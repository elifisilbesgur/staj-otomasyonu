"""Üyelik ve roller

- "uye" rolü eklenir: komisyon başkanı ve komisyon üyesi artık ayrı roller.
- Öğrenci numarası kullanıcı adı olduğu için tek olur. Aynı numara birden çok hesapta varsa ilk hesapta kalır,
  diğerlerinde silinir; o öğrenciye ilk girişte yeniden sorulur.
- kullanicilar.aktif (kapatılan hesap giremez) ve kullanicilar.microsoft_oid eklenir.

Revision ID: c8d2f4a6b913
Revises: a6c9e3f1d574
Create Date: 2026-12-23 17:00:00
"""
from alembic import op
import sqlalchemy as sa


revision = 'c8d2f4a6b913'
down_revision = 'a6c9e3f1d574'
branch_labels = None
depends_on = None

BASKAN = ("Komisyon Üyesi 1 (deneme)", "Komisyon Başkanı (deneme)")
UYE = ("Komisyon Üyesi 2 (deneme)", "Komisyon Üyesi (deneme)")


def _ad(eski: str, yeni: str) -> None:
    op.get_bind().execute(sa.text("UPDATE kullanicilar SET ad_soyad = :y WHERE ad_soyad = :e"), {"e": eski, "y": yeni})


def upgrade() -> None:
    # PostgreSQL yeni enum değerini eklendiği işlemin içinde kullandırmaz; bu yüzden ayrı işlemde eklenir.
    with op.get_context().autocommit_block():
        op.execute("ALTER TYPE rol ADD VALUE IF NOT EXISTS 'uye' AFTER 'baskan'")
    op.get_bind().execute(sa.text("UPDATE kullanicilar SET rol = 'uye' WHERE rol = 'baskan' AND ad_soyad = :a"),
                          {"a": UYE[0]})
    _ad(*BASKAN)
    _ad(*UYE)
    op.add_column("kullanicilar", sa.Column("aktif", sa.Boolean(), server_default="true", nullable=False))
    op.add_column("kullanicilar", sa.Column("microsoft_oid", sa.String(36), nullable=True))
    op.create_unique_constraint("kullanicilar_microsoft_oid_key", "kullanicilar", ["microsoft_oid"])
    op.execute("UPDATE kullanicilar SET ogrenci_no = NULL WHERE trim(ogrenci_no) = ''")
    op.execute("UPDATE kullanicilar k SET ogrenci_no = NULL WHERE EXISTS "
               "(SELECT 1 FROM kullanicilar o WHERE o.ogrenci_no = k.ogrenci_no AND o.id < k.id)")
    op.create_unique_constraint("kullanicilar_ogrenci_no_key", "kullanicilar", ["ogrenci_no"])


def downgrade() -> None:
    op.drop_constraint("kullanicilar_ogrenci_no_key", "kullanicilar", type_="unique")
    op.drop_constraint("kullanicilar_microsoft_oid_key", "kullanicilar", type_="unique")
    op.drop_column("kullanicilar", "microsoft_oid")
    op.drop_column("kullanicilar", "aktif")
    _ad(BASKAN[1], BASKAN[0])
    _ad(UYE[1], UYE[0])
    # Enum'dan değer silinemez; tür eski değerlerle yeniden kurulur.
    op.execute("ALTER TYPE rol RENAME TO rol_eski")
    op.execute("CREATE TYPE rol AS ENUM ('ogrenci', 'baskan', 'danisman', 'buro')")
    op.execute("ALTER TABLE kullanicilar ALTER COLUMN rol TYPE rol USING "
               "(CASE WHEN rol::text = 'uye' THEN 'baskan' ELSE rol::text END)::rol")
    op.execute("DROP TYPE rol_eski")
