"""Öğrenci hesabının kuralları: numara, e-posta ve ad soyad. Üyelik, ilk giriş ve başkanın düzeltmesi
aynı kuralları kullanır."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import saat
from app.ek1_bicim import ogrenci_no_sorunu
from app.modeller import Kullanici
from app.yapilandirma import yapilandirma

NUMARA_ALINMIS = ("Bu öğrenci numarasıyla açılmış bir hesap var. Hesap seninse giriş yap; "
                  "değilse komisyon başkanına başvur.")


class HesapHatasi(ValueError):
    """Bilgi kurala uymuyor. durum: HTTP kodu."""

    def __init__(self, mesaj: str, durum: int = 422):
        super().__init__(mesaj)
        self.durum = durum


def numara_denetle(ogrenci_no: str) -> str:
    numara = ogrenci_no.strip()
    sorun = ogrenci_no_sorunu(numara, saat.bugun().year)
    if sorun:
        raise HesapHatasi(f"Öğrenci numarası {sorun}.")
    return numara


def eposta_numarasi(eposta: str) -> str | None:
    """Okulun verdiği öğrenci adresi numara@ogr.balikesir.edu.tr biçimindedir; adresteki numarayı döndürür.
    Başka alan adlarında None."""
    ad, _, alan = eposta.rpartition("@")
    return ad if alan in yapilandirma().numarali_alan_adlari_kumesi else None


def eposta_numarayla_uyumlu(eposta: str, ogrenci_no: str) -> None:
    """Kimse başkasının numarasıyla hesap açamasın diye: okul adresi numaranın sahibini kanıtlar."""
    adresteki = eposta_numarasi(eposta)
    if adresteki is not None and adresteki != ogrenci_no:
        raise HesapHatasi("Öğrenci numaran ile okul e-postandaki numara aynı olmalı.")


def numara_bos_mu(db: Session, ogrenci_no: str, haric_id: int | None = None) -> None:
    sahibi = db.scalar(select(Kullanici.id).where(Kullanici.ogrenci_no == ogrenci_no))
    if sahibi is not None and sahibi != haric_id:
        raise HesapHatasi(NUMARA_ALINMIS, 409)
