from fastapi import APIRouter, HTTPException, status, Depends, Header,Query
from typing import Optional
from app.db import get_connection
from app.models.transactions import TransactionWithDetails,TransactionSummary,TransactionResponse,TransactionInDB,TransactionUpdate,TransactionCreate,TransactionBase,TransactionStatus,TransactionType
from datetime import datetime
from typing import List
from passlib.context import CryptContext
import mysql.connector
from mysql.connector import Error 
from app.auth.auth import verify_token
router = APIRouter(prefix="/transactions", tags=["transactions"], dependencies=[Depends(verify_token)],  # Applies to all endpoints
    responses={401: {"description": "Unauthorized"}})


@router.get("/", response_model=List[TransactionResponse])
async def get_all_transactions():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        cursor.execute("SELECT * FROM transactions ORDER BY created_at DESC")
        transactions = cursor.fetchall()
        return transactions
    except Error as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {e}"
        )
    finally:
        cursor.close()
        connection.close()

@router.get("/{transaction_id}", response_model=TransactionResponse)
async def get_transaction_by_id(transaction_id: int):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        cursor.execute("SELECT * FROM transactions WHERE transaction_id = %s", (transaction_id,))
        transaction = cursor.fetchone()
        
        if not transaction:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Transaction with ID {transaction_id} not found"
            )
        
        return transaction
    except Error as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {e}"
        )
    finally:
        cursor.close()
        connection.close()

