from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.services.session_auth import create_session


router = APIRouter()


@router.post("/sessions", status_code=201)
def issue_session(db: Session = Depends(get_db)):
    session_id, token = create_session(db)
    return {"session_id": session_id, "session_token": token}
