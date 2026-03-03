"""Initial schema – accounts, transactions, transaction_entries

Revision ID: 001
Revises:
Create Date: 2026-03-02 00:00:00.000000
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

revision = "001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "accounts",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("type", sa.String(50), nullable=False),
    )
    op.create_index("ix_accounts_name", "accounts", ["name"], unique=True)

    op.create_table(
        "transactions",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("description", sa.String(500), nullable=False),
        sa.Column(
            "timestamp",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )

    op.create_table(
        "transaction_entries",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "transaction_id",
            UUID(as_uuid=True),
            sa.ForeignKey("transactions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "account_id",
            UUID(as_uuid=True),
            sa.ForeignKey("accounts.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("type", sa.String(10), nullable=False),
        sa.Column("amount", sa.Numeric(precision=18, scale=6), nullable=False),
    )
    op.create_index(
        "ix_transaction_entries_transaction_id",
        "transaction_entries",
        ["transaction_id"],
    )
    op.create_index(
        "ix_transaction_entries_account_id",
        "transaction_entries",
        ["account_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_transaction_entries_account_id")
    op.drop_index("ix_transaction_entries_transaction_id")
    op.drop_table("transaction_entries")
    op.drop_table("transactions")
    op.drop_index("ix_accounts_name")
    op.drop_table("accounts")
