"""Run the API, inbox worker and built dashboard together on loopback."""
import os
from pathlib import Path
import secrets
import shutil
import socket
import subprocess
import sys
import time

import requests
from dotenv import load_dotenv


ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "frontend"


def main():
    load_dotenv(ROOT / ".env")
    node = shutil.which("node")
    if not node or not (FRONTEND / ".next" / "BUILD_ID").exists():
        raise SystemExit("Install Node and run npm.cmd --prefix frontend run build first.")
    for port in (8000, 3000):
        with socket.socket() as probe:
            try:
                probe.bind(("127.0.0.1", port))
            except OSError as exc:
                raise SystemExit(f"Port {port} is in use. Close the existing development server first.") from exc
    from alembic.config import Config
    from alembic.runtime.migration import MigrationContext
    from alembic.script import ScriptDirectory
    from app.database import engine

    config = Config(str(ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(ROOT / "migrations"))
    with engine.connect() as db:
        if MigrationContext.configure(db).get_current_revision() != ScriptDirectory.from_config(config).get_current_head():
            raise SystemExit("Apply the pending Alembic migrations before starting the dashboard.")
    engine.dispose()
    env = {**os.environ, "API_BASE_URL": "http://127.0.0.1:8000",
           "SYNC_OPERATOR_TOKEN": secrets.token_urlsafe(32)}
    services = [
        ("api", ROOT, [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"]),
        ("worker", ROOT, [sys.executable, "-m", "scripts.run_worker"]),
        ("dashboard", FRONTEND, [node, "node_modules/next/dist/bin/next", "start", "-H", "127.0.0.1", "-p", "3000"]),
    ]
    running = {}
    ready = False
    deadline = time.monotonic() + 45
    try:
        for name, cwd, command in services:
            running[name] = subprocess.Popen(command, cwd=cwd, env=env)
        while True:
            for name, process in running.items():
                if process.poll() is not None:
                    raise SystemExit(f"{name} exited with status {process.returncode}")
            if not ready:
                try:
                    api = requests.get(env["API_BASE_URL"] + "/ready", timeout=2)
                    page = requests.get("http://127.0.0.1:3000/", timeout=4)
                    ready = api.ok and page.ok and "Operations Overview" in page.text
                except requests.RequestException:
                    pass
                if ready:
                    print("Dashboard ready at http://127.0.0.1:3000/ (Ctrl+C to stop)", flush=True)
                elif time.monotonic() >= deadline:
                    raise SystemExit("Dashboard startup timed out. Check the service output above.")
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        for process in reversed(list(running.values())):
            if process.poll() is None:
                process.terminate()
        for process in running.values():
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


if __name__ == "__main__":
    main()
