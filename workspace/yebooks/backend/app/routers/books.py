from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from ..database import get_db
from ..deps import get_current_user
from ..models import Book, Category, User
from ..pagination import paginate
from ..serializers import book_to_dict

router = APIRouter(prefix="/api/books", tags=["books"])


@router.get("")
def list_books(
    category: str | None = Query(default=None),
    q: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    pageSize: int = Query(default=20, ge=1),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    stmt = select(Book).options(joinedload(Book.category))
    if category:
        stmt = stmt.where(Book.category_id.in_(select(Category.id).where(Category.name == category)))
    if q and q.strip():
        like = "%" + q.strip() + "%"
        stmt = stmt.where(or_(Book.title.ilike(like), Book.author.ilike(like), Book.isbn.ilike(like)))
    rows = db.scalars(stmt.order_by(Book.id)).unique().all()
    items, total, effective = paginate(list(rows), page, pageSize)
    return {"items": [book_to_dict(b) for b in items], "total": total, "page": page, "pageSize": effective}


@router.get("/{book_id}")
def get_book(book_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    book = db.scalars(select(Book).options(joinedload(Book.category)).where(Book.id == book_id)).unique().first()
    if book is None:
        raise HTTPException(status_code=404, detail={"code": "book_not_found"})
    return book_to_dict(book)
