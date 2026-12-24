"""Portal duyuruları

Revision ID: b9c4d1e7f238
Revises: a7b3e5d9c124
Create Date: 2026-12-24 00:30:00
"""
from alembic import op
import sqlalchemy as sa


revision = 'b9c4d1e7f238'
down_revision = 'a7b3e5d9c124'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'duyurular',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('baslik', sa.String(length=150), nullable=False),
        sa.Column('metin', sa.Text(), nullable=False),
        sa.Column('yayinda', sa.Boolean(), nullable=False),
        sa.Column('ekleyen_id', sa.Integer(), sa.ForeignKey('kullanicilar.id'), nullable=False),
        sa.Column('zaman', sa.DateTime(timezone=True), nullable=False),
        sa.Column('degisiklik_zamani', sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_table('duyurular')
