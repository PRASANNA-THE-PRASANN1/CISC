"""
API routes for the CGE System.
Endpoints for loans, farmer consent, manager approval, execution, audit,
identity verification, and notifications.
"""

import time
import json
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from datetime import datetime, timezone
from typing import Optional

from app.db.database import get_db
from app.models.loan import Loan
from app.models.consent import FarmerConsent
from app.models.approval import Approval
from app.models.blockchain import BlockchainAnchor
from app.models.disbursement import DisbursementConsent
from app.models.declaration import FarmerDeclaration
from app.models.notification import Notification
from app.schemas.loan_schemas import LoanCreate, LoanResponse, LoanListResponse
from app.schemas.consent_schemas import FarmerConsentCreate, FarmerConsentResponse
from app.schemas.approval_schemas import ApprovalCreate, ApprovalResponse
from app.schemas.disbursement_schemas import DisbursementConsentCreate, DisbursementConsentResponse
from app.schemas.declaration_schemas import FarmerDeclarationCreate, FarmerDeclarationResponse
from app.api.deps import (
    get_crypto_service,
    get_policy_engine,
    get_consent_engine,
    get_blockchain_service,
    get_penny_drop_service,
    get_sms_service,
    get_identity_service,
    get_notification_service,
)
from app.services.crypto_service import CryptoService
from app.services.policy_engine import PolicyEngine
from app.services.consent_engine import ConsentEngine
from app.services.blockchain_service import BlockchainService
from app.services.penny_drop_service import PennyDropService
from app.services.sms_service import SMSService
from app.services.identity_service import IdentityService
from app.services.notification_service import NotificationService

router = APIRouter()


#  1. LOAN ENDPOINTS

@router.post("/loans/create", response_model=LoanResponse, tags=["Loans"])
def create_loan(
    loan_data: LoanCreate,
    db: Session = Depends(get_db),
    crypto: CryptoService = Depends(get_crypto_service),
    policy: PolicyEngine = Depends(get_policy_engine),
    sms: SMSService = Depends(get_sms_service),
    notification: NotificationService = Depends(get_notification_service),
):
    """Create a new loan application (Clerk endpoint)."""
    # Validate
    validation = policy.validate_loan(loan_data.amount, loan_data.purpose)
    if not validation["is_valid"]:
        raise HTTPException(status_code=400, detail={"violations": validation["violations"]})

    # Generate unique loan_id
    loan_id = f"LN{int(time.time() * 1000)}"

    # Determine approval tier
    tier = policy.determine_tier(loan_data.amount)

    # Compute loan hash from exact parameters
    hash_params = {
        "loan_id": loan_id,
        "farmer_id": loan_data.farmer_id,
        "farmer_name": loan_data.farmer_name,
        "amount": loan_data.amount,
        "tenure_months": loan_data.tenure_months,
        "interest_rate": loan_data.interest_rate,
        "purpose": loan_data.purpose,
    }
    loan_hash = crypto.generate_loan_hash(hash_params)

    #(Fraud Type 2)
    farmer_declared_amount = None
    if loan_data.declaration_id:
        declaration = db.query(FarmerDeclaration).filter(
            FarmerDeclaration.declaration_id == loan_data.declaration_id
        ).first()
        if not declaration:
            raise HTTPException(status_code=404, detail="Declaration not found")
        farmer_declared_amount = declaration.declared_amount
        declaration.status = "linked"

    loan = Loan(
        loan_id=loan_id,
        farmer_id=loan_data.farmer_id,
        farmer_name=loan_data.farmer_name,
        farmer_mobile=loan_data.farmer_mobile,
        amount=loan_data.amount,
        tenure_months=loan_data.tenure_months,
        interest_rate=loan_data.interest_rate,
        purpose=loan_data.purpose,
        loan_hash=loan_hash,
        status="pending_farmer_consent",
        approval_tier=tier,
        created_by=loan_data.created_by,
        declaration_id=loan_data.declaration_id,
        farmer_declared_amount=farmer_declared_amount,
        amount_difference_reason=loan_data.amount_difference_reason,
    )
    db.add(loan)
    db.commit()
    db.refresh(loan)

    try:
        notification.send_loan_creation_notification(
            db=db,
            farmer_mobile=loan_data.farmer_mobile,
            loan_details={
                "amount": loan_data.amount,
                "purpose": loan_data.purpose,
                "loan_id": loan_id,
                "branch": "DCCB Branch",
            },
        )
    except Exception as e:
        print(f"⚠ Notification sending failed: {e}")

    try:
        sms.send_loan_creation_confirmation(
            mobile=loan_data.farmer_mobile,
            loan_id=loan_id,
            amount=loan_data.amount,
            declared_amount=farmer_declared_amount,
        )
    except Exception:
        pass 

    return loan


