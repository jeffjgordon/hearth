"""hash pins

Revision ID: 58e42ae0e60d
Revises: 731cb66f8eff
Create Date: 2026-11-07 13:48:28.436613

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

from app.core.security import hash_pin


# revision identifiers, used by Alembic.
revision: str = '58e42ae0e60d'
down_revision: Union[str, Sequence[str], None] = '731cb66f8eff'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column("users", "pin_code", existing_type=sa.String(length=10),
                    type_=sa.String(length=255), existing_nullable=True)
    conn = op.get_bind()
    rows = conn.execute(sa.text("SELECT id, pin_code FROM users WHERE pin_code IS NOT NULL")).fetchall()
    for user_id, pin in rows:
        conn.execute(sa.text("UPDATE users SET pin_code = :pin WHERE id = :id"),
                     {"pin": hash_pin(pin), "id": user_id})


def downgrade() -> None:
    raise NotImplementedError("PINs are hashed and can't be turned back into plain text.")
