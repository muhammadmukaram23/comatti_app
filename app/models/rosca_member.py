from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import date, datetime
from enum import Enum

class RoscaMemberStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    DEFAULTED = "defaulted"

class RoscaMemberBase(BaseModel):
    rosca_id: int
    member_id: int
    position_number: int = Field(..., ge=1)
    payout_received: Optional[bool] = False
    payout_date: Optional[date] = None
    join_date: date
    status: Optional[RoscaMemberStatus] = RoscaMemberStatus.ACTIVE

class RoscaMemberCreate(RoscaMemberBase):
    pass

class RoscaMemberUpdate(BaseModel):
    position_number: Optional[int] = Field(None, ge=1)
    payout_received: Optional[bool] = None
    payout_date: Optional[date] = None
    status: Optional[RoscaMemberStatus] = None

class RoscaMemberInDB(RoscaMemberBase):
    rosca_member_id: int
    created_at: datetime

    class Config:
        from_attributes = True
        use_enum_values = True

class RoscaMemberResponse(RoscaMemberInDB):
    pass

class RoscaMemberSummary(BaseModel):
    rosca_member_id: int
    rosca_id: int
    member_id: int
    position_number: int
    payout_received: bool
    status: RoscaMemberStatus
    join_date: date

    class Config:
        use_enum_values = True

# Extended models with member/rosca details
class RoscaMemberWithDetails(RoscaMemberResponse):
    member_first_name: str
    member_last_name: str
    rosca_name: str

    class Config:
        from_attributes = True