import csv
import io

from tests.helpers import apply_errata, candidates, detail_body, detail_code, errata_ids, find_errata, list_errata, login


def test_reprint_detail_stats_and_candidates(make_server):
    server = make_server("hidden")
    client = server.client()
    try:
        login(client, "printops")
        detail = client.get("/api/reprints/202")
        assert detail.status_code == 200, detail.text
        body = detail.json()
        assert body["printing"]["id"] == 202
        assert body["printing"]["printingNo"] == 2
        assert body["printing"]["status"] == "draft"
        assert body["printing"]["version"] == 1
        assert body["printing"]["pages"] == 256
        assert body["locked"] is False
        assert body["book"]["id"] == 101 and body["book"]["title"] == "雾中灯塔"
        assert body["previous"]["printingId"] == 201 and body["previous"]["printingNo"] == 1
        assert body["stats"] == {"appliedInPrevious": 2, "appliedInDraft": 0, "pending": 4, "rejected": 1}
        assert body["applied"] == []
        locked_detail = client.get("/api/reprints/201")
        assert locked_detail.status_code == 200, locked_detail.text
        locked_body = locked_detail.json()
        assert locked_body["locked"] is True
        assert locked_body["printing"]["status"] == "locked"
        assert locked_body["previous"] is None
        assert locked_body["stats"]["appliedInDraft"] == 2
        assert locked_body["stats"]["appliedInPrevious"] == 0
        assert sorted(item["id"] for item in locked_body["applied"]) == [301, 302]
        missing = client.get("/api/reprints/99999")
        assert missing.status_code == 404 and detail_code(missing) == "printing_not_found"
        cand = candidates(client, 202)
        assert cand["total"] == 4
        assert errata_ids(cand) == [303, 304, 308, 317]
        assert all(item["status"] == "accepted" for item in cand["items"])
        assert all(item["appliedInPrintingId"] is None for item in cand["items"])
        assert errata_ids(candidates(client, 202, category="fact")) == [303]
        assert errata_ids(candidates(client, 202, category="typo")) == [304, 317]
        assert errata_ids(candidates(client, 202, pageNo=45)) == [308]
        assert candidates(client, 202, pageNo=45, category="fact")["total"] == 0
        page_one = candidates(client, 202, page=1, pageSize=2)
        page_two = candidates(client, 202, page=2, pageSize=2)
        page_three = candidates(client, 202, page=3, pageSize=2)
        assert page_one["total"] == 4
        assert errata_ids(page_one) == [303, 304]
        assert errata_ids(page_two) == [308, 317]
        assert page_three["items"] == []
        assert errata_ids(candidates(client, 203)) == [303, 304, 308, 317]
        assert candidates(client, 205)["total"] == 2
        missing_candidates = client.get("/api/reprints/99999/candidates")
        assert missing_candidates.status_code == 404
    finally:
        client.close()


def test_create_reprint_copies_latest_baseline(make_server):
    server = make_server("hidden")
    client = server.client()
    try:
        login(client, "chief")
        created = client.post("/api/books/101/reprints")
        assert created.status_code == 201, created.text
        printing = created.json()
        new_id = printing["id"]
        assert new_id not in (201, 202, 203)
        assert printing["bookId"] == 101
        assert printing["printingNo"] == 4
        assert printing["status"] == "draft"
        assert printing["version"] == 1
        assert printing["pages"] == 264
        assert printing["trimSize"] == "152x228"
        assert printing["paper"] == "轻型纸"
        assert printing["basePrintingId"] == 203
        assert printing["lockedAt"] is None
        assert printing["createdAt"]
        listed = client.get("/api/printings", params={"bookId": 101})
        assert listed.status_code == 200
        assert listed.json()["total"] == 4
        assert any(item["id"] == new_id and item["printingNo"] == 4 for item in listed.json()["items"])
        detail = client.get(f"/api/reprints/{new_id}")
        assert detail.status_code == 200, detail.text
        assert detail.json()["previous"]["printingId"] == 203
        assert detail.json()["stats"] == {"appliedInPrevious": 0, "appliedInDraft": 0, "pending": 4, "rejected": 1}
        from_102 = client.post("/api/books/102/reprints")
        assert from_102.status_code == 201, from_102.text
        assert from_102.json()["printingNo"] == 3
        assert from_102.json()["basePrintingId"] == 206
        assert from_102.json()["pages"] == 328
        none_yet = client.post("/api/books/103/reprints")
        assert none_yet.status_code == 409 and detail_code(none_yet) == "no_printing"
        missing_book = client.post("/api/books/999/reprints")
        assert missing_book.status_code == 404 and detail_code(missing_book) == "book_not_found"
    finally:
        client.close()


