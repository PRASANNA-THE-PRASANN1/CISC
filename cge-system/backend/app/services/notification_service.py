"""
Notification Service – Independent farmer SMS notifications with audit trail.

Sends automatic SMS at every critical action to create external verification loop.
All notifications are stored in the database for audit and execution validation.
"""

import json
import logging
import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.models.notification import Notification

logger = logging.getLogger(__name__)


class NotificationService:
    """
    Automatic SMS notification service that:
    1. Alerts farmers at every loan lifecycle stage
    2. Creates external verification loop (farmer's family sees SMS)
    3. Stores audit trail for execution validation
    4. Prevents insider fraud by making all actions transparent
    """

    def __init__(self):
        self.is_mock = True  # In production will integrate with MSG91/Twilio
        self.helpline = "1800-XXX-XXXX"

    def _send_sms(self, mobile: str, message: str) -> dict:
        """
        Send SMS via gateway (mock for MVP).

        In production: integrate with MSG91, Twilio, or AWS SNS.
        """
        message_id = f"MSG_{uuid.uuid4().hex[:8].upper()}"

        logger.info(f"📱 [SMS] To: {mobile} | {message[:60]}...")
        print(f"📱 [NOTIFICATION SMS] To: +91-{mobile}")
        print(f"   Content: {message}")
        print(f"   Message ID: {message_id}")

        return {
            "success": True,
            "message_id": message_id,
            "delivery_status": "delivered",  # Mock: always delivered
            "mock": True,
        }

    def _record_notification(
        self,
        db: Session,
        loan_id: str,
        notification_type: str,
        recipient_mobile: str,
        sms_content: str,
        gateway_response: dict,
    ) -> Notification:
        """Store notification in database for audit trail."""
        notification = Notification(
            loan_id=loan_id,
            notification_type=notification_type,
            recipient_mobile=recipient_mobile,
            sms_content=sms_content,
            delivery_status=gateway_response.get("delivery_status", "sent"),
            sms_gateway_response=json.dumps(gateway_response),
        )
        db.add(notification)
        db.commit()
        db.refresh(notification)
        return notification

    # ── Method 1: Loan Creation Notification

    def send_loan_creation_notification(
        self, db: Session, farmer_mobile: str, loan_details: dict
    ) -> Notification:
        """
        Send notification immediately after clerk creates loan application.

        WHY: If clerk created fake loan in farmer's name, farmer gets immediate alert.
        Farmer can call helpline before consent is recorded.
        """
        amount = loan_details.get("amount", 0)
        purpose = loan_details.get("purpose", "N/A")
        loan_id = loan_details.get("loan_id", "N/A")
        branch = loan_details.get("branch", "DCCB Branch")

        sms_content = (
            f"Loan application created:\n"
            f"Amount: Rs {amount:,.0f}\n"
            f"Purpose: {purpose}\n"
            f"Branch: {branch}\n"
            f"Date: {datetime.now(timezone.utc).strftime('%d-%b-%Y')}\n"
            f"NOT YOU? Call: {self.helpline}\n"
            f"Loan ID: {loan_id}"
        )

        response = self._send_sms(farmer_mobile, sms_content)

        return self._record_notification(
            db=db,
            loan_id=loan_id,
            notification_type="loan_creation",
            recipient_mobile=farmer_mobile,
            sms_content=sms_content,
            gateway_response=response,
        )

    # ── Method 2: Consent Confirmation Notification

    def send_consent_confirmation_notification(
        self, db: Session, farmer_mobile: str, loan_details: dict
    ) -> Notification:
        """
        Send confirmation immediately after farmer consent is recorded.

        WHY: Creates external verification loop. Farmer's family members see SMS.
        If fraud, farmer has 24-48 hours to report before approval.
        """
        amount = loan_details.get("amount", 0)
        loan_id = loan_details.get("loan_id", "N/A")
        tenure = loan_details.get("tenure_months", "N/A")
        branch = loan_details.get("branch", "DCCB Branch")
        consent_time = loan_details.get(
            "consent_timestamp",
            datetime.now(timezone.utc).strftime("%d-%b-%Y %I:%M %p"),
        )

        # Calculate approximate EMI
        monthly_rate = loan_details.get("interest_rate", 7.0) / 12 / 100
        tenure_months = loan_details.get("tenure_months", 12)
        if monthly_rate > 0 and tenure_months > 0:
            emi = amount * monthly_rate * (1 + monthly_rate) ** tenure_months / (
                (1 + monthly_rate) ** tenure_months - 1
            )
        else:
            emi = amount / max(tenure_months, 1)

        sms_content = (
            f"Loan consent confirmed\n"
            f"Amount: Rs {amount:,.0f}\n"
            f"Monthly payment: ~Rs {emi:,.0f}\n"
            f"Duration: {tenure_months} months\n"
            f"Branch: {branch}\n"
            f"Consent Date: {consent_time}\n"
            f"NOT YOU? Call IMMEDIATELY: {self.helpline}"
        )

        response = self._send_sms(farmer_mobile, sms_content)

        return self._record_notification(
            db=db,
            loan_id=loan_id,
            notification_type="consent_confirmation",
            recipient_mobile=farmer_mobile,
            sms_content=sms_content,
            gateway_response=response,
        )

    # ── Method 3: Disbursement Notification

    def send_disbursement_notification(
        self, db: Session, farmer_mobile: str, loan_id: str,
        account_number: str, amount: float
    ) -> Notification:
        """
        Send notification after loan execution approved, before money disbursed.

        WHY: Final check before money leaves bank.
        Prevents wrong account disbursement.
        """
        masked_account = (
            f"XXXX-XXXX-{account_number[-4:]}"
            if len(account_number) >= 4
            else "****"
        )

        from datetime import timedelta as _td
        expected_date = (datetime.now(timezone.utc) + _td(days=2)).strftime('%d-%b-%Y')
        sms_content = (
            f"Loan approved - Money will be sent to:\n"
            f"Account: {masked_account}\n"
            f"Amount: Rs {amount:,.0f}\n"
            f"Expected date: {expected_date}\n"
            f"NOT YOUR ACCOUNT? Call NOW: {self.helpline}"
        )

        response = self._send_sms(farmer_mobile, sms_content)

        return self._record_notification(
            db=db,
            loan_id=loan_id,
            notification_type="disbursement",
            recipient_mobile=farmer_mobile,
            sms_content=sms_content,
            gateway_response=response,
        )

    # ── Query Helpers

    def get_notifications_for_loan(
        self, db: Session, loan_id: str
    ) -> list:
        """Get all notifications for a specific loan."""
        return (
            db.query(Notification)
            .filter(Notification.loan_id == loan_id)
            .order_by(Notification.sent_at.asc())
            .all()
        )

    def verify_notifications_sent(
        self, db: Session, loan_id: str
    ) -> dict:
        """
        Verify that all required notifications were sent and delivered.
        Used by execution validation engine.

        Returns:
            {
                "all_sent": bool,
                "all_delivered": bool,
                "missing": list[str],
                "failed": list[str],
                "notifications": dict
            }
        """
        notifications = self.get_notifications_for_loan(db, loan_id)

        by_type = {}
        for n in notifications:
            by_type[n.notification_type] = {
                "sent": True,
                "delivered": n.delivery_status == "delivered",
                "sent_at": n.sent_at.isoformat() if n.sent_at else None,
            }

        required_types = ["loan_creation", "consent_confirmation"]
        missing = [t for t in required_types if t not in by_type]
        failed = [
            t for t in required_types
            if t in by_type and not by_type[t]["delivered"]
        ]

        return {
            "all_sent": len(missing) == 0,
            "all_delivered": len(missing) == 0 and len(failed) == 0,
            "missing": missing,
            "failed": failed,
            "notifications": by_type,
        }
