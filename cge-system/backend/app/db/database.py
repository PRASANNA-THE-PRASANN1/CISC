"""
Database configuration for SQLAlchemy.
Uses SQLite by default; supports PostgreSQL via DATABASE_URL.
"""

import os
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///cge_system.db")

if DATABASE_URL.startswith("sqlite"):
    engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
else:
    engine = create_engine(DATABASE_URL)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    """Yield a database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Create all tables. Import models so they are registered on Base."""
    from app.models.loan import Loan
    from app.models.consent import FarmerConsent
    from app.models.approval import Approval
    from app.models.blockchain import BlockchainAnchor
    from app.models.user import User
    from app.models.disbursement import DisbursementConsent
    from app.models.declaration import FarmerDeclaration
    from app.models.notification import Notification

    Base.metadata.create_all(bind=engine)


def seed_users():
    """Insert predefined demo users if the table is empty."""
    import hashlib
    from app.models.user import User

    db = SessionLocal()
    try:
        if db.query(User).count() > 0:
            return  # already seeded

        def _hash(pw: str) -> str:
            return hashlib.sha256(pw.encode()).hexdigest()

        demo_users = [
            User(user_id="CLERK001", name="Anil Kumar",    role="clerk",            password_hash=_hash("clerk123")),
            User(user_id="FARM001",  name="Ramesh Sharma",  role="farmer",           password_hash=_hash("farm123")),
            User(user_id="FARM002",  name="Sita Devi",      role="farmer",           password_hash=_hash("farm123")),
            User(user_id="EMP101",   name="Suresh Kumar",   role="branch_manager",   password_hash=_hash("mgr123")),
            User(user_id="EMP201",   name="Priya Sharma",   role="credit_manager",   password_hash=_hash("mgr123")),
            User(user_id="EMP301",   name="Rajesh Patel",   role="ceo",              password_hash=_hash("mgr123")),
            User(user_id="EMP401",   name="Anita Desai",    role="board_member",     password_hash=_hash("mgr123")),
            User(user_id="AUD001",   name="Vikram Singh",   role="auditor",          password_hash=_hash("audit123")),
        ]
        db.add_all(demo_users)
        db.commit()
        print(f"✅ Seeded {len(demo_users)} demo users")
    finally:
        db.close()
