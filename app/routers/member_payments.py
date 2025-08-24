from fastapi import APIRouter, HTTPException, status, Depends, Header,Query
from typing import Optional
from app.db import get_connection
from app.models.member_payments import MemberPaymentWithDetails,MemberPaymentSummary,MemberPaymentResponse,MemberPaymentInDB,MemberPaymentUpdate,MemberPaymentCreate,MemberPaymentBase,PaymentStatus,PaymentMethod
from datetime import datetime
from typing import List
from passlib.context import CryptContext
import mysql.connector
from mysql.connector import Error 
from app.auth.auth import verify_token
router = APIRouter(prefix="/member_payments", tags=["member_payments"], dependencies=[Depends(verify_token)],  # Applies to all endpoints
    responses={401: {"description": "Unauthorized"}})

@router.get("/", response_model=List[MemberPaymentResponse])
async def get_all_member_payments():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        cursor.execute("SELECT * FROM member_payments ORDER BY created_at DESC")
        payments = cursor.fetchall()
        return payments
    except Error as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {e}"
        )
    finally:
        cursor.close()
        connection.close()

@router.get("/{payment_id}", response_model=MemberPaymentResponse)
async def get_payment_by_id(payment_id: int):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        cursor.execute("SELECT * FROM member_payments WHERE payment_id = %s", (payment_id,))
        payment = cursor.fetchone()
        
        if not payment:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Payment with ID {payment_id} not found"
            )
        
        return payment
    except Error as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {e}"
        )
    finally:
        cursor.close()
        connection.close()

