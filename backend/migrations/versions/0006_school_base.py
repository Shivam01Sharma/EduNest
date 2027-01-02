"""IDs with login names and limits, staff levels, departments, bell times, substitutes, history

Login names of the people who are there already: users first, then students, in the order of id.
The limits are enforced by a trigger, which locks the school's row, so two people added at the same
moment are counted one after the other."""

import sqlalchemy as sa
from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None

SCHOOL = "(SELECT NULLIF(current_setting('app.school_id', true), '')::integer)"
NEW_TABLES = ("departments", "school_periods", "school_logos", "substitutions", "changes")
# What the API may change. Not in the list: limits, school code, role and the fixed demo accounts.
GRANTS = (
    "SELECT, INSERT, UPDATE ON departments",
    "SELECT, INSERT, UPDATE, DELETE ON school_periods, school_logos",
    "SELECT, INSERT, DELETE ON substitutions",
    "SELECT, INSERT ON changes",
    "UPDATE (next_login_no, academic_year, week_days, logo_version) ON schools",
    "INSERT, UPDATE (email, password_hash, full_name, is_active, level, must_change_password) ON users",
    "INSERT, UPDATE (class_id, admission_no, roll_no, full_name, is_active) ON students",
    "INSERT, UPDATE (grade, section, academic_year, class_teacher_id) ON classes",
    "INSERT, UPDATE (code, name, department_id) ON subjects",
    "INSERT, DELETE ON parent_links, teacher_assignments",
    "INSERT, UPDATE, DELETE ON timetable_slots",
)
# Row-level security hides every row from a migration, so it goes through the schools one by one.
LOGIN_NAMES = """
DO $$
DECLARE
  one integer;
  last integer := (SELECT CASE WHEN is_called THEN last_value ELSE 0 END FROM schools_id_seq);
BEGIN
  FOR one IN 1..last LOOP
    PERFORM set_config('app.school_id', one::text, true);
    UPDATE schools SET code = split_part(slug, '-', 1);
    UPDATE users u SET login_name = n.code || '-' || lpad(n.place::text, 4, '0')
      FROM (SELECT x.id, s.code, row_number() OVER (ORDER BY x.id) AS place
              FROM users x JOIN schools s ON s.id = x.school_id) n WHERE n.id = u.id;
    UPDATE students u SET login_name = n.code || '-' || lpad(n.place::text, 4, '0')
      FROM (SELECT x.id, s.code, row_number() OVER (ORDER BY x.id) + (SELECT count(*) FROM users)
                   AS place FROM students x JOIN schools s ON s.id = x.school_id) n
      WHERE n.id = u.id;
    UPDATE schools SET next_login_no =
      1 + (SELECT count(*) FROM users) + (SELECT count(*) FROM students);
  END LOOP;
  PERFORM set_config('app.school_id', '', true);
END $$
"""
LIMIT = """
CREATE FUNCTION keep_id_limit() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
  most integer;
  used integer;
BEGIN
  IF TG_TABLE_NAME = 'users' THEN
    IF NEW.role = 'parent' THEN RETURN NEW; END IF;
    SELECT staff_limit INTO most FROM schools WHERE id = NEW.school_id FOR NO KEY UPDATE;
    SELECT count(*) INTO used FROM users
      WHERE school_id = NEW.school_id AND is_active AND role <> 'parent' AND id <> NEW.id;
  ELSE
    SELECT student_limit INTO most FROM schools WHERE id = NEW.school_id FOR NO KEY UPDATE;
    SELECT count(*) INTO used FROM students
      WHERE school_id = NEW.school_id AND is_active AND id <> NEW.id;
  END IF;
  IF used >= most THEN
    RAISE EXCEPTION 'All % IDs are used', most
      USING ERRCODE = 'check_violation', CONSTRAINT = TG_TABLE_NAME || '_id_limit';
  END IF;
  RETURN NEW;
END $$
"""


