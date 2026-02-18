"""
Identity Service Realistic Bank-KYC based identity verification.

Uses existing bank KYC data + OTP verification + local biometric capture.
NO Aadhaar/UIDAI integration works with cooperative bank customer master.
"""

import hashlib
import logging
import random
import string
import time
import uuid
from datetime import datetime, timezone, timedelta
from typing import Optional, Tuple

logger = logging.getLogger(__name__)


# In-memory OTP store (use Redis in production)
_otp_store: dict = {}

# Mock bank KYC database (in production, this queries the bank's customer master)
_kyc_database: dict = {
    "F001": {
        "farmer_id": "F001",
        "farmer_name": "Ramesh Kumar",
        "mobile": "9876543210",
        "address": "Village Piplani, Sehore, MP",
        "account_number": "XXXX-XXXX-1234",
        "kyc_verified": True,
        "photo_on_file": True,
    },
    "F002": {
        "farmer_id": "F002",
        "farmer_name": "Sita Devi",
        "mobile": "9876543211",
        "address": "Village Hoshangabad, MP",
        "account_number": "XXXX-XXXX-5678",
        "kyc_verified": True,
        "photo_on_file": True,
    },
    "F003": {
        "farmer_id": "F003",
        "farmer_name": "Gopal Singh",
        "mobile": "9876543212",
        "address": "Village Raisen, MP",
        "account_number": "XXXX-XXXX-9012",
        "kyc_verified": True,
        "photo_on_file": True,
    },
}


class IdentityService:
    """
    Abstract identity verification layer that works with existing bank KYC data.

    This is the realistic alternative to UIDAI/Aadhaar integration.
    Banks already maintain KYC records for all customers – we leverage that.
    """

    def __init__(self):
        self.otp_expiry_seconds = 300  # 5 minutes

    # ── Method 1: Verify farmer identity via bank KYC

    def verify_farmer_identity(
        self, farmer_id: str, mobile_number: str
    ) -> dict:
        """
        Query bank's existing KYC database for farmer record.

        In production: queries Core Banking System (CBS) customer master.
        For MVP: uses mock database.

        Returns:
            {
                "identity_verified": bool,
                "farmer_name": str | None,
                "farmer_details": dict | None,
                "verification_method": "bank_kyc"
            }
        """
        kyc_record = _kyc_database.get(farmer_id)

        if not kyc_record:
            logger.warning(f"Farmer {farmer_id} not found in bank KYC database")
            return {
                "identity_verified": False,
                "farmer_name": None,
                "farmer_details": None,
                "verification_method": "bank_kyc",
                "error": "Farmer not found in bank KYC database",
            }

        # Verify mobile matches registered mobile in KYC
        if kyc_record["mobile"] != mobile_number:
            logger.warning(
                f"Mobile mismatch for farmer {farmer_id}: "
                f"expected {kyc_record['mobile'][-4:]}, got {mobile_number[-4:]}"
            )
            return {
                "identity_verified": False,
                "farmer_name": kyc_record["farmer_name"],
                "farmer_details": None,
                "verification_method": "bank_kyc",
                "error": "Mobile number does not match bank KYC records",
            }

        logger.info(f"✅ Farmer {farmer_id} verified via bank KYC")
        return {
            "identity_verified": True,
            "farmer_name": kyc_record["farmer_name"],
            "farmer_details": {
                "farmer_id": kyc_record["farmer_id"],
                "address": kyc_record["address"],
                "kyc_verified": kyc_record["kyc_verified"],
                "photo_on_file": kyc_record["photo_on_file"],
            },
            "verification_method": "bank_kyc",
        }

    # ── Method 2: Send consent OTP

    def send_consent_otp(self, mobile_number: str) -> dict:
        """
        Generate 6-digit OTP and store with expiry.

        In production: integrates with SMS gateway (Twilio, MSG91, Fast2SMS).
        For MVP: stores in memory and logs to console.

        Returns:
            {"otp_reference_id": str, "otp_sent": bool, "expires_in_seconds": int}
        """
        otp = "".join(random.choices(string.digits, k=6))
        ref_id = f"OTP_{uuid.uuid4().hex[:8].upper()}"

        _otp_store[ref_id] = {
            "mobile": mobile_number,
            "otp": otp,
            "created_at": time.time(),
            "used": False,
        }

        # In production: send via SMS gateway
        logger.info(f"📱 OTP sent to {mobile_number[-4:]}: {otp} (ref: {ref_id})")
        print(f"📱 [MOCK OTP] To: +91-XXXXX-{mobile_number[-5:]} | OTP: {otp} | Ref: {ref_id}")

        return {
            "otp_reference_id": ref_id,
            "otp_sent": True,
            "expires_in_seconds": self.otp_expiry_seconds,
            # For demo only – remove in production
            "demo_otp": otp,
        }

    # ── Method 3: Verify consent OTP

    def verify_consent_otp(
        self, mobile_number: str, otp: str, otp_reference_id: str
    ) -> dict:
        """
        Validate OTP against stored value.

        Returns:
            {"verification_success": bool, "error": str | None}
        """
        record = _otp_store.get(otp_reference_id)

        if not record:
            return {
                "verification_success": False,
                "error": "Invalid OTP reference ID",
            }

        if record["used"]:
            return {
                "verification_success": False,
                "error": "OTP already used",
            }

        # Check expiry
        elapsed = time.time() - record["created_at"]
        if elapsed > self.otp_expiry_seconds:
            return {
                "verification_success": False,
                "error": "OTP expired",
            }

        # Check mobile match
        if record["mobile"] != mobile_number:
            return {
                "verification_success": False,
                "error": "Mobile number mismatch",
            }

        # Check OTP match
        if record["otp"] != otp:
            return {
                "verification_success": False,
                "error": "Incorrect OTP",
            }

        # Mark as used (prevent reuse)
        record["used"] = True
        logger.info(f"✅ OTP verified for mobile {mobile_number[-4:]}")

        return {
            "verification_success": True,
            "error": None,
        }

    # ── Method 4: Capture local biometric

    def capture_local_biometric(self, farmer_id: str) -> dict:
        """
        Interface with local biometric device (Morpho/Mantra) via USB.

        CRITICAL: This fingerprint is NOT sent to UIDAI. It is:
        - Stored locally as proof of physical presence
        - Used for future reference matching (if same farmer returns)
        - Acts as consent ceremony evidence

        In production: uses Morpho RD / Mantra SDK to capture.
        For MVP: generates a simulated fingerprint hash.

        Returns:
            {"fingerprint_hash": str, "captured": bool, "device": str}
        """
        # Simulate fingerprint template capture
        simulated_template = f"FINGERPRINT_{farmer_id}_{int(time.time())}_{uuid.uuid4().hex}"
        fingerprint_hash = hashlib.sha256(simulated_template.encode()).hexdigest()

        logger.info(f"🔐 Local biometric captured for farmer {farmer_id}")
        print(f"🔐 [BIOMETRIC] Farmer {farmer_id} fingerprint captured locally")
        print(f"   Hash: {fingerprint_hash[:16]}...")

        return {
            "fingerprint_hash": fingerprint_hash,
            "captured": True,
            "device": "Morpho MSO 1300 E3 (simulated)",
            "captured_at": datetime.now(timezone.utc).isoformat(),
            "storage": "local_only",  # Emphasize: NOT sent to UIDAI
        }