@router.post("/", response_model=MemberPaymentResponse, status_code=status.HTTP_201_CREATED)
async def create_member_payment(payment: MemberPaymentCreate):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        # Check if rosca exists
        cursor.execute("SELECT rosca_id FROM roscas WHERE rosca_id = %s", (payment.rosca_id,))
        if not cursor.fetchone():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Rosca with ID {payment.rosca_id} not found"
            )
        
        # Check if member exists
        cursor.execute("SELECT member_id FROM members WHERE member_id = %s", (payment.member_id,))
        if not cursor.fetchone():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Member with ID {payment.member_id} not found"
            )
        
        # Check if member is part of the rosca
        cursor.execute("SELECT member_id FROM rosca_members WHERE rosca_id = %s AND member_id = %s", 
                      (payment.rosca_id, payment.member_id))
        if not cursor.fetchone():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Member {payment.member_id} is not part of rosca {payment.rosca_id}"
            )
        
        # Check if recorded_by exists if provided
        if payment.recorded_by:
            cursor.execute("SELECT member_id FROM members WHERE member_id = %s", (payment.recorded_by,))
            if not cursor.fetchone():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Recorded by member with ID {payment.recorded_by} not found"
                )
        
        query = """
            INSERT INTO member_payments 
            (rosca_id, member_id, payment_date, amount_paid, payment_method, 
             cycle_number, payment_status, late_fee, notes, recorded_by)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        values = (
            payment.rosca_id,
            payment.member_id,
            payment.payment_date,
            float(payment.amount_paid),
            payment.payment_method.value if payment.payment_method else PaymentMethod.CASH.value,
            payment.cycle_number,
            payment.payment_status.value if payment.payment_status else PaymentStatus.PENDING.value,
            float(payment.late_fee) if payment.late_fee else 0.00,
            payment.notes,
            payment.recorded_by
        )
        
        cursor.execute(query, values)
        connection.commit()
        
        # Get the newly created payment
        cursor.execute("SELECT * FROM member_payments WHERE payment_id = %s", (cursor.lastrowid,))
        new_payment = cursor.fetchone()
        
        return new_payment
    except Error as e:
        connection.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {e}"
        )
    finally:
        cursor.close()
        connection.close()

@router.put("/{payment_id}", response_model=MemberPaymentResponse)
async def update_member_payment(payment_id: int, payment_update: MemberPaymentUpdate):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        # Check if payment exists
        cursor.execute("SELECT * FROM member_payments WHERE payment_id = %s", (payment_id,))
        existing_payment = cursor.fetchone()
        
        if not existing_payment:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Payment with ID {payment_id} not found"
            )
        
        # Build dynamic update query
        update_fields = []
        update_values = []
        
        if payment_update.payment_date is not None:
            update_fields.append("payment_date = %s")
            update_values.append(payment_update.payment_date)
        
        if payment_update.amount_paid is not None:
            update_fields.append("amount_paid = %s")
            update_values.append(float(payment_update.amount_paid))
        
        if payment_update.payment_method is not None:
            update_fields.append("payment_method = %s")
            update_values.append(payment_update.payment_method.value)
        
        if payment_update.cycle_number is not None:
            update_fields.append("cycle_number = %s")
            update_values.append(payment_update.cycle_number)
        
        if payment_update.payment_status is not None:
            update_fields.append("payment_status = %s")
            update_values.append(payment_update.payment_status.value)
        
        if payment_update.late_fee is not None:
            update_fields.append("late_fee = %s")
            update_values.append(float(payment_update.late_fee))
        
        if payment_update.notes is not None:
            update_fields.append("notes = %s")
            update_values.append(payment_update.notes)
        
        if payment_update.recorded_by is not None:
            # Check if recorded_by exists
            cursor.execute("SELECT member_id FROM members WHERE member_id = %s", (payment_update.recorded_by,))
            if not cursor.fetchone():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Recorded by member with ID {payment_update.recorded_by} not found"
                )
            update_fields.append("recorded_by = %s")
            update_values.append(payment_update.recorded_by)
        
        if not update_fields:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No fields to update"
            )
        
        update_values.append(payment_id)
        query = f"UPDATE member_payments SET {', '.join(update_fields)} WHERE payment_id = %s"
        
        cursor.execute(query, update_values)
        connection.commit()
        
        # Get the updated payment
        cursor.execute("SELECT * FROM member_payments WHERE payment_id = %s", (payment_id,))
        updated_payment = cursor.fetchone()
        
        return updated_payment
    except Error as e:
        connection.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {e}"
        )
    finally:
        cursor.close()
        connection.close()

@router.delete("/{payment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_member_payment(payment_id: int):
    connection = get_connection()
    cursor = connection.cursor()
    
    try:
        # Check if payment exists
        cursor.execute("SELECT payment_id FROM member_payments WHERE payment_id = %s", (payment_id,))
        if not cursor.fetchone():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Payment with ID {payment_id} not found"
            )
        
        cursor.execute("DELETE FROM member_payments WHERE payment_id = %s", (payment_id,))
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

@router.get("/rosca/{rosca_id}", response_model=List[MemberPaymentWithDetails])
async def get_payments_by_rosca(rosca_id: int):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        query = """
            SELECT mp.*, m.first_name as member_first_name, m.last_name as member_last_name, 
                   r.group_name as rosca_name, 
                   CONCAT(rec.first_name, ' ', rec.last_name) as recorded_by_name
            FROM member_payments mp
            JOIN members m ON mp.member_id = m.member_id
            JOIN roscas r ON mp.rosca_id = r.rosca_id
            LEFT JOIN members rec ON mp.recorded_by = rec.member_id
            WHERE mp.rosca_id = %s
            ORDER BY mp.payment_date DESC, mp.created_at DESC
        """
        cursor.execute(query, (rosca_id,))
        payments = cursor.fetchall()
        return payments
    except Error as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {e}"
        )
    finally:
        cursor.close()
        connection.close()

@router.get("/member/{member_id}", response_model=List[MemberPaymentWithDetails])
async def get_payments_by_member(member_id: int):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        query = """
            SELECT mp.*, m.first_name as member_first_name, m.last_name as member_last_name, 
                   r.group_name as rosca_name, 
                   CONCAT(rec.first_name, ' ', rec.last_name) as recorded_by_name
            FROM member_payments mp
            JOIN members m ON mp.member_id = m.member_id
            JOIN roscas r ON mp.rosca_id = r.rosca_id
            LEFT JOIN members rec ON mp.recorded_by = rec.member_id
            WHERE mp.member_id = %s
            ORDER BY mp.payment_date DESC, mp.created_at DESC
        """
        cursor.execute(query, (member_id,))
        payments = cursor.fetchall()
        return payments
    except Error as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {e}"
        )
    finally:
        cursor.close()
        connection.close()

@router.get("/status/{status}", response_model=List[MemberPaymentResponse])
async def get_payments_by_status(status: PaymentStatus):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        cursor.execute("SELECT * FROM member_payments WHERE payment_status = %s ORDER BY created_at DESC", (status.value,))
        payments = cursor.fetchall()
        return payments
    except Error as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {e}"
        )
    finally:
        cursor.close()
        connection.close()

@router.get("/cycle/{rosca_id}/{cycle_number}", response_model=List[MemberPaymentWithDetails])
async def get_payments_by_cycle(rosca_id: int, cycle_number: int):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        query = """
            SELECT mp.*, m.first_name as member_first_name, m.last_name as member_last_name, 
                   r.group_name as rosca_name, 
                   CONCAT(rec.first_name, ' ', rec.last_name) as recorded_by_name
            FROM member_payments mp
            JOIN members m ON mp.member_id = m.member_id
            JOIN roscas r ON mp.rosca_id = r.rosca_id
            LEFT JOIN members rec ON mp.recorded_by = rec.member_id
            WHERE mp.rosca_id = %s AND mp.cycle_number = %s
            ORDER BY mp.payment_date DESC
        """
        cursor.execute(query, (rosca_id, cycle_number))
        payments = cursor.fetchall()
        return payments
    except Error as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {e}"
        )
    finally:
        cursor.close()
        connection.close()