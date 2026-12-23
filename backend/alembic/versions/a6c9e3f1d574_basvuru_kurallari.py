"""Başvuru süresi kuralları ve ikinci komisyon üyesi

- basvurular.ilk_gonderim_gunu eklenir; gönderilmiş başvurularda gönderim gününden doldurulur.
- Süre 20 günden 10 güne iner, "kapanis_ek_gun" ayarı eklenir.
- 2027 yaz dönemi 1 Haziran - 15 Temmuz olur.
- 18 ve 54 numaralı maddelerin açıklaması güncellenir.
- Öğrencinin bekleyen "geç başvuru" istekleri iptal edilir; bu izni artık yalnızca komisyon verir.
Değerler yalnızca eski varsayılandaysa değişir; panelden değiştirilmiş olanlara dokunulmaz.

Revision ID: a6c9e3f1d574
Revises: f5a8b2d3c461
Create Date: 2026-12-23 01:00:00
"""
from alembic import op
import sqlalchemy as sa


revision = 'a6c9e3f1d574'
down_revision = 'f5a8b2d3c461'
branch_labels = None
depends_on = None

# no -> (eski açıklama, yeni açıklama)
ACIKLAMALAR = {
    18: ("Başvuru, herkes için aynı olan başvuru döneminde yapılmış",
         "Başvuru, başvuru döneminde ve staj başlamadan yapılmış"),
    54: ("Onay tarihi yazılmış, yükleme tarihinden sonra değil; yükleme staj başlangıcından en az 20 gün önce",
         "Onay tarihi yazılmış, yükleme tarihinden sonra değil; başvuru staj başlangıcından en az 10 gün önce "
         "(geç başvuru durdurmaz, komisyona işaretlenir)"),
}
DONEM = ("2027-05-24", "2027-06-14"), ("2027-06-01", "2027-07-15")


def _donem(eski: tuple[str, str], yeni: tuple[str, str]) -> None:
    op.get_bind().execute(sa.text(
        "UPDATE donemler SET acilis = CAST(:ya AS date), kapanis = CAST(:yk AS date) "
        "WHERE yil = 2027 AND staj_turu = 'yaz' AND acilis = CAST(:ea AS date) AND kapanis = CAST(:ek AS date)"
    ), {"ea": eski[0], "ek": eski[1], "ya": yeni[0], "yk": yeni[1]})


def _sure(eski: str, yeni: str) -> None:
    op.get_bind().execute(sa.text(
        "UPDATE ayarlar SET deger = CAST(:y AS json) WHERE ad = 'teslim_en_az_gun_once' AND deger::text = :e"
    ), {"e": eski, "y": yeni})


def upgrade() -> None:
    op.add_column("basvurular", sa.Column("ilk_gonderim_gunu", sa.Date(), nullable=True))
    baglanti = op.get_bind()
    baglanti.execute(sa.text(
        "UPDATE basvurular SET ilk_gonderim_gunu = (gonderim_zamani AT TIME ZONE 'UTC' + interval '3 hours')::date "
        "WHERE gonderim_zamani IS NOT NULL"))
    _sure("20", "10")
    baglanti.execute(sa.text(
        "INSERT INTO ayarlar (donem_id, ad, deger, acik) SELECT id, 'kapanis_ek_gun', CAST('1' AS json), true "
        "FROM donemler d WHERE NOT EXISTS (SELECT 1 FROM ayarlar a WHERE a.donem_id = d.id AND a.ad = 'kapanis_ek_gun')"))
    _donem(*DONEM)
    for no, (eski, yeni) in ACIKLAMALAR.items():
        baglanti.execute(sa.text(
            "UPDATE kontrol_maddeleri SET aciklama = :y WHERE no = :n AND aciklama = :e"),
            {"y": yeni, "n": no, "e": eski})
    baglanti.execute(sa.text("UPDATE izinler SET durum = 'iptal' WHERE tur = 'gec_basvuru' AND durum = 'bekliyor'"))
    baglanti.execute(sa.text(
        "UPDATE kullanicilar SET ad_soyad = 'Komisyon Üyesi 1 (deneme)' WHERE ad_soyad = 'Komisyon Başkanı (deneme)'"))


def downgrade() -> None:
    baglanti = op.get_bind()
    baglanti.execute(sa.text(
        "UPDATE kullanicilar SET ad_soyad = 'Komisyon Başkanı (deneme)' WHERE ad_soyad = 'Komisyon Üyesi 1 (deneme)'"))
    for no, (eski, yeni) in ACIKLAMALAR.items():
        baglanti.execute(sa.text(
            "UPDATE kontrol_maddeleri SET aciklama = :e WHERE no = :n AND aciklama = :y"),
            {"y": yeni, "n": no, "e": eski})
    _donem(DONEM[1], DONEM[0])
    baglanti.execute(sa.text("DELETE FROM ayarlar WHERE ad = 'kapanis_ek_gun'"))
    _sure("10", "20")
    op.drop_column("basvurular", "ilk_gonderim_gunu")
