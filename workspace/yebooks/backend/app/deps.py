from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from .database import get_db
from .models import SessionRecord, User
from .security import utc_now

COOKIE_NAME = "yebooks_session"


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        raise HTTPException(status_code=401, detail={"code": "unauthenticated"})
    record = db.get(SessionRecord, token)
    if record is None or record.expires_at <= utc_now():
        raise HTTPException(status_code=401, detail={"code": "unauthenticated"})
    user = db.get(User, record.user_id)
    if user is None:
        raise HTTPException(status_code=401, detail={"code": "unauthenticated"})
    return user


def require_roles(*roles: str):
    def dependency(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(status_code=403, detail={"code": "forbidden"})
        return user

    return dependency
