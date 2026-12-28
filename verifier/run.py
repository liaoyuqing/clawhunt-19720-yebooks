#!/usr/bin/env python3
"""Yebooks verifier entry point.

Runs, in order:
  1. pytest API suite against the app (fresh seeded database per test)
  2. Playwright UI suite on the default demo seed
  3. Playwright UI suite on a 1,000-errata volume seed (@volume)

Usage:
  python verifier/run.py --app workspace/yebooks
"""

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

VERIFIER_DIR = Path(__file__).resolve().parent


def npm_command() -> list[str]:
    npm = shutil.which("npm") or "npm"
    if os.name == "nt":
        return ["cmd", "/c", npm]
    return [npm]


def run(cmd: list[str], cwd: Path, env: dict | None = None, label: str = "") -> int:
    print()
    print("$ " + " ".join(cmd))
    sys.stdout.flush()
    try:
        result = subprocess.run(cmd, cwd=str(cwd), env=env)
        code = result.returncode
    except FileNotFoundError as error:
        print(f"[{label}] command not found: {error}")
        code = 127
    print(f"[{label}] exit={code}")
    sys.stdout.flush()
    return code


def detect_backend_python(app_dir: Path) -> str:
    override = os.environ.get("VERIFY_BACKEND_PYTHON", "").strip()
    if override:
        return override
    candidates = [
        app_dir / "backend" / ".venv" / "Scripts" / "python.exe",
        app_dir / "backend" / ".venv" / "bin" / "python",
    ]
    for candidate in candidates:
        if candidate.exists():
            return str(candidate)
    return sys.executable


def has_backend_deps(python: str) -> bool:
    check = "import fastapi, alembic, uvicorn, sqlalchemy, pytest, httpx"
    return subprocess.run([python, "-c", check], capture_output=True).returncode == 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the Yebooks verifier (pytest API + Playwright UI).")
    parser.add_argument("--app", default=str(VERIFIER_DIR.parent / "workspace" / "yebooks"), help="Path to the yebooks app directory")
    parser.add_argument("--skip-install", action="store_true", help="Do not install missing backend/frontend/verifier dependencies")
    parser.add_argument("--no-build", action="store_true", help="Skip the frontend production build")
    parser.add_argument("--skip-api", action="store_true", help="Skip the pytest API suite")
    parser.add_argument("--skip-ui", action="store_true", help="Skip both Playwright UI runs")
    args = parser.parse_args()

    app_dir = Path(args.app).resolve()
    if not (app_dir / "backend" / "app" / "main.py").exists():
        print(f"not an app directory: {app_dir}")
        return 2
    frontend_dir = app_dir / "frontend"
    backend_python = detect_backend_python(app_dir)
    print(f"app: {app_dir}")
    print(f"backend python: {backend_python}")

    if not has_backend_deps(backend_python):
        if args.skip_install:
            print("backend dependencies missing (fastapi/alembic/uvicorn/sqlalchemy/pytest/httpx) and --skip-install was given")
            return 2
        code = run([backend_python, "-m", "pip", "install", "--disable-pip-version-check", "-q", "-r", "requirements-dev.txt"], app_dir / "backend", label="backend pip install")
        if code != 0 or not has_backend_deps(backend_python):
            print("backend dependency installation failed")
            return 2

    node_modules = frontend_dir / "node_modules"
    if not (node_modules / "vite").exists():
        if args.skip_install:
            print("frontend node_modules missing and --skip-install was given")
            return 2
        code = run(npm_command() + ["ci", "--no-audit", "--no-fund"], frontend_dir, label="frontend npm ci")
        if code != 0:
            print("frontend npm ci failed")
            return 2

    if not args.no_build:
        code = run(npm_command() + ["run", "build"], frontend_dir, label="frontend build")
        if code != 0:
            print("frontend build failed")
            return 2

    verifier_node_modules = VERIFIER_DIR / "node_modules" / "@playwright" / "test"
    if not verifier_node_modules.exists():
        if args.skip_install:
            print("verifier node_modules missing and --skip-install was given")
            return 2
        code = run(npm_command() + ["install", "--no-audit", "--no-fund"], VERIFIER_DIR, label="verifier npm install")
        if code != 0:
            print("verifier npm install failed")
            return 2

    env = os.environ.copy()
    env["VERIFY_APP_DIR"] = str(app_dir)
    env["VERIFY_BACKEND_PYTHON"] = backend_python
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"

    api_code: int | str = "skipped"
    if not args.skip_api:
        api_code = run([backend_python, "-m", "pytest", "tests", "-q"], VERIFIER_DIR, env=env, label="pytest api")

    ui_code: int | str = "skipped"
    volume_code: int | str = "skipped"
    if not args.skip_ui:
        node = shutil.which("node") or "node"
        cli = str(VERIFIER_DIR / "node_modules" / "@playwright" / "test" / "cli.js")
        ui_env = dict(env)
        ui_env["VERIFY_DATASET"] = "default"
        ui_code = run([node, cli, "test", "--grep-invert", "@volume"], VERIFIER_DIR, env=ui_env, label="playwright ui")
        if ui_code == 0:
            volume_env = dict(env)
            volume_env["VERIFY_DATASET"] = "volume"
            volume_code = run([node, cli, "test", "--grep", "@volume"], VERIFIER_DIR, env=volume_env, label="playwright volume")
        else:
            print("skipping the @volume UI run because the default UI suite failed")

    print()
    print(f"VERIFIER api exit={api_code} ui exit={ui_code} volume exit={volume_code}")
    failures = [value for value in (api_code, ui_code, volume_code) if isinstance(value, int) and value != 0]
    if failures:
        if ui_code not in ("skipped", 0) or volume_code not in ("skipped", 0):
            print("UI failure hint: make sure Playwright Chromium is installed (npx playwright install chromium).")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

