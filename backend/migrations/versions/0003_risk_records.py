"""risk records, with the same school policy as every other table"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

SCHOOL = "(SELECT NULLIF(current_setting('app.school_id', true), '')::integer)"


def upgrade() -> None:
    op.create_table(
        "risk_records",
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column("school_id", sa.Integer(), nullable=False),
        sa.Column("student_id", sa.Integer(), nullable=False),
        sa.Column("as_of_day", sa.Integer(), nullable=False),
        sa.Column("features", postgresql.JSONB(), nullable=False),
        sa.Column("source", sa.String(length=200), nullable=False),
        sa.Column("is_demo", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(
            ["school_id", "student_id"],
            ["students.school_id", "students.id"],
            name=op.f("fk_risk_records_school_id_student_id"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["school_id"],
            ["schools.id"],
            name=op.f("fk_risk_records_school_id"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_risk_records")),
        sa.UniqueConstraint("student_id", name=op.f("uq_risk_records_student_id")),
    )
    op.create_index(op.f("ix_risk_records_school_id"), "risk_records", ["school_id"])
    op.execute("ALTER TABLE risk_records ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE risk_records FORCE ROW LEVEL SECURITY")
    op.execute(
        "CREATE POLICY same_school ON risk_records "
        f"USING (school_id = {SCHOOL}) WITH CHECK (school_id = {SCHOOL})"
    )
    op.execute("GRANT SELECT ON risk_records TO edunest_app")


def downgrade() -> None:
    op.drop_table("risk_records")
