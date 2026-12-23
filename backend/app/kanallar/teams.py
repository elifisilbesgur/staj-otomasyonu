"""Microsoft Teams: komisyonun ortak kanalına mesaj. Kişiye değil kanala gider; yalnızca komisyon konusundaki
bildirimler (yeni başvuru, talep, liste hatırlatması, yeni soru) için.

Office 365 bağlayıcıları kapatıldığı için Teams'in Workflows uygulamasındaki "Webhook isteği alındığında bir
kanala gönder" şablonu kullanılır; şablonun verdiği adres .env'de TEAMS_WEBHOOK_ADRESI'ndedir. Mesaj Adaptive
Card olarak gider.
"""

import httpx
from sqlalchemy.orm import Session

from app.kanallar import Kanal, KanalHatasi, sayfa_adresi
from app.modeller import Bildirim, Kullanici
from app.yapilandirma import yapilandirma


def _adres() -> str:
    return yapilandirma().teams_webhook_adresi.get_secret_value()


def kart(bildirim: Bildirim) -> dict:
    return {
        "type": "message",
        "attachments": [{
            "contentType": "application/vnd.microsoft.card.adaptive",
            "contentUrl": None,
            "content": {
                "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
                "type": "AdaptiveCard", "version": "1.4",
                "body": [
                    {"type": "TextBlock", "text": bildirim.baslik, "weight": "Bolder", "size": "Medium", "wrap": True},
                    {"type": "TextBlock", "text": bildirim.metin, "wrap": True},
                ],
                "actions": [{"type": "Action.OpenUrl", "title": "Sitede aç", "url": sayfa_adresi(bildirim)}],
            },
        }],
    }


class TeamsKanali(Kanal):
    ad = "teams"
    metin = "Microsoft Teams (komisyon kanalı)"
    ortak = True

    def ayarli_mi(self) -> bool:
        return bool(_adres())

    def hedef_metni(self, db: Session, kullanici: Kullanici) -> str | None:
        return "Komisyonun Teams kanalı" if self.ayarli_mi() else None

    def gonder(self, db: Session, kullanici: Kullanici, bildirim: Bildirim) -> bool:
        if not self.ayarli_mi():
            return False
        try:
            with httpx.Client(timeout=20) as c:
                yanit = c.post(_adres(), json=kart(bildirim))
        except httpx.HTTPError as e:
            raise KanalHatasi(f"Teams'e ulaşılamadı ({type(e).__name__}).") from None
        if yanit.status_code in (200, 202):
            return True
        if yanit.status_code in (400, 401, 403, 404):
            return False                             # adres yanlış ya da akış kapatıldı; yeniden denenmez
        raise KanalHatasi(f"Teams {yanit.status_code} döndü.")
