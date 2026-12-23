"""Hesap yönetimi. Yalnızca komisyon başkanı kullanır.

Başkan komisyon üyesi, danışman ve staj bürosu hesabı açar, hesabı kapatır ya da yeniden açar ve öğrencinin
yanlış yazılmış adını ya da numarasını düzeltir. Başvuru kararlarında ve panelde başkan ile üyenin yetkisi aynıdır.
"""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import hesaplar
from app.basvuru_islemleri import islem_yaz
from app.giris import alan_adi_izinli, rol_gerekli
from app.hoca_api import ROL_METINLERI
from app.modeller import Kullanici, Rol
from app.veritabani import db_oturumu

router = APIRouter(prefix="/api/hesaplar", tags=["hesaplar"])

BASKAN = rol_gerekli(Rol.baskan)
ACILABILEN_ROLLER = (Rol.uye, Rol.danisman, Rol.buro)
EN_COK_OGRENCI = 50


def _bilgi(k: Kullanici, ben: Kullanici) -> dict:
    return {
        "id": k.id, "eposta": k.eposta, "ad_soyad": k.ad_soyad, "ogrenci_no": k.ogrenci_no,
        "rol": k.rol.value, "rol_metni": ROL_METINLERI[k.rol], "aktif": k.aktif,
        "kapatilabilir": k.id != ben.id,
    }


def _hesap(db: Session, kullanici_id: int) -> Kullanici:
    kullanici = db.get(Kullanici, kullanici_id)
    if kullanici is None:
        raise HTTPException(404, "Hesap bulunamadı.")
    return kullanici


@router.get("")
def listele(ogrenci: str = "", ben: Kullanici = Depends(BASKAN), db: Session = Depends(db_oturumu)) -> dict:
    """Görevliler her zaman, öğrenciler yalnızca aranınca listelenir."""
    gorevliler = db.scalars(select(Kullanici).where(Kullanici.rol != Rol.ogrenci).order_by(Kullanici.id)).all()
    aranan = ogrenci.strip()
    ogrenciler = [] if not aranan else db.scalars(
        select(Kullanici).where(Kullanici.rol == Rol.ogrenci, or_(
            Kullanici.ad_soyad.icontains(aranan, autoescape=True),
            Kullanici.ogrenci_no.contains(aranan, autoescape=True),
            Kullanici.eposta.icontains(aranan, autoescape=True),
        )).order_by(Kullanici.ad_soyad, Kullanici.id).limit(EN_COK_OGRENCI)).all()
    return {
        "gorevliler": [_bilgi(k, ben) for k in gorevliler],
        "ogrenciler": [_bilgi(k, ben) for k in ogrenciler],
        "roller": [{"rol": r.value, "metin": ROL_METINLERI[r]} for r in ACILABILEN_ROLLER],
    }


class YeniHesap(BaseModel):
    eposta: str = Field(max_length=255)
    ad_soyad: str = Field(max_length=200)
    rol: str


@router.post("", status_code=201)
def ekle(istek: YeniHesap, ben: Kullanici = Depends(BASKAN), db: Session = Depends(db_oturumu)) -> dict:
    """Kişi bu e-postayla, gelen kodu yazarak girer; şifre verilmez."""
    if istek.rol not in {r.value for r in ACILABILEN_ROLLER}:
        raise HTTPException(422, "Bu rolde hesap açılamaz.")
    eposta, ad = istek.eposta.strip().lower(), istek.ad_soyad.strip()
    if not ad:
        raise HTTPException(422, "Ad soyad yaz.")
    if not alan_adi_izinli(eposta):
        raise HTTPException(422, "Okul e-posta adresi yaz.")
    if db.scalar(select(Kullanici.id).where(Kullanici.eposta == eposta)) is not None:
        raise HTTPException(409, "Bu e-postayla açılmış bir hesap var.")
    kullanici = Kullanici(eposta=eposta, ad_soyad=ad, rol=Rol(istek.rol))
    db.add(kullanici)
    try:
        db.flush()
    except IntegrityError:
        raise HTTPException(409, "Bu e-postayla açılmış bir hesap var.") from None
    islem_yaz(db, "hesap_acildi", kullanici_id=ben.id, yeni=istek.rol, ayrinti={"hesap": kullanici.id})
    db.commit()
    return _bilgi(kullanici, ben)


class DurumIstegi(BaseModel):
    aktif: bool


@router.put("/{kullanici_id}/durum")
def durum(kullanici_id: int, istek: DurumIstegi, ben: Kullanici = Depends(BASKAN),
          db: Session = Depends(db_oturumu)) -> dict:
    """Kapatılan hesap giremez, açık oturumu da biter. Kayıtları silinmez."""
    kullanici = _hesap(db, kullanici_id)
    if kullanici.id == ben.id:
        raise HTTPException(409, "Kendi hesabını kapatamazsın.")
    if kullanici.aktif != istek.aktif:
        kullanici.aktif = istek.aktif
        islem_yaz(db, "hesap_acik" if istek.aktif else "hesap_kapandi", kullanici_id=ben.id,
                  ayrinti={"hesap": kullanici.id})
        db.commit()
    return _bilgi(kullanici, ben)


class OgrenciDuzeltme(BaseModel):
    ad_soyad: str = Field(max_length=200)
    ogrenci_no: str = Field(max_length=20)


@router.put("/{kullanici_id}/ogrenci")
def ogrenci_duzelt(kullanici_id: int, istek: OgrenciDuzeltme, ben: Kullanici = Depends(BASKAN),
                   db: Session = Depends(db_oturumu)) -> dict:
    kullanici = _hesap(db, kullanici_id)
    if kullanici.rol != Rol.ogrenci:
        raise HTTPException(422, "Yalnızca öğrenci hesabı düzeltilir.")
    ad = istek.ad_soyad.strip()
    if not ad:
        raise HTTPException(422, "Ad soyad yaz.")
    eski = f"{kullanici.ad_soyad}, {kullanici.ogrenci_no}"
    try:
        numara = hesaplar.numara_denetle(istek.ogrenci_no)
        hesaplar.numara_bos_mu(db, numara, haric_id=kullanici.id)
        kullanici.ad_soyad, kullanici.ogrenci_no = ad, numara
        db.flush()
    except hesaplar.HesapHatasi as e:
        mesaj = "Bu öğrenci numarası başka bir hesapta kayıtlı." if e.durum == 409 else str(e)
        raise HTTPException(e.durum, mesaj) from None
    except IntegrityError:
        raise HTTPException(409, "Bu öğrenci numarası başka bir hesapta kayıtlı.") from None
    islem_yaz(db, "hesap_duzeltildi", kullanici_id=ben.id, eski=eski, yeni=f"{ad}, {numara}",
              ayrinti={"hesap": kullanici.id})
    db.commit()
    return _bilgi(kullanici, ben)
