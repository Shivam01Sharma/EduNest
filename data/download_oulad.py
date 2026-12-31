"""Download the OULAD dataset into data/raw/oulad and check that it is complete.

    python data/download_oulad.py

Source and licence: docs/DATA.md. Uses only the standard library.
"""

import hashlib
import shutil
import urllib.request
import zipfile
from pathlib import Path

URL = (
    "https://archive.ics.uci.edu/static/public/349/open+university+learning+analytics+dataset.zip"
)
SHA256 = "f2ed1902616c1fe8d2824d872c0b7d2d72be435bf0124d077044fe4be2c6d3e4"
TARGET = Path(__file__).resolve().parent / "raw" / "oulad"
FILES = (
    "assessments.csv",
    "courses.csv",
    "studentAssessment.csv",
    "studentInfo.csv",
    "studentRegistration.csv",
    "studentVle.csv",
    "vle.csv",
)


def sha256(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def main() -> None:
    TARGET.mkdir(parents=True, exist_ok=True)
    archive = TARGET / "oulad.zip"
    if not archive.exists():
        partial = archive.with_suffix(".part")
        with urllib.request.urlopen(URL, timeout=60) as source, partial.open("wb") as out:  # noqa: S310 - fixed https address
            shutil.copyfileobj(source, out, 1 << 20)
        partial.rename(archive)
    found = sha256(archive)
    if found != SHA256:
        raise SystemExit(f"Checksum does not match: {found}. Delete {archive} and try again.")
    with zipfile.ZipFile(archive) as zipped:
        members = {Path(name).name: name for name in zipped.namelist()}
        for name in FILES:  # fixed names, so an archive cannot write anywhere else
            with zipped.open(members[name]) as source, (TARGET / name).open("wb") as out:
                shutil.copyfileobj(source, out, 1 << 20)
    print(f"Ready: {len(FILES)} files in {TARGET}")


if __name__ == "__main__":
    main()
