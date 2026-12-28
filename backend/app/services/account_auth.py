import hashlib, secrets, uuid
from datetime import datetime, timedelta, timezone
from fastapi import HTTPException, Request, Response
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, VerificationError
from sqlalchemy.orm import Session
from app.models.account import FarmerAccount, AuthSession
from app.core.config import get_settings

_ph = PasswordHasher()
COOKIE = "ramu_auth"
CSRF_COOKIE = "ramu_csrf"
SESSION_DAYS = 30

def normalize_mobile(value: str) -> str:
    digits = "".join(ch for ch in (value or "") if ch.isdigit())
    if digits.startswith("91") and len(digits) == 12: digits = digits[2:]
    if len(digits) != 10 or digits[0] not in "6789": raise ValueError("invalid mobile")
    return digits

def _digest(value: str) -> str: return hashlib.sha256(value.encode()).hexdigest()

def new_recovery_code(): return "-".join(secrets.token_urlsafe(12).upper()[i:i+4] for i in range(0, 12, 4))

def issue_auth(db: Session, account: FarmerAccount, response: Response):
    raw = secrets.token_urlsafe(48); csrf = secrets.token_urlsafe(24)
    db.add(AuthSession(account_id=account.id, token_hash=_digest(raw), csrf_token_hash=_digest(csrf), expires_at=datetime.now(timezone.utc)+timedelta(days=SESSION_DAYS)))
    db.commit()
    secure = get_settings().APP_ENV.lower() == "production"
    # Web and API are separate Render origins. Cross-origin fetches require
    # SameSite=None in production; Secure remains mandatory there. CSRF
    # protection is still enforced for every state-changing endpoint.
    same_site = "none" if secure else "lax"
    # The auth endpoints live under /api/v1/auth, but the same account cookie
    # must also authenticate /profile, /chat and the other API routes.
    response.set_cookie(COOKIE, raw, httponly=True, secure=secure, samesite=same_site, path="/", max_age=SESSION_DAYS*86400)
    response.set_cookie(CSRF_COOKIE, csrf, httponly=False, secure=secure, samesite=same_site, path="/", max_age=SESSION_DAYS*86400)
    return csrf

def refresh_csrf(request: Request, db: Session, response: Response):
    raw = request.cookies.get(COOKIE)
    record = db.query(AuthSession).filter(AuthSession.token_hash == _digest(raw or ""), AuthSession.revoked_at.is_(None)).first()
    if not record:
        raise HTTPException(401, "कृपया पहले लॉगिन करें।")
    csrf = secrets.token_urlsafe(24)
    record.csrf_token_hash = _digest(csrf)
    db.commit()
    secure = get_settings().APP_ENV.lower() == "production"
    same_site = "none" if secure else "lax"
    response.set_cookie(CSRF_COOKIE, csrf, httponly=False, secure=secure, samesite=same_site, path="/", max_age=SESSION_DAYS*86400)
    return csrf

def current_account(request: Request, db: Session) -> FarmerAccount:
    raw = request.cookies.get(COOKIE)
    if not raw: raise HTTPException(401, "कृपया पहले लॉगिन करें।")
    record = db.query(AuthSession).filter(AuthSession.token_hash == _digest(raw), AuthSession.revoked_at.is_(None)).first()
    now = datetime.now(timezone.utc)
    if not record or record.expires_at.replace(tzinfo=timezone.utc) <= now: raise HTTPException(401, "आपका लॉगिन समाप्त हो गया है।")
    account = db.get(FarmerAccount, record.account_id)
    if not account or not account.is_active: raise HTTPException(401, "खाता उपलब्ध नहीं है।")
    record.last_used_at = now; return account

def require_csrf(request: Request, db: Session):
    raw = request.cookies.get(COOKIE); csrf = request.headers.get("X-CSRF-Token")
    record = db.query(AuthSession).filter(AuthSession.token_hash == _digest(raw or ""), AuthSession.revoked_at.is_(None)).first()
    if not record or not csrf or not secrets.compare_digest(record.csrf_token_hash, _digest(csrf)): raise HTTPException(403, "सुरक्षा जाँच असफल हुई।")

def verify_pin(account: FarmerAccount, pin: str) -> bool:
    try: return _ph.verify(account.pin_hash, pin)
    except (VerifyMismatchError, VerificationError): return False
