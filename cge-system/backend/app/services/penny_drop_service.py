"""
Penny Drop Service – Mock implementation for bank account verification.
In production, this would integrate with Cashfree/Razorpay/NPCI APIs.
For the demo, it simulates account ownership verification via name matching.
"""

import re
from typing import Dict, Any


class PennyDropService:
    """
    Verifies bank account ownership by performing a small (₹1) deposit
    and checking the account holder name via bank response.
    """

    def __init__(self):
        self.is_mock = True  # Flag to indicate this is a mock service

    def verify_account_ownership(
        self,
        account_number: str,
        ifsc_code: str,
        expected_name: str,
    ) -> Dict[str, Any]:
        """
        Mock penny-drop verification.
        Simulates a real API call by checking if the expected name
        fuzzy-matches the account holder name.

        In production, this would:
        1. Call bank API with account_number + IFSC
        2. Deposit ₹1 to the account
        3. Retrieve the account holder name from the bank's response
        4. Compare with the expected farmer name

        Returns:
            {
                "verified": bool,
                "name_matched": bool,
                "account_holder_name": str,
                "account_status": str,
                "ifsc_valid": bool,
                "bank_name": str,
                "mock": bool,
            }
        """
        # Validate IFSC format (11 chars: 4 alpha + 0 + 6 alphanumeric)
        ifsc_valid = bool(re.match(r"^[A-Z]{4}0[A-Z0-9]{6}$", ifsc_code.upper()))

        # Validate account number (8-18 digits)
        account_valid = bool(re.match(r"^\d{8,18}$", account_number))

        if not ifsc_valid or not account_valid:
            return {
                "verified": False,
                "name_matched": False,
                "account_holder_name": "",
                "account_status": "invalid_details",
                "ifsc_valid": ifsc_valid,
                "bank_name": "",
                "mock": True,
            }

        # Mock: simulate bank lookup — return the expected name as "found" name
        # In production, the bank returns the real account holder name
        found_name = expected_name  # Mock always "finds" the name provided

        # Fuzzy name matching (case-insensitive, whitespace-normalized)
        name_matched = self._fuzzy_name_match(expected_name, found_name)

        # Derive mock bank name from IFSC prefix
        bank_prefix = ifsc_code[:4].upper()
        bank_names = {
            "SBIN": "State Bank of India",
            "HDFC": "HDFC Bank",
            "ICIC": "ICICI Bank",
            "PUNB": "Punjab National Bank",
            "BKID": "Bank of India",
            "UBIN": "Union Bank of India",
            "CNRB": "Canara Bank",
            "BARB": "Bank of Baroda",
            "IOBA": "Indian Overseas Bank",
            "UCBA": "UCO Bank",
        }
        bank_name = bank_names.get(bank_prefix, f"{bank_prefix} Bank (Cooperative)")

        return {
            "verified": True,
            "name_matched": name_matched,
            "account_holder_name": found_name,
            "account_status": "active",
            "ifsc_valid": True,
            "bank_name": bank_name,
            "mock": True,
        }

    @staticmethod
    def _fuzzy_name_match(name1: str, name2: str) -> bool:
        """
        Case-insensitive, whitespace-normalized name comparison.
        In production, this would use more sophisticated matching
        (Soundex, Levenshtein distance, etc.)
        """
        def normalize(name: str) -> str:
            return " ".join(name.strip().lower().split())

        return normalize(name1) == normalize(name2)
