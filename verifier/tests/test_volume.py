from tests.helpers import candidates, errata_ids, list_errata, login


def test_thousand_errata_listing_pagination_and_counts(make_server):
    server = make_server("volume")
    client = server.client()
    try:
        login(client, "printops")
        first = list_errata(client, 201, page=1, pageSize=50)
        assert first["total"] == 1000
        assert first["pageSize"] == 50
        assert len(first["items"]) == 50
        assert first["counts"] == {"pending": 400, "accepted": 400, "rejected": 200}
        seen: list[int] = []
        for page in range(1, 21):
            payload = list_errata(client, 201, page=page, pageSize=50)
            assert payload["total"] == 1000
            seen.extend(errata_ids(payload))
        assert len(seen) == 1000 and len(set(seen)) == 1000
        assert min(seen) == 1001 and max(seen) == 2000
        beyond = list_errata(client, 201, page=21, pageSize=50)
        assert beyond["total"] == 1000 and beyond["items"] == []
        ordered = list_errata(client, 201, page=1, pageSize=200)
        assert len(ordered["items"]) == 200
        keys = [(item["pageNo"], item["lineNo"], item["id"]) for item in ordered["items"]]
        assert keys == sorted(keys)
        clamped = list_errata(client, 201, page=1, pageSize=5000)
        assert clamped["pageSize"] <= 200
        assert len(clamped["items"]) == clamped["pageSize"]
        filtered = list_errata(client, 201, status="pending", pageSize=50)
        assert filtered["total"] == 400
        assert all(item["status"] == "pending" for item in filtered["items"])
        by_category = list_errata(client, 201, category="fact", pageSize=50)
        assert by_category["total"] == 250
        assert all(item["category"] == "fact" for item in by_category["items"])
        combined = list_errata(client, 201, status="rejected", category="layout", pageSize=50)
        assert combined["total"] == 50
        assert all(item["status"] == "rejected" and item["category"] == "layout" for item in combined["items"])
        page_five = list_errata(client, 201, pageNo=5, pageSize=50)
        assert page_five["total"] == 20
        assert all(item["pageNo"] == 5 and item["status"] == "rejected" for item in page_five["items"])
        page_five_ok = list_errata(client, 201, pageNo=1, pageSize=50)
        assert page_five_ok["total"] == 20
        assert all(item["status"] == "accepted" for item in page_five_ok["items"])
        assert list_errata(client, 201, pageNo=5, status="pending")["total"] == 0
    finally:
        client.close()


def test_thousand_errata_candidates_and_workbench(make_server):
    server = make_server("volume")
    client = server.client()
    try:
        login(client, "printops")
        detail = client.get("/api/reprints/401")
        assert detail.status_code == 200, detail.text
        body = detail.json()
        assert body["printing"]["version"] == 1
        assert body["previous"] is None
        assert body["stats"] == {"appliedInPrevious": 0, "appliedInDraft": 0, "pending": 400, "rejected": 200}
        first_page = candidates(client, 401, page=1, pageSize=100)
        assert first_page["total"] == 400
        assert len(first_page["items"]) == 100
        seen: list[int] = []
        for page in range(1, 5):
            payload = candidates(client, 401, page=page, pageSize=100)
            assert payload["total"] == 400
            seen.extend(errata_ids(payload))
        assert len(seen) == 400 and len(set(seen)) == 400
        assert candidates(client, 401, page=5, pageSize=100)["items"] == []
        assert all(item["status"] == "accepted" and item["appliedInPrintingId"] is None for item in first_page["items"])
        typo = candidates(client, 401, category="typo", pageSize=100)
        assert typo["total"] == 100
        assert candidates(client, 401, pageNo=3, pageSize=50)["total"] == 0
        assert candidates(client, 401, pageNo=1, pageSize=50)["total"] == 20
    finally:
        client.close()


def test_new_errata_added_above_thousand(make_server):
    server = make_server("volume")
    client = server.client()
    try:
        login(client, "editor2")
        created = client.post(
            "/api/books/201/errata",
            json={"pageNo": 49, "lineNo": 9, "oldText": "千页校样的新增原文", "newText": "千页校样的新增改文", "category": "fact", "note": "千页之上新增"},
        )
        assert created.status_code == 201, created.text
        new_id = created.json()["id"]
        assert isinstance(new_id, int) and new_id > 0 and not (1001 <= new_id <= 2000)
        payload = list_errata(client, 201, page=1, pageSize=50)
        assert payload["total"] == 1001
        assert payload["counts"] == {"pending": 401, "accepted": 400, "rejected": 200}
        pending_last = list_errata(client, 201, status="pending", page=1, pageSize=500)
        assert pending_last["total"] == 401
        all_ids = set()
        for page in range(1, 22):
            page_payload = list_errata(client, 201, page=page, pageSize=50)
            all_ids.update(errata_ids(page_payload))
        assert new_id in all_ids and len(all_ids) == 1001
    finally:
        client.close()

