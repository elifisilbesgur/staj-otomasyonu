"""Yönetim paneli uçları (taslak 8). Yalnızca komisyon (başkan ve üye) girer; diğer herkes 403 alır."""

from typing import Any

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import bildirimler, panel
from app.basvuru_api import _hata
from app.basvuru_islemleri import IsKuraliHatasi
from app.giris import rol_gerekli
from app.modeller import KOMISYON, Donem, Kullanici, PanelGecmisi
from app.veritabani import db_oturumu

router = APIRouter(prefix="/api/yonetim")
KOMISYON_YETKISI = rol_gerekli(*KOMISYON)


class Degisiklik(BaseModel):
    donem_id: int
    tur: str = Field(max_length=20)
    anahtar: str = Field(max_length=100)
    deger: Any = None


class YeniMadde(BaseModel):
    donem_id: int
    belge: str = Field(max_length=50)
    aciklama: str = Field(max_length=300)


def _donem(db: Session, donem_id: int | None) -> Donem:
    donem = db.get(Donem, donem_id) if donem_id is not None else \
        db.scalars(select(Donem).order_by(Donem.yil.desc(), Donem.staj_turu)).first()
    if donem is None:
        raise HTTPException(404, "Dönem bulunamadı.")
    return donem


@router.get("/panel")
def panel_getir(donem_id: int | None = None, _: Kullanici = Depends(KOMISYON_YETKISI),
                db: Session = Depends(db_oturumu)) -> dict:
    donem = _donem(db, donem_id)
    donemler = db.scalars(select(Donem).order_by(Donem.yil.desc(), Donem.staj_turu)).all()
    return {**panel.panel_verisi(db, donem),
            "donemler": [{"id": d.id, "yil": d.yil, "staj_turu": d.staj_turu.value} for d in donemler]}


@router.post("/onizle")
def onizle(istek: Degisiklik, _: Kullanici = Depends(KOMISYON_YETKISI), db: Session = Depends(db_oturumu)) -> dict:
    """Kaydetmeden önce: kaç başvuru etkilenir? Hiçbir şey kaydedilmez."""
    try:
        return panel.onizle(db, _donem(db, istek.donem_id), istek.tur, istek.anahtar, istek.deger)
    except IsKuraliHatasi as e:
        db.rollback()
        raise _hata(e)


@router.post("/kaydet")
def kaydet(istek: Degisiklik, arka: BackgroundTasks, kullanici: Kullanici = Depends(KOMISYON_YETKISI), db: Session = Depends(db_oturumu)) -> dict:
    try:
        kayit = panel.kaydet(db, _donem(db, istek.donem_id), istek.tur, istek.anahtar, istek.deger, kullanici)
    except IsKuraliHatasi as e:
        db.rollback()
        raise _hata(e)
    db.commit()
    arka.add_task(bildirimler.epostalari_gonder)
    return {"gecmis_id": kayit.id, "etkilenen": kayit.etkilenen}


@router.post("/maddeler")
def madde_ekle(istek: YeniMadde, arka: BackgroundTasks, kullanici: Kullanici = Depends(KOMISYON_YETKISI), db: Session = Depends(db_oturumu)) -> dict:
    try:
        kayit = panel.madde_ekle(db, _donem(db, istek.donem_id), istek.belge, istek.aciklama, kullanici)
    except IsKuraliHatasi as e:
        db.rollback()
        raise _hata(e)
    db.commit()
    arka.add_task(bildirimler.epostalari_gonder)
    return {"gecmis_id": kayit.id, "no": int(kayit.anahtar)}


def _gecmis_kaydi(db: Session, gecmis_id: int) -> PanelGecmisi:
    kayit = db.get(PanelGecmisi, gecmis_id)
    if kayit is None:
        raise HTTPException(404, "Değişiklik bulunamadı.")
    return kayit


@router.post("/gecmis/{gecmis_id}/geri-al/onizle")
def geri_al_onizle(gecmis_id: int, _: Kullanici = Depends(KOMISYON_YETKISI), db: Session = Depends(db_oturumu)) -> dict:
    kayit = _gecmis_kaydi(db, gecmis_id)
    try:
        return panel.onizle(db, db.get(Donem, kayit.donem_id), kayit.tur, kayit.anahtar, panel.geri_alma_degeri(db, kayit))
    except IsKuraliHatasi as e:
        db.rollback()
        raise _hata(e)


@router.post("/gecmis/{gecmis_id}/geri-al")
def geri_al(gecmis_id: int, arka: BackgroundTasks, kullanici: Kullanici = Depends(KOMISYON_YETKISI), db: Session = Depends(db_oturumu)) -> dict:
    """Eski değere döner; geri alma da yeni bir değişiklik olarak geçmişe yazılır."""
    kayit = _gecmis_kaydi(db, gecmis_id)
    try:
        yeni = panel.kaydet(db, db.get(Donem, kayit.donem_id), kayit.tur, kayit.anahtar,
                            panel.geri_alma_degeri(db, kayit), kullanici, geri_alinan=kayit)
    except IsKuraliHatasi as e:
        db.rollback()
        raise _hata(e)
    db.commit()
    arka.add_task(bildirimler.epostalari_gonder)
    return {"gecmis_id": yeni.id, "etkilenen": yeni.etkilenen}
