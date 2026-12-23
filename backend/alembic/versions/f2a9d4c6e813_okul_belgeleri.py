"""Dönem içi stajda okul belgeleri

- 57 (ders programı ve transkript) ve 58 (ders günüyle çakışma) numaralı kontroller var olan dönemlere
  eklenir. Komisyonun panelden eklediği maddeler 57'den başlıyordu; numaraları 100 artar.
- Öğrencinin durumu ve ders günleri başvuru formunun JSON alanında durur, sütun eklenmez.

Revision ID: f2a9d4c6e813
Revises: e5b8c2d7f491
Create Date: 2026-12-23 23:00:00
"""
from alembic import op
import sqlalchemy as sa


revision = 'f2a9d4c6e813'
down_revision = 'e5b8c2d7f491'
branch_labels = None
depends_on = None

ILK, KAYDIRMA = 57, 100
MADDELER = [
    (57, "Okul belgeleri", "Dönem içi stajda transkript, dersi devam edende ders programı da yüklenmiş", "mesaj"),
    (58, "Ders programı", "Dönem içi stajın günleri ders günleriyle çakışmıyor", "hocaya_duser"),
]


def _eklenenleri_kaydir(ilk: int, fark: int) -> None:
    """Panel geçmişi maddeyi numarasıyla tuttuğu için o da güncellenir."""
    db = op.get_bind()
    db.execute(sa.text("UPDATE panel_gecmisi SET anahtar = (anahtar::int + :f)::text "
                       "WHERE tur IN ('madde', 'madde_ekle') AND anahtar ~ '^[0-9]+$' AND anahtar::int >= :i"),
               {"f": fark, "i": ilk})
    # Numara dönem içinde tek olduğundan önce boş bir aralığa, sonra yerine taşınır.
    db.execute(sa.text("UPDATE kontrol_maddeleri SET no = -(no + :f) WHERE no >= :i"), {"f": fark, "i": ilk})
    db.execute(sa.text("UPDATE kontrol_maddeleri SET no = -no WHERE no < 0"))


def upgrade() -> None:
    _eklenenleri_kaydir(ILK, KAYDIRMA)
    for no, belge, aciklama, sorun in MADDELER:
        op.get_bind().execute(sa.text(
            "INSERT INTO kontrol_maddeleri (donem_id, no, belge, aciklama, karar_veren, sorun_olursa, sabit, acik) "
            "SELECT d.id, :n, :b, :a, 'Kod', :s, false, true FROM donemler d "
            "WHERE EXISTS (SELECT 1 FROM kontrol_maddeleri k WHERE k.donem_id = d.id)"),
            {"n": no, "b": belge, "a": aciklama, "s": sorun})


def downgrade() -> None:
    op.execute("DELETE FROM kontrol_sonuclari WHERE madde_no IN (57, 58)")
    op.execute("DELETE FROM kontrol_maddeleri WHERE no IN (57, 58)")
    _eklenenleri_kaydir(ILK + KAYDIRMA, -KAYDIRMA)
