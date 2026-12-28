import csv
import io

from .conftest import login


def test_unauthenticated_requests_are_rejected(client):
    for path in ("/api/books", "/api/printings", "/api/exports/books.csv", "/api/auth/me"):
        response = client.get(path)
        assert response.status_code == 401, path
        assert response.json()["detail"]["code"] == "unauthenticated"


def test_login_and_logout(client):
    bad = client.post("/api/auth/login", json={"username": "editor1", "password": "wrong"})
    assert bad.status_code == 401
    ok = client.post("/api/auth/login", json={"username": "editor1", "password": "yebooks-demo"})
    assert ok.status_code == 200
    user = ok.json()["user"]
    assert user["username"] == "editor1"
    assert user["role"] == "editor"
    me = client.get("/api/auth/me")
    assert me.status_code == 200
    assert me.json()["user"]["displayName"] == "林知夏"
    out = client.post("/api/auth/logout")
    assert out.status_code == 204
    assert client.get("/api/auth/me").status_code == 401


def test_books_list_shape_and_filters(printops):
    response = printops.get("/api/books")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 3
    assert body["page"] == 1
    assert len(body["items"]) == 3
    required = {"id", "title", "author", "isbn", "category", "createdAt"}
    for item in body["items"]:
        assert required <= set(item.keys())
        assert isinstance(item["id"], int)
        assert isinstance(item["title"], str)
        assert isinstance(item["isbn"], str)
        assert isinstance(item["category"], str)
        assert item["createdAt"].endswith("Z")
    filtered = printops.get("/api/books", params={"category": "科普"}).json()
    assert filtered["total"] == 1
    assert filtered["items"][0]["title"] == "潮汐观测手记"
    searched = printops.get("/api/books", params={"q": "顾清和"}).json()
    assert searched["total"] == 1
    assert searched["items"][0]["category"] == "文学"
    by_isbn = printops.get("/api/books", params={"q": "978-7-0010-1003-5"}).json()
    assert by_isbn["total"] == 1
    assert printops.get("/api/books", params={"category": "不存在"}).json()["total"] == 0


def test_book_detail_and_categories(printops):
    detail = printops.get("/api/books/1")
    assert detail.status_code == 200
    assert detail.json()["title"] == "潮汐观测手记"
    assert detail.json()["category"] == "科普"
    missing = printops.get("/api/books/9999")
    assert missing.status_code == 404
    assert missing.json()["detail"]["code"] == "book_not_found"
    cats = printops.get("/api/categories")
    assert cats.status_code == 200
    assert [c["name"] for c in cats.json()["items"]] == ["文学", "科普", "少儿"]


def test_books_export_csv(printops):
    response = printops.get("/api/exports/books.csv")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    rows = list(csv.reader(io.StringIO(response.text)))
    assert rows[0] == ["id", "title", "author", "isbn", "category"]
    assert len(rows) == 4
    assert rows[1][1] == "潮汐观测手记"
    filtered = printops.get("/api/exports/books.csv", params={"category": "少儿"})
    filtered_rows = list(csv.reader(io.StringIO(filtered.text)))
    assert len(filtered_rows) == 2
    assert filtered_rows[1][4] == "少儿"
