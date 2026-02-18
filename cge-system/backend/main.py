"""
CGE System FastAPI Application Entry Point.
"""

import os
import sys
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.db.database import init_db, seed_users
from app.api.routes import router


app = FastAPI(
    title="CGE System API",
    description="Cryptographic Consent & Governance Engine – Loan processing with "
                "cryptographic consent, multi-level approvals, policy enforcement, "
                "and blockchain audit trail.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api")


@app.on_event("startup")
def on_startup():
    """Initialize the database and data directories on startup."""
    os.makedirs(os.path.join(os.path.dirname(__file__), "..", "data", "keys"), exist_ok=True)
    os.makedirs(os.path.join(os.path.dirname(__file__), "..", "data", "blockchain"), exist_ok=True)
    init_db()
    seed_users()


@app.get("/", tags=["Health"])
def root():
    return {
        "service": "CGE System API",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
    }


@app.get("/api/health", tags=["Health"])
def health():
    return {"status": "healthy"}
