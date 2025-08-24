from fastapi import APIRouter, HTTPException, status, Depends, Header, Query
from typing import Optional
from app.db import get_connection
from app.models.roscas import RoscaSummary,RoscaResponse,RoscaInDB,RoscaUpdate,RoscaCreate,RoscaBase,RoscaStatus
from datetime import datetime
from typing import List
from passlib.context import CryptContext
import mysql.connector
from mysql.connector import Error 
from app.auth.auth import verify_token
router = APIRouter(prefix="/roscas", tags=["roscas"], dependencies=[Depends(verify_token)],  # Applies to all endpoints
    responses={401: {"description": "Unauthorized"}})

@router.get("/", response_model=List[RoscaResponse])
async def get_all_roscas():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        cursor.execute("SELECT * FROM roscas ORDER BY created_at DESC")
        roscas = cursor.fetchall()
        return roscas
    except Error as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {e}"
        )
    finally:
        cursor.close()
        connection.close()

@router.get("/{rosca_id}", response_model=RoscaResponse)
async def get_rosca_by_id(rosca_id: int):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        cursor.execute("SELECT * FROM roscas WHERE rosca_id = %s", (rosca_id,))
        rosca = cursor.fetchone()
        
        if not rosca:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Rosca with ID {rosca_id} not found"
            )
        
        return rosca
    except Error as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {e}"
        )
    finally:
        cursor.close()
        connection.close()

@router.post("/", response_model=RoscaResponse, status_code=status.HTTP_201_CREATED)
async def create_rosca(rosca: RoscaCreate):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        # Check if creator exists
        cursor.execute("SELECT member_id FROM members WHERE member_id = %s", (rosca.created_by,))
        if not cursor.fetchone():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Member with ID {rosca.created_by} not found"
            )
        
        query = """
            INSERT INTO roscas (group_name, description, contribution_amount, 
                              cycle_duration_days, max_members, start_date, status, created_by)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """
        values = (
            rosca.group_name,
            rosca.description,
            float(rosca.contribution_amount),  # Convert Decimal to float for MySQL
            rosca.cycle_duration_days,
            rosca.max_members,
            rosca.start_date,
            rosca.status.value if rosca.status else RoscaStatus.PLANNING.value,
            rosca.created_by
        )
        
        cursor.execute(query, values)
        connection.commit()
        
        # Get the newly created rosca
        cursor.execute("SELECT * FROM roscas WHERE rosca_id = %s", (cursor.lastrowid,))
        new_rosca = cursor.fetchone()
        
        return new_rosca
    except Error as e:
        connection.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {e}"
        )
    finally:
        cursor.close()
        connection.close()

@router.put("/{rosca_id}", response_model=RoscaResponse)
async def update_rosca(rosca_id: int, rosca_update: RoscaUpdate):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        # Check if rosca exists
        cursor.execute("SELECT * FROM roscas WHERE rosca_id = %s", (rosca_id,))
        existing_rosca = cursor.fetchone()
        
        if not existing_rosca:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Rosca with ID {rosca_id} not found"
            )
        
        # Build dynamic update query
        update_fields = []
        update_values = []
        
        if rosca_update.group_name is not None:
            update_fields.append("group_name = %s")
            update_values.append(rosca_update.group_name)
        
        if rosca_update.description is not None:
            update_fields.append("description = %s")
            update_values.append(rosca_update.description)
        
        if rosca_update.contribution_amount is not None:
            update_fields.append("contribution_amount = %s")
            update_values.append(float(rosca_update.contribution_amount))
        
        if rosca_update.cycle_duration_days is not None:
            update_fields.append("cycle_duration_days = %s")
            update_values.append(rosca_update.cycle_duration_days)
        
        if rosca_update.max_members is not None:
            update_fields.append("max_members = %s")
            update_values.append(rosca_update.max_members)
        
        if rosca_update.start_date is not None:
            update_fields.append("start_date = %s")
            update_values.append(rosca_update.start_date)
        
        if rosca_update.status is not None:
            update_fields.append("status = %s")
            update_values.append(rosca_update.status.value)
        
        if rosca_update.created_by is not None:
            # Check if new creator exists
            cursor.execute("SELECT member_id FROM members WHERE member_id = %s", (rosca_update.created_by,))
            if not cursor.fetchone():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Member with ID {rosca_update.created_by} not found"
                )
            update_fields.append("created_by = %s")
            update_values.append(rosca_update.created_by)
        
        if not update_fields:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No fields to update"
            )
        
        update_values.append(rosca_id)
        query = f"UPDATE roscas SET {', '.join(update_fields)} WHERE rosca_id = %s"
        
        cursor.execute(query, update_values)
        connection.commit()
        
        # Get the updated rosca
        cursor.execute("SELECT * FROM roscas WHERE rosca_id = %s", (rosca_id,))
        updated_rosca = cursor.fetchone()
        
        return updated_rosca
    except Error as e:
        connection.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {e}"
        )
    finally:
        cursor.close()
        connection.close()

@router.delete("/{rosca_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_rosca(rosca_id: int):
    connection = get_connection()
    cursor = connection.cursor()
    
    try:
        # Check if rosca exists
        cursor.execute("SELECT rosca_id FROM roscas WHERE rosca_id = %s", (rosca_id,))
        if not cursor.fetchone():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Rosca with ID {rosca_id} not found"
            )
        
        cursor.execute("DELETE FROM roscas WHERE rosca_id = %s", (rosca_id,))
        connection.commit()
        
        return None
    except Error as e:
        connection.rollback()
        # Check if foreign key constraint violation
        if "foreign key constraint" in str(e).lower():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot delete rosca as it is referenced by other records"
            )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {e}"
        )
    finally:
        cursor.close()
        connection.close()

@router.get("/status/{status}", response_model=List[RoscaResponse])
async def get_roscas_by_status(status: RoscaStatus):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        cursor.execute("SELECT * FROM roscas WHERE status = %s ORDER BY created_at DESC", (status.value,))
        roscas = cursor.fetchall()
        return roscas
    except Error as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {e}"
        )
    finally:
        cursor.close()
        connection.close()

@router.get("/creator/{member_id}", response_model=List[RoscaResponse])
async def get_roscas_by_creator(member_id: int):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        cursor.execute("SELECT * FROM roscas WHERE created_by = %s ORDER BY created_at DESC", (member_id,))
        roscas = cursor.fetchall()
        return roscas
    except Error as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {e}"
        )
    finally:
        cursor.close()
        connection.close()

@router.get("/search/", response_model=List[RoscaSummary])
async def search_roscas(
    name: Optional[str] = Query(None),
    min_amount: Optional[float] = Query(None, ge=0),
    max_amount: Optional[float] = Query(None, ge=0),
    status: Optional[RoscaStatus] = None
):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        query = "SELECT rosca_id, group_name, contribution_amount, max_members, current_members, status, start_date FROM roscas WHERE 1=1"
        params = []
        
        if name:
            query += " AND group_name LIKE %s"
            params.append(f"%{name}%")
        
        if min_amount is not None:
            query += " AND contribution_amount >= %s"
            params.append(min_amount)
        
        if max_amount is not None:
            query += " AND contribution_amount <= %s"
            params.append(max_amount)
        
        if status:
            query += " AND status = %s"
            params.append(status.value)
        
        query += " ORDER BY group_name"
        
        cursor.execute(query, params)
        roscas = cursor.fetchall()
        return roscas
    except Error as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {e}"
        )
    finally:
        cursor.close()
        connection.close()