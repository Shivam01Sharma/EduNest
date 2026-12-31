"""notices can replace older ones; searchable notice parts with the usual school policy

The vector extension is created by scripts.bootstrap, because it needs the superuser.
"""

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects import postgresql

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

SCHOOL = "(SELECT NULLIF(current_setting('app.school_id', true), '')::integer)"


def upgrade() -> None:
    op.add_column("notices", sa.Column("replaces_id", sa.Integer(), nullable=True))
    op.create_unique_constraint(op.f("uq_notices_school_id_id"), "notices", ["school_id", "id"])
    op.create_unique_constraint(op.f("uq_notices_replaces_id"), "notices", ["replaces_id"])
    op.create_check_constraint(op.f("ck_notices_not_itself"), "notices", "replaces_id <> id")
    op.create_foreign_key(
        op.f("fk_notices_school_id_replaces_id"),
        "notices",
        "notices",
        ["school_id", "replaces_id"],
        ["school_id", "id"],
        ondelete="SET NULL (replaces_id)",
    )
    op.create_table(
        "notice_chunks",
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column("school_id", sa.Integer(), nullable=False),
        sa.Column("notice_id", sa.Integer(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("embedding", Vector(384), nullable=False),
        sa.Column(
            "words",
            postgresql.TSVECTOR(),
            sa.Computed("to_tsvector('english', title || ' ' || content)", persisted=True),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["school_id", "notice_id"],
            ["notices.school_id", "notices.id"],
            name=op.f("fk_notice_chunks_school_id_notice_id"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["school_id"],
            ["schools.id"],
            name=op.f("fk_notice_chunks_school_id"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_notice_chunks")),
        sa.UniqueConstraint(
            "notice_id", "position", name=op.f("uq_notice_chunks_notice_id_position")
        ),
    )
    op.create_index(op.f("ix_notice_chunks_school_id"), "notice_chunks", ["school_id"])
    op.create_index(
        op.f("ix_notice_chunks_words"), "notice_chunks", ["words"], postgresql_using="gin"
    )
    op.execute("ALTER TABLE notice_chunks ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE notice_chunks FORCE ROW LEVEL SECURITY")
    op.execute(
        "CREATE POLICY same_school ON notice_chunks "
        f"USING (school_id = {SCHOOL}) WITH CHECK (school_id = {SCHOOL})"
    )
    op.execute("GRANT SELECT, INSERT ON notice_chunks TO edunest_app")


def downgrade() -> None:
    op.drop_table("notice_chunks")
    op.drop_constraint(op.f("fk_notices_school_id_replaces_id"), "notices", type_="foreignkey")
    op.drop_constraint(op.f("ck_notices_not_itself"), "notices", type_="check")
    op.drop_constraint(op.f("uq_notices_replaces_id"), "notices", type_="unique")
    op.drop_constraint(op.f("uq_notices_school_id_id"), "notices", type_="unique")
    op.drop_column("notices", "replaces_id")
