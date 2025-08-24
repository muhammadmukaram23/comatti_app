from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import date, datetime
from enum import Enum
from decimal import Decimal

class TransactionType(str, Enum):
    PAYOUT = "payout"
    PENALTY = "penalty"
    BONUS = "bonus"
    FEE = "fee"
    REFUND = "refund"

class TransactionStatus(str, Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    CANCELLED = "cancelled"

class TransactionBase(BaseModel):
    rosca_id: int
    recipient_member_id: Optional[int] = None
    transaction_type: TransactionType
    amount: Decimal = Field(..., gt=0)
    transaction_date: date
    cycle_number: int = Field(..., ge=1)
    description: Optional[str] = None
    status: Optional[TransactionStatus] = TransactionStatus.PENDING
    processed_by: Optional[int] = None

class TransactionCreate(TransactionBase):
    pass

class TransactionUpdate(BaseModel):
    recipient_member_id: Optional[int] = None
    transaction_type: Optional[TransactionType] = None
    amount: Optional[Decimal] = Field(None, gt=0)
    transaction_date: Optional[date] = None
    cycle_number: Optional[int] = Field(None, ge=1)
    description: Optional[str] = None
    status: Optional[TransactionStatus] = None
    processed_by: Optional[int] = None

class TransactionInDB(TransactionBase):
    transaction_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
        use_enum_values = True
        arbitrary_types_allowed = True

class TransactionResponse(TransactionInDB):
    pass

class TransactionSummary(BaseModel):
    transaction_id: int
    rosca_id: int
    transaction_type: TransactionType
    amount: Decimal
    transaction_date: date
    status: TransactionStatus
    cycle_number: int

    class Config:
        use_enum_values = True
        arbitrary_types_allowed = True

# Extended models with details
class TransactionWithDetails(TransactionResponse):
    rosca_name: str
    recipient_name: Optional[str] = None
    processed_by_name: Optional[str] = None

    class Config:
        from_attributes = True