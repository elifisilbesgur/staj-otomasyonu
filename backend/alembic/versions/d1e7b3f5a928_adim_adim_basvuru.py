"""Adım adım başvuru ve dönem içi staj

- basvuru_formlari: öğrencinin başvuru adımlarında yazdıkları; TC ve IBAN şifreli durur.
- basvurular.isaretli_gunler: dönem içi stajda çalışılan günler.
- 56 numaralı kontrol var olan dönemlere eklenir; EK-1A'yı da kapsayan maddelerin yazısı güncellenir.
  Başkanın açma/kapama seçimlerine dokunulmaz.

Revision ID: d1e7b3f5a928
Revises: c8d2f4a6b913
Create Date: 2026-12-23 19:00:00
"""
from alembic import op
import sqlalchemy as sa


revision = 'd1e7b3f5a928'
down_revision = 'c8d2f4a6b913'
branch_labels = None
depends_on = None

YENI_MADDE, KAYDIRMA = 56, 100
EK1A_MADDELERI = tuple(range(44, 56))
YAZILAR = {
    15: ("Staj pazartesi başlıyor ya da başka gün için hoca onayı var",
         "Staj pazartesi (dönem içinde işaretli ilk gün) başlıyor ya da başka gün için hoca onayı var"),
    27: ("Ücret alan öğrenci EK-2 yüklemiş", "İşyeri ücretin bir kısmını devletten isteyecekse EK-2 yüklenmiş"),
}


def _maddeleri_guncelle(ileri: bool) -> None:
    db = op.get_bind()
    eski, yeni = ("EK-1", "EK-1, EK-1A") if ileri else ("EK-1, EK-1A", "EK-1")
    db.execute(sa.text("UPDATE kontrol_maddeleri SET belge = :y WHERE no BETWEEN :b AND :s AND belge = :e"),
               {"y": yeni, "e": eski, "b": EK1A_MADDELERI[0], "s": EK1A_MADDELERI[-1]})
    for no, (once, sonra) in YAZILAR.items():
        e, y = (once, sonra) if ileri else (sonra, once)
        db.execute(sa.text("UPDATE kontrol_maddeleri SET aciklama = :y WHERE no = :n AND aciklama = :e"),
                   {"y": y, "e": e, "n": no})


def _eklenenleri_kaydir(ilk: int, fark: int) -> None:
    """Komisyonun panelden eklediği maddeler 56'dan başlıyordu; yeni maddeyle çakışmasın diye 156'ya kayar.
    Panel geçmişi maddeyi numarasıyla tuttuğu için o da güncellenir."""
    db = op.get_bind()
    db.execute(sa.text("UPDATE panel_gecmisi SET anahtar = (anahtar::int + :f)::text "
                       "WHERE tur IN ('madde', 'madde_ekle') AND anahtar ~ '^[0-9]+$' AND anahtar::int >= :i"),
               {"f": fark, "i": ilk})
    db.execute(sa.text("UPDATE kontrol_maddeleri SET no = no + :f WHERE no >= :i"), {"f": fark, "i": ilk})


def upgrade() -> None:
    op.create_table(
        "basvuru_formlari",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("ogrenci_id", sa.Integer(), sa.ForeignKey("kullanicilar.id"), nullable=False),
        sa.Column("basvuru_id", sa.Integer(), sa.ForeignKey("basvurular.id", ondelete="CASCADE"), nullable=True),
        sa.Column("bilgiler", sa.JSON(), nullable=False),
        sa.Column("guncelleme", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("basvuru_id"),
    )
    op.create_index("ix_basvuru_formlari_ogrenci_id", "basvuru_formlari", ["ogrenci_id"])
    op.add_column("basvurular", sa.Column("isaretli_gunler", sa.JSON(), nullable=True))
    _maddeleri_guncelle(True)
    _eklenenleri_kaydir(ilk=YENI_MADDE, fark=KAYDIRMA)
    op.get_bind().execute(sa.text(
        "INSERT INTO kontrol_maddeleri (donem_id, no, belge, aciklama, karar_veren, sorun_olursa, sabit, acik) "
        "SELECT d.id, 56, 'EK-1, EK-1A, EK-2', "
        "'Formdaki bilgiler, öğrencinin başvuru adımlarında yazdıklarıyla aynı', 'Kod', 'hocaya_duser', false, true "
        "FROM donemler d WHERE EXISTS (SELECT 1 FROM kontrol_maddeleri k WHERE k.donem_id = d.id)"))


def downgrade() -> None:
    op.execute("DELETE FROM kontrol_sonuclari WHERE madde_no = 56")
    op.execute("DELETE FROM kontrol_maddeleri WHERE no = 56")
    _eklenenleri_kaydir(ilk=YENI_MADDE + KAYDIRMA, fark=-KAYDIRMA)
    _maddeleri_guncelle(False)
    op.drop_column("basvurular", "isaretli_gunler")
    op.drop_table("basvuru_formlari")
