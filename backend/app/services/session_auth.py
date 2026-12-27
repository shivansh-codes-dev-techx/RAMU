import hashlib
import secrets
import uuid

from fastapi import Header, HTTPException
from sqlalchemy.orm import Session

from app.models.session import ChatSession
from app.models.account import FarmerAccount
from app.services.account_auth import current_account


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_session(db: Session):
    session_id = str(uuid.uuid4())
    token = secrets.token_urlsafe(32)
    db.add(ChatSession(session_id=session_id, token_hash=_hash_token(token)))
    db.commit()
    return session_id, token


def require_session(db: Session, session_id: str, token: str):
    if not session_id or not token:
        raise HTTPException(status_code=401, detail="Session credential required")
    record = db.query(ChatSession).filter(ChatSession.session_id == session_id).first()
    if not record or not secrets.compare_digest(record.token_hash, _hash_token(token)):
        raise HTTPException(status_code=403, detail="Invalid session credential")
    return record

def require_account_session(db: Session, session_id: str, token: str, account_id: int):
    record = require_session(db, session_id, token)
    if record.account_id != account_id:
        raise HTTPException(status_code=403, detail="यह चैट सत्र आपके खाते का नहीं है।")
    return record

def require_cookie_owned_session(db: Session, session_id: str, account_id: int):
    record = db.query(ChatSession).filter(
        ChatSession.session_id == session_id,
        ChatSession.account_id == account_id,
    ).first()
    if not record:
        raise HTTPException(status_code=403, detail="यह चैट सत्र आपके खाते का नहीं है।")
    return record


def session_token_header(x_session_token: str = Header(default=None, alias="X-Session-Token")):
    return x_session_token

def create_account_chat_session(db: Session, account: FarmerAccount):
    session_id, token = create_session(db)
    record = db.query(ChatSession).filter(ChatSession.session_id == session_id).one()
    record.account_id = account.id
    db.commit()
    return session_id, token