def test_apply_single_draft_ownership_and_history(make_server):
    server = make_server("hidden")
    editor = server.client()
    chief = server.client()
    try:
        login(editor, "editor1")
        login(chief, "chief")
        reapply_locked = apply_errata(editor, 202, [301], 1, "reapply-locked")
        assert reapply_locked.status_code == 409, "an erratum already merged into a locked printing must not be merged again"
        assert detail_code(reapply_locked) == "errata_not_applicable"
        assert detail_body(reapply_locked).get("errataIds") == [301]
        reapply_locked_two = apply_errata(editor, 202, [302], 1, "reapply-locked-two")
        assert reapply_locked_two.status_code == 409 and detail_code(reapply_locked_two) == "errata_not_applicable"
        assert editor.get("/api/reprints/202").json()["printing"]["version"] == 1
        first = apply_errata(editor, 202, [303], 1, "apply-one")
        assert first.status_code == 200, first.text
        first_body = first.json()
        assert first_body["printingId"] == 202
        assert first_body["printingNo"] == 2
        assert first_body["version"] == 2
        assert first_body["appliedCount"] == 1
        assert len(first_body["applied"]) == 1
        applied_item = first_body["applied"][0]
        assert applied_item["id"] == 303
        assert applied_item["appliedInPrintingId"] == 202
        assert applied_item["appliedAt"]
        detail = editor.get("/api/reprints/202").json()
        assert detail["printing"]["version"] == 2
        assert detail["stats"]["appliedInDraft"] == 1
        assert detail["stats"]["appliedInPrevious"] == 2
        assert detail["stats"]["pending"] == 3
        assert [item["id"] for item in detail["applied"]] == [303]
        assert errata_ids(candidates(editor, 202)) == [304, 308, 317]
        listed = list_errata(editor, 101, status="accepted")
        row = find_errata(listed, 303)
        assert row["appliedInPrintingId"] == 202
        assert row["appliedAt"] == applied_item["appliedAt"]
        second_draft = chief.post("/api/books/101/reprints")
        assert second_draft.status_code == 201, second_draft.text
        second_id = second_draft.json()["id"]
        assert second_draft.json()["printingNo"] == 4
        assert second_draft.json()["basePrintingId"] == 203
        reused = apply_errata(editor, second_id, [303], 1, "apply-two")
        assert reused.status_code == 409
        assert detail_code(reused) == "errata_not_applicable"
        assert 303 in detail_body(reused).get("errataIds", [])
        second_detail = editor.get(f"/api/reprints/{second_id}").json()
        assert second_detail["printing"]["version"] == 1
        assert second_detail["applied"] == []
        assert errata_ids(candidates(editor, second_id)) == [304, 308, 317]
        assert errata_ids(candidates(editor, 202)) == [304, 308, 317]
        moved = apply_errata(editor, second_id, [304], 1, "apply-three")
        assert moved.status_code == 200, moved.text
        assert moved.json()["version"] == 2
        assert errata_ids(candidates(editor, 202)) == [308, 317]
        history = editor.get("/api/books/101/history")
        assert history.status_code == 200, history.text
        history_body = history.json()
        assert history_body["book"]["title"] == "雾中灯塔"
        order = [item["printingNo"] for item in history_body["printings"]]
        assert order == sorted(order, reverse=True)
        by_number = {item["printingNo"]: item for item in history_body["printings"]}
        assert [row["id"] for row in by_number[1]["errata"]] == [301, 302]
        assert [row["id"] for row in by_number[2]["errata"]] == [303]
        assert [row["id"] for row in by_number[3]["errata"]] == []
        assert [row["id"] for row in by_number[4]["errata"]] == [304]
        assert [row["id"] for row in history_body["rejected"]] == [306]
        assert history_body["rejected"][0]["rejectReason"] == "插图编号核对无误，维持原版"
        accepted_after = list_errata(editor, 101, status="accepted")
        assert accepted_after["total"] == 6
        assert find_errata(accepted_after, 303)["rejectReason"] is None
        missing_history = editor.get("/api/books/999/history")
        assert missing_history.status_code == 404 and detail_code(missing_history) == "book_not_found"
    finally:
        editor.close()
        chief.close()


