"""Keep the database that the 16 waiting check cases need, and prove that the copy works.

    python -m scripts.keep_check save       dump the demo database and the settings in use
    python -m scripts.keep_check restore    put the copy into its own database, edunest_check

The copy is in evals/progress/before-school-build (not in Git). Steps: docs/ASSISTANT.md.
"""

import json
import os
import shutil
import subprocess
import sys

import psycopg
from psycopg import sql

from app.config import ROOT, get_settings
from app.rag.embedding import EMBEDDER_REVISION
from scripts.bootstrap import bootstrap
from scripts.localdb import find_program

FOLDER = ROOT / "evals" / "progress" / "before-school-build"
DUMP = FOLDER / "edunest.dump"
COPY = "edunest_check"


def _connect(database: str) -> psycopg.Connection:
    settings = get_settings()
    return psycopg.connect(
        host=settings.pg_host,
        port=settings.pg_port,
        dbname=database,
        user=settings.pg_superuser,
        password=settings.pg_superuser_password.get_secret_value(),
    )


def _run(program: str, *args: str) -> None:
    settings = get_settings()
    place = ["-h", settings.pg_host, "-p", str(settings.pg_port), "-U", settings.pg_superuser]
    password = {"PGPASSWORD": settings.pg_superuser_password.get_secret_value()}
    subprocess.run(  # noqa: S603
        [find_program(program), *place, *args], env=os.environ | password, check=True
    )


def prints(database: str) -> dict[str, list]:
    """Rows and a fingerprint of every table."""
    with _connect(database) as conn:
        names = conn.execute(
            "SELECT relname FROM pg_class WHERE relkind = 'r' "
            "AND relnamespace = 'public'::regnamespace ORDER BY 1"
        ).fetchall()
        return {
            name: list(
                conn.execute(
                    sql.SQL(
                        "SELECT count(*), md5(string_agg(md5(t::text), '' ORDER BY md5(t::text)))"
                        " FROM {} t"
                    ).format(sql.Identifier(name))
                ).fetchone()
            )
            for (name,) in names
        }


def save() -> None:
    if DUMP.exists():
        sys.exit("A copy exists already. It is not replaced.")
    settings = get_settings()
    (FOLDER / "progress").mkdir(parents=True, exist_ok=True)
    _run("pg_dump", "-Fc", "-f", str(DUMP), settings.pg_database)
    for path in FOLDER.parent.glob("agent-check-*.jsonl"):
        shutil.copy2(path, FOLDER / "progress")
    shutil.copy2(ROOT / "evals" / "agent_weak_run.json", FOLDER)
    shutil.copytree(
        ROOT / "ml" / "artifacts" / settings.risk_model, FOLDER / "risk_model", dirs_exist_ok=True
    )
    kept = {
        "risk_model": settings.risk_model,
        "answer_model": settings.answer_model,
        "search_mode": settings.search_mode,
        "embedder_revision": EMBEDDER_REVISION,
        "tables": prints(settings.pg_database),
    }
    (FOLDER / "settings.json").write_text(json.dumps(kept, indent=2), encoding="utf-8")
    print(f"Saved {DUMP.stat().st_size // 1024} KB")


def restore() -> None:
    bootstrap(get_settings(), COPY, recreate=True)
    _run("pg_restore", "--exit-on-error", "--clean", "--if-exists", "-d", COPY, str(DUMP))
    kept = json.loads((FOLDER / "settings.json").read_text(encoding="utf-8"))["tables"]
    found = prints(COPY)
    if found != kept:
        sys.exit(f"Not the same: {[name for name in kept if found.get(name) != kept[name]]}")
    print(f"{COPY}: all {len(kept)} tables are the same as the saved ones")


if __name__ == "__main__":
    steps = {"save": save, "restore": restore}
    if len(sys.argv) != 2 or sys.argv[1] not in steps:
        sys.exit(__doc__)
    steps[sys.argv[1]]()
