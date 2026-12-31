"""conversations with the assistant, with the same school policy as every other table"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None

SCHOOL = "(SELECT NULLIF(current_setting('app.school_id', true), '')::integer)"


def _school_key(table: str) -> sa.ForeignKeyConstraint:
    name = op.f(f"fk_{table}_school_id")
    return sa.ForeignKeyConstraint(["school_id"], ["schools.id"], name=name, ondelete="CASCADE")


def _created_at() -> sa.Column:
    return sa.Column(
        "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
    )


def upgrade() -> None:
    op.create_table(
        "chats",
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column("school_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        _created_at(),
        sa.ForeignKeyConstraint(
            ["school_id", "user_id"],
            ["users.school_id", "users.id"],
            name=op.f("fk_chats_school_id_user_id"),
            ondelete="CASCADE",
        ),
        _school_key("chats"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_chats")),
        sa.UniqueConstraint("school_id", "id", name=op.f("uq_chats_school_id_id")),
    )
    op.create_table(
        "chat_messages",
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column("school_id", sa.Integer(), nullable=False),
        sa.Column("chat_id", sa.Integer(), nullable=False),
        sa.Column("question", sa.String(length=500), nullable=False),
        sa.Column("understood", postgresql.JSONB(), nullable=False),
        sa.Column("outcome", sa.String(length=20), nullable=False),
        sa.Column("answer", sa.Text(), nullable=False),
        _created_at(),
        sa.ForeignKeyConstraint(
            ["school_id", "chat_id"],
            ["chats.school_id", "chats.id"],
            name=op.f("fk_chat_messages_school_id_chat_id"),
            ondelete="CASCADE",
        ),
        _school_key("chat_messages"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_chat_messages")),
    )
    op.create_index(op.f("ix_chats_school_id"), "chats", ["school_id"])
    op.create_index(op.f("ix_chats_user_id"), "chats", ["user_id"])
    op.create_index(op.f("ix_chat_messages_school_id"), "chat_messages", ["school_id"])
    op.create_index(op.f("ix_chat_messages_chat_id"), "chat_messages", ["chat_id"])
    for table in ("chats", "chat_messages"):
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"CREATE POLICY same_school ON {table} "
            f"USING (school_id = {SCHOOL}) WITH CHECK (school_id = {SCHOOL})"
        )
        op.execute(f"GRANT SELECT, INSERT, DELETE ON {table} TO edunest_app")


def downgrade() -> None:
    op.drop_table("chat_messages")
    op.drop_table("chats")
