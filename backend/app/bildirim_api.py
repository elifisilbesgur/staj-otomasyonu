"""Bildirim uçları: herkes yalnızca kendi bildirimlerini görür."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app import bildirimler
from app.giris import gecerli_kullanici
from app.modeller import Kullanici
from app.veritabani import db_oturumu

router = APIRouter(prefix="/api/bildirimler")


@router.get("")
def bildirimlerim(kullanici: Kullanici = Depends(gecerli_kullanici), db: Session = Depends(db_oturumu)) -> dict:
    return bildirimler.son_bildirimler(db, kullanici)


class OkunduIstegi(BaseModel):
    en_son_id: int


@router.post("/okundu")
def okundu(istek: OkunduIstegi, kullanici: Kullanici = Depends(gecerli_kullanici),
           db: Session = Depends(db_oturumu)) -> dict:
    bildirimler.okundu_isaretle(db, kullanici, istek.en_son_id)
    db.commit()
    return bildirimler.son_bildirimler(db, kullanici)
