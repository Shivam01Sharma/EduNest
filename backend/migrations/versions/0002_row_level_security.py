"""Row-level security and API role permissions

FORCE makes the policies apply to the table owner too, so migrations and the seed are also
limited to one school at a time. Without app.school_id no row is visible or writable.
"""

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

SCHOOL = "(SELECT NULLIF(current_setting('app.school_id', true), '')::integer)"
OWNED = (
    "users",
    "user_sessions",
    "classes",
    "subjects",
    "students",
    "parent_links",
    "teacher_assignments",
    "attendance",
    "exam_results",
    "timetable_slots",
    "notices",
)
# Login happens before the school is known: one row, readable only by its exact key.
LOOKUPS = (
    ("users", "email", "app.login_email"),
    ("user_sessions", "token_hash", "app.session_hash"),
)


def upgrade() -> None:
    for table in ("schools", *OWNED):
        key = "id" if table == "schools" else "school_id"
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"CREATE POLICY same_school ON {table} "
            f"USING ({key} = {SCHOOL}) WITH CHECK ({key} = {SCHOOL})"
        )
        op.execute(f"GRANT SELECT ON {table} TO edunest_app")
    for table, column, setting in LOOKUPS:
        op.execute(
            f"CREATE POLICY login_lookup ON {table} FOR SELECT "
            f"USING ({column} = (SELECT NULLIF(current_setting('{setting}', true), '')))"
        )
    op.execute("GRANT INSERT, DELETE ON user_sessions TO edunest_app")
    op.execute("GRANT INSERT, UPDATE, DELETE ON attendance, exam_results, notices TO edunest_app")


def downgrade() -> None:
    for table, _, _ in LOOKUPS:
        op.execute(f"DROP POLICY login_lookup ON {table}")
    for table in ("schools", *OWNED):
        op.execute(f"REVOKE ALL ON {table} FROM edunest_app")
        op.execute(f"DROP POLICY same_school ON {table}")
        op.execute(f"ALTER TABLE {table} NO FORCE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY")
