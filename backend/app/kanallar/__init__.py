"""Bildirimlerin dış kanalları. Her kanal aynı küçük arayüzü uygular (Kanal); app.bildirimler hangisinin ne
olduğunu bilmeden gönderir. Yeni kanal eklemek için sınıfı yazıp HEPSI listesine eklemek yeterli.

Kanal ayarları (sunucu, anahtar) .env'den okunur, koda yazılmaz. Ayarı olmayan kanal "hazır değil" görünür ve
gönderim kaydı "gonderilmedi" olarak kapanır.
"""

from sqlalchemy.orm import Session

from app.modeller import Bildirim, Kullanici
from app.yapilandirma import yapilandirma


class KanalHatasi(RuntimeError):
    """Gönderim şimdilik olmadı; yeniden denenir."""


class Kanal:
    ad = ""
    metin = ""
    # Kullanıcı ayar yapmadıysa açık mı
    varsayilan = True
    # Kullanıcının hesabını bağlaması gerekiyor mu (Telegram, telefon)
    baglanabilir = False

    def ayarli_mi(self) -> bool:
        raise NotImplementedError

    def hedef_metni(self, db: Session, kullanici: Kullanici) -> str | None:
        """Ekranda "nereye gider" diye yazılan; bağlı değilse None."""
        raise NotImplementedError

    def gonder(self, db: Session, kullanici: Kullanici, bildirim: Bildirim) -> bool:
        """Gittiyse True; bilerek gönderilmediyse (uydurma adres, ayar ya da bağlantı yok) False.
        Geçici bir sorunda KanalHatasi."""
        raise NotImplementedError


def sayfa_adresi(bildirim: Bildirim) -> str:
    return yapilandirma().site_adresi.rstrip("/") + (bildirim.adres or "/bildirimler")


from app.kanallar.eposta import EpostaKanali  # noqa: E402

HEPSI: list[Kanal] = [EpostaKanali()]


def bul(ad: str) -> Kanal | None:
    return next((k for k in HEPSI if k.ad == ad), None)
