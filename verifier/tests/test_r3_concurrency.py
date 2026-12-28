import threading
from concurrent.futures import ThreadPoolExecutor

from tests.helpers import apply_errata, candidates, detail_body, detail_code, errata_ids, list_errata, login


def test_roles_are_enforced_by_the_api(make_server):
    server = make_server("hidden")
    editor = server.client()
    chief = server.client()
    ops = server.client()
    try:
        login(editor, "editor1")
        login(chief, "chief")
        login(ops, "printops")
        errata_body = {"pageNo": 5, "lineNo": 1, "oldText": "原文", "newText": "改文", "category": "typo"}
        assert ops.post("/api/books/101/errata", json=errata_body).status_code == 403
        assert detail_code(ops.post("/api/books/101/errata", json=errata_body)) == "forbidden"
        assert ops.post("/api/errata/305/accept").status_code == 403
        assert ops.post("/api/errata/305/reject", json={"reason": "越权拒绝"}).status_code == 403
        assert apply_errata(ops, 202, [303], 1, "ops-key").status_code == 403
        assert ops.post("/api/books/101/reprints").status_code == 403
        assert ops.post("/api/printings/202/lock", json={"version": 1}).status_code == 403
        assert chief.post("/api/books/101/errata", json=errata_body).status_code == 403
        assert chief.post("/api/errata/305/accept").status_code == 403
        assert chief.post("/api/errata/305/reject", json={"reason": "越权拒绝"}).status_code == 403
        assert apply_errata(chief, 202, [303], 1, "chief-key").status_code == 403
        assert editor.post("/api/books/101/reprints").status_code == 403
        assert editor.post("/api/printings/202/lock", json={"version": 1}).status_code == 403
        still_pending = list_errata(ops, 101, status="pending")
        assert errata_ids(still_pending) == [318, 307, 305]
        assert list_errata(ops, 101)["total"] == 10
        unpolluted = ops.get("/api/reprints/202").json()
        assert unpolluted["printing"]["version"] == 1
        assert unpolluted["applied"] == []
        assert candidates(ops, 202)["total"] == 4
        assert ops.get("/api/books/101/history").status_code == 200
        assert ops.get("/api/exports/books.csv").status_code == 200
        assert ops.post("/api/auth/login", json={"username": "printops", "password": "wrong"}).status_code == 401
    finally:
        editor.close()
        chief.close()
        ops.close()


def _race_apply(server, errata_id: int, version: int):
    barrier = threading.Barrier(2)

    def worker(username: str, key: str):
        client = server.client()
        try:
            login(client, username)
            barrier.wait(timeout=15)
            response = apply_errata(client, 202, [errata_id], version, key)
            return username, response.status_code, response.json()
        finally:
            client.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        future_a = pool.submit(worker, "editor1", f"race-a-{errata_id}-{version}")
        future_b = pool.submit(worker, "editor2", f"race-b-{errata_id}-{version}")
        return [future_a.result(timeout=60), future_b.result(timeout=60)]


def test_concurrent_apply_of_same_errata_only_once_succeeds(make_server):
    server = make_server("hidden")
    try:
        for errata_id, expected_version in ((303, 1), (304, 2)):
            results = _race_apply(server, errata_id, expected_version)
            statuses = sorted(item[1] for item in results)
            assert statuses == [200, 409], f"expected one success and one conflict, got {results}"
            winner = next(item for item in results if item[1] == 200)
            loser = next(item for item in results if item[1] == 409)
            assert winner[2]["version"] == expected_version + 1
            assert winner[2]["appliedCount"] == 1
            assert winner[2]["applied"][0]["id"] == errata_id
            assert winner[2]["applied"][0]["appliedInPrintingId"] == 202
            loser_detail = loser[2]["detail"]
            assert loser_detail["code"] == "version_conflict", f"loser should see stale version, got {loser[2]}"
            assert loser_detail["currentVersion"] == expected_version + 1
        checker = server.client()
        try:
            login(checker, "printops")
            detail = checker.get("/api/reprints/202").json()
            assert detail["printing"]["version"] == 3
            assert [item["id"] for item in detail["applied"]] == [303, 304]
            assert detail["stats"]["appliedInDraft"] == 2
            assert detail["stats"]["pending"] == 2
            assert errata_ids(candidates(checker, 202)) == [308, 317]
            accepted = list_errata(checker, 101, status="accepted")
            applied_ids = sorted(item["id"] for item in accepted["items"] if item["appliedInPrintingId"] is not None)
            assert applied_ids == [301, 302, 303, 304]
        finally:
            checker.close()
    finally:
        server.stop()


def _race_lock(server, version: int):
    barrier = threading.Barrier(2)

    def worker(username: str):
        client = server.client()
        try:
            login(client, username)
            barrier.wait(timeout=15)
            response = client.post("/api/printings/202/lock", json={"version": version})
            return username, response.status_code, response.json()
        finally:
            client.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        future_a = pool.submit(worker, "chief")
        future_b = pool.submit(worker, "chief2")
        return [future_a.result(timeout=60), future_b.result(timeout=60)]


