def test_printings_list_shape(printops):
    response = printops.get("/api/printings")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 6
    required = {"id", "bookId", "printingNo", "pages", "trimSize", "paper", "status", "lockedAt", "createdAt"}
    for item in body["items"]:
        assert required <= set(item.keys())
        assert item["status"] in ("draft", "locked")
        assert isinstance(item["printingNo"], int)
    locked = printops.get("/api/printings", params={"status": "locked"}).json()
    assert locked["total"] == 2
    assert all(item["lockedAt"] for item in locked["items"])
    book_one = printops.get("/api/printings", params={"bookId": 1}).json()
    assert book_one["total"] == 2
    assert [item["printingNo"] for item in book_one["items"]] == [1, 2]


def test_printing_detail(printops):
    detail = printops.get("/api/printings/1")
    assert detail.status_code == 200
    assert detail.json()["status"] == "locked"
    assert detail.json()["pages"] == 288
    missing = printops.get("/api/printings/9999")
    assert missing.status_code == 404
    assert missing.json()["detail"]["code"] == "printing_not_found"


def test_seed_counts_are_stable(printops):
    assert printops.get("/api/books").json()["total"] == 3
    assert printops.get("/api/printings").json()["total"] == 6
    assert printops.get("/api/printings", params={"status": "locked"}).json()["total"] == 2
