from fastapi import APIRouter, HTTPException, status, Depends, Header,Query
from typing import Optional
from app.db import get_connection
from app.models.rosca_member import RoscaMemberWithDetails,RoscaMemberSummary,RoscaMemberResponse,RoscaMemberInDB,RoscaMemberUpdate,RoscaMemberCreate,RoscaMemberBase,RoscaMemberStatus
from datetime import datetime
from typing import List
from passlib.context import CryptContext
import mysql.connector
from mysql.connector import Error 
from app.auth.auth import verify_token
router = APIRouter(prefix="/rosca_members", tags=["rosca_members"], dependencies=[Depends(verify_token)],  # Applies to all endpoints
    responses={401: {"description": "Unauthorized"}})


@router.get("/", response_model=List[RoscaMemberResponse])
async def get_all_rosca_members():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        cursor.execute("SELECT * FROM rosca_members ORDER BY created_at DESC")
        rosca_members = cursor.fetchall()
        return rosca_members
    except Error as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {e}"
        )
    finally:
        cursor.close()
        connection.close()

@router.get("/{rosca_member_id}", response_model=RoscaMemberResponse)
async def get_rosca_member_by_id(rosca_member_id: int):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        cursor.execute("SELECT * FROM rosca_members WHERE rosca_member_id = %s", (rosca_member_id,))
        rosca_member = cursor.fetchone()
        
        if not rosca_member:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Rosca member with ID {rosca_member_id} not found"
            )
        
        return rosca_member
    except Error as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {e}"
        )
    finally:
        cursor.close()
        connection.close()

