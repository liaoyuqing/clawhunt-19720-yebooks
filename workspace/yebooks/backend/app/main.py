from fastapi import FastAPI

from .routers import auth, books, categories, exports, printings

app = FastAPI(title="页间书局 出版后台 API", version="1.0.0")


@app.get("/api/health")
def health():
    return {"status": "ok"}


app.include_router(auth.router)
app.include_router(categories.router)
app.include_router(books.router)
app.include_router(printings.router)
app.include_router(exports.router)
