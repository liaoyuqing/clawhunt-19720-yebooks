import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND = Path(__file__).resolve().parent.parent
TMP = Path(tempfile.mkdtemp(prefix="yebooks-tests-"))
os.environ["YBOOKS_DB_PATH"] = str(TMP / "legacy.db")

subprocess.run([sys.executable, "-m", "app.seed_cli", "--reset"], cwd=str(BACKEND), check=True, capture_output=True)

from app.main import app  # noqa: E402

DEMO_PASSWORD = "yebooks-demo"


def login(client: TestClient, username: str) -> TestClient:
    response = client.post("/api/auth/login", json={"username": username, "password": DEMO_PASSWORD})
    assert response.status_code == 200, response.text
    return client


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="session")
def printops(client):
    return login(client, "printops")
