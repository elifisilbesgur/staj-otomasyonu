"""Uygulamanın giriş noktası. Uç noktalar /api altında; belgesi /docs adresinde."""

import hmac
import logging
from contextlib import asynccontextmanager
from datetime import date

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import bildirimler, hesaplar, okuma_isi, saat
from app.basvuru_api import router as basvuru_router
from app.bildirim_api import router as bildirim_router
from app.form_api import router as form_router
from app.giris import gecerli_kullanici, rol_gerekli, router as giris_router
from app.hesap_api import router as hesap_router
from app.hoca_api import ROL_METINLERI, router as hoca_router
from app.portal_api import router as portal_router
from app.soru_cevap_api import router as soru_cevap_router
from app.sohbet_api import router as sohbet_router
from app.imza_kontrolu_api import router as imza_kontrolu_router
from app.staj_sonu_api import router as staj_sonu_router
from app.talep_api import router as talep_router
from app.toplu_api import router as toplu_router
from app.panel_api import router as panel_router
from app.microsoft_giris import router as microsoft_router
from app.modeller import KOMISYON, Donem, Kullanici, Rol
from app.veritabani import db_oturumu
from app.yapilandirma import yapilandirma



@asynccontextmanager
async def omur(_: FastAPI):
    # Arka plan okuma: yarım kalan işleri kurtarır, kuyruğa düzenli bakar (testlerde kapalı).
    okuma_isi.zamanlayiciyi_baslat()
    yield
    okuma_isi.zamanlayiciyi_durdur()


app = FastAPI(title="Staj otomasyonu", lifespan=omur)


@app.middleware("http")
async def sunucusuz_bildirim(istek: Request, sonraki):
    """Sunucusuz çalışmada bildirimleri gönderen zamanlayıcı yok: veri değiştiren her istekten sonra
    sıradaki bildirimler (e-posta, Telegram, telefon, Teams) gönderilir."""
    cevap = await sonraki(istek)
    if yapilandirma().sunucusuz and istek.method in ("POST", "PUT", "PATCH", "DELETE"):
        try:
            await run_in_threadpool(bildirimler.gonder)
        except Exception:                       # bildirim gidemezse istek yine başarılı sayılır
            logging.getLogger("bildirim").exception("Bildirimler gönderilemedi")
    return cevap


@app.get("/api/is/gunluk", include_in_schema=False)
def gunluk_is(authorization: str | None = Header(None)) -> dict:
    """Vercel Cron günde bir kez çağırır (Authorization: Bearer <CRON_SECRET>)."""
    gizli = yapilandirma().cron_secret.get_secret_value()
    if not yapilandirma().sunucusuz or not gizli or not hmac.compare_digest(authorization or "", f"Bearer {gizli}"):
        raise HTTPException(404)
    return okuma_isi.gunluk_tur()


app.include_router(giris_router)
app.include_router(basvuru_router)
app.include_router(form_router)
app.include_router(bildirim_router)
app.include_router(hoca_router)
app.include_router(toplu_router)
app.include_router(talep_router)
app.include_router(staj_sonu_router)
app.include_router(panel_router)
app.include_router(hesap_router)
app.include_router(microsoft_router)
app.include_router(portal_router)
app.include_router(soru_cevap_router)
app.include_router(sohbet_router)
app.include_router(imza_kontrolu_router)


@app.get("/api/saglik")
def saglik() -> dict:
    return {"durum": "çalışıyor", "ortam": yapilandirma().ortam, "bugun": saat.bugun().isoformat()}


def _kullanici_bilgisi(k: Kullanici) -> dict:
    return {
        "eposta": k.eposta,
        "ad_soyad": k.ad_soyad,
        "ogrenci_no": k.ogrenci_no,
        "telefon": k.telefon,
        "rol": k.rol.value,
        "rol_metni": ROL_METINLERI[k.rol],
        "profil_eksik": k.profil_eksik,
    }


