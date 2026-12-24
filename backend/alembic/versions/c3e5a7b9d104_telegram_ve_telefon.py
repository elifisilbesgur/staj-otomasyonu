"""Telegram ve telefon bildirimi: kullanicilar.telegram_sohbet_id, kanal_baglanti_kodlari, push_abonelikleri

Revision ID: c3e5a7b9d104
Revises: b6d1f3a8c492
Create Date: 2026-12-24 04:00:00
"""
from alembic import op
import sqlalchemy as sa


revision = 'c3e5a7b9d104'
down_revision = 'b6d1f3a8c492'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('kullanicilar', sa.Column('telegram_sohbet_id', sa.String(30), nullable=True))
    op.create_table(
        'kanal_baglanti_kodlari',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('kod', sa.String(40), nullable=False, unique=True),
        sa.Column('kullanici_id', sa.Integer(), sa.ForeignKey('kullanicilar.id', ondelete='CASCADE'), nullable=False),
        sa.Column('kanal', sa.String(20), nullable=False),
        sa.Column('son_gecerlilik', sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index('ix_kanal_baglanti_kodlari_kullanici_id', 'kanal_baglanti_kodlari', ['kullanici_id'])
    op.create_table(
        'push_abonelikleri',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('kullanici_id', sa.Integer(), sa.ForeignKey('kullanicilar.id', ondelete='CASCADE'), nullable=False),
        sa.Column('endpoint', sa.String(1000), nullable=False, unique=True),
        sa.Column('p256dh', sa.String(200), nullable=False),
        sa.Column('auth', sa.String(100), nullable=False),
        sa.Column('olusturma', sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index('ix_push_abonelikleri_kullanici_id', 'push_abonelikleri', ['kullanici_id'])


def downgrade() -> None:
    op.drop_index('ix_push_abonelikleri_kullanici_id', table_name='push_abonelikleri')
    op.drop_table('push_abonelikleri')
    op.drop_index('ix_kanal_baglanti_kodlari_kullanici_id', table_name='kanal_baglanti_kodlari')
    op.drop_table('kanal_baglanti_kodlari')
    op.drop_column('kullanicilar', 'telegram_sohbet_id')
