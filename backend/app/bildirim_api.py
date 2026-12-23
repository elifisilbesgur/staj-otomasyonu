"""Bildirim uçları: herkes yalnızca kendi bildirimlerini ve ayarlarını görür.

- GET  /api/bildirimler?once=<id>: en yeniden eskiye, sayfa sayfa
- GET  /api/bildirimler/sayi: okunmamış sayısı (üst çubuktaki zil sık sorar)
- POST /api/bildirimler/okundu
- GET/PUT /api/bildirimler/ayarlar: hangi kanaldan, hangi konularda
"""

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app import bildirimler
from app.giris import gecerli_kullanici
from app.modeller import Kullanici
from app.veritabani import db_oturumu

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
