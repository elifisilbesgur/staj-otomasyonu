"""Adım adım başvuru uçları (öğrenci). Ekran: frontend/src/sayfalar/basvuru/.

- GET  /api/basvuru-formu: süren taslak ya da başvuru; hangi adımda ne eksik
- POST /api/basvuru-formu: yeni taslak
- PUT  /api/basvuru-formu/{id}/{adim}: 1-3. adımlar (bilgiler, isyeri, yetkili); yarım da saklanır
- PUT  /api/basvuru-formu/{id}/tarihler: 4. adım; ilk kayıtta başvuru açılır
- GET  /api/basvuru-formu/{id}/resmi-form/{tur}: bilgilerle doldurulmuş EK-1, EK-1A ya da EK-2 (Word)
5. ve 6. adım (imzalı formu yükleme, gözden geçirip gönderme) app.basvuru_api içindedir.
"""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app import basvuru_formu as bf, basvuru_islemleri as bi, form_doldur, staj_sonu
from app.basvuru_api import OGRENCI, GunlerIstegi, _hata, _kendi_basvurusu, basvuru_detay
from app.form_alanlari import katki_isteniyor
from app.modeller import BasvuruFormu, Kullanici
from app.veritabani import db_oturumu

router = APIRouter(prefix="/api/basvuru-formu")


def _kendi_formu(db: Session, form_id: int, kullanici: Kullanici, kilitle: bool = False) -> BasvuruFormu:
    form = db.get(BasvuruFormu, form_id)
    if form is None or form.ogrenci_id != kullanici.id:
        raise HTTPException(404, "Başvuru bulunamadı.")
    if kilitle and form.basvuru_id is not None:
        _kendi_basvurusu(db, form.basvuru_id, kullanici, kilitle=True)
    return form


def _cevap(db: Session, kullanici: Kullanici, form: BasvuruFormu | None) -> dict:
    basvuru = form.basvuru if form is not None else bf.guncel_basvuru(db, kullanici)
    return {
        "form": None if form is None else bf.gorunum(form),
        "basvuru": None if basvuru is None else basvuru_detay(db, basvuru),
        "yeni_baslatabilir": bf.yeni_baslatabilir_mi(db, kullanici),
    }


@router.get("")
def guncel(kullanici: Kullanici = Depends(OGRENCI), db: Session = Depends(db_oturumu)) -> dict:
    form = bf.acik_taslak(db, kullanici)
    if form is None and (basvuru := bf.guncel_basvuru(db, kullanici)) is not None:
        form = basvuru.form
        if staj_sonu.teslime_gecir(db, basvuru):       # stajı bittiyse teslim aşamasına geçer
            db.commit()
    return _cevap(db, kullanici, form)


@router.post("", status_code=201)
def baslat(kullanici: Kullanici = Depends(OGRENCI), db: Session = Depends(db_oturumu)) -> dict:
    try:
        form = bf.baslat(db, kullanici)
    except bi.IsKuraliHatasi as e:
        db.rollback()
        raise _hata(e)
    db.commit()
    return _cevap(db, kullanici, form)


class TarihIstegi(GunlerIstegi):
    kacinci_staj: int = 1            # 1. adımdaki "önceki staj" cevabından bulunur; gönderilen değere bakılmaz
    staj_turu: str = "yaz"
    # Dönem içi stajda: "devam" ya da "mezun"; dersi devam edenin ders günleri (0 pazartesi ... 5 cumartesi)
    ders_durumu: str | None = None
    ders_gunleri: list[int] | None = None
    ders_beyani: bool = False


# {adim} yolundan önce tanımlı olmalı; yoksa "tarihler" bir adım adı sanılır.
@router.put("/{form_id}/tarihler")
def tarihler(form_id: int, istek: TarihIstegi, kullanici: Kullanici = Depends(OGRENCI),
             db: Session = Depends(db_oturumu)) -> dict:
    form = _kendi_formu(db, form_id, kullanici, kilitle=True)
    try:
        bf.tarihleri_kaydet(db, form, kullanici, istek.staj_turu, istek.baslangic, istek.cumartesi,
                            istek.isaretli_gunler, istek.baslangic_gerekcesi, istek.ders_beyani,
                            istek.gun_sayisi, istek.ders_durumu, istek.ders_gunleri)
    except bi.IsKuraliHatasi as e:
        db.rollback()
        raise _hata(e)
    db.commit()
    return _cevap(db, kullanici, form)


@router.put("/{form_id}/{adim}")
def adim_kaydet(form_id: int, adim: str, bilgiler: dict[str, Any], kullanici: Kullanici = Depends(OGRENCI),
                db: Session = Depends(db_oturumu)) -> dict:
    form = _kendi_formu(db, form_id, kullanici, kilitle=True)
    try:
        bf.kaydet(db, form, kullanici, adim, bilgiler)
    except bi.IsKuraliHatasi as e:
        db.rollback()
        raise _hata(e)
    db.commit()
    return _cevap(db, kullanici, form)


@router.get("/{form_id}/resmi-form/{tur}")
def resmi_form(form_id: int, tur: str, kullanici: Kullanici = Depends(OGRENCI),
               db: Session = Depends(db_oturumu)) -> Response:
    form = _kendi_formu(db, form_id, kullanici)
    tur = tur.upper()
    basvuru = form.basvuru
    if basvuru is None:
        raise HTTPException(409, {"mesaj": "Önce staj tarihlerini kaydet."})
    if tur not in (bi.kabul_formu(basvuru.staj_turu), "EK-2") or (
            tur == "EK-2" and not katki_isteniyor(form.bilgiler or {})):
        raise HTTPException(404, {"mesaj": f"Bu başvuruda {tur} formu yok."})
    eksikler = bi.form_eksikleri(basvuru)
    if eksikler:
        raise HTTPException(409, {"mesaj": "Formu indirmek için önce eksik adımları tamamla. " + " ".join(eksikler)})
    icerik = form_doldur.doldur(tur, basvuru, basvuru.gun_sayisi)
    bi.islem_yaz(db, "resmi_form_indirildi", kullanici_id=kullanici.id, basvuru_id=basvuru.id, yeni=tur)
    db.commit()
    return Response(icerik, media_type=form_doldur.WORD_TURU, headers={
        "Content-Disposition": f'attachment; filename="{tur}_{kullanici.ogrenci_no}.docx"',
        "X-Content-Type-Options": "nosniff", "Cache-Control": "private, no-store"})
