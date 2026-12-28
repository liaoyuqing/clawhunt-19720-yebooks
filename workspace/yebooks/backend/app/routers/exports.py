import csv
import io

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from ..database import get_db
from ..deps import get_current_user
from ..models import Book, Category, User

router = APIRouter(prefix="/api/exports", tags=["exports"])


@router.get("/books.csv")
def export_books_csv(
    category: str | None = Query(default=None),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    stmt = select(Book).options(joinedload(Book.category)).order_by(Book.id)
    if category:
        stmt = stmt.where(Book.category_id.in_(select(Category.id).where(Category.name == category)))
    rows = db.scalars(stmt).unique().all()
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(["id", "title", "author", "isbn", "category"])
    for book in rows:
        writer.writerow([book.id, book.title, book.author, book.isbn, book.category.name])
    headers = {"Content-Disposition": 'attachment; filename="books.csv"'}
    return Response(content=buffer.getvalue(), media_type="text/csv; charset=utf-8", headers=headers)
