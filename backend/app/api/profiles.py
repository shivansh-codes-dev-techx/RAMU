from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.farmer_profile import FarmerProfile
from app.models.chat_turn import ChatTurn
from app.services.session_auth import require_session, session_token_header
from app.services.account_auth import current_account, require_csrf


router = APIRouter()

@router.get("/profile")
def get_authenticated_profile(request: Request, db: Session = Depends(get_db)):
    account = current_account(request, db)
    profile = db.query(FarmerProfile).filter(FarmerProfile.account_id == account.id).first()
    return _to_dict(profile) if profile else {"account_id": account.id, "name": account.name, "state": account.state, "district": account.district, "village": account.village, "preferred_language": account.preferred_language}

@router.put("/profile")
def update_authenticated_profile(request: Request, payload: "ProfilePayload", db: Session = Depends(get_db)):
    account = current_account(request, db); require_csrf(request, db)
    profile = db.query(FarmerProfile).filter(FarmerProfile.account_id == account.id).first()
    if not profile:
        profile = FarmerProfile(account_id=account.id, session_id=f"account-{account.id}")
        db.add(profile)
    for key, value in payload.model_dump(exclude_unset=True).items(): setattr(profile, key, value)
    for key in ("name", "state", "district", "village", "preferred_language"):
        if key in payload.model_fields_set and hasattr(account, key): setattr(account, key, getattr(payload, key))
    db.commit(); db.refresh(profile); return _to_dict(profile)


class ProfilePayload(BaseModel):
    name: Optional[str] = None
    state: Optional[str] = None
    district: Optional[str] = None
    village: Optional[str] = None
    land_area: Optional[float] = Field(default=None, ge=0)
    land_unit: Optional[str] = None
    soil_type: Optional[str] = None
    irrigation_available: Optional[str] = None
    water_source: Optional[str] = None
    primary_crops: Optional[List[str]] = None
    current_season: Optional[str] = None
    current_crops: Optional[List[str]] = None
    previous_cropping_history: Optional[List[Any]] = None
    preferred_language: Optional[str] = None
    preferences: Optional[Dict[str, Any]] = None
    notes: Optional[str] = None

    @field_validator("*", mode="before")
    @classmethod
    def sanitize_optional_strings(cls, value):
        if isinstance(value, str):
            value = " ".join(value.strip().split())
            return value or None
        return value


def _to_dict(profile: FarmerProfile):
    return {
        "session_id": profile.session_id,
        "name": profile.name,
        "state": profile.state,
        "district": profile.district,
        "village": profile.village,
        "land_area": profile.land_area,
        "land_unit": profile.land_unit,
        "soil_type": profile.soil_type,
        "irrigation_available": profile.irrigation_available,
        "water_source": profile.water_source,
        "primary_crops": profile.primary_crops or [],
        "current_season": profile.current_season,
        "current_crops": profile.current_crops or [],
        "previous_cropping_history": profile.previous_cropping_history or [],
        "preferred_language": profile.preferred_language,
        "preferences": profile.preferences or {},
        "notes": profile.notes,
    }


@router.post("/profiles/{session_id}", status_code=status.HTTP_201_CREATED)
def create_profile(
    session_id: str,
    payload: ProfilePayload,
    db: Session = Depends(get_db),
    session_token: str = Depends(session_token_header),
):
    if not session_id.strip():
        raise HTTPException(status_code=422, detail="session_id is required")
    require_session(db, session_id, session_token)
    existing = db.query(FarmerProfile).filter(FarmerProfile.session_id == session_id).first()
    if existing:
        raise HTTPException(status_code=409, detail="Profile already exists")
    profile = FarmerProfile(session_id=session_id, **payload.model_dump(exclude_unset=True))
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return _to_dict(profile)


@router.get("/profiles/{session_id}")
def get_profile(
    session_id: str,
    db: Session = Depends(get_db),
    session_token: str = Depends(session_token_header),
):
    require_session(db, session_id, session_token)
    profile = db.query(FarmerProfile).filter(FarmerProfile.session_id == session_id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    return _to_dict(profile)


@router.put("/profiles/{session_id}")
def update_profile(
    session_id: str,
    payload: ProfilePayload,
    db: Session = Depends(get_db),
    session_token: str = Depends(session_token_header),
):
    require_session(db, session_id, session_token)
    profile = db.query(FarmerProfile).filter(FarmerProfile.session_id == session_id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(profile, key, value)
    db.commit()
    db.refresh(profile)
    return _to_dict(profile)


@router.delete("/profiles/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_profile(
    session_id: str,
    db: Session = Depends(get_db),
    session_token: str = Depends(session_token_header),
):
    require_session(db, session_id, session_token)
    profile = db.query(FarmerProfile).filter(FarmerProfile.session_id == session_id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    db.delete(profile)
    db.query(ChatTurn).filter(ChatTurn.session_id == session_id).delete()
    db.commit()
    from app.api.chat import chat_history

    chat_history.pop(session_id, None)
    return None
