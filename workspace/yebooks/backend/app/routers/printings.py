from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import Printing, User
from ..serializers import printing_to_dict

router = APIRouter(prefix="/api/printings", tags=["printings"])


@router.get("")
def list_printings(
    bookId: int | None = Query(default=None),
    status: str | None = Query(default=None),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    stmt = select(Printing)
    if bookId is not None:
        stmt = stmt.where(Printing.book_id == bookId)
    if status:
        stmt = stmt.where(Printing.status == status)
    rows = db.scalars(stmt.order_by(Printing.book_id, Printing.printing_no, Printing.id)).all()
    return {"items": [printing_to_dict(p) for p in rows], "total": len(rows)}


@router.get("/{printing_id}")
def get_printing(printing_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    printing = db.get(Printing, printing_id)
    if printing is None:
        raise HTTPException(status_code=404, detail={"code": "printing_not_found"})
    return printing_to_dict(printing)