@app.get("/api/ben")
def ben(kullanici: Kullanici = Depends(gecerli_kullanici)) -> dict:
    return _kullanici_bilgisi(kullanici)


class ProfilIstegi(BaseModel):
    ad_soyad: str = Field(min_length=1, max_length=200)
    ogrenci_no: str = Field(min_length=1, max_length=20)
    telefon: str = Field(min_length=1, max_length=20)


@app.put("/api/ben/profil")
def profil_doldur(
    istek: ProfilIstegi,
    kullanici: Kullanici = Depends(rol_gerekli(Rol.ogrenci)),
    db: Session = Depends(db_oturumu),
) -> dict:
    """İlk girişte öğrenciye ad soyad, öğrenci no ve telefon sorulur.

    Ad soyad ve öğrenci no ilk girişten sonra kilitlenir; düzeltmeyi komisyon başkanı yapar.
    Telefon /api/ben/telefon ile her zaman değişir.
    """
    if not kullanici.profil_eksik:
        raise HTTPException(
            409,
            "Ad soyad ve öğrenci numarası kilitli; düzeltme için komisyon başkanına başvurun. "
            "Telefonunuzu değiştirebilirsiniz.",
        )
    degerler = {k: v.strip() for k, v in istek.model_dump().items()}
    if not all(degerler.values()):
        raise HTTPException(422, "Bütün alanları doldurun.")
    try:
        degerler["ogrenci_no"] = hesaplar.numara_denetle(degerler["ogrenci_no"])
        hesaplar.eposta_numarayla_uyumlu(kullanici.eposta, degerler["ogrenci_no"])
        hesaplar.numara_bos_mu(db, degerler["ogrenci_no"], haric_id=kullanici.id)
    except hesaplar.HesapHatasi as e:
        raise HTTPException(e.durum, str(e)) from None
    kullanici = db.merge(kullanici)
    kullanici.ad_soyad = degerler["ad_soyad"]
    kullanici.ogrenci_no = degerler["ogrenci_no"]
    kullanici.telefon = degerler["telefon"]
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, hesaplar.NUMARA_ALINMIS) from None
    return _kullanici_bilgisi(kullanici)


class TelefonIstegi(BaseModel):
    telefon: str = Field(min_length=1, max_length=20)


@app.put("/api/ben/telefon")
def telefon_degistir(
    istek: TelefonIstegi,
    kullanici: Kullanici = Depends(rol_gerekli(Rol.ogrenci)),
    db: Session = Depends(db_oturumu),
) -> dict:
    """Öğrenci telefonunu her zaman değiştirebilir."""
    telefon = istek.telefon.strip()
    if not telefon:
        raise HTTPException(422, "Telefon numarasını yazın.")
    kullanici.telefon = telefon
    db.commit()
    return _kullanici_bilgisi(kullanici)


@app.get("/api/yonetim/donemler")
def donemler(
    _: Kullanici = Depends(rol_gerekli(*KOMISYON)),
    db: Session = Depends(db_oturumu),
) -> list[dict]:
    """Yönetim paneli 4. aşamada gelecek; şimdilik yalnızca komisyonun girebildiğini gösterir."""
    return [
        {"yil": d.yil, "staj_turu": d.staj_turu.value, "acilis": d.acilis, "kapanis": d.kapanis}
        for d in db.scalars(select(Donem).order_by(Donem.yil))
    ]


# --- Yalnızca geliştirme: sistemin "bugün"ünü ayarlama ----------------------


class BugunIstegi(BaseModel):
    bugun: date | None


@app.put("/api/gelistirme/bugun")
def bugunu_ayarla(istek: BugunIstegi) -> dict:
    if not yapilandirma().gelistirme:
        raise HTTPException(404)
    saat.bugunu_ayarla(istek.bugun)
    return {"bugun": saat.bugun().isoformat()}