@router.post("/", response_model=RoscaMemberResponse, status_code=status.HTTP_201_CREATED)
async def create_rosca_member(rosca_member: RoscaMemberCreate):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        # Check if rosca exists
        cursor.execute("SELECT rosca_id, max_members, current_members FROM roscas WHERE rosca_id = %s", (rosca_member.rosca_id,))
        rosca = cursor.fetchone()
        if not rosca:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Rosca with ID {rosca_member.rosca_id} not found"
            )
        
        # Check if member exists
        cursor.execute("SELECT member_id FROM members WHERE member_id = %s", (rosca_member.member_id,))
        if not cursor.fetchone():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Member with ID {rosca_member.member_id} not found"
            )
        
        # Check if position is available
        cursor.execute("SELECT position_number FROM rosca_members WHERE rosca_id = %s AND position_number = %s", 
                      (rosca_member.rosca_id, rosca_member.position_number))
        if cursor.fetchone():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Position {rosca_member.position_number} is already taken in this rosca"
            )
        
        # Check if member is already in this rosca
        cursor.execute("SELECT member_id FROM rosca_members WHERE rosca_id = %s AND member_id = %s", 
                      (rosca_member.rosca_id, rosca_member.member_id))
        if cursor.fetchone():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Member is already part of this rosca"
            )
        
        # Check if rosca has available slots
        if rosca['current_members'] >= rosca['max_members']:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Rosca is already full (max {rosca['max_members']} members)"
            )
        
        query = """
            INSERT INTO rosca_members (rosca_id, member_id, position_number, 
                                     payout_received, payout_date, join_date, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        values = (
            rosca_member.rosca_id,
            rosca_member.member_id,
            rosca_member.position_number,
            rosca_member.payout_received,
            rosca_member.payout_date,
            rosca_member.join_date,
            rosca_member.status.value if rosca_member.status else RoscaMemberStatus.ACTIVE.value
        )
        
        cursor.execute(query, values)
        
        # Update rosca current_members count
        cursor.execute("UPDATE roscas SET current_members = current_members + 1 WHERE rosca_id = %s", 
                      (rosca_member.rosca_id,))
        
        connection.commit()
        
        # Get the newly created rosca member
        cursor.execute("SELECT * FROM rosca_members WHERE rosca_member_id = %s", (cursor.lastrowid,))
        new_rosca_member = cursor.fetchone()
        
        return new_rosca_member
    except Error as e:
        connection.rollback()
        if "Duplicate entry" in str(e):
            if "unique_member_rosca" in str(e):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Member is already part of this rosca"
                )
            elif "unique_position" in str(e):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Position number is already taken in this rosca"
                )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {e}"
        )
    finally:
        cursor.close()
        connection.close()

@router.put("/{rosca_member_id}", response_model=RoscaMemberResponse)
async def update_rosca_member(rosca_member_id: int, rosca_member_update: RoscaMemberUpdate):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        # Check if rosca member exists
        cursor.execute("SELECT * FROM rosca_members WHERE rosca_member_id = %s", (rosca_member_id,))
        existing_rosca_member = cursor.fetchone()
        
        if not existing_rosca_member:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Rosca member with ID {rosca_member_id} not found"
            )
        
        # Build dynamic update query
        update_fields = []
        update_values = []
        
        if rosca_member_update.position_number is not None:
            # Check if new position is available
            if rosca_member_update.position_number != existing_rosca_member['position_number']:
                cursor.execute("SELECT position_number FROM rosca_members WHERE rosca_id = %s AND position_number = %s", 
                              (existing_rosca_member['rosca_id'], rosca_member_update.position_number))
                if cursor.fetchone():
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Position {rosca_member_update.position_number} is already taken in this rosca"
                    )
            update_fields.append("position_number = %s")
            update_values.append(rosca_member_update.position_number)
        
        if rosca_member_update.payout_received is not None:
            update_fields.append("payout_received = %s")
            update_values.append(rosca_member_update.payout_received)
        
        if rosca_member_update.payout_date is not None:
            update_fields.append("payout_date = %s")
            update_values.append(rosca_member_update.payout_date)
        
        if rosca_member_update.status is not None:
            update_fields.append("status = %s")
            update_values.append(rosca_member_update.status.value)
        
        if not update_fields:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No fields to update"
            )
        
        update_values.append(rosca_member_id)
        query = f"UPDATE rosca_members SET {', '.join(update_fields)} WHERE rosca_member_id = %s"
        
        cursor.execute(query, update_values)
        connection.commit()
        
        # Get the updated rosca member
        cursor.execute("SELECT * FROM rosca_members WHERE rosca_member_id = %s", (rosca_member_id,))
        updated_rosca_member = cursor.fetchone()
        
        return updated_rosca_member
    except Error as e:
        connection.rollback()
        if "Duplicate entry" in str(e) and "unique_position" in str(e):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Position number is already taken in this rosca"
            )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {e}"
        )
    finally:
        cursor.close()
        connection.close()

@router.delete("/{rosca_member_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_rosca_member(rosca_member_id: int):
    connection = get_connection()
    cursor = connection.cursor()
    
    try:
        # Check if rosca member exists and get rosca_id
        cursor.execute("SELECT rosca_id FROM rosca_members WHERE rosca_member_id = %s", (rosca_member_id,))
        rosca_member = cursor.fetchone()
        
        if not rosca_member:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Rosca member with ID {rosca_member_id} not found"
            )
        
        cursor.execute("DELETE FROM rosca_members WHERE rosca_member_id = %s", (rosca_member_id,))
        
        # Update rosca current_members count
        cursor.execute("UPDATE roscas SET current_members = current_members - 1 WHERE rosca_id = %s", 
                      (rosca_member['rosca_id'],))
        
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

@router.get("/rosca/{rosca_id}", response_model=List[RoscaMemberWithDetails])
async def get_members_by_rosca(rosca_id: int):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        query = """
            SELECT rm.*, m.first_name as member_first_name, m.last_name as member_last_name, 
                   r.group_name as rosca_name
            FROM rosca_members rm
            JOIN members m ON rm.member_id = m.member_id
            JOIN roscas r ON rm.rosca_id = r.rosca_id
            WHERE rm.rosca_id = %s
            ORDER BY rm.position_number
        """
        cursor.execute(query, (rosca_id,))
        rosca_members = cursor.fetchall()
        return rosca_members
    except Error as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {e}"
        )
    finally:
        cursor.close()
        connection.close()

@router.get("/member/{member_id}", response_model=List[RoscaMemberWithDetails])
async def get_roscas_by_member(member_id: int):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        query = """
            SELECT rm.*, m.first_name as member_first_name, m.last_name as member_last_name, 
                   r.group_name as rosca_name
            FROM rosca_members rm
            JOIN members m ON rm.member_id = m.member_id
            JOIN roscas r ON rm.rosca_id = r.rosca_id
            WHERE rm.member_id = %s
            ORDER BY r.created_at DESC
        """
        cursor.execute(query, (member_id,))
        rosca_members = cursor.fetchall()
        return rosca_members
    except Error as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {e}"
        )
    finally:
        cursor.close()
        connection.close()

@router.get("/status/{status}", response_model=List[RoscaMemberResponse])
async def get_rosca_members_by_status(status: RoscaMemberStatus):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        cursor.execute("SELECT * FROM rosca_members WHERE status = %s ORDER BY created_at DESC", (status.value,))
        rosca_members = cursor.fetchall()
        return rosca_members
    except Error as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {e}"
        )
    finally:
        cursor.close()
        connection.close()