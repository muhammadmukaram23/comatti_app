from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import date, datetime
from enum import Enum
from decimal import Decimal

class RoscaStatus(str, Enum):
    PLANNING = "planning"
    ACTIVE = "active"
    COMPLETED = "completed"
    CANCELLED = "cancelled"

class RoscaBase(BaseModel):
    group_name: str = Field(..., max_length=100)
    description: Optional[str] = None
    contribution_amount: Decimal = Field(..., gt=0)
    cycle_duration_days: int = Field(default=30, ge=1)
    max_members: int = Field(default=12, ge=1)
    start_date: date
    status: Optional[RoscaStatus] = RoscaStatus.PLANNING
    created_by: int

class RoscaCreate(RoscaBase):
    pass

class RoscaUpdate(BaseModel):
    group_name: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = None
    contribution_amount: Optional[Decimal] = Field(None, gt=0)
    cycle_duration_days: Optional[int] = Field(None, ge=1)
    max_members: Optional[int] = Field(None, ge=1)
    start_date: Optional[date] = None
    status: Optional[RoscaStatus] = None
    created_by: Optional[int] = None

class RoscaInDB(RoscaBase):
    rosca_id: int
    current_members: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
        use_enum_values = True
        arbitrary_types_allowed = True

class RoscaResponse(RoscaInDB):
    pass

class RoscaSummary(BaseModel):
    rosca_id: int
    group_name: str
    contribution_amount: Decimal
    max_members: int
    current_members: int
    status: RoscaStatus
    start_date: date

    class Config:
        use_enum_values = True
        arbitrary_types_allowed = True