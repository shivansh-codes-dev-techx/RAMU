from datetime import datetime, timedelta, timezone
import secrets
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session
from argon2 import PasswordHasher
from app.database.session import get_db
from app.models.account import FarmerAccount, AuthSession
from app.models.session import ChatSession
from app.services.account_auth import normalize_mobile, new_recovery_code, issue_auth, refresh_csrf, current_account, require_csrf, verify_pin, _ph, _digest, COOKIE

router = APIRouter(prefix="/auth")

class RegisterPayload(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    mobile_number: str
    pin: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")
    confirm_pin: str
    @field_validator("mobile_number")
    @classmethod
    def mobile(cls, value):
        try: return normalize_mobile(value)
        except ValueError: raise ValueError("मोबाइल नंबर सही नहीं है।")

class LoginPayload(BaseModel): mobile_number: str; pin: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")
class PinPayload(BaseModel): old_pin: str; new_pin: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")
class RecoverPayload(BaseModel): mobile_number: str; recovery_code: str; new_pin: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")

def public(account):
    return {"id": account.id, "name": account.name, "mobile_number": account.mobile_number_normalized, "state": account.state, "district": account.district, "block_tehsil": account.block_tehsil, "village": account.village, "preferred_language": account.preferred_language, "onboarding_status": account.onboarding_status}

@router.post("/register", status_code=201)
def register(payload: RegisterPayload, response: Response, db: Session = Depends(get_db)):
    if payload.pin != payload.confirm_pin: raise HTTPException(422, "दोनों PIN एक जैसे होने चाहिए।")
    if db.query(FarmerAccount).filter_by(mobile_number_normalized=payload.mobile_number).first(): raise HTTPException(409, "यह मोबाइल नंबर पहले से पंजीकृत है।")
    code = new_recovery_code(); account = FarmerAccount(name=payload.name.strip(), mobile_number_normalized=payload.mobile_number, pin_hash=_ph.hash(payload.pin), recovery_code_hash=_ph.hash(code))
    db.add(account); db.commit(); db.refresh(account); csrf = issue_auth(db, account, response)
    return {"account": public(account), "recovery_code": code, "csrf_token": csrf, "message": "यह recovery code सुरक्षित जगह लिख लें। इसे दोबारा नहीं दिखाया जाएगा।"}

@router.post("/login")
def login(payload: LoginPayload, response: Response, db: Session = Depends(get_db)):
    try: mobile = normalize_mobile(payload.mobile_number)
    except ValueError: raise HTTPException(401, "मोबाइल नंबर या PIN गलत है।")
    account = db.query(FarmerAccount).filter_by(mobile_number_normalized=mobile).first()
    now = datetime.now(timezone.utc)
    if not account or (account.locked_until and account.locked_until.replace(tzinfo=timezone.utc) > now) or not verify_pin(account, payload.pin):
        if account:
            account.failed_login_count += 1
            if account.failed_login_count >= 5: account.locked_until = now + timedelta(minutes=min(30, account.failed_login_count-4))
            db.commit()
        raise HTTPException(401, "मोबाइल नंबर या PIN गलत है।")
    account.failed_login_count = 0; account.locked_until = None; account.last_login_at = now; db.commit(); csrf = issue_auth(db, account, response)
    return {"account": public(account), "csrf_token": csrf}

@router.get("/me")
def me(request: Request, db: Session = Depends(get_db)): return {"account": public(current_account(request, db))}

@router.get("/csrf")
def csrf(request: Request, response: Response, db: Session = Depends(get_db)):
    current_account(request, db)
    return {"csrf_token": refresh_csrf(request, db, response)}

@router.post("/logout", status_code=204)
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    raw = request.cookies.get(COOKIE); record = db.query(AuthSession).filter_by(token_hash=_digest(raw or "")).first()
    if record: record.revoked_at = datetime.now(timezone.utc); db.commit()
    response.delete_cookie(COOKIE, path="/"); response.delete_cookie("ramu_csrf", path="/")

@router.post("/change-pin")
def change_pin(payload: PinPayload, request: Request, response: Response, db: Session = Depends(get_db)):
    account = current_account(request, db); require_csrf(request, db)
    if not verify_pin(account, payload.old_pin): raise HTTPException(401, "पुराना PIN गलत है।")
    account.pin_hash = _ph.hash(payload.new_pin); db.commit(); return {"message": "PIN बदल दिया गया है।"}

@router.post("/recover")
def recover(payload: RecoverPayload, response: Response, db: Session = Depends(get_db)):
    try: mobile = normalize_mobile(payload.mobile_number)
    except ValueError: raise HTTPException(401, "मोबाइल नंबर या recovery code गलत है।")
    account = db.query(FarmerAccount).filter_by(mobile_number_normalized=mobile).first()
    if not account or not verify_pin(type("Recovery", (), {"pin_hash": account.recovery_code_hash})(), payload.recovery_code):
        raise HTTPException(401, "मोबाइल नंबर या recovery code गलत है।")
    account.pin_hash = _ph.hash(payload.new_pin); account.recovery_code_hash = _ph.hash(secrets.token_urlsafe(32)); db.commit(); csrf = issue_auth(db, account, response)
    return {"account": public(account), "csrf_token": csrf, "message": "PIN बदल दिया गया है। पुराना recovery code अब काम नहीं करेगा।"}
