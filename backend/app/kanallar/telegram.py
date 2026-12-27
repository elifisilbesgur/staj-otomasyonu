"""Telegram kanalı. Bot BotFather'dan açılır; anahtarı .env'deki TELEGRAM_BOT_ANAHTARI'ndadır.

Bağlama: kullanıcı sitede "Telegram'ı bağla"ya basar, tek kullanımlık kodlu bağlantıyla (t.me/<bot>?start=<kod>)
bota gider ve "Başlat"a basar. Bot "/start <kod>" mesajını alınca sohbetin numarası hesaba yazılır. Mesajlar
zamanlayıcıyla düzenli alınır (getUpdates); sunucunun dışarıdan erişilebilir olması gerekmez.
Sunucusuz çalışmada (Vercel) zamanlayıcı olmadığı için Telegram mesajları web kancasıyla (setWebhook) gönderir;
kanca ilk "Telegram'ı bağla"da kendiliğinden kurulur. İstek, anahtardan türetilen gizli başlıkla doğrulanır.

Kaynak: core.telegram.org/bots/api (getUpdates, sendMessage), core.telegram.org/bots/features (deep linking).
"""

import hashlib
import hmac
import logging
import secrets
from datetime import timedelta

import httpx
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app import saat
from app.kanallar import Kanal, KanalHatasi, sayfa_adresi
from app.modeller import Bildirim, KanalBaglantiKodu, Kullanici
from app.veritabani import OturumYap
from app.yapilandirma import yapilandirma

gunluk = logging.getLogger("telegram")

KOD_GECERLILIK_DK = 15
ADRES = "https://api.telegram.org/bot{anahtar}/{yontem}"
_son_guncelleme: int | None = None          # getUpdates için bir sonraki numara


def _anahtar() -> str:
    return yapilandirma().telegram_bot_anahtari.get_secret_value()


def ayarli_mi() -> bool:
    ayar = yapilandirma()
    return bool(_anahtar() and ayar.telegram_bot_adi)


def _istek(yontem: str, govde: dict, istemci: httpx.Client | None = None) -> httpx.Response:
    """Anahtar adreste olduğu için hata metni günlüğe yazılmaz; yalnızca türü yazılır."""
    try:
        if istemci:
            return istemci.post(ADRES.format(anahtar=_anahtar(), yontem=yontem), json=govde)
        with httpx.Client(timeout=20) as c:
            return c.post(ADRES.format(anahtar=_anahtar(), yontem=yontem), json=govde)
    except httpx.HTTPError as e:
        raise KanalHatasi(f"Telegram'a ulaşılamadı ({type(e).__name__}).") from None


def mesaj_gonder(sohbet_id: str, metin: str, istemci: httpx.Client | None = None) -> httpx.Response:
    return _istek("sendMessage", {"chat_id": sohbet_id, "text": metin, "disable_web_page_preview": True}, istemci)


def baglanti_kodu(db: Session, kullanici: Kullanici) -> str:
    db.execute(delete(KanalBaglantiKodu).where(KanalBaglantiKodu.kullanici_id == kullanici.id,
                                               KanalBaglantiKodu.kanal == "telegram"))
    kod = secrets.token_urlsafe(24)[:32]
    db.add(KanalBaglantiKodu(kod=kod, kullanici_id=kullanici.id, kanal="telegram",
                             son_gecerlilik=saat.simdi() + timedelta(minutes=KOD_GECERLILIK_DK)))
    return f"https://t.me/{yapilandirma().telegram_bot_adi}?start={kod}"


def _baglan(db: Session, kod: str, sohbet_id: str) -> Kullanici | None:
    kayit = db.scalar(select(KanalBaglantiKodu).where(KanalBaglantiKodu.kod == kod, KanalBaglantiKodu.kanal == "telegram"))
    if kayit is None or kayit.son_gecerlilik < saat.simdi():
        return None
    kullanici = db.get(Kullanici, kayit.kullanici_id)
    db.delete(kayit)
    if kullanici is None or not kullanici.aktif:
        return None
    # Aynı sohbet başka hesaba bağlıysa oradan çözülür
    for eski in db.scalars(select(Kullanici).where(Kullanici.telegram_sohbet_id == sohbet_id)):
        eski.telegram_sohbet_id = None
    kullanici.telegram_sohbet_id = sohbet_id
    return kullanici


