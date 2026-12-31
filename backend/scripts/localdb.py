"""Project-only PostgreSQL server for machines without Docker.

Uses the installed PostgreSQL programs but its own data folder (.pgdata) and port,
so any other PostgreSQL server on the machine is not touched.

    python -m scripts.localdb start | stop | status
"""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from app.config import ROOT, get_settings

DATA = ROOT / ".pgdata"


def find_program(name: str) -> str:
    folders = [Path(os.environ["PG_BIN"])] if os.environ.get("PG_BIN") else []
    folders += sorted(Path("C:/Program Files/PostgreSQL").glob("*/bin"), reverse=True)
    for folder in folders:
        found = shutil.which(name, path=str(folder))
        if found:
            return found
    found = shutil.which(name)
    if not found:
        sys.exit(f"{name} not found. Install PostgreSQL or set PG_BIN to its bin folder.")
    return found


def init() -> None:
    settings = get_settings()
    handle, name = tempfile.mkstemp()
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as pwfile:
            pwfile.write(settings.pg_superuser_password.get_secret_value())
        subprocess.run(  # noqa: S603
            [
                find_program("initdb"),
                f"--pgdata={DATA}",
                f"--username={settings.pg_superuser}",
                f"--pwfile={name}",
                "--auth=scram-sha-256",
                "--encoding=UTF8",
                "--locale=C",
            ],
            check=True,
            stdout=subprocess.DEVNULL,
        )
    finally:
        os.unlink(name)
    with (DATA / "postgresql.conf").open("a", encoding="utf-8") as conf:
        conf.write(f"\nport = {settings.pg_port}\nlisten_addresses = 'localhost'\n")


def pg_ctl(*args: str) -> int:
    command = [find_program("pg_ctl"), "-D", str(DATA), *args]
    # The server inherits these handles, so they must not be pipes.
    return subprocess.run(  # noqa: S603
        command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    ).returncode


def main() -> None:
    action = sys.argv[1] if len(sys.argv) == 2 else ""
    if action not in {"start", "stop", "status"}:
        sys.exit(__doc__)
    exists = (DATA / "PG_VERSION").exists()
    running = exists and pg_ctl("status") == 0
    if action == "start" and not running:
        if not exists:
            init()
        if pg_ctl("-w", "-l", str(DATA / "server.log"), "start") != 0:
            sys.exit(f"Could not start. See {DATA / 'server.log'}")
        running = True
    elif action == "stop" and running:
        if pg_ctl("-w", "-m", "fast", "stop") != 0:
            sys.exit("Could not stop the server")
        running = False
    print("running" if running else "stopped")


if __name__ == "__main__":
    main()
