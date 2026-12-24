"""Soru-cevap bölümü: sorular tablosu

Revision ID: a4c8e2f1b735
Revises: e7c4a1b9d260
Create Date: 2026-12-24 02:00:00
"""
from alembic import op
import sqlalchemy as sa


revision = 'a4c8e2f1b735'
down_revision = 'e7c4a1b9d260'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'sorular',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('metin', sa.Text(), nullable=False),
        sa.Column('durum', sa.String(20), nullable=False),
        sa.Column('cevap', sa.Text(), nullable=True),
        sa.Column('yapay_zeka_cevabi', sa.Text(), nullable=True),
        sa.Column('yapay_zeka_gerekcesi', sa.Text(), nullable=True),
        sa.Column('yapay_zeka_sonucu', sa.String(20), nullable=True),
        sa.Column('tatmin_olmadi', sa.Boolean(), server_default='false', nullable=False),
        sa.Column('kaynak', sa.String(20), server_default='ogrenci', nullable=False),
        sa.Column('yil', sa.String(20), nullable=True),
        sa.Column('yayinda', sa.Boolean(), server_default='false', nullable=False),
        sa.Column('soran_id', sa.Integer(), sa.ForeignKey('kullanicilar.id', ondelete='SET NULL'), nullable=True),
        sa.Column('cevaplayan_id', sa.Integer(), sa.ForeignKey('kullanicilar.id'), nullable=True),
        sa.Column('zaman', sa.DateTime(timezone=True), nullable=False),
        sa.Column('cevap_zamani', sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index('ix_sorular_durum', 'sorular', ['durum'])
    op.create_index('ix_sorular_yayinda', 'sorular', ['yayinda'])


def downgrade() -> None:
    op.drop_index('ix_sorular_yayinda', table_name='sorular')
    op.drop_index('ix_sorular_durum', table_name='sorular')
    op.drop_table('sorular')