def mesaji_isle(db: Session, mesaj: dict, istemci: httpx.Client | None = None) -> None:
    sohbet = mesaj.get("chat") or {}
    if sohbet.get("type") != "private" or "id" not in sohbet:
        return
    sohbet_id = str(sohbet["id"])
    metin = (mesaj.get("text") or "").strip()
    if metin.startswith("/start"):
        kod = metin[len("/start"):].strip()
        kullanici = _baglan(db, kod, sohbet_id) if kod else None
        cevap = ("Bağlandı. Staj bildirimlerin artık buraya da gelecek. Kapatmak için sitedeki Bildirimler sayfasını "
                 "kullan ya da /durdur yaz." if kullanici else
                 "Bağlantı kodu geçersiz ya da süresi dolmuş. Sitedeki Bildirimler sayfasından yeniden \"Telegram'ı bağla\"ya bas.")
    elif metin.startswith("/durdur"):
        for k in db.scalars(select(Kullanici).where(Kullanici.telegram_sohbet_id == sohbet_id)):
            k.telegram_sohbet_id = None
        cevap = "Telegram bildirimleri kapatıldı. Yeniden açmak için sitedeki Bildirimler sayfasını kullan."
    else:
        cevap = "Bu bot yalnızca staj bildirimlerini gönderir. Sorunu sitedeki Soru-cevap bölümünden sorabilirsin."
    db.commit()
    try:
        mesaj_gonder(sohbet_id, cevap, istemci)
    except KanalHatasi:
        pass


def guncellemeleri_isle(oturum_yap=OturumYap, istemci: httpx.Client | None = None) -> int:
    """Zamanlayıcıdan çağrılır: bota gelen mesajları alır ve işler."""
    global _son_guncelleme
    if not ayarli_mi() or yapilandirma().sunucusuz:
        return 0
    govde = {"timeout": 0, "allowed_updates": ["message"]}
    if _son_guncelleme is not None:
        govde["offset"] = _son_guncelleme
    try:
        yanit = _istek("getUpdates", govde, istemci)
    except KanalHatasi as e:
        gunluk.warning("%s", e)
        return 0
    if yanit.status_code != 200:
        gunluk.warning("Telegram getUpdates %s döndü.", yanit.status_code)
        return 0
    sayi = 0
    for guncelleme in yanit.json().get("result", []):
        _son_guncelleme = int(guncelleme["update_id"]) + 1
        if "message" in guncelleme:
            with oturum_yap() as db:
                mesaji_isle(db, guncelleme["message"], istemci)
            sayi += 1
    return sayi


# --- web kancası (sunucusuz çalışma) -------------------------------------------------

KANCA_YOLU = "/api/bildirimler/telegram/web-kancasi"


def kanca_gizlisi() -> str:
    """Telegram'ın her istekte X-Telegram-Bot-Api-Secret-Token başlığında geri gönderdiği değer."""
    return hmac.new(yapilandirma().jwt_gizli_anahtar.encode(), b"telegram-web-kancasi", hashlib.sha256).hexdigest()


def kanca_dogru_mu(baslik: str | None) -> bool:
    return bool(baslik) and hmac.compare_digest(baslik, kanca_gizlisi())


def kancayi_kur(istemci: httpx.Client | None = None) -> bool:
    """Web kancası sitenin adresine kurulu değilse kurar. Getirisi: kanca hazır mı."""
    if not ayarli_mi():
        return False
    adres = yapilandirma().site_adresi.rstrip("/") + KANCA_YOLU
    try:
        bilgi = _istek("getWebhookInfo", {}, istemci)
        if bilgi.status_code == 200 and (bilgi.json().get("result") or {}).get("url") == adres:
            return True
        yanit = _istek("setWebhook", {"url": adres, "secret_token": kanca_gizlisi(),
                                      "allowed_updates": ["message"]}, istemci)
    except KanalHatasi as e:
        gunluk.warning("%s", e)
        return False
    if yanit.status_code != 200:
        gunluk.warning("Telegram setWebhook %s döndü.", yanit.status_code)
        return False
    return True


def guncellemeyi_isle(guncelleme: dict, oturum_yap=OturumYap) -> None:
    """Web kancasına gelen tek güncelleme."""
    if "message" in guncelleme:
        with oturum_yap() as db:
            mesaji_isle(db, guncelleme["message"])


class TelegramKanali(Kanal):
    ad = "telegram"
    metin = "Telegram"
    baglanabilir = True

    def ayarli_mi(self) -> bool:
        return ayarli_mi()

    def hedef_metni(self, db: Session, kullanici: Kullanici) -> str | None:
        return "Bağlı" if kullanici.telegram_sohbet_id else None

    def gonder(self, db: Session, kullanici: Kullanici, bildirim: Bildirim) -> bool:
        if not ayarli_mi() or not kullanici.telegram_sohbet_id:
            return False
        yanit = mesaj_gonder(kullanici.telegram_sohbet_id,
                             f"{bildirim.baslik}\n\n{bildirim.metin}\n\nAyrıntısı: {sayfa_adresi(bildirim)}")
        if yanit.status_code == 200:
            return True
        if yanit.status_code in (400, 403):          # bot engellendi ya da sohbet yok: bağlantı çözülür
            kullanici.telegram_sohbet_id = None
            return False
        raise KanalHatasi(f"Telegram {yanit.status_code} döndü.")
