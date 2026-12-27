from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.services.session_auth import create_session, create_account_chat_session
from app.services.account_auth import current_account


router = APIRouter()


@router.post("/sessions", status_code=201)
def issue_session(request: Request, db: Session = Depends(get_db)):
    try:
        account = current_account(request, db)
    except Exception:
        account = None
    session_id, token = create_account_chat_session(db, account) if account else create_session(db)
    return {"session_id": session_id, "session_token": token}
