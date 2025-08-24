from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import date, datetime
from enum import Enum
from decimal import Decimal

class PaymentMethod(str, Enum):
    CASH = "cash"
    BANK_TRANSFER = "bank_transfer"
    MOBILE_MONEY = "mobile_money"
    CHECK = "check"

class PaymentStatus(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    LATE = "late"
    MISSED = "missed"

class MemberPaymentBase(BaseModel):
    rosca_id: int
    member_id: int
    payment_date: date
    amount_paid: Decimal = Field(..., gt=0)
    payment_method: Optional[PaymentMethod] = PaymentMethod.CASH
    cycle_number: int = Field(..., ge=1)
    payment_status: Optional[PaymentStatus] = PaymentStatus.PENDING
    late_fee: Optional[Decimal] = Field(default=0.00, ge=0)
    notes: Optional[str] = None
    recorded_by: Optional[int] = None

class MemberPaymentCreate(MemberPaymentBase):
    pass

class MemberPaymentUpdate(BaseModel):
    payment_date: Optional[date] = None
    amount_paid: Optional[Decimal] = Field(None, gt=0)
    payment_method: Optional[PaymentMethod] = None
    cycle_number: Optional[int] = Field(None, ge=1)
    payment_status: Optional[PaymentStatus] = None
    late_fee: Optional[Decimal] = Field(None, ge=0)
    notes: Optional[str] = None
    recorded_by: Optional[int] = None

class MemberPaymentInDB(MemberPaymentBase):
    payment_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
        use_enum_values = True
        arbitrary_types_allowed = True

class MemberPaymentResponse(MemberPaymentInDB):
    pass

class MemberPaymentSummary(BaseModel):
    payment_id: int
    rosca_id: int
    member_id: int
    payment_date: date
    amount_paid: Decimal
    payment_status: PaymentStatus
    cycle_number: int

    class Config:
        use_enum_values = True
        arbitrary_types_allowed = True

# Extended models with member/rosca details
class MemberPaymentWithDetails(MemberPaymentResponse):
    member_first_name: str
    member_last_name: str
    rosca_name: str
    recorded_by_name: Optional[str] = None

    class Config:
        from_attributes = True