def upgrade() -> None:
    op.create_table(
        "school_logos",
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column("school_id", sa.Integer(), nullable=False),
        sa.Column("png", sa.LargeBinary(), nullable=False),
        sa.ForeignKeyConstraint(
            ["school_id"],
            ["schools.id"],
            name=op.f("fk_school_logos_school_id"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_school_logos")),
        sa.UniqueConstraint("school_id", name=op.f("uq_school_logos_school_id")),
    )
    op.create_index(op.f("ix_school_logos_school_id"), "school_logos", ["school_id"], unique=False)
    op.create_table(
        "school_periods",
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column("school_id", sa.Integer(), nullable=False),
        sa.Column("period", sa.Integer(), nullable=False),
        sa.Column("starts_at", sa.Time(), nullable=False),
        sa.Column("ends_at", sa.Time(), nullable=False),
        sa.CheckConstraint("period BETWEEN 1 AND 12", name=op.f("ck_school_periods_period_range")),
        sa.CheckConstraint("starts_at < ends_at", name=op.f("ck_school_periods_time_order")),
        sa.ForeignKeyConstraint(
            ["school_id"],
            ["schools.id"],
            name=op.f("fk_school_periods_school_id"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_school_periods")),
        sa.UniqueConstraint("school_id", "period", name=op.f("uq_school_periods_school_id_period")),
    )
    op.create_index(
        op.f("ix_school_periods_school_id"), "school_periods", ["school_id"], unique=False
    )
    op.create_table(
        "changes",
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column("school_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column(
            "at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.Column("kind", sa.String(length=20), nullable=False),
        sa.Column("what", sa.String(length=300), nullable=False),
        sa.ForeignKeyConstraint(
            ["school_id", "user_id"],
            ["users.school_id", "users.id"],
            name=op.f("fk_changes_school_id_user_id"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["school_id"], ["schools.id"], name=op.f("fk_changes_school_id"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_changes")),
    )
    op.create_index(op.f("ix_changes_school_id"), "changes", ["school_id"], unique=False)
    op.create_index(op.f("ix_changes_school_id_at"), "changes", ["school_id", "at"], unique=False)
    op.create_table(
        "departments",
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column("school_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("head_id", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(
            ["school_id", "head_id"],
            ["users.school_id", "users.id"],
            name=op.f("fk_departments_school_id_head_id"),
            ondelete="SET NULL (head_id)",
        ),
        sa.ForeignKeyConstraint(
            ["school_id"], ["schools.id"], name=op.f("fk_departments_school_id"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_departments")),
        sa.UniqueConstraint("school_id", "id", name=op.f("uq_departments_school_id_id")),
        sa.UniqueConstraint("school_id", "name", name=op.f("uq_departments_school_id_name")),
    )
    op.create_index(op.f("ix_departments_school_id"), "departments", ["school_id"], unique=False)
    op.create_table(
        "substitutions",
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column("school_id", sa.Integer(), nullable=False),
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("period", sa.Integer(), nullable=False),
        sa.Column("class_id", sa.Integer(), nullable=False),
        sa.Column("subject_id", sa.Integer(), nullable=False),
        sa.Column("absent_id", sa.Integer(), nullable=False),
        sa.Column("substitute_id", sa.Integer(), nullable=False),
        sa.CheckConstraint(
            "substitute_id <> absent_id", name=op.f("ck_substitutions_two_teachers")
        ),
        sa.ForeignKeyConstraint(
            ["school_id", "absent_id"],
            ["users.school_id", "users.id"],
            name=op.f("fk_substitutions_school_id_absent_id"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["school_id", "class_id"],
            ["classes.school_id", "classes.id"],
            name=op.f("fk_substitutions_school_id_class_id"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["school_id", "subject_id"],
            ["subjects.school_id", "subjects.id"],
            name=op.f("fk_substitutions_school_id_subject_id"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["school_id", "substitute_id"],
            ["users.school_id", "users.id"],
            name=op.f("fk_substitutions_school_id_substitute_id"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["school_id"],
            ["schools.id"],
            name=op.f("fk_substitutions_school_id"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_substitutions")),
        sa.UniqueConstraint(
            "class_id", "day", "period", name=op.f("uq_substitutions_class_id_day_period")
        ),
        sa.UniqueConstraint(
            "substitute_id", "day", "period", name=op.f("uq_substitutions_substitute_id_day_period")
        ),
    )
    op.create_index(
        op.f("ix_substitutions_school_id"), "substitutions", ["school_id"], unique=False
    )
    op.add_column("classes", sa.Column("class_teacher_id", sa.Integer(), nullable=True))
    op.create_foreign_key(
        op.f("fk_classes_school_id_class_teacher_id"),
        "classes",
        "users",
        ["school_id", "class_teacher_id"],
        ["school_id", "id"],
        ondelete="SET NULL (class_teacher_id)",
    )
    op.add_column("schools", sa.Column("code", sa.String(length=12), nullable=True))
    op.add_column(
        "schools", sa.Column("next_login_no", sa.Integer(), server_default="1", nullable=False)
    )
    op.add_column(
        "schools", sa.Column("staff_limit", sa.Integer(), server_default="50", nullable=False)
    )
    op.add_column(
        "schools", sa.Column("student_limit", sa.Integer(), server_default="500", nullable=False)
    )
    op.add_column(
        "schools",
        sa.Column("academic_year", sa.String(length=9), server_default="2026-27", nullable=False),
    )
    op.add_column(
        "schools", sa.Column("week_days", sa.Integer(), server_default="5", nullable=False)
    )
    op.add_column(
        "schools", sa.Column("logo_version", sa.Integer(), server_default="0", nullable=False)
    )
    op.create_unique_constraint(op.f("uq_schools_code"), "schools", ["code"])
    op.add_column("students", sa.Column("login_name", sa.String(length=24), nullable=True))
    op.add_column(
        "students", sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False)
    )
    op.create_unique_constraint(op.f("uq_students_login_name"), "students", ["login_name"])
    op.add_column("subjects", sa.Column("department_id", sa.Integer(), nullable=True))
    op.create_foreign_key(
        op.f("fk_subjects_school_id_department_id"),
        "subjects",
        "departments",
        ["school_id", "department_id"],
        ["school_id", "id"],
        ondelete="SET NULL (department_id)",
    )
    op.add_column("users", sa.Column("login_name", sa.String(length=24), nullable=True))
    op.add_column(
        "users",
        sa.Column(
            "level",
            sa.Enum(
                "principal",
                "vice_principal",
                name="Level",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            nullable=True,
        ),
    )
    op.add_column(
        "users",
        sa.Column("must_change_password", sa.Boolean(), server_default="false", nullable=False),
    )
    op.add_column(
        "users", sa.Column("is_fixed", sa.Boolean(), server_default="false", nullable=False)
    )
    op.alter_column("users", "email", existing_type=sa.VARCHAR(length=254), nullable=True)
    op.create_unique_constraint(op.f("uq_users_login_name"), "users", ["login_name"])
    op.execute(LOGIN_NAMES)
    op.alter_column("schools", "code", nullable=False)
    op.alter_column("users", "login_name", nullable=False)
    op.alter_column("students", "login_name", nullable=False)
    for table, name, rule in (
        ("schools", "code_format", "code ~ '^[a-z][a-z0-9]{1,11}$'"),
        ("schools", "limits_positive", "staff_limit >= 0 AND student_limit >= 0"),
        ("schools", "week_days", "week_days IN (5, 6)"),
        ("users", "level_of_teacher", "level IS NULL OR role = 'teacher'"),
    ):
        op.create_check_constraint(op.f(f"ck_{table}_{name}"), table, rule)
    for table in NEW_TABLES:
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"CREATE POLICY same_school ON {table} "
            f"USING (school_id = {SCHOOL}) WITH CHECK (school_id = {SCHOOL})"
        )
    for grant in GRANTS:
        op.execute(f"GRANT {grant} TO edunest_app")
    # As for the email: one user, readable before the school is known only by the exact login name.
    op.execute(
        "CREATE POLICY login_name_lookup ON users FOR SELECT "
        "USING (login_name = (SELECT NULLIF(current_setting('app.login_name', true), '')))"
    )
    op.execute(LIMIT)
    for table in ("users", "students"):
        op.execute(
            f"CREATE TRIGGER id_limit_new BEFORE INSERT ON {table} "
            "FOR EACH ROW WHEN (NEW.is_active) EXECUTE FUNCTION keep_id_limit()"
        )
        op.execute(
            f"CREATE TRIGGER id_limit_back BEFORE UPDATE ON {table} "
            "FOR EACH ROW WHEN (NEW.is_active AND NOT OLD.is_active) "
            "EXECUTE FUNCTION keep_id_limit()"
        )


def downgrade() -> None:
    for table in ("users", "students"):
        op.execute(f"DROP TRIGGER id_limit_new ON {table}")
        op.execute(f"DROP TRIGGER id_limit_back ON {table}")
    op.execute("DROP FUNCTION keep_id_limit")
    op.execute("DROP POLICY login_name_lookup ON users")
    for what in (
        "INSERT, UPDATE ON users, students, classes, subjects",
        "UPDATE ON schools",
        "INSERT, UPDATE, DELETE ON parent_links, teacher_assignments, timetable_slots",
    ):
        op.execute(f"REVOKE {what} FROM edunest_app")
    op.drop_constraint(op.f("ck_users_level_of_teacher"), "users", type_="check")
    op.drop_constraint(op.f("uq_users_login_name"), "users", type_="unique")
    op.alter_column("users", "email", existing_type=sa.VARCHAR(length=254), nullable=False)
    op.drop_column("users", "is_fixed")
    op.drop_column("users", "must_change_password")
    op.drop_column("users", "level")
    op.drop_column("users", "login_name")
    op.drop_constraint(op.f("fk_subjects_school_id_department_id"), "subjects", type_="foreignkey")
    op.drop_column("subjects", "department_id")
    op.drop_constraint(op.f("uq_students_login_name"), "students", type_="unique")
    op.drop_column("students", "is_active")
    op.drop_column("students", "login_name")
    op.drop_constraint(op.f("uq_schools_code"), "schools", type_="unique")
    op.drop_column("schools", "logo_version")
    op.drop_column("schools", "week_days")
    op.drop_column("schools", "academic_year")
    op.drop_column("schools", "student_limit")
    op.drop_column("schools", "staff_limit")
    op.drop_column("schools", "next_login_no")
    op.drop_column("schools", "code")
    op.drop_constraint(op.f("fk_classes_school_id_class_teacher_id"), "classes", type_="foreignkey")
    op.drop_column("classes", "class_teacher_id")
    op.drop_index(op.f("ix_substitutions_school_id"), table_name="substitutions")
    op.drop_table("substitutions")
    op.drop_index(op.f("ix_departments_school_id"), table_name="departments")
    op.drop_table("departments")
    op.drop_index(op.f("ix_changes_school_id_at"), table_name="changes")
    op.drop_index(op.f("ix_changes_school_id"), table_name="changes")
    op.drop_table("changes")
    op.drop_index(op.f("ix_school_periods_school_id"), table_name="school_periods")
    op.drop_table("school_periods")
    op.drop_index(op.f("ix_school_logos_school_id"), table_name="school_logos")
    op.drop_table("school_logos")
