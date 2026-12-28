from tests.helpers import candidates, detail_body, detail_code, errata_ids, find_errata, list_errata, login


def test_unauthenticated_requests_are_rejected(make_server):
    server = make_server("hidden")
    client = server.client()
    try:
        cases = [
            ("GET", "/api/books", None),
            ("GET", "/api/printings", None),
            ("GET", "/api/categories", None),
            ("GET", "/api/exports/books.csv", None),
            ("GET", "/api/auth/me", None),
            ("GET", "/api/books/101/errata", None),
            ("GET", "/api/books/101/history", None),
            ("GET", "/api/reprints/202", None),
            ("GET", "/api/reprints/202/candidates", None),
            ("POST", "/api/books/101/errata", {"pageNo": 1, "lineNo": 1, "oldText": "a", "newText": "b", "category": "typo"}),
            ("POST", "/api/errata/305/accept", None),
            ("POST", "/api/errata/305/reject", {"reason": "x"}),
            ("POST", "/api/books/101/reprints", None),
            ("POST", "/api/reprints/202/apply", {"errataIds": [303], "version": 1}),
            ("POST", "/api/printings/202/lock", {"version": 1}),
        ]
        for method, path, body in cases:
            response = client.request(method, path, json=body) if body is not None else client.request(method, path)
            assert response.status_code == 401, f"{method} {path} -> {response.status_code} {response.text}"
            assert detail_code(response) == "unauthenticated", f"{method} {path} -> {response.text}"
    finally:
        client.close()


def test_login_me_and_logout(make_server):
    server = make_server("hidden")
    client = server.client()
    try:
        bad = client.post("/api/auth/login", json={"username": "editor1", "password": "not-the-password"})
        assert bad.status_code == 401
        assert detail_code(bad) == "invalid_credentials"
        assert client.get("/api/auth/me").status_code == 401
        login(client, "editor1")
        ok = client.post("/api/auth/login", json={"username": "editor1", "password": "yebooks-demo"})
        assert ok.status_code == 200
        assert ok.json()["user"]["displayName"] == "闻溪"
        assert ok.json()["user"]["role"] == "editor"
        me = client.get("/api/auth/me")
        assert me.status_code == 200
        assert me.json()["user"]["username"] == "editor1"
        out = client.post("/api/auth/logout")
        assert out.status_code == 204
        assert client.get("/api/auth/me").status_code == 401
    finally:
        client.close()


def test_create_errata_and_listing(make_server):
    server = make_server("hidden")
    client = server.client()
    try:
        login(client, "editor1")
        payload = {
            "pageNo": 77,
            "lineNo": 4,
            "oldText": "校对样张的页码跳过了第七页",
            "newText": "校对样张的页码补上第七页",
            "category": "layout",
            "note": "重排后复核",
        }
        created = client.post("/api/books/101/errata", json=payload)
        assert created.status_code == 201, created.text
        body = created.json()
        assert isinstance(body["id"], int) and body["id"] > 0
        assert body["bookId"] == 101
        assert body["pageNo"] == 77 and body["lineNo"] == 4
        assert body["oldText"] == payload["oldText"]
        assert body["newText"] == payload["newText"]
        assert body["category"] == "layout"
        assert body["note"] == "重排后复核"
        assert body["status"] == "pending"
        assert body["rejectReason"] is None
        assert body["createdBy"] == "editor1"
        assert body["appliedAt"] is None and body["appliedInPrintingId"] is None
        listed = list_errata(client, 101, status="pending")
        assert listed["total"] == 4
        assert listed["counts"] == {"pending": 4, "accepted": 6, "rejected": 1}
        assert errata_ids(listed) == [318, 307, 305, body["id"]]
        all_items = list_errata(client, 101)
        assert all_items["total"] == 11
        pages = {item["pageNo"] for item in all_items["items"]}
        assert 77 in pages
    finally:
        client.close()


def test_create_errata_validation(make_server):
    server = make_server("hidden")
    client = server.client()
    try:
        login(client, "editor1")
        base = {"pageNo": 5, "lineNo": 1, "oldText": "原文", "newText": "改文", "category": "typo"}
        invalid_bodies = [
            {**base, "pageNo": 0},
            {**base, "lineNo": 0},
            {**base, "category": "banana"},
            {**base, "oldText": ""},
            {**base, "oldText": "   "},
            {**base, "newText": ""},
            {**base, "newText": "   "},
            {key: value for key, value in base.items() if key != "pageNo"},
            {key: value for key, value in base.items() if key != "oldText"},
        ]
        for invalid in invalid_bodies:
            response = client.post("/api/books/101/errata", json=invalid)
            assert response.status_code == 422, f"{invalid} -> {response.status_code} {response.text}"
        missing_book = client.post("/api/books/999/errata", json=base)
        assert missing_book.status_code == 404
        assert detail_code(missing_book) == "book_not_found"
        assert list_errata(client, 101)["total"] == 10
    finally:
        client.close()


