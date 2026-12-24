"""Staj sonu uçları (app.staj_sonu).

Öğrenci:
- GET  /api/staj-sonu: onaylı stajları, istenen belgeler, süre ve sonuç
- POST /api/basvurular/{id}/staj-sonu/belgeler/{DEFTER ya da DEKONT}
- PUT  /api/basvurular/{id}/staj-sonu: vlog bağlantısı ve danışman
- POST /api/basvurular/{id}/staj-sonu/gonder
Komisyon (hepsi POST /api/hoca/basvurular/{id}/staj-sonu/...):
- elden-teslim, defter-iste, duzeltme, sicil-notlari, sicil-fisi (tarama), sonuc, sonuc-geri-al
"""

from collections.abc import Callable

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app import ayarlar, belge_dosyasi, bildirimler, pdf_inceleme, staj_sonu
from app.basvuru_api import OGRENCI, _hata, _kendi_basvurusu
from app.basvuru_islemleri import IsKuraliHatasi
from app.hoca_api import KOMISYON_YETKISI, _hoca_basvurusu, basvuru_incele
from app.modeller import Basvuru, Kullanici
from app.veritabani import db_oturumu

router = APIRouter(prefix="/api")


@router.get("/staj-sonu")
def stajlarim(kullanici: Kullanici = Depends(OGRENCI), db: Session = Depends(db_oturumu)) -> list[dict]:
    stajlar = staj_sonu.ogrencinin_stajlari(db, kullanici)
    db.commit()              # stajı biten başvuru burada teslim aşamasına geçmiş olabilir
    return stajlar


def _uygula(db: Session, islem: Callable[[], None]) -> None:
    try:
        islem()
    except IsKuraliHatasi as e:
        db.rollback()
        raise _hata(e)
    db.commit()


async def _oku(dosya: UploadFile, en_cok_mb: float) -> bytes:
    return await dosya.read(int(en_cok_mb * 1024 * 1024) + 1)


def _tur_ve_boyut(icerik: bytes, en_cok_mb: float, yalniz_pdf: bool) -> tuple[str, str]:
    try:
        belge_dosyasi.boyutu_denetle(icerik, en_cok_mb)
        mime, uzanti = belge_dosyasi.tur_bul(icerik)
    except belge_dosyasi.DosyaHatasi as e:
        raise HTTPException(e.durum_kodu, {"mesaj": str(e)})
    if yalniz_pdf and mime != "application/pdf":
        raise HTTPException(415, {"mesaj": "Defterin bütün sayfalarını tek PDF dosyası olarak tarayıp yükle."})
    return mime, uzanti


@router.post("/basvurular/{basvuru_id}/staj-sonu/belgeler/{tur}", status_code=201)
async def belge_yukle(basvuru_id: int, tur: str, dosya: UploadFile = File(...),
                      kullanici: Kullanici = Depends(OGRENCI), db: Session = Depends(db_oturumu)) -> dict:
    tur = tur.upper()
    if tur not in staj_sonu.OGRENCI_BELGELERI:
        raise HTTPException(404, "Belge türü bulunamadı.")
    # Dosya kilit alınmadan okunur (app.basvuru_api._dosyayi_oku ile aynı neden)
    ayar = "en_buyuk_defter_mb" if tur == staj_sonu.DEFTER else "en_buyuk_dosya_mb"
    en_cok_mb = ayarlar.deger(db, _kendi_basvurusu(db, basvuru_id, kullanici).donem_id, ayar)
    icerik = await _oku(dosya, en_cok_mb)
    basvuru = _kendi_basvurusu(db, basvuru_id, kullanici, kilitle=True)
    try:
        staj_sonu.yuklenebilir_mi(db, basvuru, tur)
    except IsKuraliHatasi as e:
        db.rollback()
        raise _hata(e)
    mime, uzanti = _tur_ve_boyut(icerik, en_cok_mb, tur == staj_sonu.DEFTER)
    sayfa = None
    if tur == staj_sonu.DEFTER:
        try:
            sayfa = pdf_inceleme.sayfa_sayisi(icerik)
        except belge_dosyasi.DosyaHatasi as e:
            raise HTTPException(e.durum_kodu, {"mesaj": str(e)})
    staj_sonu.belge_yaz(db, basvuru, kullanici, tur, icerik, mime, uzanti, dosya.filename, sayfa)
    db.commit()
    return staj_sonu.ogrenciye(db, basvuru)


class BilgiIstegi(BaseModel):
    vlog_baglantisi: str | None = Field(default=None, max_length=500)
    danisman_id: int | None = None


@router.put("/basvurular/{basvuru_id}/staj-sonu")
def bilgi_kaydet(basvuru_id: int, istek: BilgiIstegi, kullanici: Kullanici = Depends(OGRENCI),
                 db: Session = Depends(db_oturumu)) -> dict:
    basvuru = _kendi_basvurusu(db, basvuru_id, kullanici, kilitle=True)
    _uygula(db, lambda: staj_sonu.bilgi_kaydet(db, basvuru, kullanici, istek.vlog_baglantisi, istek.danisman_id))
    return staj_sonu.ogrenciye(db, basvuru)


