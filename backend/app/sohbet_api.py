"""Staj sohbeti (app.sohbet). Giriş yapan herkes sorabilir; sınır kişi başına saatte 30 soru.

- POST /api/sohbet: {"soru", "baglam"?, "gecmis"?: [{"soru","cevap"}]}
"""

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app import sohbet
from app.basvuru_api import _hata
from app.basvuru_islemleri import IsKuraliHatasi
from app.giris import gecerli_kullanici
from app.modeller import Kullanici
from app.soru_cevap_api import cevaplayici
from app.okuma.yapay_zeka import YapayZeka
from app.veritabani import db_oturumu

router = APIRouter(prefix="/api")


class OncekiSoru(BaseModel):
    soru: str = Field(max_length=1000)
    cevap: str = Field(max_length=4000)


class SohbetIstegi(BaseModel):
    soru: str = Field(max_length=1000)
    baglam: str = Field(default="", max_length=3000)
    gecmis: list[OncekiSoru] = Field(default_factory=list, max_length=10)


@router.post("/sohbet")
def sor(istek: SohbetIstegi, kullanici: Kullanici = Depends(gecerli_kullanici),
        yz: YapayZeka | None = Depends(cevaplayici), db: Session = Depends(db_oturumu)) -> dict:
    try:
        if yz is not None:
            sohbet.siniri_denetle(kullanici.id)
        return sohbet.cevapla(db, istek.soru, yz, istek.baglam, [g.model_dump() for g in istek.gecmis])
    except IsKuraliHatasi as e:
        raise _hata(e)
