"""
Blockchain service for the CGE system.
Anchors final consent tokens on the simple blockchain for immutability.
"""

import os
import sys
import json
import hashlib
from datetime import datetime, timezone
from typing import Dict, Any, List

from sqlalchemy.orm import Session

from app.models.blockchain import BlockchainAnchor

sys.path.insert(
    0,
    os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")),
)
from blockchain.simple_blockchain import Blockchain


class BlockchainService:
    """Anchors consent tokens on the blockchain and provides verification."""

    def __init__(self, data_path: str = None):
        self.data_path = data_path or os.path.abspath(
            os.path.join(
                os.path.dirname(__file__),
                "..",
                "..",
                "..",
                "blockchain",
                "blockchain_data.json",
            )
        )
        self.blockchain = Blockchain(self.data_path)

    def anchor_consent(
        self,
        db: Session,
        loan_id: str,
        final_consent_token: dict,
    ) -> BlockchainAnchor:
        """
        Hash the final consent token and store it on the blockchain.
        Returns the BlockchainAnchor record.
        """
        # Compute consent hash
        token_str = json.dumps(
            final_consent_token, sort_keys=True, separators=(",", ":")
        )
        consent_hash = hashlib.sha256(token_str.encode("utf-8")).hexdigest()

        # Add to blockchain
        block_data = {
            "loan_id": loan_id,
            "consent_hash": consent_hash,
            "event": "consent_anchored",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        new_block = self.blockchain.add_block(block_data)

        # Create DB record
        anchor = BlockchainAnchor(
            loan_id=loan_id,
            consent_hash=consent_hash,
            block_number=new_block["index"],
            transaction_hash=new_block["hash"],
            blockchain_response=json.dumps(new_block),
        )
        db.add(anchor)
        db.commit()
        db.refresh(anchor)
        return anchor

    def get_anchor(self, db: Session, loan_id: str):
        """Retrieve the blockchain anchor for a loan."""
        return (
            db.query(BlockchainAnchor)
            .filter(BlockchainAnchor.loan_id == loan_id)
            .first()
        )

    def verify_chain_integrity(self) -> Dict[str, Any]:
        """Verify the integrity of the entire blockchain."""
        is_valid = self.blockchain.is_chain_valid()
        chain_length = len(self.blockchain.chain)
        return {
            "is_valid": is_valid,
            "chain_length": chain_length,
            "last_block_hash": self.blockchain.chain[-1]["hash"]
            if chain_length > 0
            else None,
            "verified_at": datetime.now(timezone.utc).isoformat(),
        }

    def get_full_chain(self) -> List[Dict]:
        """Return the full blockchain."""
        return self.blockchain.chain

    def get_block(self, block_number: int) -> Dict:
        """Get a specific block by index."""
        return self.blockchain.get_block(block_number)
