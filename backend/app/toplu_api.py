"""Toplu işlem uçları (taslak 7) ve staj bürosunun SGK işareti.

Kim ne yapar:
- Komisyon üyesi: haftalık SGK giriş listesini indirir (app.sgk_listesi), dönemin bütün EK-3 Excel'ini indirir ("Onaylandı" -> "Büroda"), imzalanacak
  EK-1'leri tek PDF indirir, imzalı taramayı yükler ve öğrencilere dağıtır.
- Staj bürosu: yalnızca onaylanmış başvuruları görür ve "SGK girişi yapıldı" işaretler ("Büroda" -> "Stajda").
  EK-3 Excel'inde TC kimlik no yazdığı için onu indiremez, dosyayı komisyondan alır. Belge açamaz.
- Danışman ve öğrenci bu uçlara giremez.
"""

from datetime import date

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import ayarlar, belge_dosyasi, sgk_listesi, toplu_islem as ti
from app.basvuru_api import _hata
from app.basvuru_islemleri import DURUM_METINLERI, IsKuraliHatasi
from app.giris import rol_gerekli
from app.hoca_api import ROL_METINLERI
from app.modeller import KOMISYON, Basvuru, BasvuruDurumu, Donem, IslemKaydi, Kullanici, Rol
from app.veritabani import db_oturumu

router = APIRouter(prefix="/api/hoca/toplu")

TOPLU = rol_gerekli(*KOMISYON, Rol.buro)
KOMISYON_YETKISI = rol_gerekli(*KOMISYON)
BURO = rol_gerekli(Rol.buro)


def _donem(db: Session, donem_id: int | None) -> Donem:
    if donem_id is not None:
        donem = db.get(Donem, donem_id)
    else:
        donem = db.scalars(select(Donem).order_by(Donem.yil.desc(), Donem.staj_turu)).first()
    if donem is None:
        raise HTTPException(404, "Dönem bulunamadı.")
    return donem


def _sgk_kaydi(db: Session, basvuru: Basvuru) -> dict | None:
    kayit = db.execute(
        select(IslemKaydi, Kullanici).join(Kullanici, Kullanici.id == IslemKaydi.kullanici_id)
        .where(IslemKaydi.basvuru_id == basvuru.id, IslemKaydi.islem == "sgk_girisi")
        .order_by(IslemKaydi.id.desc())
    ).first()
    if kayit is None:
        return None
    k, u = kayit
    return {"kim": u.ad_soyad or u.eposta, "rol": ROL_METINLERI[u.rol], "zaman": k.zaman}


@router.get("")
def toplu_durum(donem_id: int | None = None, kullanici: Kullanici = Depends(TOPLU),
                db: Session = Depends(db_oturumu)) -> dict:
    donem = _donem(db, donem_id)
    komisyon = kullanici.rol in KOMISYON
    basvurular = ti.liste(db, donem.id, ti.LISTEDEKI_DURUMLAR if komisyon else ti.BURO_DURUMLARI)
    satirlar = []
    for b in basvurular:
        imzali = ti.imzali_ek1(b)
        satirlar.append({
            "id": b.id,
            "ogrenci": {"ad_soyad": b.ogrenci.ad_soyad, "ogrenci_no": b.ogrenci.ogrenci_no},
            "durum": b.durum, "durum_metni": DURUM_METINLERI[b.durum],
            "baslangic": b.baslangic, "bitis": b.bitis,
            "imzali_ek1": imzali is not None,
            "sgk": _sgk_kaydi(db, b),
            "sgk_isaretlenebilir": kullanici.rol == Rol.buro and b.durum == BasvuruDurumu.buroda.value,
        })
    donemler = db.scalars(select(Donem).order_by(Donem.yil.desc(), Donem.staj_turu)).all()
    yazdirma = ti.son_yazdirma(db, donem.id)
    return {
        "donem": {"id": donem.id, "yil": donem.yil, "staj_turu": donem.staj_turu.value,
                  "kapanis": donem.kapanis},
        "donemler": [{"id": d.id, "yil": d.yil, "staj_turu": d.staj_turu.value} for d in donemler],
        "rol": kullanici.rol.value,
        "basvurular": satirlar,
        "excel_sayisi": len(ti.liste(db, donem.id)),
        "imzalanacak_sayisi": len(ti.imzalanacaklar(db, donem.id)) if komisyon else 0,
        "son_yazdirma": None if yazdirma is None else {
            "zaman": yazdirma.zaman, "form": len(yazdirma.ayrinti["sira"]),
            "sayfa": sum(s["sayfa"] for s in yazdirma.ayrinti["sira"]),
        },
    }


@router.get("/ek3.xlsx")
def ek3_indir(donem_id: int | None = None, kullanici: Kullanici = Depends(KOMISYON_YETKISI),
              db: Session = Depends(db_oturumu)) -> Response:
    donem = _donem(db, donem_id)
    basvurular = ti.liste(db, donem.id)
    if not basvurular:
        raise HTTPException(409, "Listede onaylanmış başvuru yok.")
    try:
        icerik = ti.ek3_excel(db, basvurular)
    except IsKuraliHatasi as e:
        raise _hata(e)
    ti.ek3_indirildi(db, basvurular, kullanici)
    db.commit()
    ad = f"EK-3_{donem.yil}_{donem.staj_turu.value}.xlsx"
    return Response(icerik, media_type=ti.EXCEL_TURU, headers={"Content-Disposition": f'attachment; filename="{ad}"'})


