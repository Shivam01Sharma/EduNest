"""Create .env from .env.example with random passwords. Never overwrites, never prints secrets."""

import secrets
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main() -> None:
    target = ROOT / ".env"
    if target.exists():
        print(".env already exists; left unchanged")
        return
    lines = [
        line.replace("change-me", secrets.token_urlsafe(18)) if "=change-me" in line else line
        for line in (ROOT / ".env.example").read_text(encoding="utf-8").splitlines()
    ]
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("Created .env with random passwords")


if __name__ == "__main__":
    main()
