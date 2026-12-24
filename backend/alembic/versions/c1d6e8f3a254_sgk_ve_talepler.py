"""Onaydan sonra iptal ve tarih değişikliği talebi

- talepler tablosu; bir başvurunun aynı anda tek bekleyen talebi olur.
- "talep_en_az_gun_once" ayarı (5 gün) bütün dönemlere eklenir.

Revision ID: c1d6e8f3a254
Revises: b9c4d1e7f238
Create Date: 2026-12-23 22:00:00
"""
from alembic import op
import sqlalchemy as sa


revision = 'c1d6e8f3a254'
down_revision = 'b9c4d1e7f238'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'talepler',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('basvuru_id', sa.Integer(), sa.ForeignKey('basvurular.id', ondelete='CASCADE'), nullable=False),
        sa.Column('tur', sa.String(length=10), nullable=False),
        sa.Column('neden_turu', sa.String(length=10), nullable=False),
        sa.Column('aciklama', sa.Text(), nullable=False),
        sa.Column('eski_baslangic', sa.Date(), nullable=False),
        sa.Column('eski_bitis', sa.Date(), nullable=False),
        sa.Column('yeni_baslangic', sa.Date(), nullable=True),
        sa.Column('yeni_bitis', sa.Date(), nullable=True),
        sa.Column('baslangic_gerekcesi', sa.Text(), nullable=True),
        sa.Column('durum', sa.String(length=20), nullable=False),
        sa.Column('zaman', sa.DateTime(timezone=True), nullable=False),
        sa.Column('gun', sa.Date(), nullable=False),
        sa.Column('cevaplayan_id', sa.Integer(), sa.ForeignKey('kullanicilar.id'), nullable=True),
        sa.Column('cevap_zamani', sa.DateTime(timezone=True), nullable=True),
        sa.Column('cevap_notu', sa.Text(), nullable=True),
    )
    op.create_index('ix_talepler_basvuru_id', 'talepler', ['basvuru_id'])
    op.create_index('ix_talepler_tek_bekleyen', 'talepler', ['basvuru_id'], unique=True,
                    postgresql_where=sa.text("durum = 'bekliyor'"))
    op.execute(
        "INSERT INTO ayarlar (donem_id, ad, deger, acik) SELECT id, 'talep_en_az_gun_once', CAST('5' AS json), true "
        "FROM donemler d WHERE NOT EXISTS "
        "(SELECT 1 FROM ayarlar a WHERE a.donem_id = d.id AND a.ad = 'talep_en_az_gun_once')")


def downgrade() -> None:
    op.execute("DELETE FROM ayar_gecmisi WHERE ayar_id IN (SELECT id FROM ayarlar WHERE ad = 'talep_en_az_gun_once')")
    op.execute("DELETE FROM ayarlar WHERE ad = 'talep_en_az_gun_once'")
    op.drop_table('talepler')
