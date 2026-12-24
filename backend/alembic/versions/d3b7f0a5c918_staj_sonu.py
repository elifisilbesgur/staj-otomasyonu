"""Staj sonu: teslim, değerlendirme ve sonuç

- staj_sonu tablosu
- "teslim_suresi_ay" (2 ay) yerine "teslim_suresi_gun" (30 gün); hatırlatma günü, defterin dosya sınırı ve sicil
  fişindeki geçme sınırı ayarları

Revision ID: d3b7f0a5c918
Revises: c1d6e8f3a254
Create Date: 2026-12-24 00:00:00
"""
from alembic import op
import sqlalchemy as sa


revision = 'd3b7f0a5c918'
down_revision = 'c1d6e8f3a254'
branch_labels = None
depends_on = None

YENI = {'teslim_suresi_gun': 30, 'teslim_hatirlatma_gun': 10, 'en_buyuk_defter_mb': 50, 'sicil_gecme_ortalamasi': 2}


def _ekle(ad: str, deger: int) -> None:
    op.execute(
        f"INSERT INTO ayarlar (donem_id, ad, deger, acik) SELECT id, '{ad}', CAST('{deger}' AS json), true "
        f"FROM donemler d WHERE NOT EXISTS (SELECT 1 FROM ayarlar a WHERE a.donem_id = d.id AND a.ad = '{ad}')")


def _sil(ad: str) -> None:
    op.execute(f"DELETE FROM ayar_gecmisi WHERE ayar_id IN (SELECT id FROM ayarlar WHERE ad = '{ad}')")
    op.execute(f"DELETE FROM panel_gecmisi WHERE tur = 'ayar' AND anahtar = '{ad}'")
    op.execute(f"DELETE FROM ayarlar WHERE ad = '{ad}'")


def upgrade() -> None:
    op.create_table(
        'staj_sonu',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('basvuru_id', sa.Integer(), sa.ForeignKey('basvurular.id', ondelete='CASCADE'), nullable=False, unique=True),
        sa.Column('vlog_baglantisi', sa.String(length=500), nullable=True),
        sa.Column('danisman_id', sa.Integer(), sa.ForeignKey('kullanicilar.id'), nullable=True),
        sa.Column('defter_sayfa', sa.Integer(), nullable=True),
        sa.Column('gonderim_zamani', sa.DateTime(timezone=True), nullable=True),
        sa.Column('ilk_gonderim_gunu', sa.Date(), nullable=True),
        sa.Column('duzeltme_notu', sa.Text(), nullable=True),
        sa.Column('defter_istendi', sa.DateTime(timezone=True), nullable=True),
        sa.Column('defter_istek_notu', sa.Text(), nullable=True),
        sa.Column('teslimler', sa.JSON(), nullable=False),
        sa.Column('sicil_notlari', sa.JSON(), nullable=False),
        sa.Column('kabul_gun', sa.Integer(), nullable=True),
        sa.Column('sonuc_notu', sa.Text(), nullable=True),
        sa.Column('sonuc_zamani', sa.DateTime(timezone=True), nullable=True),
        sa.Column('sonuc_uye_id', sa.Integer(), sa.ForeignKey('kullanicilar.id'), nullable=True),
    )
    for ad, deger in YENI.items():
        _ekle(ad, deger)
    _sil('teslim_suresi_ay')


def downgrade() -> None:
    _ekle('teslim_suresi_ay', 2)
    for ad in YENI:
        _sil(ad)
    op.drop_table('staj_sonu')
