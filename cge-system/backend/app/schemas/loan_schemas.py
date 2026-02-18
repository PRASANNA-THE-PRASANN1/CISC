"""
Pydantic schemas for Loan operations.
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Any
from datetime import datetime


# --- Request Schemas ---

class LoanCreate(BaseModel):
    farmer_id: str = Field(..., min_length=1, max_length=100)
    farmer_name: str = Field(..., min_length=2, max_length=255)
    farmer_mobile: str = Field(..., min_length=10, max_length=15)
    amount: float = Field(..., gt=0)
    tenure_months: int = Field(..., gt=0)
    interest_rate: float = Field(..., gt=0)
    purpose: str = Field(..., min_length=5)
    created_by: Optional[str] = None
    # Fraud Prevention: Declaration linkage
    declaration_id: Optional[str] = None
    amount_difference_reason: Optional[str] = None


# --- Response Schemas ---

class LoanResponse(BaseModel):
    id: int
    loan_id: str
    farmer_id: str
    farmer_name: str
    farmer_mobile: str
    amount: float
    tenure_months: int
    interest_rate: float
    purpose: str
    loan_hash: Optional[str] = None
    status: str
    approval_tier: Optional[str] = None
    created_by: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    # Fraud Prevention fields
    declaration_id: Optional[str] = None
    farmer_declared_amount: Optional[float] = None
    amount_difference_reason: Optional[str] = None

    class Config:
        from_attributes = True


class LoanListResponse(BaseModel):
    loans: List[LoanResponse]
    total: int