def test_errata_filters_and_pagination(make_server):
    server = make_server("hidden")
    client = server.client()
    try:
        login(client, "printops")
        pending = list_errata(client, 101, status="pending")
        assert pending["total"] == 3
        assert errata_ids(pending) == [318, 307, 305]
        assert all(item["status"] == "pending" for item in pending["items"])
        assert pending["counts"] == {"pending": 3, "accepted": 6, "rejected": 1}
        accepted = list_errata(client, 101, status="accepted")
        assert accepted["total"] == 6
        assert errata_ids(accepted) == [301, 303, 302, 304, 308, 317]
        rejected = list_errata(client, 101, status="rejected")
        assert errata_ids(rejected) == [306]
        assert rejected["items"][0]["rejectReason"] == "插图编号核对无误，维持原版"
        by_category = list_errata(client, 101, category="fact")
        assert errata_ids(by_category) == [301, 303, 307, 305]
        combined = list_errata(client, 101, status="accepted", category="typo")
        assert errata_ids(combined) == [302, 304, 317]
        by_page = list_errata(client, 101, pageNo=45)
        assert errata_ids(by_page) == [307, 308]
        page_one = list_errata(client, 101, page=1, pageSize=4)
        page_two = list_errata(client, 101, page=2, pageSize=4)
        page_three = list_errata(client, 101, page=3, pageSize=4)
        assert page_one["total"] == 10 and page_one["pageSize"] == 4
        assert errata_ids(page_one) == [301, 303, 318, 302]
        assert errata_ids(page_two) == [304, 307, 308, 305]
        assert errata_ids(page_three) == [306, 317]
        all_ids = errata_ids(page_one) + errata_ids(page_two) + errata_ids(page_three)
        assert len(all_ids) == len(set(all_ids)) == 10
        empty_filter = list_errata(client, 101, status="pending", category="other")
        assert empty_filter["total"] == 0 and empty_filter["items"] == []
        no_book = client.get("/api/books/999/errata")
        assert no_book.status_code == 404 and detail_code(no_book) == "book_not_found"
        bad_status = client.get("/api/books/101/errata", params={"status": "unknown"})
        assert bad_status.status_code == 422
        assert list_errata(client, 102)["total"] == 5
        assert list_errata(client, 103)["total"] == 3
    finally:
        client.close()


def test_accept_and_reject_flow(make_server):
    server = make_server("hidden")
    client = server.client()
    try:
        login(client, "editor2")
        accepted = client.post("/api/errata/305/accept")
        assert accepted.status_code == 200, accepted.text
        assert accepted.json()["status"] == "accepted"
        assert accepted.json()["reviewedBy"] == "editor2"
        assert accepted.json()["reviewedAt"]
        assert accepted.json()["rejectReason"] is None
        again = client.post("/api/errata/305/accept")
        assert again.status_code == 409 and detail_code(again) == "invalid_transition"
        reject_after_accept = client.post("/api/errata/305/reject", json={"reason": "迟到的拒绝"})
        assert reject_after_accept.status_code == 409 and detail_code(reject_after_accept) == "invalid_transition"
        rejected = client.post("/api/errata/307/reject", json={"reason": "  依据原稿，表述不改  "})
        assert rejected.status_code == 200, rejected.text
        assert rejected.json()["status"] == "rejected"
        assert rejected.json()["rejectReason"] == "依据原稿，表述不改"
        assert rejected.json()["reviewedBy"] == "editor2"
        assert client.post("/api/errata/307/accept").status_code == 409
        assert client.post("/api/errata/307/reject", json={"reason": "再次拒绝"}).status_code == 409
        blank = client.post("/api/errata/318/reject", json={"reason": "   "})
        assert blank.status_code == 422, blank.text
        missing = client.post("/api/errata/318/reject", json={})
        assert missing.status_code == 422
        still_pending = list_errata(client, 101, status="pending")
        assert errata_ids(still_pending) == [318]
        assert client.post("/api/errata/999999/accept").status_code == 404
        missing_reject = client.post("/api/errata/999999/reject", json={"reason": "无此条"})
        assert missing_reject.status_code == 404 and detail_code(missing_reject) == "errata_not_found"
        last = client.post("/api/errata/318/accept")
        assert last.status_code == 200 and last.json()["status"] == "accepted"
        counts = list_errata(client, 101)["counts"]
        assert counts == {"pending": 0, "accepted": 8, "rejected": 2}
        rejected_list = list_errata(client, 101, status="rejected")
        assert errata_ids(rejected_list) == [307, 306]
        assert find_errata(rejected_list, 307)["rejectReason"] == "依据原稿，表述不改"
    finally:
        client.close()


def test_reject_requires_reason_and_keeps_history(make_server):
    server = make_server("hidden")
    client = server.client()
    try:
        login(client, "editor1")
        blank = client.post("/api/errata/305/reject", json={"reason": ""})
        assert blank.status_code == 422
        too_long = client.post("/api/errata/305/reject", json={"reason": "长" * 501})
        assert too_long.status_code == 422
        ok = client.post("/api/errata/305/reject", json={"reason": "图稿与正文不一致，保留原样"})
        assert ok.status_code == 200
        history = client.get("/api/books/101/history")
        assert history.status_code == 200, history.text
        rejected_ids = [item["id"] for item in history.json()["rejected"]]
        assert 305 in rejected_ids and 306 in rejected_ids
        item = next(row for row in history.json()["rejected"] if row["id"] == 305)
        assert item["rejectReason"] == "图稿与正文不一致，保留原样"
        assert item["status"] == "rejected"
        assert detail_body(ok) != {} or ok.status_code == 200
        assert candidates(client, 202)["total"] == 4
    finally:
        client.close()

