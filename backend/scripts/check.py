"""Run every check for backend/ and ml/: lint, format, migration drift and all tests.

    python -m scripts.check
    python -m scripts.check people levels     only lint and these test files

Test files run at the same time, each on its own copy of a
freshly built PostgreSQL database.
"""

import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

from app.config import ROOT
from scripts.testdb import build

BACKEND = ROOT / "backend"
TEMPLATE = "edunest_test_template"


def run(
    name: str, args: list[str], env: dict[str, str], project: str = "backend"
) -> tuple[str, int, str, float]:
    start = time.perf_counter()
    # ml/ has its own environment, and uv starts the right Python there.
    python = [sys.executable] if project == "backend" else ["uv", "run", "python"]
    done = subprocess.run(  # noqa: S603
        [*python, "-m", *args],
        cwd=ROOT / project,
        env=os.environ | env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return name, done.returncode, done.stdout + done.stderr, time.perf_counter() - start


def main() -> None:
    static = [
        ("lint", ["ruff", "check", "."], {}),
        ("format", ["ruff", "format", "--check", "."], {}),
        ("migrations match models", ["alembic", "check"], {}),
    ]
    ml = [
        ("ml lint", ["ruff", "check", "."], {}, "ml"),
        ("ml format", ["ruff", "format", "--check", "."], {}, "ml"),
        ("ml tests", ["pytest"], {}, "ml"),
    ]
    tests = [
        (
            path.name,
            ["pytest", str(path)],
            {"PG_TEST_DATABASE": f"edunest_{path.stem}", "PG_TEST_TEMPLATE": TEMPLATE},
        )
        for path in sorted((BACKEND / "tests").glob("test_*.py"))
    ]
    if chosen := set(sys.argv[1:]):
        static, ml = static[:2], []
        tests = [job for job in tests if job[0].removeprefix("test_").removesuffix(".py") in chosen]
        if len(tests) != len(chosen):
            sys.exit("There is no such test file")
    with ThreadPoolExecutor(max_workers=4) as pool:
        first = [pool.submit(run, *job) for job in [*static, *ml]]
        build(TEMPLATE)
        results = [job.result() for job in [*first, *(pool.submit(run, *job) for job in tests)]]
    passed = 0
    for name, code, output, seconds in results:
        found = re.search(r"(\d+) passed", output)
        passed += int(found[1]) if found else 0
        status = "ok  " if code == 0 else "FAIL"
        print(f"{status} {name} {found[0] if found else ''} {seconds:.1f}s")
        if code != 0:
            print(output[-6000:])
    print(f"Total tests passed: {passed}")
    sys.exit(any(code for _, code, _, _ in results))


if __name__ == "__main__":
    main()
