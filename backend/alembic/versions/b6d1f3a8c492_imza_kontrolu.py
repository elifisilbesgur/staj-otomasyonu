"""İmzalı formda yapay zekânın imza ve kaşe kontrolü: belgeler.imza_kontrolu

Revision ID: b6d1f3a8c492
Revises: a4c8e2f1b735
Create Date: 2026-12-24 03:00:00
"""
from alembic import op
import sqlalchemy as sa


revision = 'b6d1f3a8c492'
down_revision = 'a4c8e2f1b735'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('belgeler', sa.Column('imza_kontrolu', sa.JSON(), nullable=True))


def downgrade() -> None:
    op.drop_column('belgeler', 'imza_kontrolu')
