"""Bildirim uçları: herkes yalnızca kendi bildirimlerini ve ayarlarını görür.

- GET  /api/bildirimler?once=<id>: en yeniden eskiye, sayfa sayfa
- GET  /api/bildirimler/sayi: okunmamış sayısı (üst çubuktaki zil sık sorar)
- POST /api/bildirimler/okundu
- GET/PUT /api/bildirimler/ayarlar: hangi kanaldan, hangi konularda
- POST /api/bildirimler/telegram/bagla, DELETE /api/bildirimler/telegram
- POST /api/bildirimler/telegram/web-kancasi: yalnızca sunucusuz çalışmada, Telegram'ın kendisi çağırır
- GET /api/bildirimler/telefon/anahtar, POST /api/bildirimler/telefon, POST /api/bildirimler/telefon/sil
"""

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app import bildirimler
from app.kanallar import telefon, telegram
from app.giris import gecerli_kullanici
from app.modeller import Kullanici
from app.veritabani import db_oturumu
from app.yapilandirma import yapilandirma

router = APIRouter(prefix="/api/bildirimler")


@router.get("")
def bildirimlerim(once: int | None = None, kullanici: Kullanici = Depends(gecerli_kullanici),
                  db: Session = Depends(db_oturumu)) -> dict:
    return bildirimler.son_bildirimler(db, kullanici, once)


@router.get("/sayi")
def sayi(kullanici: Kullanici = Depends(gecerli_kullanici), db: Session = Depends(db_oturumu)) -> dict:
    return {"okunmamis": bildirimler.okunmamis_sayisi(db, kullanici)}


class OkunduIstegi(BaseModel):
    en_son_id: int


@router.post("/okundu")
def okundu(istek: OkunduIstegi, kullanici: Kullanici = Depends(gecerli_kullanici),
           db: Session = Depends(db_oturumu)) -> dict:
    bildirimler.okundu_isaretle(db, kullanici, istek.en_son_id)
    db.commit()
    return bildirimler.son_bildirimler(db, kullanici)


@router.get("/ayarlar")
def ayarlar(kullanici: Kullanici = Depends(gecerli_kullanici), db: Session = Depends(db_oturumu)) -> dict:
    return bildirimler.ayarlari_gorunum(db, kullanici)


class AyarIstegi(BaseModel):
    kanallar: dict[str, bool] = {}
    kategoriler: dict[str, bool] = {}


@router.put("/ayarlar")
def ayarlari_kaydet(istek: AyarIstegi, kullanici: Kullanici = Depends(gecerli_kullanici),
                    db: Session = Depends(db_oturumu)) -> dict:
    bildirimler.ayarlari_kaydet(db, kullanici, istek.kanallar, istek.kategoriler)
    db.commit()
    return bildirimler.ayarlari_gorunum(db, kullanici)


# --- Telegram ve telefon bildirimini bağlama --------------------------------------------------------


@router.post("/telegram/bagla")
def telegram_bagla(kullanici: Kullanici = Depends(gecerli_kullanici), db: Session = Depends(db_oturumu)) -> dict:
    """Tek kullanımlık bağlantı: kullanıcı bunu açıp botta "Başlat"a basınca hesabına bağlanır."""
    if not telegram.ayarli_mi():
        raise HTTPException(409, {"mesaj": "Telegram bildirimi sistemde henüz kurulmadı."})
    if yapilandirma().sunucusuz and not telegram.kancayi_kur():
        raise HTTPException(503, {"mesaj": "Telegram'a şu an ulaşılamadı. Biraz sonra yeniden dene."})
    adres = telegram.baglanti_kodu(db, kullanici)
    db.commit()
    return {"adres": adres, "gecerlilik_dk": telegram.KOD_GECERLILIK_DK}


@router.post(telegram.KANCA_YOLU.removeprefix("/api/bildirimler"), include_in_schema=False)
async def telegram_web_kancasi(
    istek: Request, gizli: str | None = Header(None, alias="X-Telegram-Bot-Api-Secret-Token"),
) -> dict:
    if not yapilandirma().sunucusuz or not telegram.kanca_dogru_mu(gizli):
        raise HTTPException(404)
    await run_in_threadpool(telegram.guncellemeyi_isle, await istek.json())
    return {"tamam": True}


@router.delete("/telegram")
def telegram_coz(kullanici: Kullanici = Depends(gecerli_kullanici), db: Session = Depends(db_oturumu)) -> dict:
    kullanici.telegram_sohbet_id = None
    db.commit()
    return bildirimler.ayarlari_gorunum(db, kullanici)


@router.get("/telefon/anahtar")
def telefon_anahtari(_: Kullanici = Depends(gecerli_kullanici)) -> dict:
    """Tarayıcının aboneliği açarken kullandığı açık VAPID anahtarı; kanal kurulmadıysa null."""
    return {"acik_anahtar": yapilandirma().vapid_acik_anahtar if telefon.ayarli_mi() else None}


class AbonelikAnahtarlari(BaseModel):
    p256dh: str = Field(max_length=200)
    auth: str = Field(max_length=100)


class Abonelik(BaseModel):
    endpoint: str = Field(max_length=1000, pattern=r"^https://")
    keys: AbonelikAnahtarlari


@router.post("/telefon")
def telefon_abone(abonelik: Abonelik, kullanici: Kullanici = Depends(gecerli_kullanici),
                  db: Session = Depends(db_oturumu)) -> dict:
    if not telefon.ayarli_mi():
        raise HTTPException(409, {"mesaj": "Telefon bildirimi sistemde henüz kurulmadı."})
    telefon.abone_et(db, kullanici, abonelik.endpoint, abonelik.keys.p256dh, abonelik.keys.auth)
    db.commit()
    return bildirimler.ayarlari_gorunum(db, kullanici)


class AbonelikSil(BaseModel):
    endpoint: str = Field(max_length=1000)


@router.post("/telefon/sil")
def telefon_sil(istek: AbonelikSil, kullanici: Kullanici = Depends(gecerli_kullanici),
                db: Session = Depends(db_oturumu)) -> dict:
    telefon.abonelikten_cik(db, kullanici, istek.endpoint)
    db.commit()
    return bildirimler.ayarlari_gorunum(db, kullanici)
