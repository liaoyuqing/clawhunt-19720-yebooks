from fixtures.dataset import DEMO_PASSWORD


def detail_code(response) -> str | None:
    try:
        body = response.json()
        detail = body.get("detail")
        if isinstance(detail, dict):
            return detail.get("code")
        return None
    except Exception:
        return None


def detail_body(response) -> dict:
    try:
        detail = response.json().get("detail")
        return detail if isinstance(detail, dict) else {}
    except Exception:
        return {}


def login(client, username: str, password: str = DEMO_PASSWORD):
    response = client.post("/api/auth/login", json={"username": username, "password": password})
    assert response.status_code == 200, f"login failed for {username}: {response.status_code} {response.text}"
    return client


def list_errata(client, book_id: int, **params) -> dict:
    params.setdefault("pageSize", 200)
    response = client.get(f"/api/books/{book_id}/errata", params=params)
    assert response.status_code == 200, f"errata list failed: {response.status_code} {response.text}"
    return response.json()


def errata_ids(payload: dict) -> list[int]:
    return [item["id"] for item in payload["items"]]


def find_errata(payload: dict, errata_id: int) -> dict:
    for item in payload["items"]:
        if item["id"] == errata_id:
            return item
    raise AssertionError(f"erratum {errata_id} not found in payload of {len(payload['items'])} items")


def apply_errata(client, printing_id: int, errata_ids: list[int], version: int, key: str | None, **extra):
    headers = {}
    if key is not None:
        headers["Idempotency-Key"] = key
    body = {"errataIds": errata_ids, "version": version}
    body.update(extra)
    return client.post(f"/api/reprints/{printing_id}/apply", json=body, headers=headers)


def candidates(client, printing_id: int, **params) -> dict:
    params.setdefault("pageSize", 200)
    response = client.get(f"/api/reprints/{printing_id}/candidates", params=params)
    assert response.status_code == 200, f"candidates failed: {response.status_code} {response.text}"
    return response.json()