@router.get("/loans/{loan_id}", response_model=LoanResponse, tags=["Loans"])
def get_loan(loan_id: str, db: Session = Depends(get_db)):
    """Get a single loan by loan_id."""
    loan = db.query(Loan).filter(Loan.loan_id == loan_id).first()
    if not loan:
        raise HTTPException(status_code=404, detail="Loan not found")
    return loan


@router.get("/loans", response_model=LoanListResponse, tags=["Loans"])
def list_loans(
    status: Optional[str] = Query(None),
    farmer_id: Optional[str] = Query(None),
    created_by: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """List all loans with optional filters."""
    query = db.query(Loan)
    if status:
        query = query.filter(Loan.status == status)
    if farmer_id:
        query = query.filter(Loan.farmer_id == farmer_id)
    if created_by:
        query = query.filter(Loan.created_by == created_by)

    total = query.count()
    loans = query.order_by(Loan.created_at.desc()).all()
    return LoanListResponse(loans=loans, total=total)


#  2. FARMER CONSENT ENDPOINTS


@router.post(
    "/loans/{loan_id}/farmer-consent",
    response_model=FarmerConsentResponse,
    tags=["Consent"],
)
def create_farmer_consent(
    loan_id: str,
    data: FarmerConsentCreate,
    db: Session = Depends(get_db),
    consent_engine: ConsentEngine = Depends(get_consent_engine),
    notification: NotificationService = Depends(get_notification_service),
):
    """Farmer grants cryptographic consent to exact loan terms."""
    loan = db.query(Loan).filter(Loan.loan_id == loan_id).first()
    if not loan:
        raise HTTPException(status_code=404, detail="Loan not found")

    try:
        consent = consent_engine.create_farmer_consent(
            db=db,
            loan=loan,
            otp=data.otp,
            device_info=data.device_info,
            ip_address=data.ip_address,
            live_photo_base64=data.live_photo_base64,
            gps_latitude=data.gps_latitude,
            gps_longitude=data.gps_longitude,
            device_fingerprint=data.device_fingerprint,
            bank_kyc_verified=data.bank_kyc_verified or False,
            otp_reference_id=data.otp_reference_id,
            fingerprint_hash=data.fingerprint_hash,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    try:
        notification.send_consent_confirmation_notification(
            db=db,
            farmer_mobile=loan.farmer_mobile,
            loan_details={
                "amount": loan.amount,
                "loan_id": loan.loan_id,
                "tenure_months": loan.tenure_months,
                "interest_rate": loan.interest_rate,
                "branch": "DCCB Branch",
                "consent_timestamp": consent.consented_at.strftime("%d-%b-%Y %I:%M %p")
                if consent.consented_at else None,
            },
        )
    except Exception as e:
        print(f"⚠ Consent notification failed: {e}")

    return consent


#  2b. DISBURSEMENT CONSENT ENDPOINT (Fraud Type 1)

@router.post(
    "/loans/{loan_id}/disbursement-consent",
    response_model=DisbursementConsentResponse,
    tags=["Fraud Prevention"],
)
def create_disbursement_consent(
    loan_id: str,
    data: DisbursementConsentCreate,
    db: Session = Depends(get_db),
    penny_drop: PennyDropService = Depends(get_penny_drop_service),
    crypto: CryptoService = Depends(get_crypto_service),
    sms: SMSService = Depends(get_sms_service),
    notification: NotificationService = Depends(get_notification_service),
):
    """Farmer verifies their bank account for disbursement (Benami fraud prevention)."""
    loan = db.query(Loan).filter(Loan.loan_id == loan_id).first()
    if not loan:
        raise HTTPException(status_code=404, detail="Loan not found")

    existing = db.query(DisbursementConsent).filter(
        DisbursementConsent.loan_id == loan_id
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Disbursement consent already exists")

    verification = penny_drop.verify_account_ownership(
        account_number=data.account_number,
        ifsc_code=data.ifsc_code,
        expected_name=data.account_holder_name,
    )

    disbursement_data = {
        "loan_id": loan_id,
        "account_number": data.account_number,
        "ifsc_code": data.ifsc_code,
        "account_holder_name": data.account_holder_name,
    }
    disbursement_hash = crypto.generate_loan_hash(disbursement_data)

    disbursement = DisbursementConsent(
        loan_id=loan_id,
        account_number=data.account_number,
        account_holder_name=data.account_holder_name,
        ifsc_code=data.ifsc_code,
        penny_drop_verified=verification["verified"],
        penny_drop_name_matched=verification["name_matched"],
        penny_drop_response=json.dumps(verification),
        disbursement_hash=disbursement_hash,
    )
    db.add(disbursement)
    db.commit()
    db.refresh(disbursement)

    try:
        notification.send_disbursement_notification(
            db=db,
            farmer_mobile=loan.farmer_mobile,
            loan_id=loan_id,
            account_number=data.account_number,
            amount=loan.amount,
        )
    except Exception:
        pass

    try:
        sms.send_disbursement_confirmation(
            mobile=loan.farmer_mobile,
            loan_id=loan_id,
            account_number=data.account_number,
        )
    except Exception:
        pass

    response = DisbursementConsentResponse(
        id=disbursement.id,
        loan_id=disbursement.loan_id,
        account_number=disbursement.account_number,
        account_holder_name=disbursement.account_holder_name,
        ifsc_code=disbursement.ifsc_code,
        penny_drop_verified=disbursement.penny_drop_verified,
        penny_drop_name_matched=disbursement.penny_drop_name_matched,
        bank_name=verification.get("bank_name"),
        disbursement_hash=disbursement.disbursement_hash,
        consented_at=disbursement.consented_at,
    )
    return response

#  2c. FARMER DECLARATION ENDPOINT (Fraud Type 2)

@router.post(
    "/farmer-declaration",
    response_model=FarmerDeclarationResponse,
    tags=["Fraud Prevention"],
)
def create_farmer_declaration(
    data: FarmerDeclarationCreate,
    db: Session = Depends(get_db),
    crypto: CryptoService = Depends(get_crypto_service),
    sms: SMSService = Depends(get_sms_service),
):
    """Farmer self-declares the loan amount they need (Amount Inflation prevention)."""
    import uuid

    declaration_id = f"DEC{int(time.time() * 1000)}"

    # Hash the declaration
    declaration_params = {
        "farmer_id": data.farmer_id,
        "farmer_name": data.farmer_name,
        "declared_amount": data.declared_amount,
        "purpose": data.purpose,
    }
    declaration_hash = crypto.generate_loan_hash(declaration_params)

    # Sign the declaration
    key_id = f"farmer_{data.farmer_id}"
    try:
        declaration_signature = crypto.sign_data(declaration_hash, key_id)
    except Exception:
        declaration_signature = None

    declaration = FarmerDeclaration(
        declaration_id=declaration_id,
        farmer_id=data.farmer_id,
        farmer_name=data.farmer_name,
        farmer_mobile=data.farmer_mobile,
        declared_amount=data.declared_amount,
        purpose=data.purpose,
        declaration_hash=declaration_hash,
        declaration_signature=declaration_signature,
        otp_verified=True,
        status="active",
    )
    db.add(declaration)
    db.commit()
    db.refresh(declaration)

    # Send SMS confirmation (mock)
    try:
        sms.send_declaration_confirmation(
            mobile=data.farmer_mobile,
            declaration_id=declaration_id,
            amount=data.declared_amount,
        )
    except Exception:
        pass

    return declaration


@router.get(
    "/farmer-declaration/{declaration_id}",
    response_model=FarmerDeclarationResponse,
    tags=["Fraud Prevention"],
)
def get_farmer_declaration(
    declaration_id: str,
    db: Session = Depends(get_db),
):
    """Get a farmer declaration by ID."""
    declaration = db.query(FarmerDeclaration).filter(
        FarmerDeclaration.declaration_id == declaration_id
    ).first()
    if not declaration:
        raise HTTPException(status_code=404, detail="Declaration not found")
    return declaration

#  3. APPROVAL ENDPOINTS

@router.post(
    "/loans/{loan_id}/approve",
    response_model=ApprovalResponse,
    tags=["Approvals"],
)
def create_approval(
    loan_id: str,
    data: ApprovalCreate,
    db: Session = Depends(get_db),
    consent_engine: ConsentEngine = Depends(get_consent_engine),
    policy: PolicyEngine = Depends(get_policy_engine),
):
    """Manager approves a loan with a cryptographic signature."""
    loan = db.query(Loan).filter(Loan.loan_id == loan_id).first()
    if not loan:
        raise HTTPException(status_code=404, detail="Loan not found")

    try:
        approval = consent_engine.create_manager_approval(
            db=db,
            loan=loan,
            approver_id=data.approver_id,
            approver_name=data.approver_name,
            approver_role=data.approver_role,
            comments=data.comments,
            ip_address=data.ip_address,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    current_approvals = (
        db.query(Approval).filter(Approval.loan_id == loan_id).all()
    )
    approvals_dicts = [
        {"approver_role": a.approver_role, "approver_id": a.approver_id}
        for a in current_approvals
    ]
    missing = policy.get_missing_approvals(loan.amount, approvals_dicts)
    is_complete = len(missing) == 0

    return approval


@router.get("/loans/{loan_id}/approvals", tags=["Approvals"])
def get_approvals(
    loan_id: str,
    db: Session = Depends(get_db),
    policy: PolicyEngine = Depends(get_policy_engine),
):
    """Get all approvals for a loan and the approval status."""
    loan = db.query(Loan).filter(Loan.loan_id == loan_id).first()
    if not loan:
        raise HTTPException(status_code=404, detail="Loan not found")

    approvals = (
        db.query(Approval)
        .filter(Approval.loan_id == loan_id)
        .order_by(Approval.approved_at.asc())
        .all()
    )
    approvals_dicts = [
        {"approver_role": a.approver_role, "approver_id": a.approver_id}
        for a in approvals
    ]
    missing = policy.get_missing_approvals(loan.amount, approvals_dicts)
    required = policy.get_required_approvals(loan.amount)

    return {
        "loan_id": loan_id,
        "approvals": [
            {
                "id": a.id,
                "approver_id": a.approver_id,
                "approver_name": a.approver_name,
                "approver_role": a.approver_role,
                "loan_hash": a.loan_hash,
                "comments": a.comments,
                "approved_at": a.approved_at.isoformat() if a.approved_at else None,
            }
            for a in approvals
        ],
        "required_approvals": required,
        "missing_approvals": missing,
        "approvals_complete": len(missing) == 0,
        "total_approvals": len(approvals),
    }

#  4. EXECUTION ENDPOINT

@router.post("/execute-loan", tags=["Execution"])
def execute_loan(
    loan_id: str = Query(...),
    db: Session = Depends(get_db),
    consent_engine: ConsentEngine = Depends(get_consent_engine),
    blockchain: BlockchainService = Depends(get_blockchain_service),
):
    """Validate and execute a loan, anchoring proof on blockchain."""
    is_eligible, final_token, error = consent_engine.validate_execution_eligibility(
        db, loan_id
    )

    if not is_eligible:
        raise HTTPException(status_code=400, detail=error)

    # Update loan status
    loan = db.query(Loan).filter(Loan.loan_id == loan_id).first()
    loan.status = "executed"
    loan.updated_at = datetime.now(timezone.utc)
    db.commit()

    # Anchor on blockchain
    anchor = blockchain.anchor_consent(db, loan_id, final_token)

    loan.status = "anchored"
    loan.updated_at = datetime.now(timezone.utc)
    db.commit()

    return {
        "execution_authorized": True,
        "loan_id": loan_id,
        "final_consent_token": final_token,
        "blockchain_anchor": {
            "block_number": anchor.block_number,
            "transaction_hash": anchor.transaction_hash,
            "consent_hash": anchor.consent_hash,
            "anchored_at": anchor.anchored_at.isoformat() if anchor.anchored_at else None,
        },
    }

#  5. AUDIT ENDPOINTS

@router.get("/audit/{loan_id}", tags=["Audit"])
def audit_loan(
    loan_id: str,
    db: Session = Depends(get_db),
    crypto: CryptoService = Depends(get_crypto_service),
    policy: PolicyEngine = Depends(get_policy_engine),
    blockchain: BlockchainService = Depends(get_blockchain_service),
):
    """Comprehensive audit verification of a loan."""
    loan = db.query(Loan).filter(Loan.loan_id == loan_id).first()
    if not loan:
        raise HTTPException(status_code=404, detail="Loan not found")

    checks = []

    # 1. Recompute loan hash
    loan_params = {
        "loan_id": loan.loan_id,
        "farmer_id": loan.farmer_id,
        "farmer_name": loan.farmer_name,
        "amount": loan.amount,
        "tenure_months": loan.tenure_months,
        "interest_rate": loan.interest_rate,
        "purpose": loan.purpose,
    }
    recomputed_hash = crypto.generate_loan_hash(loan_params)
    hash_match = recomputed_hash == loan.loan_hash
    checks.append({
        "check": "Hash Integrity",
        "status": "valid" if hash_match else "invalid",
        "detail": f"Stored: {loan.loan_hash}, Recomputed: {recomputed_hash}",
    })

    # 2. Verify farmer consent
    consent = db.query(FarmerConsent).filter(FarmerConsent.loan_id == loan_id).first()
    if consent:
        farmer_key_id = f"farmer_{loan.farmer_id}"
        farmer_sig_valid = crypto.verify_signature(
            loan.loan_hash, consent.farmer_signature, farmer_key_id
        )
        checks.append({
            "check": "Farmer Signature",
            "status": "valid" if farmer_sig_valid else "invalid",
            "detail": f"Farmer {loan.farmer_name}",
        })
        # Add consent verification details
        checks.append({
            "check": "Farmer Identity Verification",
            "status": "valid" if consent.bank_kyc_verified or consent.otp_verified else "pending",
            "detail": {
                "bank_kyc_verified": consent.bank_kyc_verified or False,
                "otp_verified": consent.otp_verified is not None,
                "fingerprint_captured": consent.fingerprint_hash is not None,
                "consent_method": consent.consent_method,
            },
        })
    else:
        checks.append({
            "check": "Farmer Signature",
            "status": "missing",
            "detail": "No farmer consent found",
        })
        farmer_sig_valid = False

    # 3. Verify manager approvals
    approvals = db.query(Approval).filter(Approval.loan_id == loan_id).all()
    for appr in approvals:
        approver_key_id = f"approver_{appr.approver_id}"
        sig_valid = crypto.verify_signature(
            loan.loan_hash, appr.approver_signature, approver_key_id
        )
        checks.append({
            "check": f"{appr.approver_role.replace('_', ' ').title()} Signature",
            "status": "valid" if sig_valid else "invalid",
            "detail": f"{appr.approver_name} ({appr.approver_id})",
        })

    # 4. Policy compliance
    approvals_dicts = [
        {"approver_role": a.approver_role, "approver_id": a.approver_id}
        for a in approvals
    ]
    is_compliant, compliance_msg = policy.validate_approvals(loan.amount, approvals_dicts)
    checks.append({
        "check": "Policy Compliance",
        "status": "valid" if is_compliant else "invalid",
        "detail": compliance_msg,
    })

    # 5. Notification verification
    notifications = db.query(Notification).filter(Notification.loan_id == loan_id).all()
    notif_types = {n.notification_type: n.delivery_status for n in notifications}
    all_notified = "loan_creation" in notif_types and "consent_confirmation" in notif_types
    checks.append({
        "check": "Farmer Notifications",
        "status": "valid" if all_notified else "missing",
        "detail": {
            "loan_creation": notif_types.get("loan_creation", "not_sent"),
            "consent_confirmation": notif_types.get("consent_confirmation", "not_sent"),
            "disbursement": notif_types.get("disbursement", "not_sent"),
        },
    })

    # 6. Blockchain verification
    anchor = db.query(BlockchainAnchor).filter(BlockchainAnchor.loan_id == loan_id).first()
    blockchain_status = "not_anchored"
    blockchain_detail = {}
    if anchor:
        try:
            block = blockchain.get_block(anchor.block_number)
            chain_valid = blockchain.verify_chain_integrity()["is_valid"]
            db_hash = anchor.consent_hash
            bc_hash = block.get("data", {}).get("consent_hash", "")
            hash_match_bc = db_hash == bc_hash
            blockchain_status = "valid" if (chain_valid and hash_match_bc) else "invalid"
            blockchain_detail = {
                "block_number": anchor.block_number,
                "transaction_hash": anchor.transaction_hash,
                "consent_hash_db": db_hash,
                "consent_hash_blockchain": bc_hash,
                "chain_valid": chain_valid,
                "hash_match": hash_match_bc,
            }
        except Exception as e:
            blockchain_status = "error"
            blockchain_detail = {"error": str(e)}

    checks.append({
        "check": "Blockchain Anchor",
        "status": blockchain_status,
        "detail": blockchain_detail,
    })

    # Overall result
    all_valid = all(c["status"] == "valid" for c in checks)
    overall = "AUTHENTIC" if all_valid else "TAMPERED"

    return {
        "loan_id": loan_id,
        "overall_status": overall,
        "loan": {
            "farmer_name": loan.farmer_name,
            "farmer_id": loan.farmer_id,
            "amount": loan.amount,
            "tenure_months": loan.tenure_months,
            "interest_rate": loan.interest_rate,
            "purpose": loan.purpose,
            "loan_hash": loan.loan_hash,
            "status": loan.status,
            "approval_tier": loan.approval_tier,
        },
        "checks": checks,
        "verified_at": datetime.now(timezone.utc).isoformat(),
    }

#  6. BLOCKCHAIN ENDPOINTS

@router.get("/blockchain/chain", tags=["Blockchain"])
def get_blockchain_chain(
    blockchain: BlockchainService = Depends(get_blockchain_service),
):
    """Return the full blockchain."""
    chain = blockchain.get_full_chain()
    return {"chain": chain, "length": len(chain)}


@router.get("/blockchain/verify", tags=["Blockchain"])
def verify_blockchain(
    blockchain: BlockchainService = Depends(get_blockchain_service),
):
    """Verify the integrity of the blockchain."""
    return blockchain.verify_chain_integrity()

#  7. POLICY ENDPOINT

@router.get("/policy/tier-info", tags=["Policy"])
def get_tier_info(
    amount: float = Query(..., gt=0),
    policy: PolicyEngine = Depends(get_policy_engine),
):
    """Get approval tier info for a given loan amount."""
    try:
        info = policy.get_tier_info(amount)
        return info
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


#  8. AUTHENTICATION ENDPOINTS

import hashlib
import base64
import json as _json

from app.models.user import User
from app.schemas.auth_schemas import LoginRequest, LoginResponse


@router.post("/auth/login", response_model=LoginResponse, tags=["Auth"])
def login(req: LoginRequest, db: Session = Depends(get_db)):
    """Authenticate a user by user_id and password."""
    user = db.query(User).filter(User.user_id == req.user_id).first()
    if not user:
        raise HTTPException(status_code=401, detail="Invalid user ID or password")

    pw_hash = hashlib.sha256(req.password.encode()).hexdigest()
    if pw_hash != user.password_hash:
        raise HTTPException(status_code=401, detail="Invalid user ID or password")

    # Create a simple base64 token (prototype only)
    token_payload = _json.dumps({
        "user_id": user.user_id,
        "name": user.name,
        "role": user.role,
    })
    token = base64.b64encode(token_payload.encode()).decode()

    return LoginResponse(
        user_id=user.user_id,
        name=user.name,
        role=user.role,
        token=token,
    )


@router.get("/auth/me", tags=["Auth"])
def get_current_user(token: str = Query(...), db: Session = Depends(get_db)):
    """Verify a token and return the current user info."""
    try:
        payload = _json.loads(base64.b64decode(token).decode())
        user = db.query(User).filter(User.user_id == payload.get("user_id")).first()
        if not user:
            raise HTTPException(status_code=401, detail="Invalid token")
        return {
            "user_id": user.user_id,
            "name": user.name,
            "role": user.role,
        }
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid token")


#  9. IDENTITY VERIFICATION ENDPOINTS

@router.post("/identity/verify", tags=["Identity"])
def verify_farmer_identity(
    farmer_id: str = Query(...),
    mobile: str = Query(...),
    identity: IdentityService = Depends(get_identity_service),
):
    """Verify farmer identity via bank KYC database."""
    result = identity.verify_farmer_identity(farmer_id, mobile)
    if not result["identity_verified"]:
        raise HTTPException(status_code=400, detail=result.get("error", "Verification failed"))
    return result


@router.post("/identity/send-otp", tags=["Identity"])
def send_otp(
    mobile: str = Query(...),
    identity: IdentityService = Depends(get_identity_service),
):
    """Send OTP to farmer's registered mobile."""
    return identity.send_consent_otp(mobile)


@router.post("/identity/verify-otp", tags=["Identity"])
def verify_otp(
    mobile: str = Query(...),
    otp: str = Query(...),
    otp_reference_id: str = Query(...),
    identity: IdentityService = Depends(get_identity_service),
):
    """Verify OTP entered by farmer."""
    result = identity.verify_consent_otp(mobile, otp, otp_reference_id)
    if not result["verification_success"]:
        raise HTTPException(status_code=400, detail=result.get("error", "OTP verification failed"))
    return result


@router.post("/identity/capture-biometric", tags=["Identity"])
def capture_biometric(
    farmer_id: str = Query(...),
    identity: IdentityService = Depends(get_identity_service),
):
    """Capture local biometric (fingerprint) – NOT sent to UIDAI."""
    return identity.capture_local_biometric(farmer_id)


#  10. NOTIFICATION ENDPOINTS

@router.get("/loans/{loan_id}/notifications", tags=["Notifications"])
def get_loan_notifications(
    loan_id: str,
    db: Session = Depends(get_db),
    notification: NotificationService = Depends(get_notification_service),
):
    """Get all notifications sent for a loan (audit trail)."""
    loan = db.query(Loan).filter(Loan.loan_id == loan_id).first()
    if not loan:
        raise HTTPException(status_code=404, detail="Loan not found")

    notifications = notification.get_notifications_for_loan(db, loan_id)

    return {
        "loan_id": loan_id,
        "notifications": [
            {
                "id": n.id,
                "notification_type": n.notification_type,
                "recipient_mobile": n.recipient_mobile,
                "sms_content": n.sms_content,
                "sent_at": n.sent_at.isoformat() if n.sent_at else None,
                "delivery_status": n.delivery_status,
            }
            for n in notifications
        ],
        "verification": notification.verify_notifications_sent(db, loan_id),
    }
