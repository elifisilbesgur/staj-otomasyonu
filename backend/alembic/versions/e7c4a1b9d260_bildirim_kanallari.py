"""Bildirim kanalları: konu, sayfa adresi, kanal başına gönderim kaydı ve kullanıcının bildirim ayarları

- bildirimler: kategori, adres, dagitim; eposta_durumu yerine bildirim_gonderimleri tablosu
- kullanicilar.bildirim_ayarlari

Revision ID: e7c4a1b9d260
Revises: d3b7f0a5c918
Create Date: 2026-12-24 01:00:00
"""
from alembic import op
import sqlalchemy as sa


revision = 'e7c4a1b9d260'
down_revision = 'd3b7f0a5c918'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('kullanicilar', sa.Column('bildirim_ayarlari', sa.JSON(), server_default=sa.text("'{}'"), nullable=False))
    op.add_column('bildirimler', sa.Column('kategori', sa.String(length=20), server_default='durum', nullable=False))
    op.add_column('bildirimler', sa.Column('adres', sa.String(length=200), nullable=True))
    op.add_column('bildirimler', sa.Column('dagitim', sa.DateTime(timezone=True), nullable=True))
    op.create_index(op.f('ix_bildirimler_dagitim'), 'bildirimler', ['dagitim'], unique=False)
    op.create_table(
        'bildirim_gonderimleri',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('bildirim_id', sa.Integer(), nullable=False),
        sa.Column('kanal', sa.String(length=20), nullable=False),
        sa.Column('durum', sa.String(length=20), nullable=False),
        sa.Column('deneme', sa.Integer(), server_default='0', nullable=False),
        sa.Column('sonraki_deneme', sa.DateTime(timezone=True), nullable=True),
        sa.Column('hata', sa.String(length=200), nullable=True),
        sa.ForeignKeyConstraint(['bildirim_id'], ['bildirimler.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_bildirim_gonderimleri_bildirim_id'), 'bildirim_gonderimleri', ['bildirim_id'], unique=False)
    op.create_index(op.f('ix_bildirim_gonderimleri_durum'), 'bildirim_gonderimleri', ['durum'], unique=False)
    # Eski e-posta durumları gönderim kaydına taşınır; bekleyenler yeni sırada gönderilir.
    op.execute(
        "INSERT INTO bildirim_gonderimleri (bildirim_id, kanal, durum, deneme) "
        "SELECT id, 'eposta', eposta_durumu, 1 FROM bildirimler WHERE eposta_durumu <> 'bekliyor'")
    op.execute("UPDATE bildirimler SET dagitim = zaman WHERE eposta_durumu <> 'bekliyor'")
    op.drop_index('ix_bildirimler_eposta_durumu', table_name='bildirimler')
    op.drop_column('bildirimler', 'eposta_durumu')


def downgrade() -> None:
    op.add_column('bildirimler', sa.Column('eposta_durumu', sa.String(length=20), server_default='bekliyor', nullable=False))
    op.execute(
        "UPDATE bildirimler b SET eposta_durumu = g.durum FROM bildirim_gonderimleri g "
        "WHERE g.bildirim_id = b.id AND g.kanal = 'eposta'")
    op.alter_column('bildirimler', 'eposta_durumu', server_default=None)
    op.create_index('ix_bildirimler_eposta_durumu', 'bildirimler', ['eposta_durumu'], unique=False)
    op.drop_index(op.f('ix_bildirim_gonderimleri_durum'), table_name='bildirim_gonderimleri')
    op.drop_index(op.f('ix_bildirim_gonderimleri_bildirim_id'), table_name='bildirim_gonderimleri')
    op.drop_table('bildirim_gonderimleri')
    op.drop_index(op.f('ix_bildirimler_dagitim'), table_name='bildirimler')
    op.drop_column('bildirimler', 'dagitim')
    op.drop_column('bildirimler', 'adres')
    op.drop_column('bildirimler', 'kategori')
    op.drop_column('kullanicilar', 'bildirim_ayarlari')
