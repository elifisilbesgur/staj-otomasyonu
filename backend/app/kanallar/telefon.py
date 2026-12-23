"""Telefon ve bilgisayar bildirimi (PWA, Web Push). Kullanıcı sitede "Bu cihazda aç"a basınca tarayıcı izin
ister; abonelik kaydedilir. Bildirim, VAPID anahtarıyla imzalanıp tarayıcının push servisine gönderilir.

iPhone ve iPad'de yalnızca site ana ekrana eklenip oradan açılınca çalışır (iOS 16.4 ve sonrası).
Anahtar çifti: python -m app.vapid_uret ; .env'de VAPID_GIZLI_ANAHTAR, VAPID_ACIK_ANAHTAR, VAPID_ILETISIM.
"""

import json
import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import saat
from app.kanallar import Kanal, KanalHatasi
from app.modeller import Bildirim, Kullanici, PushAboneligi
from app.yapilandirma import yapilandirma

gunluk = logging.getLogger("telefon")


def ayarli_mi() -> bool:
    ayar = yapilandirma()
    return bool(ayar.vapid_gizli_anahtar.get_secret_value() and ayar.vapid_acik_anahtar and ayar.vapid_iletisim)


def abone_et(db: Session, kullanici: Kullanici, endpoint: str, p256dh: str, auth: str) -> None:
    kayit = db.scalar(select(PushAboneligi).where(PushAboneligi.endpoint == endpoint))
    if kayit is None:
        db.add(PushAboneligi(kullanici_id=kullanici.id, endpoint=endpoint, p256dh=p256dh, auth=auth,
                             olusturma=saat.simdi()))
    else:                                        # aynı tarayıcıda başka hesapla girildiyse yeni hesaba geçer
        kayit.kullanici_id, kayit.p256dh, kayit.auth = kullanici.id, p256dh, auth


def abonelikten_cik(db: Session, kullanici: Kullanici, endpoint: str) -> None:
    kayit = db.scalar(select(PushAboneligi).where(PushAboneligi.endpoint == endpoint,
                                                  PushAboneligi.kullanici_id == kullanici.id))
    if kayit:
        db.delete(kayit)


def _gonder(abonelik: PushAboneligi, veri: dict):
    """Testlerde değiştirilir."""
    from pywebpush import webpush

    ayar = yapilandirma()
    return webpush({"endpoint": abonelik.endpoint, "keys": {"p256dh": abonelik.p256dh, "auth": abonelik.auth}},
                   json.dumps(veri, ensure_ascii=False), vapid_private_key=ayar.vapid_gizli_anahtar.get_secret_value(),
                   vapid_claims={"sub": ayar.vapid_iletisim}, ttl=24 * 3600, timeout=20)


class TelefonKanali(Kanal):
    ad = "telefon"
    metin = "Telefon ya da bilgisayar bildirimi"
    baglanabilir = True

    def ayarli_mi(self) -> bool:
        return ayarli_mi()

    def hedef_metni(self, db: Session, kullanici: Kullanici) -> str | None:
        sayi = len(db.scalars(select(PushAboneligi.id).where(PushAboneligi.kullanici_id == kullanici.id)).all())
        return f"{sayi} cihazda açık" if sayi else None

    def gonder(self, db: Session, kullanici: Kullanici, bildirim: Bildirim) -> bool:
        if not ayarli_mi():
            return False
        from pywebpush import WebPushException

        abonelikler = db.scalars(select(PushAboneligi).where(PushAboneligi.kullanici_id == kullanici.id)).all()
        veri = {"baslik": bildirim.baslik, "metin": bildirim.metin, "adres": bildirim.adres or "/bildirimler"}
        giden, gecici_hata = 0, False
        for abonelik in abonelikler:
            try:
                _gonder(abonelik, veri)
                giden += 1
            except WebPushException as e:
                kod = getattr(e.response, "status_code", None)
                if kod in (404, 410):                # tarayıcı aboneliği bıraktı
                    db.delete(abonelik)
                else:
                    gunluk.warning("Push gönderilemedi (%s).", kod)
                    gecici_hata = True
        if giden == 0 and gecici_hata:
            raise KanalHatasi("Push servisi şimdilik cevap vermedi.")
        return giden > 0
