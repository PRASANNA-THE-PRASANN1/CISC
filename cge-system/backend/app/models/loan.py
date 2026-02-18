"""
Loan SQLAlchemy model.
Stores farmer loan applications with cryptographic hash binding.
"""

from sqlalchemy import Column, String, Float, Integer, DateTime, Text, JSON, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
import uuid


from app.db.database import Base


class Loan(Base):
    __tablename__ = "loans"

    id = Column(Integer, primary_key=True, autoincrement=True)
    loan_id = Column(String(50), unique=True, index=True, nullable=False)
    farmer_id = Column(String(100), index=True, nullable=False)
    farmer_name = Column(String(255), nullable=False)
    farmer_mobile = Column(String(15), nullable=False)
    amount = Column(Float, nullable=False)
    tenure_months = Column(Integer, nullable=False)
    interest_rate = Column(Float, nullable=False)
    purpose = Column(Text, nullable=False)

    # Farmer declaration linkage (Fraud Type 2)
    declaration_id = Column(String, ForeignKey("farmer_declarations.declaration_id"), nullable=True)
    farmer_declared_amount = Column(Float, nullable=True)
    amount_difference_reason = Column(String(500), nullable=True)
    amount_verified_by_senior = Column(String(100), nullable=True)

    loan_hash = Column(String(64), unique=True, index=True, nullable=True)
    status = Column(
        String(50), default="pending_farmer_consent"
    )  # pending_farmer_consent, pending_approvals, approved, ready_for_execution, executed, anchored, rejected
    approval_tier = Column(String(20), nullable=True)  # tier_1, tier_2, tier_3, tier_4
    created_by = Column(String(100), nullable=True)  # clerk employee_id
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
    metadata_json = Column(JSON, nullable=True)

    # Relationships
    farmer_consent = relationship(
        "FarmerConsent", back_populates="loan", uselist=False, cascade="all, delete-orphan"
    )
    approvals = relationship("Approval", back_populates="loan", cascade="all, delete-orphan")
    blockchain_anchor = relationship(
        "BlockchainAnchor", back_populates="loan", uselist=False, cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<Loan(loan_id={self.loan_id}, farmer={self.farmer_name}, amount={self.amount}, status={self.status})>"
