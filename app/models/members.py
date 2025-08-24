from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import date, datetime
from enum import Enum

class MemberStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    SUSPENDED = "suspended"

class MemberBase(BaseModel):
    first_name: str
    last_name: str
    email: Optional[EmailStr] = None
    phone: str
    address: Optional[str] = None
    national_id: Optional[str] = None
    date_joined: date
    status: Optional[MemberStatus] = MemberStatus.ACTIVE

class MemberCreate(MemberBase):
    pass

class MemberUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    national_id: Optional[str] = None
    date_joined: Optional[date] = None
    status: Optional[MemberStatus] = None

class MemberInDB(MemberBase):
    member_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
        use_enum_values = True

class MemberResponse(MemberInDB):
    pass

class MemberSummary(BaseModel):
    member_id: int
    first_name: str
    last_name: str
    email: Optional[str] = None
    status: MemberStatus

    class Config:
        use_enum_values = True