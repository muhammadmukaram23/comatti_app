from fastapi import APIRouter, HTTPException, status, Depends, Header
from typing import Optional
from app.db import get_connection
from app.models.members import  MemberSummary,MemberResponse,MemberInDB,MemberUpdate,MemberCreate,MemberStatus,MemberBase
from datetime import datetime
from typing import List
from passlib.context import CryptContext
import mysql.connector
from mysql.connector import Error 
from app.auth.auth import verify_token
router = APIRouter(prefix="/members", tags=["members"], dependencies=[Depends(verify_token)],  # Applies to all endpoints
    responses={401: {"description": "Unauthorized"}})

@router.get("/", response_model=List[MemberResponse])
async def get_all_members():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        cursor.execute("SELECT * FROM members ORDER BY created_at DESC")
        members = cursor.fetchall()
        return members
    except Error as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {e}"
        )
    finally:
        cursor.close()
        connection.close()

@router.get("/{member_id}", response_model=MemberResponse)
async def get_member_by_id(member_id: int):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        cursor.execute("SELECT * FROM members WHERE member_id = %s", (member_id,))
        member = cursor.fetchone()
        
        if not member:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Member with ID {member_id} not found"
            )
        
        return member
    except Error as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {e}"
        )
    finally:
        cursor.close()
        connection.close()

@router.post("/", response_model=MemberResponse, status_code=status.HTTP_201_CREATED)
async def create_member(member: MemberCreate):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        query = """
            INSERT INTO members (first_name, last_name, email, phone, address, national_id, date_joined, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """
        values = (
            member.first_name,
            member.last_name,
            member.email,
            member.phone,
            member.address,
            member.national_id,
            member.date_joined,
            member.status.value if member.status else MemberStatus.ACTIVE.value
        )
        
        cursor.execute(query, values)
        connection.commit()
        
        # Get the newly created member
        cursor.execute("SELECT * FROM members WHERE member_id = %s", (cursor.lastrowid,))
        new_member = cursor.fetchone()
        
        return new_member
    except Error as e:
        connection.rollback()
        if "Duplicate entry" in str(e):
            if "email" in str(e):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Email already exists"
                )
            elif "national_id" in str(e):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="National ID already exists"
                )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {e}"
        )
    finally:
        cursor.close()
        connection.close()

@router.put("/{member_id}", response_model=MemberResponse)
async def update_member(member_id: int, member_update: MemberUpdate):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        # Check if member exists
        cursor.execute("SELECT * FROM members WHERE member_id = %s", (member_id,))
        existing_member = cursor.fetchone()
        
        if not existing_member:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Member with ID {member_id} not found"
            )
        
        # Build dynamic update query
        update_fields = []
        update_values = []
        
        if member_update.first_name is not None:
            update_fields.append("first_name = %s")
            update_values.append(member_update.first_name)
        
        if member_update.last_name is not None:
            update_fields.append("last_name = %s")
            update_values.append(member_update.last_name)
        
        if member_update.email is not None:
            update_fields.append("email = %s")
            update_values.append(member_update.email)
        
        if member_update.phone is not None:
            update_fields.append("phone = %s")
            update_values.append(member_update.phone)
        
        if member_update.address is not None:
            update_fields.append("address = %s")
            update_values.append(member_update.address)
        
        if member_update.national_id is not None:
            update_fields.append("national_id = %s")
            update_values.append(member_update.national_id)
        
        if member_update.date_joined is not None:
            update_fields.append("date_joined = %s")
            update_values.append(member_update.date_joined)
        
        if member_update.status is not None:
            update_fields.append("status = %s")
            update_values.append(member_update.status.value)
        
        if not update_fields:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No fields to update"
            )
        
        update_values.append(member_id)
        query = f"UPDATE members SET {', '.join(update_fields)} WHERE member_id = %s"
        
        cursor.execute(query, update_values)
        connection.commit()
        
        # Get the updated member
        cursor.execute("SELECT * FROM members WHERE member_id = %s", (member_id,))
        updated_member = cursor.fetchone()
        
        return updated_member
    except Error as e:
        connection.rollback()
        if "Duplicate entry" in str(e):
            if "email" in str(e):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Email already exists"
                )
            elif "national_id" in str(e):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="National ID already exists"
                )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {e}"
        )
    finally:
        cursor.close()
        connection.close()

@router.delete("/{member_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_member(member_id: int):
    connection = get_connection()
    cursor = connection.cursor()
    
    try:
        # Check if member exists
        cursor.execute("SELECT member_id FROM members WHERE member_id = %s", (member_id,))
        if not cursor.fetchone():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Member with ID {member_id} not found"
            )
        
        cursor.execute("DELETE FROM members WHERE member_id = %s", (member_id,))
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


@router.get("/status/{status}", response_model=List[MemberResponse])
async def get_members_by_status(status: MemberStatus):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        cursor.execute("SELECT * FROM members WHERE status = %s ORDER BY created_at DESC", (status.value,))
        members = cursor.fetchall()
        return members
    except Error as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {e}"
        )
    finally:
        cursor.close()
        connection.close()

@router.get("/search/", response_model=List[MemberSummary])
async def search_members(
    name: Optional[str] = None,
    email: Optional[str] = None,
    phone: Optional[str] = None
):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        query = "SELECT member_id, first_name, last_name, email, status FROM members WHERE 1=1"
        params = []
        
        if name:
            query += " AND (first_name LIKE %s OR last_name LIKE %s)"
            params.extend([f"%{name}%", f"%{name}%"])
        
        if email:
            query += " AND email LIKE %s"
            params.append(f"%{email}%")
        
        if phone:
            query += " AND phone LIKE %s"
            params.append(f"%{phone}%")
        
        query += " ORDER BY first_name, last_name"
        
        cursor.execute(query, params)
        members = cursor.fetchall()
        return members
    except Error as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {e}"
        )
    finally:
        cursor.close()
        connection.close()