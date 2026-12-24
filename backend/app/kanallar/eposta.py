"""E-posta kanalı (app.eposta ile gönderir)."""

from sqlalchemy.orm import Session

from app import eposta
from app.kanallar import Kanal, KanalHatasi, sayfa_adresi
from app.modeller import Bildirim, Kullanici


class EpostaKanali(Kanal):
    ad = "eposta"
    metin = "E-posta"

    def ayarli_mi(self) -> bool:
        return eposta.ayarli_mi()

    def hedef_metni(self, db: Session, kullanici: Kullanici) -> str | None:
        return kullanici.eposta

    def gonder(self, db: Session, kullanici: Kullanici, bildirim: Bildirim) -> bool:
        if not eposta.ayarli_mi():
            return False
        try:
            return eposta.gonder(kullanici.eposta, f"Staj: {bildirim.baslik}",
                                 f"{bildirim.metin}\n\nAyrıntısı: {sayfa_adresi(bildirim)}\n\n"
                                 "Hangi bildirimlerin e-postayla geleceğini sitedeki Bildirimler sayfasından seçebilirsin.")
        except eposta.EpostaHatasi as e:
            raise KanalHatasi(str(e)) from None