def test_apply_validation_and_atomicity(make_server):
    server = make_server("hidden")
    client = server.client()
    try:
        login(client, "editor1")
        no_key = apply_errata(client, 202, [303], 1, None)
        assert no_key.status_code == 400 and detail_code(no_key) == "idempotency_key_required"
        long_key = apply_errata(client, 202, [303], 1, "k" * 129)
        assert long_key.status_code == 400 and detail_code(long_key) == "idempotency_key_too_long"
        for body in (
            {"errataIds": [], "version": 1},
            {"errataIds": [303, 303], "version": 1},
            {"errataIds": [0], "version": 1},
            {"errataIds": [303], "version": 0},
            {"errataIds": [303]},
            {"version": 1},
        ):
            response = client.post("/api/reprints/202/apply", json=body, headers={"Idempotency-Key": "bad-body"})
            assert response.status_code == 422, f"{body} -> {response.status_code} {response.text}"
        stale = apply_errata(client, 202, [303], 9, "stale-version")
        assert stale.status_code == 409
        assert detail_code(stale) == "version_conflict"
        assert detail_body(stale).get("currentVersion") == 1
        mixed = apply_errata(client, 202, [303, 305], 1, "mixed-atomic")
        assert mixed.status_code == 409
        assert detail_code(mixed) == "errata_not_applicable"
        assert detail_body(mixed).get("errataIds") == [305]
        detail = client.get("/api/reprints/202").json()
        assert detail["printing"]["version"] == 1
        assert detail["applied"] == []
        assert errata_ids(candidates(client, 202)) == [303, 304, 308, 317]
        rejected_item = apply_errata(client, 202, [306], 1, "rejected-item")
        assert rejected_item.status_code == 409 and detail_code(rejected_item) == "errata_not_applicable"
        other_book = apply_errata(client, 202, [309], 1, "other-book")
        assert other_book.status_code == 409 and detail_code(other_book) == "errata_not_applicable"
        assert detail_body(other_book).get("errataIds") == [309]
        unknown_item = apply_errata(client, 202, [999999], 1, "unknown-item")
        assert unknown_item.status_code == 409 and detail_code(unknown_item) == "errata_not_applicable"
        assert detail_body(unknown_item).get("errataIds") == [999999]
        missing_printing = apply_errata(client, 99999, [303], 1, "missing-printing")
        assert missing_printing.status_code == 404 and detail_code(missing_printing) == "printing_not_found"
        assert client.get("/api/reprints/202").json()["printing"]["version"] == 1
        ok = apply_errata(client, 202, [303, 304], 1, "valid-pair")
        assert ok.status_code == 200, ok.text
        assert ok.json()["version"] == 2
        assert ok.json()["appliedCount"] == 2
        assert sorted(item["id"] for item in ok.json()["applied"]) == [303, 304]
    finally:
        client.close()


def test_idempotent_replay_conflict_and_persistence(make_server):
    server = make_server("hidden")
    client = server.client()
    try:
        login(client, "editor1")
        original = apply_errata(client, 202, [303, 304], 1, "idem-key-1")
        assert original.status_code == 200, original.text
        original_body = original.json()
        assert original_body["version"] == 2
        replay = apply_errata(client, 202, [303, 304], 1, "idem-key-1")
        assert replay.status_code == 200, replay.text
        assert replay.json() == original_body
        detail = client.get("/api/reprints/202").json()
        assert detail["printing"]["version"] == 2
        assert detail["stats"]["appliedInDraft"] == 2
        different_body = apply_errata(client, 202, [303], 1, "idem-key-1")
        assert different_body.status_code == 409 and detail_code(different_body) == "idempotency_conflict"
        different_body_two = apply_errata(client, 202, [303, 304], 2, "idem-key-1")
        assert different_body_two.status_code == 409 and detail_code(different_body_two) == "idempotency_conflict"
        stale_new_key = apply_errata(client, 202, [303, 304], 1, "idem-key-2")
        assert stale_new_key.status_code == 409
        assert detail_code(stale_new_key) == "version_conflict"
        assert detail_body(stale_new_key).get("currentVersion") == 2
        already_applied = apply_errata(client, 202, [304], 2, "idem-key-3")
        assert already_applied.status_code == 409 and detail_code(already_applied) == "errata_not_applicable"
        third = apply_errata(client, 202, [308], 2, "idem-key-4")
        assert third.status_code == 200, third.text
        assert third.json()["version"] == 3
        replay_after_progress = apply_errata(client, 202, [303, 304], 1, "idem-key-1")
        assert replay_after_progress.status_code == 200
        assert replay_after_progress.json() == original_body
        final = client.get("/api/reprints/202").json()
        assert final["printing"]["version"] == 3
        assert [item["id"] for item in final["applied"]] == [303, 304, 308]
        persisted = apply_errata(client, 202, [317], 3, "idem-key-5")
        assert persisted.status_code == 200, persisted.text
        persisted_body = persisted.json()
        server.restart()
        replay_after_restart = apply_errata(client, 202, [317], 3, "idem-key-5")
        assert replay_after_restart.status_code == 200, replay_after_restart.text
        assert replay_after_restart.json() == persisted_body
        after_restart = client.get("/api/reprints/202").json()
        assert after_restart["printing"]["version"] == 4
        assert [item["id"] for item in after_restart["applied"]] == [303, 304, 308, 317]
    finally:
        client.close()