@router.get("/sgk-listeleri")
def sgk_listeleri(_: Kullanici = Depends(KOMISYON_YETKISI), db: Session = Depends(db_oturumu)) -> list[dict]:
    """Haftalara göre SGK giriş listeleri; bütün dönemler birlikte."""
    return sgk_listesi.haftalar(db)


@router.get("/sgk.xlsx")
def sgk_indir(hafta: date, kullanici: Kullanici = Depends(KOMISYON_YETKISI),
              db: Session = Depends(db_oturumu)) -> Response:
    """hafta: o haftanın pazartesisi (haftanın başka bir günü de olur)."""
    try:
        icerik, pazartesi = sgk_listesi.excel(db, hafta, kullanici)
    except IsKuraliHatasi as e:
        raise _hata(e)
    db.commit()
    ad = f"SGK_giris_listesi_{pazartesi.isoformat()}.xlsx"
    return Response(icerik, media_type=ti.EXCEL_TURU, headers={"Content-Disposition": f'attachment; filename="{ad}"'})


@router.get("/ek1.pdf")
def ek1_yazdir(donem_id: int | None = None, kullanici: Kullanici = Depends(KOMISYON_YETKISI),
               db: Session = Depends(db_oturumu)) -> Response:
    donem = _donem(db, donem_id)
    try:
        icerik, _ = ti.yazdirma_pdf(db, donem.id, kullanici)
    except IsKuraliHatasi as e:
        raise _hata(e)
    db.commit()
    ad = f"EK-1_imzalanacak_{donem.yil}.pdf"
    return Response(icerik, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="{ad}"'})


@router.post("/tarama")
async def tarama_yukle(donem_id: int | None = None, dosya: UploadFile = File(...),
                       kullanici: Kullanici = Depends(KOMISYON_YETKISI), db: Session = Depends(db_oturumu)) -> dict:
    donem = _donem(db, donem_id)
    # Bir tarama birden çok form taşır: sınır, form başına en büyük dosya boyutu çarpı form sayısı
    yazdirma = ti.son_yazdirma(db, donem.id)
    form = len(yazdirma.ayrinti["sira"]) if yazdirma else 1
    en_cok_mb = ayarlar.deger(db, donem.id, "en_buyuk_dosya_mb") * form
    icerik = await dosya.read(int(en_cok_mb * 1024 * 1024) + 1)
    try:
        belge_dosyasi.boyutu_denetle(icerik, en_cok_mb)
        dagilim = ti.tarama_yukle(db, donem.id, icerik, kullanici)
    except belge_dosyasi.DosyaHatasi as e:
        raise HTTPException(e.durum_kodu, {"mesaj": str(e)})
    except IsKuraliHatasi as e:
        db.commit()            # reddedilen tarama işlem kaydında kalsın
        raise _hata(e)
    db.commit()
    return {"tarama_id": dagilim.kayit_id, "toplam_sayfa": dagilim.toplam_sayfa, "dagilim": dagilim.satirlar}


@router.get("/tarama/{tarama_id}/dosya")
def tarama_dosyasi(tarama_id: int, kullanici: Kullanici = Depends(KOMISYON_YETKISI),
                   db: Session = Depends(db_oturumu)) -> Response:
    """Yüklenen imzalı tarama: dağıtmadan önce bütün sayfalara bakmak için."""
    kayit = db.get(IslemKaydi, tarama_id)
    if kayit is None or kayit.islem != "imzali_tarama_yuklendi":
        raise HTTPException(404, "Yüklenen tarama bulunamadı.")
    try:
        icerik = belge_dosyasi.oku(kayit.ayrinti["dosya"])
    except belge_dosyasi.DosyaHatasi:
        raise HTTPException(404, "Yüklenen tarama bulunamadı.") from None
    return Response(icerik, media_type="application/pdf", headers={"Content-Disposition": "inline"})


@router.post("/tarama/{tarama_id}/dagit")
def tarama_dagit(tarama_id: int, kullanici: Kullanici = Depends(KOMISYON_YETKISI), db: Session = Depends(db_oturumu)) -> dict:
    try:
        belgeler = ti.dagit(db, tarama_id, kullanici)
    except IsKuraliHatasi as e:
        raise _hata(e)
    db.commit()
    return {"dagitilan": len(belgeler)}


@router.post("/basvurular/{basvuru_id}/sgk")
def sgk_isaretle(basvuru_id: int, kullanici: Kullanici = Depends(BURO), db: Session = Depends(db_oturumu)) -> dict:
    basvuru = db.get(Basvuru, basvuru_id)
    if basvuru is None:
        raise HTTPException(404, "Başvuru bulunamadı.")
    try:
        ti.sgk_isaretle(db, basvuru, kullanici)
    except IsKuraliHatasi as e:
        raise _hata(e)
    db.commit()
    return {"durum": basvuru.durum, "durum_metni": DURUM_METINLERI[basvuru.durum], "sgk": _sgk_kaydi(db, basvuru)}
