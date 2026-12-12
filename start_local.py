"""Start the local CampusFlow demo and keep both services in one session."""

import http.client
import json
import os
from pathlib import Path
import shutil
import signal
import socket
import subprocess
import sys
import time


ROOT = Path(__file__).resolve().parent
HOST = "127.0.0.1"
API_PORT = 8000
WEB_PORT = 3000
WINDOWS = os.name == "nt"


def ensure_port_is_free(port):
    with socket.socket() as listener:
        if WINDOWS:
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        else:
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            listener.bind((HOST, port))
        except OSError as exc:
            raise RuntimeError(f"{HOST}:{port} is unavailable. Stop any existing server on that port.") from exc


def start_service(command, directory, env):
    return subprocess.Popen(
        command,
        cwd=directory,
        env=env,
        start_new_session=not WINDOWS,
        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if WINDOWS else 0,
    )


def check_processes(services):
    for name, process in services:
        if process.poll() is not None:
            raise RuntimeError(f"{name} stopped (exit code {process.returncode}). See its output above.")


def endpoint_ready(port, path):
    connection = http.client.HTTPConnection(HOST, port, timeout=3)
    try:
        connection.request("GET", path)
        response = connection.getresponse()
        if response.status != 200:
            return False
        if path == "/ready":
            return json.load(response).get("database") == "connected"
        return True
    except (OSError, http.client.HTTPException, ValueError):
        return False
    finally:
        connection.close()


def wait_for_service(name, port, path, services):
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        check_processes(services)
        if endpoint_ready(port, path):
            return
        time.sleep(0.4)
    raise RuntimeError(f"{name} did not become ready at http://{HOST}:{port}{path}. See its output above.")


def stop_service(process):
    if WINDOWS:
        if process.poll() is None:
            subprocess.run(
                ["taskkill", "/PID", str(process.pid), "/T", "/F"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
    else:
        try:
            os.killpg(process.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()


def main():
    backend = ROOT / "backend"
    frontend = ROOT / "frontend"
    python = backend / ".venv" / ("Scripts/python.exe" if WINDOWS else "bin/python")
    node = shutil.which("node")
    next_cli = frontend / "node_modules" / "next" / "dist" / "bin" / "next"
    if not python.is_file():
        raise RuntimeError("Set up the backend virtual environment first. See Local Development in README.md.")
    if not node or not next_cli.is_file():
        raise RuntimeError("Install Node.js and run npm ci in frontend first. See Local Development in README.md.")

    ensure_port_is_free(API_PORT)
    ensure_port_is_free(WEB_PORT)
    env = os.environ.copy()
    env.pop("OPENAI_API_KEY", None)
    env.pop("GEMINI_API_KEY", None)
    env["AI_PROVIDER"] = "local"
    env["NEXT_PUBLIC_API_URL"] = f"http://{HOST}:{API_PORT}"
    env["CORS_ORIGINS"] = f"http://{HOST}:{WEB_PORT},http://localhost:{WEB_PORT}"

    services = []
    try:
        api = start_service(
            [str(python), "-m", "uvicorn", "app.main:app", "--host", HOST, "--port", str(API_PORT)],
            backend,
            env,
        )
        services.append(("API", api))
        wait_for_service("API", API_PORT, "/ready", services)
        web = start_service(
            [node, str(next_cli), "dev", "-H", HOST, "-p", str(WEB_PORT)],
            frontend,
            env,
        )
        services.append(("Frontend", web))
        wait_for_service("Frontend", WEB_PORT, "/", services)
        check_processes(services)
        print(f"CampusFlow is ready at http://{HOST}:{WEB_PORT} (local AI). Press Ctrl+C to stop.", flush=True)
        while True:
            check_processes(services)
            time.sleep(1)
    finally:
        for _, process in reversed(services):
            stop_service(process)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except (OSError, RuntimeError) as error:
        print(f"CampusFlow startup: {error}", file=sys.stderr)
        sys.exit(1)
