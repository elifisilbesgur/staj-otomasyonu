"""Portal uçları.

- GET /api/portal: giriş istemez; başvuru dönemi, rehberde geçen sayılar, form sürümleri ve yayındaki duyurular
- /api/duyurular: yalnızca komisyon; duyuru ekler, düzeltir, yayından kaldırır
Boş formlar app.basvuru_api içindeki /api/bos-formlar/{tur} adresinden iner.
"""

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import ayarlar, basvuru_islemleri as bi, saat
from app.giris import rol_gerekli
from app.modeller import KOMISYON, Donem, Duyuru, Kullanici, StajTuru
from app.veritabani import db_oturumu

router = APIRouter(prefix="/api", tags=["portal"])
KOMISYON_YETKISI = rol_gerekli(*KOMISYON)
EN_COK_DUYURU = 20
# Tek tuşla kapatılabilen ve rehberde adı geçen şartlar
SARTLAR = ("staj_defteri", "vlog", "sicil_fisi", "ek2")


def _yaz_bilgisi(db: Session, donem: Donem) -> dict:
    bugun = saat.bugun()
    acik = bi.donem_acik_mi(db, donem)
    return {
        "yil": donem.yil, "acilis": donem.acilis, "kapanis": donem.kapanis, "acik": acik,
        "acilacak": donem.acilis is not None and bugun < donem.acilis,
        # Yazılan son günden sonraki ek gün öğrenciye söylenmez
        "kalan_gun": (donem.kapanis - bugun).days if acik and bugun <= donem.kapanis else None,
    }


def _kurallar(db: Session, yaz: Donem) -> dict:
    # Haftalık en az gün dönem içi stajın ayarıdır; o dönem tanımlı değilse yazın değeri kullanılır.
    donem_ici = db.scalar(select(Donem).where(Donem.yil == yaz.yil, Donem.staj_turu == StajTuru.donem_ici)) or yaz
    surumler = ayarlar.deger(db, yaz.id, "form_surumleri")
    return {
        "staj_sayisi": ayarlar.deger(db, yaz.id, "zorunlu_staj_sayisi"),
        "is_gunu": ayarlar.deger(db, yaz.id, "staj_suresi_is_gunu"),
        "en_az_gun_once": ayarlar.deger(db, yaz.id, "teslim_en_az_gun_once"),
        "haftalik_en_az_gun": ayarlar.deger(db, donem_ici.id, "donem_ici_haftalik_en_az_gun"),
        "talep_en_az_gun": ayarlar.deger(db, yaz.id, "talep_en_az_gun_once"),
        "vlog_dakika": ayarlar.deger(db, yaz.id, "vlog_en_az_dakika"),
        "teslim_gun": ayarlar.deger(db, yaz.id, "teslim_suresi_gun"),
        "sartlar": {ad: ayarlar.acik_mi(db, yaz.id, ad) for ad in SARTLAR},
        "form_surumleri": {ad: {k: s.get(k) for k in ("dokuman_no", "revizyon_no", "revizyon_tarihi")}
                           for ad, s in surumler.items()},
    }


@router.get("/portal")
def portal(cevap: Response, db: Session = Depends(db_oturumu)) -> dict:
    """Yeni yılın dönemi henüz tanımlanmadıysa "yaz" ve "kurallar" boş gelir, duyurular yine görünür.

    Herkese aynı cevap gider; yayında Vercel önbelleği bir dakika tutar ve süresi geçince de eskisini hemen
    verip arkada yeniler. Sunucu ya da veritabanı uykudaysa ana sayfa onları beklemez.
    """
    # Tarayıcı her seferinde sorar (yeni duyuru hemen görünsün); bekletme yalnızca Vercel'in önbelleğinde.
    cevap.headers["Cache-Control"] = "no-cache"
    cevap.headers["Vercel-CDN-Cache-Control"] = "s-maxage=60, stale-while-revalidate=86400"
    yaz = db.scalar(select(Donem).where(Donem.yil == bi.guncel_yaz_yili(), Donem.staj_turu == StajTuru.yaz))
    duyurular = db.scalars(select(Duyuru).where(Duyuru.yayinda).order_by(Duyuru.zaman.desc(), Duyuru.id.desc())
                           .limit(EN_COK_DUYURU))
    return {
        "yaz": None if yaz is None else _yaz_bilgisi(db, yaz),
        "kurallar": None if yaz is None else _kurallar(db, yaz),
        "duyurular": [{"id": d.id, "baslik": d.baslik, "metin": d.metin, "zaman": d.zaman} for d in duyurular],
    }


class DuyuruIstegi(BaseModel):
    baslik: str = Field(max_length=150)
    metin: str = Field(max_length=5000)
    yayinda: bool = True

    @field_validator("baslik", "metin")
    @classmethod
    def bos_olamaz(cls, deger: str) -> str:
        if not deger.strip():
            raise ValueError("Boş bırakılamaz.")
        return deger.strip()


def _bilgi(db: Session, d: Duyuru) -> dict:
    ekleyen = db.get(Kullanici, d.ekleyen_id)
    return {"id": d.id, "baslik": d.baslik, "metin": d.metin, "yayinda": d.yayinda, "zaman": d.zaman,
            "degisiklik_zamani": d.degisiklik_zamani, "ekleyen": ekleyen.ad_soyad or ekleyen.eposta}


@router.get("/duyurular")
def listele(_: Kullanici = Depends(KOMISYON_YETKISI), db: Session = Depends(db_oturumu)) -> list[dict]:
    return [_bilgi(db, d) for d in db.scalars(select(Duyuru).order_by(Duyuru.zaman.desc(), Duyuru.id.desc()))]


@router.post("/duyurular", status_code=201)
def ekle(istek: DuyuruIstegi, kullanici: Kullanici = Depends(KOMISYON_YETKISI),
         db: Session = Depends(db_oturumu)) -> dict:
    duyuru = Duyuru(**istek.model_dump(), ekleyen_id=kullanici.id, zaman=saat.simdi())
    db.add(duyuru)
    db.flush()
    bi.islem_yaz(db, "duyuru_eklendi", kullanici_id=kullanici.id, yeni=duyuru.baslik, ayrinti={"duyuru_id": duyuru.id})
    db.commit()
    return _bilgi(db, duyuru)


@router.put("/duyurular/{duyuru_id}")
def degistir(duyuru_id: int, istek: DuyuruIstegi, kullanici: Kullanici = Depends(KOMISYON_YETKISI),
             db: Session = Depends(db_oturumu)) -> dict:
    duyuru = db.get(Duyuru, duyuru_id)
    if duyuru is None:
        raise HTTPException(404, "Duyuru bulunamadı.")
    if istek.yayinda != duyuru.yayinda:
        islem = "duyuru_yayinlandi" if istek.yayinda else "duyuru_kaldirildi"
    else:
        islem = "duyuru_degisti"
    bi.islem_yaz(db, islem, kullanici_id=kullanici.id, eski=duyuru.baslik, yeni=istek.baslik,
                 ayrinti={"duyuru_id": duyuru.id, "eski_metin": duyuru.metin})
    for ad, deger in istek.model_dump().items():
        setattr(duyuru, ad, deger)
    duyuru.degisiklik_zamani = saat.simdi()
    db.commit()
    return _bilgi(db, duyuru)
