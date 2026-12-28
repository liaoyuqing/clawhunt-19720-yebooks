def user_to_dict(user) -> dict:
    return {
        "id": user.id,
        "username": user.username,
        "displayName": user.display_name,
        "role": user.role,
    }


def book_to_dict(book) -> dict:
    return {
        "id": book.id,
        "title": book.title,
        "author": book.author,
        "isbn": book.isbn,
        "category": book.category.name,
        "createdAt": book.created_at,
    }


def printing_to_dict(printing) -> dict:
    return {
        "id": printing.id,
        "bookId": printing.book_id,
        "printingNo": printing.printing_no,
        "pages": printing.pages,
        "trimSize": printing.trim_size,
        "paper": printing.paper,
        "status": printing.status,
        "lockedAt": printing.locked_at,
        "createdAt": printing.created_at,
    }
