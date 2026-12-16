#!/usr/bin/env python3
"""Run the live API smoke suite against an isolated temporary database.

Usage (from the backend directory):

    .venv/Scripts/python scripts/run_api_smoke.py

Creates a temporary SQLite database, applies migrations, seeds demo data,
starts a Django server on a free local port, runs ``api_smoke.py``, then stops
the server and removes the database. Your normal ``db.sqlite3`` is untouched.
"""
from __future__ import annotations

import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
SMOKE_SCRIPT = Path(__file__).resolve().with_name("api_smoke.py")
RUN_ID = uuid.uuid4().hex[:8]
DB_NAME = f"api_smoke_{RUN_ID}.sqlite3"
DB_PATH = BACKEND_DIR / DB_NAME
SERVER_LOG = Path(tempfile.gettempdir()) / f"api_smoke_server_{RUN_ID}.log"


def find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def build_env(port: int) -> dict[str, str]:
    env = os.environ.copy()
    env["DATABASE_URL"] = f"sqlite:///{DB_NAME}"
    env["DJANGO_SETTINGS_MODULE"] = "config.settings.development"
    env["ALLOWED_HOSTS"] = "localhost,127.0.0.1,testserver"
    env["CORS_ALLOWED_ORIGINS"] = "http://127.0.0.1:5173,http://localhost:5173"
    env["DEBUG"] = "True"
    env["API_SMOKE_BASE_URL"] = f"http://127.0.0.1:{port}"
    return env


def run_checked(args: list[str], env: dict[str, str]) -> None:
    result = subprocess.run(
        args,
        cwd=BACKEND_DIR,
        env=env,
        text=True,
        capture_output=True,
    )
    if result.returncode != 0:
        sys.stdout.write(result.stdout)
        sys.stderr.write(result.stderr)
        raise SystemExit(result.returncode)


def wait_for_server(process: subprocess.Popen, base_url: str, timeout: int = 60) -> bool:
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    deadline = time.time() + timeout
    while time.time() < deadline:
        if process.poll() is not None:
            return False
        try:
            with opener.open(base_url + "/api/health/", timeout=2) as response:
                if response.status == 200:
                    return True
        except (urllib.error.URLError, OSError):
            time.sleep(0.5)
    return False


def remove_database() -> None:
    # Windows can keep the SQLite handle open for a moment after the server
    # process exits, so retry briefly instead of silently leaving files behind.
    paths = list(BACKEND_DIR.glob(DB_NAME + "*"))
    for _ in range(20):
        remaining = []
        for path in paths:
            try:
                path.unlink()
            except FileNotFoundError:
                pass
            except OSError:
                remaining.append(path)
        if not remaining:
            return
        paths = remaining
        time.sleep(0.25)
    for path in paths:
        print(f"Warning: could not remove temporary file {path}", file=sys.stderr)


def print_log_tail() -> None:
    if not SERVER_LOG.exists():
        return
    lines = SERVER_LOG.read_text(encoding="utf-8", errors="replace").splitlines()
    if lines:
        print("--- server log (last 40 lines) ---")
        print("\n".join(lines[-40:]))
        print("----------------------------------")


def main() -> int:
    remove_database()
    port = find_free_port()
    env = build_env(port)
    base_url = env["API_SMOKE_BASE_URL"]
    server_process = None
    server_handle = None
    exit_code = 1

    print(f"Preparing temporary database {DB_NAME}...", flush=True)
    try:
        run_checked([sys.executable, "manage.py", "migrate", "--noinput"], env)
        print("Seeding demo data...", flush=True)
        run_checked([sys.executable, "manage.py", "seed_demo"], env)

        server_handle = SERVER_LOG.open("w", encoding="utf-8")
        print(f"Starting server at {base_url}...", flush=True)
        server_process = subprocess.Popen(
            [
                sys.executable,
                "manage.py",
                "runserver",
                f"127.0.0.1:{port}",
                "--noreload",
            ],
            cwd=BACKEND_DIR,
            env=env,
            stdout=server_handle,
            stderr=subprocess.STDOUT,
        )

        if not wait_for_server(server_process, base_url):
            print("Server failed to become ready.", flush=True)
            print_log_tail()
            return 1

        print("Running live API smoke suite...\n", flush=True)
        result = subprocess.run([sys.executable, str(SMOKE_SCRIPT)], cwd=BACKEND_DIR, env=env)
        exit_code = result.returncode
        if exit_code != 0:
            print_log_tail()
        return exit_code
    finally:
        if server_process and server_process.poll() is None:
            server_process.terminate()
            try:
                server_process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                server_process.kill()
                server_process.wait(timeout=10)
        if server_handle:
            server_handle.close()
        remove_database()
        try:
            SERVER_LOG.unlink()
        except OSError:
            pass
        print("Temporary server stopped and database removed.", flush=True)


if __name__ == "__main__":
    sys.exit(main())
