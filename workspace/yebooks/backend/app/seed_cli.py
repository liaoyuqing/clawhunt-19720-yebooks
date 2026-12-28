import argparse
import json
from pathlib import Path

from alembic import command
from alembic.config import Config

from .database import BACKEND_DIR, SessionLocal, db_path, engine
from .models import Book, Category, Erratum, Printing, User
from .security import hash_password

DEFAULT_DATA = BACKEND_DIR / "seed_data" / "default.json"


def run_migrations() -> None:
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    command.upgrade(cfg, "head")


def reset_database() -> None:
    engine.dispose()
    base = db_path()
    for suffix in ("", "-wal", "-shm"):
        candidate = Path(str(base) + suffix)
        if candidate.exists():
            candidate.unlink()
    run_migrations()


def load_dataset(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def seed(data: dict, reset: bool) -> dict:
    if reset:
        reset_database()
    session = SessionLocal()
    try:
        categories_by_name: dict[str, Category] = {}
        for index, name in enumerate(data.get("categories", []), start=1):
            category = Category(id=index, name=name)
            session.add(category)
            categories_by_name[name] = category
        session.flush()
        for item in data.get("users", []):
            digest, salt = hash_password(item["password"])
            session.add(User(
                id=item.get("id"),
                username=item["username"],
                display_name=item["displayName"],
                role=item["role"],
                password_hash=digest,
                password_salt=salt,
                created_at=item.get("createdAt", "2025-09-01T00:00:00Z"),
            ))
        for item in data.get("books", []):
            session.add(Book(
                id=item.get("id"),
                title=item["title"],
                author=item["author"],
                isbn=item["isbn"],
                category_id=categories_by_name[item["category"]].id,
                created_at=item["createdAt"],
            ))
        for item in data.get("printings", []):
            session.add(Printing(
                id=item.get("id"),
                book_id=item["bookId"],
                printing_no=item["printingNo"],
                pages=item["pages"],
                trim_size=item.get("trimSize", "148x210"),
                paper=item.get("paper", "胶版纸"),
                status=item["status"],
                locked_at=item.get("lockedAt"),
                created_at=item["createdAt"],
            ))
        for item in data.get("errata", []):
            session.add(Erratum(
                id=item.get("id"),
                book_id=item["bookId"],
                page_no=item["pageNo"],
                line_no=item["lineNo"],
                old_text=item["oldText"],
                new_text=item["newText"],
                category=item["category"],
                note=item.get("note", ""),
                status=item["status"],
                reject_reason=item.get("rejectReason"),
                created_by=item.get("createdBy"),
                reviewed_by=item.get("reviewedBy"),
                reviewed_at=item.get("reviewedAt"),
                created_at=item["createdAt"],
                applied_at=item.get("appliedAt"),
                applied_in_printing_id=item.get("appliedInPrintingId"),
            ))
        session.commit()
    finally:
        session.close()
    return counts()


def counts() -> dict:
    session = SessionLocal()
    try:
        return {
            "books": session.query(Book).count(),
            "printings": session.query(Printing).count(),
            "lockedPrintings": session.query(Printing).filter(Printing.status == "locked").count(),
            "errata": session.query(Erratum).count(),
            "users": session.query(User).count(),
            "categories": session.query(Category).count(),
        }
    finally:
        session.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Reset and seed the Yebooks database.")
    parser.add_argument("--data", default=str(DEFAULT_DATA), help="Path to a seed dataset JSON file.")
    parser.add_argument("--reset", action="store_true", help="Drop the database file, migrate, then seed.")
    args = parser.parse_args()
    result = seed(load_dataset(Path(args.data).resolve()), args.reset)
    print(json.dumps(result, separators=(",", ":"), sort_keys=True))


if __name__ == "__main__":
    main()