def test_legacy_endpoints_remain_backward_compatible(make_server):
    server = make_server("hidden")
    editor = server.client()
    ops = server.client()
    try:
        login(editor, "editor1")
        login(ops, "printops")
        assert apply_errata(editor, 202, [303], 1, "compat-apply").status_code == 200
        books = ops.get("/api/books")
        assert books.status_code == 200
        books_body = books.json()
        assert books_body["total"] == 3
        assert books_body["page"] == 1 and books_body["pageSize"] == 20
        required = {"id", "title", "author", "isbn", "category", "createdAt"}
        for item in books_body["items"]:
            assert required <= set(item.keys())
            assert isinstance(item["id"], int)
            assert isinstance(item["title"], str) and isinstance(item["author"], str)
            assert isinstance(item["isbn"], str) and isinstance(item["category"], str)
            assert isinstance(item["createdAt"], str) and item["createdAt"].endswith("Z")
        first = books_body["items"][0]
        expected_first = {
            "id": 101,
            "title": "雾中灯塔",
            "author": "岑野",
            "isbn": "978-7-0011-2001-2",
            "category": "文学",
            "createdAt": "2026-01-05T08:00:00Z",
        }
        for key, value in expected_first.items():
            assert first[key] == value, f"legacy field {key} changed: {first.get(key)!r}"
        assert ops.get("/api/books", params={"category": "科普"}).json()["total"] == 1
        assert ops.get("/api/books", params={"category": "科普"}).json()["items"][0]["id"] == 102
        assert ops.get("/api/books", params={"q": "向晚"}).json()["items"][0]["id"] == 102
        assert ops.get("/api/books", params={"q": "2003"}).json()["items"][0]["id"] == 103
        assert ops.get("/api/books", params={"category": "无此类"}).json()["total"] == 0
        detail = ops.get("/api/books/101")
        assert detail.status_code == 200 and detail.json()["title"] == "雾中灯塔"
        missing = ops.get("/api/books/999")
        assert missing.status_code == 404 and detail_code(missing) == "book_not_found"
        cats = ops.get("/api/categories")
        assert [item["name"] for item in cats.json()["items"]] == ["文学", "科普", "少儿"]
        printings = ops.get("/api/printings")
        assert printings.status_code == 200
        printing_body = printings.json()
        assert printing_body["total"] == 6
        printing_required = {"id", "bookId", "printingNo", "pages", "trimSize", "paper", "status", "lockedAt", "createdAt"}
        for item in printing_body["items"]:
            assert printing_required <= set(item.keys())
            assert item["status"] in ("draft", "locked")
            assert isinstance(item["printingNo"], int) and isinstance(item["pages"], int)
            assert isinstance(item["trimSize"], str) and isinstance(item["paper"], str)
            assert isinstance(item["createdAt"], str)
        locked = ops.get("/api/printings", params={"status": "locked"}).json()
        assert sorted(item["id"] for item in locked["items"]) == [201, 204]
        assert all(item["lockedAt"] for item in locked["items"])
        by_book = ops.get("/api/printings", params={"bookId": 102}).json()
        assert [item["printingNo"] for item in by_book["items"]] == [1, 2, 2]
        assert ops.get("/api/printings/203").json()["status"] == "draft"
        missing_printing = ops.get("/api/printings/999")
        assert missing_printing.status_code == 404 and detail_code(missing_printing) == "printing_not_found"
        export = ops.get("/api/exports/books.csv")
        assert export.status_code == 200
        assert export.headers["content-type"].startswith("text/csv")
        rows = list(csv.reader(io.StringIO(export.text)))
        assert rows[0] == ["id", "title", "author", "isbn", "category"]
        assert len(rows) == 4
        assert rows[1][1] == "雾中灯塔"
        filtered_csv = ops.get("/api/exports/books.csv", params={"category": "少儿"})
        filtered_rows = list(csv.reader(io.StringIO(filtered_csv.text)))
        assert len(filtered_rows) == 2 and filtered_rows[1][4] == "少儿"
        assert ops.get("/api/reprints/202").json()["stats"]["appliedInDraft"] == 1
        assert list_errata(ops, 101, status="accepted")["total"] == 6
    finally:
        editor.close()
        ops.close()

