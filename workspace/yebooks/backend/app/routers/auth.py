from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import COOKIE_NAME, get_current_user
from ..models import SessionRecord, User
from ..schemas import LoginRequest
from ..security import SESSION_DAYS, new_session_token, utc_after_days, utc_now, verify_password
from ..serializers import user_to_dict

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/login")
def login(payload: LoginRequest, response: Response, db: Session = Depends(get_db)):
    user = db.scalars(select(User).where(User.username == payload.username)).first()
    if user is None or not verify_password(payload.password, user.password_salt, user.password_hash):
        raise HTTPException(status_code=401, detail={"code": "invalid_credentials"})
    token = new_session_token()
    db.add(SessionRecord(token=token, user_id=user.id, created_at=utc_now(), expires_at=utc_after_days(SESSION_DAYS)))
    db.commit()
    response.set_cookie(key=COOKIE_NAME, value=token, httponly=True, samesite="lax", path="/", max_age=SESSION_DAYS * 86400)
    return {"user": user_to_dict(user)}


@router.post("/logout")
def logout(request: Request, db: Session = Depends(get_db)):
    token = request.cookies.get(COOKIE_NAME)
    if token:
        db.execute(delete(SessionRecord).where(SessionRecord.token == token))
        db.commit()
    response = Response(status_code=204)
    response.delete_cookie(COOKIE_NAME, path="/")
    return response


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return {"user": user_to_dict(user)}
