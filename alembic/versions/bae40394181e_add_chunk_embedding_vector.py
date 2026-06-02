"""add chunk embedding vector

Revision ID: bae40394181e
Revises: f9fbde4d3e28
Create Date: 2026-06-02 18:25:50.535014

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "bae40394181e"
down_revision: str | Sequence[str] | None = "f9fbde4d3e28"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("ALTER TABLE document_chunks ADD COLUMN embedding vector(1536)")


def downgrade() -> None:
    op.execute("ALTER TABLE document_chunks DROP COLUMN embedding")
