"""Komisyon incelemesi: incelemeye alma, kısmi düzeltme ve bildirimler

Yeni durum "incelemede" metin sütununda durur, tür değişikliği gerekmez.

Revision ID: a7b3e5d9c124
Revises: f2a9d4c6e813
Create Date: 2026-12-23 23:30:00
"""
from alembic import op
import sqlalchemy as sa


revision = 'a7b3e5d9c124'
down_revision = 'f2a9d4c6e813'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('basvurular', sa.Column('inceleyen_id', sa.Integer(), nullable=True))
    op.create_foreign_key('basvurular_inceleyen_id_fkey', 'basvurular', 'kullanicilar', ['inceleyen_id'], ['id'])
    op.add_column('basvurular', sa.Column('inceleme_zamani', sa.DateTime(timezone=True), nullable=True))
    op.add_column('basvurular', sa.Column('duzeltme_kisimlari', sa.JSON(none_as_null=True), nullable=True))
    op.create_table(
        'bildirimler',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('kullanici_id', sa.Integer(), sa.ForeignKey('kullanicilar.id'), nullable=False),
        sa.Column('basvuru_id', sa.Integer(), sa.ForeignKey('basvurular.id', ondelete='CASCADE'), nullable=True),
        sa.Column('baslik', sa.String(length=100), nullable=False),
        sa.Column('metin', sa.Text(), nullable=False),
        sa.Column('zaman', sa.DateTime(timezone=True), nullable=False),
        sa.Column('okunma', sa.DateTime(timezone=True), nullable=True),
        sa.Column('eposta_durumu', sa.String(length=20), nullable=False),
    )
    op.create_index(op.f('ix_bildirimler_kullanici_id'), 'bildirimler', ['kullanici_id'])
    op.create_index(op.f('ix_bildirimler_eposta_durumu'), 'bildirimler', ['eposta_durumu'])


def downgrade() -> None:
    op.drop_table('bildirimler')
    # Eski sürüm "incelemede" durumunu bilmez; o başvurular yeniden komisyonda bekler.
    op.execute("UPDATE basvurular SET durum = 'komisyonda' WHERE durum = 'incelemede'")
    op.drop_column('basvurular', 'duzeltme_kisimlari')
    op.drop_column('basvurular', 'inceleme_zamani')
    op.drop_constraint('basvurular_inceleyen_id_fkey', 'basvurular', type_='foreignkey')
    op.drop_column('basvurular', 'inceleyen_id')
