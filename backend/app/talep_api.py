"""Onaydan sonraki iptal ve tarih değişikliği talebinin uçları (app.talepler).

- GET  /api/talepler: öğrencinin talep açabileceği stajları ve talepleri
- POST /api/basvurular/{id}/talep, POST /api/basvurular/{id}/talep/geri-al: yalnızca başvurunun sahibi
- POST /api/hoca/basvurular/{id}/talep-karari: yalnızca komisyon üyesi
"""

from datetime import date

from fastapi import APIRouter, BackgroundTasks, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app import bildirimler, talepler
from app.basvuru_api import OGRENCI, _hata, _kendi_basvurusu
from app.basvuru_islemleri import IsKuraliHatasi
from app.hoca_api import KOMISYON_YETKISI, _hoca_basvurusu, basvuru_incele
from app.modeller import Kullanici
from app.veritabani import db_oturumu

router = APIRouter(prefix="/api")


@router.get("/talepler")
def taleplerim(kullanici: Kullanici = Depends(OGRENCI), db: Session = Depends(db_oturumu)) -> list[dict]:
    return talepler.ogrencinin_stajlari(db, kullanici)


class TalepIstegi(BaseModel):
    tur: str
    neden_turu: str
    aciklama: str = Field(max_length=1000)
    yeni_baslangic: date | None = None
    baslangic_gerekcesi: str | None = Field(default=None, max_length=500)


@router.post("/basvurular/{basvuru_id}/talep", status_code=201)
def talep_ac(basvuru_id: int, istek: TalepIstegi, arka: BackgroundTasks, kullanici: Kullanici = Depends(OGRENCI),
             db: Session = Depends(db_oturumu)) -> list[dict]:
    basvuru = _kendi_basvurusu(db, basvuru_id, kullanici, kilitle=True)
    try:
        talepler.ac(db, basvuru, kullanici, istek.tur, istek.neden_turu, istek.aciklama, istek.yeni_baslangic,
                    istek.baslangic_gerekcesi)
    except IsKuraliHatasi as e:
        db.rollback()
        raise _hata(e)
    db.commit()
    arka.add_task(bildirimler.epostalari_gonder)
    return talepler.ogrencinin_stajlari(db, kullanici)


@router.post("/basvurular/{basvuru_id}/talep/geri-al")
def talep_geri_al(basvuru_id: int, kullanici: Kullanici = Depends(OGRENCI),
                  db: Session = Depends(db_oturumu)) -> list[dict]:
    basvuru = _kendi_basvurusu(db, basvuru_id, kullanici, kilitle=True)
    try:
        talepler.geri_al(db, basvuru, kullanici)
    except IsKuraliHatasi as e:
        db.rollback()
        raise _hata(e)
    db.commit()
    return talepler.ogrencinin_stajlari(db, kullanici)


class TalepKarari(BaseModel):
    # Ekrandaki talep: öğrenci bu arada geri alıp yenisini açtıysa karar yanlış talebe verilmez
    talep_id: int
    kabul: bool
    notu: str | None = Field(default=None, max_length=1000)


@router.post("/hoca/basvurular/{basvuru_id}/talep-karari")
def talep_karari(basvuru_id: int, istek: TalepKarari, arka: BackgroundTasks,
                 kullanici: Kullanici = Depends(KOMISYON_YETKISI), db: Session = Depends(db_oturumu)) -> dict:
    basvuru = _hoca_basvurusu(db, basvuru_id, kilitle=True)
    try:
        talepler.karar_ver(db, basvuru, kullanici, istek.talep_id, istek.kabul, istek.notu)
    except IsKuraliHatasi as e:
        db.rollback()
        raise _hata(e)
    db.commit()
    arka.add_task(bildirimler.epostalari_gonder)
    return basvuru_incele(basvuru_id, kullanici, db)
