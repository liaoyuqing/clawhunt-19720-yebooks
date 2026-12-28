import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest

from fixtures.dataset import build_dataset

VERIFIER_DIR = Path(__file__).resolve().parent.parent


def _app_dir() -> Path:
    raw = os.environ.get("VERIFY_APP_DIR", "").strip()
    if not raw:
        raise RuntimeError("VERIFY_APP_DIR is required: point it at the yebooks app directory")
    return Path(raw).resolve()


def _backend_python() -> str:
    override = os.environ.get("VERIFY_BACKEND_PYTHON", "").strip()
    if override:
        return override
    backend = _app_dir() / "backend"
    candidates = [backend / ".venv" / "Scripts" / "python.exe", backend / ".venv" / "bin" / "python"]
    for candidate in candidates:
        if candidate.exists():
            return str(candidate)
    return sys.executable


def _free_port() -> int:
    with socket.socket(socket.AF_INET6, socket.SOCK_STREAM) as sock:
        sock.bind(("::1", 0))
        return sock.getsockname()[1]


class Server:
    def __init__(self, proc, port: int, db_path: Path, env: dict, log_path: Path):
        self.proc = proc
        self.port = port
        self.db_path = db_path
        self.env = env
        self.log_path = log_path
        self.base_url = f"http://[::1]:{port}"

    def client(self) -> httpx.Client:
        return httpx.Client(base_url=self.base_url, timeout=20.0, trust_env=False)

    def log_tail(self, limit: int = 3000) -> str:
        try:
            return self.log_path.read_text(encoding="utf-8", errors="replace")[-limit:]
        except OSError:
            return ""

    def stop(self) -> None:
        if self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=15)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait(timeout=10)

    def restart(self) -> None:
        self.stop()
        self.proc = _spawn(self.port, self.env, self.log_path)
        _wait_health(self)


def _spawn(port: int, env: dict, log_path: Path):
    backend = _app_dir() / "backend"
    log_file = open(log_path, "ab")
    try:
        return subprocess.Popen(
            [_backend_python(), "-m", "uvicorn", "app.main:app", "--host", "::1", "--port", str(port), "--log-level", "warning"],
            cwd=str(backend),
            env=env,
            stdout=log_file,
            stderr=subprocess.STDOUT,
        )
    finally:
        log_file.close()


def _wait_health(server: Server, timeout: float = 40.0) -> None:
    deadline = time.time() + timeout
    client = httpx.Client(timeout=1.5, trust_env=False)
    try:
        while time.time() < deadline:
            if server.proc.poll() is not None:
                raise AssertionError(f"uvicorn exited early ({server.proc.returncode}) log: " + server.log_tail())
            try:
                response = client.get(server.base_url + "/api/health")
                if response.status_code == 200:
                    return
            except httpx.HTTPError:
                pass
            time.sleep(0.2)
        raise AssertionError("backend did not become healthy log: " + server.log_tail())
    finally:
        client.close()


@pytest.fixture(scope="session")
def app_dir() -> Path:
    return _app_dir()


@pytest.fixture
def make_server(tmp_path):
    servers: list[Server] = []
    counter = {"n": 0}

    def _make(kind: str = "hidden") -> Server:
        counter["n"] += 1
        run_dir = tmp_path / f"run{counter['n']}"
        run_dir.mkdir(parents=True, exist_ok=True)
        db_path = run_dir / "verify.db"
        data_path = run_dir / "dataset.json"
        data_path.write_text(json.dumps(build_dataset(kind), ensure_ascii=False), encoding="utf-8")
        env = os.environ.copy()
        env["YBOOKS_DB_PATH"] = str(db_path)
        env["PYTHONUTF8"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        seed = subprocess.run(
            [_backend_python(), "-m", "app.seed_cli", "--reset", "--data", str(data_path)],
            cwd=str(_app_dir() / "backend"),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        assert seed.returncode == 0, f"seed failed ({seed.returncode}):\n{seed.stdout}\n{seed.stderr}"
        port = _free_port()
        log_path = run_dir / "uvicorn.log"
        proc = _spawn(port, env, log_path)
        server = Server(proc, port, db_path, env, log_path)
        try:
            _wait_health(server)
        except Exception:
            server.stop()
            raise
        servers.append(server)
        return server

    yield _make
    for server in servers:
        server.stop()

