"""
FastAPI dependency injection.
Provides service instances to route handlers.
"""

from app.services.crypto_service import CryptoService
from app.services.policy_engine import PolicyEngine
from app.services.consent_engine import ConsentEngine
from app.services.blockchain_service import BlockchainService
from app.services.penny_drop_service import PennyDropService
from app.services.sms_service import SMSService
from app.services.identity_service import IdentityService
from app.services.notification_service import NotificationService


def get_crypto_service() -> CryptoService:
    return CryptoService()


def get_policy_engine() -> PolicyEngine:
    return PolicyEngine()


def get_consent_engine() -> ConsentEngine:
    return ConsentEngine()


def get_blockchain_service() -> BlockchainService:
    return BlockchainService()


def get_penny_drop_service() -> PennyDropService:
    return PennyDropService()


def get_sms_service() -> SMSService:
    return SMSService()


def get_identity_service() -> IdentityService:
    return IdentityService()


def get_notification_service() -> NotificationService:
    return NotificationService()