def test_concurrent_double_lock_only_once_succeeds_and_freezes(make_server):
    server = make_server("hidden")
    try:
        results = _race_lock(server, 1)
        statuses = sorted(item[1] for item in results)
        assert statuses == [200, 409], f"expected one success and one conflict, got {results}"
        winner = next(item for item in results if item[1] == 200)
        loser = next(item for item in results if item[1] == 409)
        assert winner[2]["status"] == "locked"
        assert winner[2]["version"] == 2
        assert winner[2]["lockedAt"]
        loser_detail = loser[2]["detail"]
        assert loser_detail["code"] in ("already_locked", "version_conflict"), loser[2]
        if loser_detail["code"] == "version_conflict":
            assert loser_detail["currentVersion"] == 2
        editor = server.client()
        chief = server.client()
        ops = server.client()
        try:
            login(editor, "editor1")
            login(chief, "chief")
            login(ops, "printops")
            locked = ops.get("/api/printings/202").json()
            assert locked["status"] == "locked"
            assert locked["version"] == 2
            assert locked["lockedAt"]
            again = chief.post("/api/printings/202/lock", json={"version": 2})
            assert again.status_code == 409 and detail_code(again) == "already_locked"
            write_attempt = apply_errata(editor, 202, [303], 2, "after-lock-a")
            assert write_attempt.status_code == 409 and detail_code(write_attempt) == "printing_locked"
            stale_attempt = apply_errata(editor, 202, [303], 1, "after-lock-b")
            assert stale_attempt.status_code == 409 and detail_code(stale_attempt) == "printing_locked"
            assert ops.get("/api/exports/books.csv").status_code == 200
            assert ops.get("/api/reprints/202").json()["locked"] is True
            assert candidates(ops, 202)["total"] == 4
            new_draft = chief.post("/api/books/101/reprints")
            assert new_draft.status_code == 201, new_draft.text
            new_draft_body = new_draft.json()
            assert new_draft_body["printingNo"] == 4
            assert new_draft_body["version"] == 1
            assert new_draft_body["status"] == "draft"
            assert new_draft_body["basePrintingId"] == 203
            moved = apply_errata(editor, new_draft_body["id"], [303], 1, "next-draft-apply")
            assert moved.status_code == 200, moved.text
            assert moved.json()["version"] == 2
            assert errata_ids(candidates(ops, new_draft_body["id"])) == [304, 308, 317]
            still_pending = list_errata(ops, 101, status="pending")
            assert errata_ids(still_pending) == [318, 307, 305]
            assert all(item["appliedInPrintingId"] is None for item in still_pending["items"])
        finally:
            editor.close()
            chief.close()
            ops.close()
    finally:
        server.stop()


def test_lock_rechecks_duplicate_numbers_and_requires_version(make_server):
    server = make_server("hidden")
    client = server.client()
    try:
        login(client, "chief")
        duplicate_one = client.post("/api/printings/205/lock", json={"version": 1})
        assert duplicate_one.status_code == 409
        assert detail_code(duplicate_one) == "duplicate_printing_number"
        assert detail_body(duplicate_one).get("conflictingPrintingId") == 206
        duplicate_two = client.post("/api/printings/206/lock", json={"version": 1})
        assert duplicate_two.status_code == 409
        assert detail_code(duplicate_two) == "duplicate_printing_number"
        assert detail_body(duplicate_two).get("conflictingPrintingId") == 205
        assert client.get("/api/printings/205").json()["status"] == "draft"
        assert client.get("/api/printings/206").json()["status"] == "draft"
        assert client.get("/api/printings/205").json()["version"] == 1
        stale = client.post("/api/printings/203/lock", json={"version": 7})
        assert stale.status_code == 409 and detail_code(stale) == "version_conflict"
        assert detail_body(stale).get("currentVersion") == 1
        assert client.post("/api/printings/203/lock", json={}).status_code == 422
        assert client.post("/api/printings/203/lock", json={"version": 0}).status_code == 422
        missing = client.post("/api/printings/99999/lock", json={"version": 1})
        assert missing.status_code == 404 and detail_code(missing) == "printing_not_found"
        already = client.post("/api/printings/201/lock", json={"version": 1})
        assert already.status_code == 409 and detail_code(already) == "already_locked"
        ok = client.post("/api/printings/203/lock", json={"version": 1})
        assert ok.status_code == 200, ok.text
        assert ok.json()["status"] == "locked"
        assert ok.json()["version"] == 2
        assert ok.json()["lockedAt"]
        assert ok.json()["pages"] == 264 and ok.json()["trimSize"] == "152x228"
        assert client.post("/api/printings/203/lock", json={"version": 2}).status_code == 409
        assert client.post("/api/printings/203/lock", json={"version": 1}).status_code == 409
        assert detail_code(client.post("/api/printings/203/lock", json={"version": 2})) == "already_locked"
        locked_list = client.get("/api/printings", params={"status": "locked"}).json()
        assert sorted(item["id"] for item in locked_list["items"]) == [201, 203, 204]
    finally:
        client.close()

