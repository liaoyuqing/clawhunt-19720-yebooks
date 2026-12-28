from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import Category, User

router = APIRouter(prefix="/api/categories", tags=["categories"])


@router.get("")
def list_categories(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = db.scalars(select(Category).order_by(Category.id)).all()
    return {"items": [{"id": c.id, "name": c.name} for c in rows]}
