"""Staj tarihleri: gün sayısı ve pazartesi dışı başlangıcın gerekçesi

- basvurular.gun_sayisi: öğrencinin yazdığı iş günü sayısı.
- basvurular.baslangic_gerekcesi: eski izin isteğinde yazılan açıklama buraya taşınır. İzin isteği artık
  yok; bekleyenler iptal edilir. Açıklaması yazılmamış başvuruda öğrenci gerekçeyi yazar.
- 15 numaralı kontrolün yazısı güncellenir.
"Yarım günleri say" ayarını başlangıç verisi ekler (kapalı).

Revision ID: e5b8c2d7f491
Revises: d1e7b3f5a928
Create Date: 2026-12-23 21:00:00
"""
from alembic import op
import sqlalchemy as sa


revision = 'e5b8c2d7f491'
down_revision = 'd1e7b3f5a928'
branch_labels = None
depends_on = None

ESKI = "Staj pazartesi (dönem içinde işaretli ilk gün) başlıyor ya da başka gün için hoca onayı var"
YENI = "Staj pazartesi (dönem içinde işaretli ilk gün) başlıyor ya da başka gün için gerekçe yazılmış"
ACIKLAMASIZ = "Staj, kuraldaki başlangıç gününden başka bir günde başlıyor."


def _maddeyi_yaz(eski: str, yeni: str) -> None:
    op.get_bind().execute(sa.text("UPDATE kontrol_maddeleri SET aciklama = :y WHERE no = 15 AND aciklama = :e"),
                          {"y": yeni, "e": eski})


def upgrade() -> None:
    op.add_column("basvurular", sa.Column("gun_sayisi", sa.Integer(), server_default="20", nullable=False))
    op.add_column("basvurular", sa.Column("baslangic_gerekcesi", sa.Text(), nullable=True))
    db = op.get_bind()
    # İzin verilmiş başvuruda açıklama yoksa komisyonun izni gerekçe yerine geçer; yeniden yazması istenmez.
    db.execute(sa.text("""
        UPDATE basvurular b SET baslangic_gerekcesi = CASE
            WHEN i.aciklama IS NOT NULL AND i.aciklama <> :bos THEN i.aciklama
            WHEN i.durum = 'onaylandi' THEN 'Komisyon bu başlangıç gününe izin verdi.' END
        FROM izinler i WHERE i.id = (
            SELECT max(id) FROM izinler WHERE basvuru_id = b.id AND tur = 'farkli_gun' AND istenen_gun = b.baslangic
            AND durum IN ('bekliyor', 'onaylandi'))
    """), {"bos": ACIKLAMASIZ})
    db.execute(sa.text("UPDATE izinler SET durum = 'iptal' WHERE tur = 'farkli_gun' AND durum = 'bekliyor'"))
    _maddeyi_yaz(ESKI, YENI)


def downgrade() -> None:
    _maddeyi_yaz(YENI, ESKI)
    op.drop_column("basvurular", "baslangic_gerekcesi")
    op.drop_column("basvurular", "gun_sayisi")