@router.post("/", response_model=TransactionResponse, status_code=status.HTTP_201_CREATED)
async def create_transaction(transaction: TransactionCreate):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        # Check if rosca exists
        cursor.execute("SELECT rosca_id FROM roscas WHERE rosca_id = %s", (transaction.rosca_id,))
        if not cursor.fetchone():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Rosca with ID {transaction.rosca_id} not found"
            )
        
        # Check if recipient member exists if provided
        if transaction.recipient_member_id:
            cursor.execute("SELECT member_id FROM members WHERE member_id = %s", (transaction.recipient_member_id,))
            if not cursor.fetchone():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Recipient member with ID {transaction.recipient_member_id} not found"
                )
            
            # For payout transactions, check if recipient is part of the rosca
            if transaction.transaction_type == TransactionType.PAYOUT:
                cursor.execute("SELECT member_id FROM rosca_members WHERE rosca_id = %s AND member_id = %s", 
                              (transaction.rosca_id, transaction.recipient_member_id))
                if not cursor.fetchone():
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Recipient member {transaction.recipient_member_id} is not part of rosca {transaction.rosca_id}"
                    )
        
        # Check if processed_by exists if provided
        if transaction.processed_by:
            cursor.execute("SELECT member_id FROM members WHERE member_id = %s", (transaction.processed_by,))
            if not cursor.fetchone():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Processed by member with ID {transaction.processed_by} not found"
                )
        
        query = """
            INSERT INTO transactions 
            (rosca_id, recipient_member_id, transaction_type, amount, transaction_date, 
             cycle_number, description, status, processed_by)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        values = (
            transaction.rosca_id,
            transaction.recipient_member_id,
            transaction.transaction_type.value,
            float(transaction.amount),
            transaction.transaction_date,
            transaction.cycle_number,
            transaction.description,
            transaction.status.value if transaction.status else TransactionStatus.PENDING.value,
            transaction.processed_by
        )
        
        cursor.execute(query, values)
        connection.commit()
        
        # Get the newly created transaction
        cursor.execute("SELECT * FROM transactions WHERE transaction_id = %s", (cursor.lastrowid,))
        new_transaction = cursor.fetchone()
        
        return new_transaction
    except Error as e:
        connection.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {e}"
        )
    finally:
        cursor.close()
        connection.close()

@router.put("/{transaction_id}", response_model=TransactionResponse)
async def update_transaction(transaction_id: int, transaction_update: TransactionUpdate):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        # Check if transaction exists
        cursor.execute("SELECT * FROM transactions WHERE transaction_id = %s", (transaction_id,))
        existing_transaction = cursor.fetchone()
        
        if not existing_transaction:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Transaction with ID {transaction_id} not found"
            )
        
        # Build dynamic update query
        update_fields = []
        update_values = []
        
        if transaction_update.recipient_member_id is not None:
            if transaction_update.recipient_member_id == 0:  # Handle null case
                update_fields.append("recipient_member_id = NULL")
            else:
                # Check if recipient member exists
                cursor.execute("SELECT member_id FROM members WHERE member_id = %s", (transaction_update.recipient_member_id,))
                if not cursor.fetchone():
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Recipient member with ID {transaction_update.recipient_member_id} not found"
                    )
                update_fields.append("recipient_member_id = %s")
                update_values.append(transaction_update.recipient_member_id)
        
        if transaction_update.transaction_type is not None:
            update_fields.append("transaction_type = %s")
            update_values.append(transaction_update.transaction_type.value)
        
        if transaction_update.amount is not None:
            update_fields.append("amount = %s")
            update_values.append(float(transaction_update.amount))
        
        if transaction_update.transaction_date is not None:
            update_fields.append("transaction_date = %s")
            update_values.append(transaction_update.transaction_date)
        
        if transaction_update.cycle_number is not None:
            update_fields.append("cycle_number = %s")
            update_values.append(transaction_update.cycle_number)
        
        if transaction_update.description is not None:
            update_fields.append("description = %s")
            update_values.append(transaction_update.description)
        
        if transaction_update.status is not None:
            update_fields.append("status = %s")
            update_values.append(transaction_update.status.value)
        
        if transaction_update.processed_by is not None:
            if transaction_update.processed_by == 0:  # Handle null case
                update_fields.append("processed_by = NULL")
            else:
                # Check if processed_by exists
                cursor.execute("SELECT member_id FROM members WHERE member_id = %s", (transaction_update.processed_by,))
                if not cursor.fetchone():
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Processed by member with ID {transaction_update.processed_by} not found"
                    )
                update_fields.append("processed_by = %s")
                update_values.append(transaction_update.processed_by)
        
        if not update_fields:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No fields to update"
            )
        
        update_values.append(transaction_id)
        query = f"UPDATE transactions SET {', '.join(update_fields)} WHERE transaction_id = %s"
        
        cursor.execute(query, update_values)
        connection.commit()
        
        # Get the updated transaction
        cursor.execute("SELECT * FROM transactions WHERE transaction_id = %s", (transaction_id,))
        updated_transaction = cursor.fetchone()
        
        return updated_transaction
    except Error as e:
        connection.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {e}"
        )
    finally:
        cursor.close()
        connection.close()

@router.delete("/{transaction_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_transaction(transaction_id: int):
    connection = get_connection()
    cursor = connection.cursor()
    
    try:
        # Check if transaction exists
        cursor.execute("SELECT transaction_id FROM transactions WHERE transaction_id = %s", (transaction_id,))
        if not cursor.fetchone():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Transaction with ID {transaction_id} not found"
            )
        
        cursor.execute("DELETE FROM transactions WHERE transaction_id = %s", (transaction_id,))
        connection.commit()
        
        return None
    except Error as e:
        connection.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {e}"
        )
    finally:
        cursor.close()
        connection.close()

@router.get("/rosca/{rosca_id}", response_model=List[TransactionWithDetails])
async def get_transactions_by_rosca(rosca_id: int):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        query = """
            SELECT t.*, r.group_name as rosca_name, 
                   CONCAT(rm.first_name, ' ', rm.last_name) as recipient_name,
                   CONCAT(pm.first_name, ' ', pm.last_name) as processed_by_name
            FROM transactions t
            JOIN roscas r ON t.rosca_id = r.rosca_id
            LEFT JOIN members rm ON t.recipient_member_id = rm.member_id
            LEFT JOIN members pm ON t.processed_by = pm.member_id
            WHERE t.rosca_id = %s
            ORDER BY t.transaction_date DESC, t.created_at DESC
        """
        cursor.execute(query, (rosca_id,))
        transactions = cursor.fetchall()
        return transactions
    except Error as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {e}"
        )
    finally:
        cursor.close()
        connection.close()

@router.get("/member/{member_id}", response_model=List[TransactionWithDetails])
async def get_transactions_by_member(member_id: int):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        query = """
            SELECT t.*, r.group_name as rosca_name, 
                   CONCAT(rm.first_name, ' ', rm.last_name) as recipient_name,
                   CONCAT(pm.first_name, ' ', pm.last_name) as processed_by_name
            FROM transactions t
            JOIN roscas r ON t.rosca_id = r.rosca_id
            LEFT JOIN members rm ON t.recipient_member_id = rm.member_id
            LEFT JOIN members pm ON t.processed_by = pm.member_id
            WHERE t.recipient_member_id = %s OR t.processed_by = %s
            ORDER BY t.transaction_date DESC, t.created_at DESC
        """
        cursor.execute(query, (member_id, member_id))
        transactions = cursor.fetchall()
        return transactions
    except Error as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {e}"
        )
    finally:
        cursor.close()
        connection.close()

@router.get("/status/{status}", response_model=List[TransactionResponse])
async def get_transactions_by_status(status: TransactionStatus):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        cursor.execute("SELECT * FROM transactions WHERE status = %s ORDER BY created_at DESC", (status.value,))
        transactions = cursor.fetchall()
        return transactions
    except Error as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {e}"
        )
    finally:
        cursor.close()
        connection.close()

@router.get("/type/{transaction_type}", response_model=List[TransactionResponse])
async def get_transactions_by_type(transaction_type: TransactionType):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        cursor.execute("SELECT * FROM transactions WHERE transaction_type = %s ORDER BY created_at DESC", (transaction_type.value,))
        transactions = cursor.fetchall()
        return transactions
    except Error as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {e}"
        )
    finally:
        cursor.close()
        connection.close()

@router.get("/cycle/{rosca_id}/{cycle_number}", response_model=List[TransactionWithDetails])
async def get_transactions_by_cycle(rosca_id: int, cycle_number: int):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        query = """
            SELECT t.*, r.group_name as rosca_name, 
                   CONCAT(rm.first_name, ' ', rm.last_name) as recipient_name,
                   CONCAT(pm.first_name, ' ', pm.last_name) as processed_by_name
            FROM transactions t
            JOIN roscas r ON t.rosca_id = r.rosca_id
            LEFT JOIN members rm ON t.recipient_member_id = rm.member_id
            LEFT JOIN members pm ON t.processed_by = pm.member_id
            WHERE t.rosca_id = %s AND t.cycle_number = %s
            ORDER BY t.transaction_date DESC
        """
        cursor.execute(query, (rosca_id, cycle_number))
        transactions = cursor.fetchall()
        return transactions
    except Error as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {e}"
        )
    finally:
        cursor.close()
        connection.close()