@router.post("/basvurular/{basvuru_id}/staj-sonu/gonder")
def gonder(basvuru_id: int, arka: BackgroundTasks, kullanici: Kullanici = Depends(OGRENCI),
           db: Session = Depends(db_oturumu)) -> dict:
    basvuru = _kendi_basvurusu(db, basvuru_id, kullanici, kilitle=True)
    _uygula(db, lambda: staj_sonu.gonder(db, basvuru, kullanici))
    arka.add_task(bildirimler.epostalari_gonder)
    return staj_sonu.ogrenciye(db, basvuru)


# --- komisyon --------------------------------------------------------------------------------

HOCA_YOLU = "/hoca/basvurular/{basvuru_id}/staj-sonu"


def _komisyon_islemi(db: Session, basvuru_id: int, kullanici: Kullanici, arka: BackgroundTasks,
                     islem: Callable[[Basvuru], None]) -> dict:
    basvuru = _hoca_basvurusu(db, basvuru_id, kilitle=True)
    _uygula(db, lambda: islem(basvuru))
    arka.add_task(bildirimler.epostalari_gonder)
    return basvuru_incele(basvuru_id, kullanici, db)


class TeslimIstegi(BaseModel):
    ne: str
    alindi: bool


@router.post(HOCA_YOLU + "/elden-teslim")
def elden_teslim(basvuru_id: int, istek: TeslimIstegi, arka: BackgroundTasks,
                 kullanici: Kullanici = Depends(KOMISYON_YETKISI), db: Session = Depends(db_oturumu)) -> dict:
    return _komisyon_islemi(db, basvuru_id, kullanici, arka,
                            lambda b: staj_sonu.teslim_isaretle(db, b, kullanici, istek.ne, istek.alindi))


class NotIstegi(BaseModel):
    notu: str = Field(default="", max_length=2000)


@router.post(HOCA_YOLU + "/defter-iste")
def defter_iste(basvuru_id: int, istek: NotIstegi, arka: BackgroundTasks,
                kullanici: Kullanici = Depends(KOMISYON_YETKISI), db: Session = Depends(db_oturumu)) -> dict:
    return _komisyon_islemi(db, basvuru_id, kullanici, arka, lambda b: staj_sonu.defteri_iste(db, b, kullanici, istek.notu))


@router.post(HOCA_YOLU + "/duzeltme")
def duzeltme(basvuru_id: int, istek: NotIstegi, arka: BackgroundTasks,
             kullanici: Kullanici = Depends(KOMISYON_YETKISI), db: Session = Depends(db_oturumu)) -> dict:
    return _komisyon_islemi(db, basvuru_id, kullanici, arka, lambda b: staj_sonu.duzeltme_iste(db, b, kullanici, istek.notu))


class SicilNotlari(BaseModel):
    notlar: dict[str, str | None]


@router.post(HOCA_YOLU + "/sicil-notlari")
def sicil_notlari(basvuru_id: int, istek: SicilNotlari, arka: BackgroundTasks,
                  kullanici: Kullanici = Depends(KOMISYON_YETKISI), db: Session = Depends(db_oturumu)) -> dict:
    return _komisyon_islemi(db, basvuru_id, kullanici, arka, lambda b: staj_sonu.notlari_yaz(db, b, kullanici, istek.notlar))


@router.post(HOCA_YOLU + "/sicil-fisi")
async def sicil_fisi_yukle(basvuru_id: int, dosya: UploadFile = File(...),
                           kullanici: Kullanici = Depends(KOMISYON_YETKISI), db: Session = Depends(db_oturumu)) -> dict:
    """Zarftan çıkan sicil fişinin taraması. Yalnızca komisyon açabilir."""
    en_cok_mb = ayarlar.deger(db, _hoca_basvurusu(db, basvuru_id).donem_id, "en_buyuk_dosya_mb")
    icerik = await _oku(dosya, en_cok_mb)
    basvuru = _hoca_basvurusu(db, basvuru_id, kilitle=True)
    if basvuru.durum not in (staj_sonu.BEKLENEN, staj_sonu.DEGERLENDIRMEDE):
        raise HTTPException(409, "Bu başvurunun şu anki durumunda sicil fişi yüklenmez.")
    mime, uzanti = _tur_ve_boyut(icerik, en_cok_mb, False)
    staj_sonu.belge_yaz(db, basvuru, kullanici, staj_sonu.SICIL, icerik, mime, uzanti, dosya.filename)
    db.commit()
    return basvuru_incele(basvuru_id, kullanici, db)


class SonucIstegi(BaseModel):
    kabul_gun: int
    notu: str | None = Field(default=None, max_length=2000)


@router.post(HOCA_YOLU + "/sonuc")
def sonuc(basvuru_id: int, istek: SonucIstegi, arka: BackgroundTasks,
          kullanici: Kullanici = Depends(KOMISYON_YETKISI), db: Session = Depends(db_oturumu)) -> dict:
    return _komisyon_islemi(db, basvuru_id, kullanici, arka,
                            lambda b: staj_sonu.sonuclandir(db, b, kullanici, istek.kabul_gun, istek.notu))


@router.post(HOCA_YOLU + "/sonuc-geri-al")
def sonuc_geri_al(basvuru_id: int, istek: NotIstegi, arka: BackgroundTasks,
                  kullanici: Kullanici = Depends(KOMISYON_YETKISI), db: Session = Depends(db_oturumu)) -> dict:
    return _komisyon_islemi(db, basvuru_id, kullanici, arka, lambda b: staj_sonu.sonucu_geri_al(db, b, kullanici, istek.notu))
