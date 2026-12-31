"""Create the database roles and an empty database (works for Docker and local servers).

python -m scripts.bootstrap             create what is missing
python -m scripts.bootstrap --recreate  drop and recreate the development database
"""

import argparse

import psycopg
from psycopg import sql

from app.config import Settings, get_settings

ROLE_OPTIONS = "LOGIN NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE NOINHERIT"


def bootstrap(
    settings: Settings, database: str, *, recreate: bool = False, template: str = "template1"
) -> None:
    if recreate and settings.edunest_env == "production":
        raise SystemExit("Refusing to drop a production database")
    admin = {
        "host": settings.pg_host,
        "port": settings.pg_port,
        "user": settings.pg_superuser,
        "password": settings.pg_superuser_password.get_secret_value(),
    }
    db = sql.Identifier(database)
    with psycopg.connect(dbname="postgres", autocommit=True, **admin) as conn:
        # One at a time: parallel test runs share the roles. Released on disconnect.
        conn.execute("SELECT pg_advisory_lock(20260701)")
        for role, password in (
            ("edunest_owner", settings.pg_owner_password),
            ("edunest_app", settings.pg_app_password),
        ):
            exists = conn.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (role,)).fetchone()
            conn.execute(
                sql.SQL("{} ROLE {} WITH {} PASSWORD {}").format(
                    sql.SQL("ALTER" if exists else "CREATE"),
                    sql.Identifier(role),
                    sql.SQL(ROLE_OPTIONS),
                    sql.Literal(password.get_secret_value()),
                )
            )
        if recreate:
            conn.execute(sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(db))
        if not conn.execute("SELECT 1 FROM pg_database WHERE datname = %s", (database,)).fetchone():
            conn.execute(
                sql.SQL("CREATE DATABASE {} OWNER edunest_owner TEMPLATE {}").format(
                    db, sql.Identifier(template)
                )
            )
        conn.execute(sql.SQL("REVOKE ALL ON DATABASE {} FROM PUBLIC").format(db))
        conn.execute(sql.SQL("GRANT CONNECT ON DATABASE {} TO edunest_app").format(db))
    with psycopg.connect(dbname=database, autocommit=True, **admin) as conn:
        conn.execute("CREATE EXTENSION IF NOT EXISTS vector")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--recreate", action="store_true")
    args = parser.parse_args()
    settings = get_settings()
    bootstrap(settings, settings.pg_database, recreate=args.recreate)
    print(f"Database {settings.pg_database} is ready")


if __name__ == "__main__":
    main()
