"""Soru-cevap uçları (app.soru_cevap).

Herkes (giriş istemez):
- GET  /api/soru-cevap?ara=...: komisyonun onayladığı sorular ve cevaplar
Öğrenci:
- POST /api/soru-cevap/sorular: soru sor ({"metin", "yine_de_sor"})
- GET  /api/soru-cevap/sorularim
- POST /api/soru-cevap/sorular/{id}/tatmin-olmadim
Komisyon:
- GET  /api/hoca/soru-cevap?durum=bekleyen|cevaplandi
- POST /api/hoca/soru-cevap/{id}/cevap, /api/hoca/soru-cevap/{id}/yayin
- POST /api/hoca/soru-cevap/toplu (Excel ya da CSV), GET /api/hoca/soru-cevap/ornek.csv
"""

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app import bildirimler, soru_cevap
from app.basvuru_api import OGRENCI, _hata
from app.basvuru_islemleri import IsKuraliHatasi
from app.hoca_api import KOMISYON_YETKISI
from app.modeller import Kullanici
from app.okuma.yapay_zeka import YapayZeka, yapay_zeka_olustur
from app.veritabani import db_oturumu

router = APIRouter(prefix="/api")

EN_BUYUK_TOPLU_MB = 5


def cevaplayici() -> YapayZeka | None:
    """Testlerde app.dependency_overrides ile değiştirilir."""
    return yapay_zeka_olustur()


def _calistir(db: Session, islem):
    try:
        sonuc = islem()
    except IsKuraliHatasi as e:
        db.rollback()
        raise _hata(e)
    db.commit()
    return sonuc


@router.get("/soru-cevap")
def liste(ara: str = "", db: Session = Depends(db_oturumu)) -> list[dict]:
    ara = ara.strip()[:200]
    if ara:
        return [soru_cevap.herkese_gorunum(s) for _, s in soru_cevap.benzerleri(db, ara, sinir=0.15, en_cok=50)]
    return [soru_cevap.herkese_gorunum(s) for s in soru_cevap.yayindakiler(db)]


class SoruIstegi(BaseModel):
    metin: str = Field(max_length=2000)
    yine_de_sor: bool = False


@router.post("/soru-cevap/sorular")
def sor(istek: SoruIstegi, arka: BackgroundTasks, kullanici: Kullanici = Depends(OGRENCI),
        db: Session = Depends(db_oturumu), yz: YapayZeka | None = Depends(cevaplayici)) -> dict:
    sonuc = _calistir(db, lambda: soru_cevap.sor(db, kullanici, istek.metin, istek.yine_de_sor, yz))
    arka.add_task(bildirimler.gonder)
    return sonuc


@router.get("/soru-cevap/sorularim")
def sorularim(kullanici: Kullanici = Depends(OGRENCI), db: Session = Depends(db_oturumu)) -> list[dict]:
    return soru_cevap.sorularim(db, kullanici)


@router.post("/soru-cevap/sorular/{soru_id}/tatmin-olmadim")
def tatmin_olmadim(soru_id: int, arka: BackgroundTasks, kullanici: Kullanici = Depends(OGRENCI),
                   db: Session = Depends(db_oturumu)) -> dict:
    sonuc = _calistir(db, lambda: soru_cevap.tatmin_olmadim(db, kullanici, soru_id))
    arka.add_task(bildirimler.gonder)
    return sonuc


@router.get("/hoca/soru-cevap")
def komisyon_listesi(durum: str = "bekleyen", _: Kullanici = Depends(KOMISYON_YETKISI),
                     db: Session = Depends(db_oturumu)) -> dict:
    return soru_cevap.komisyon_listesi(db, durum)


class CevapIstegi(BaseModel):
    cevap: str = Field(max_length=5000)
    soru: str | None = Field(default=None, max_length=2000)
    yayinla: bool = True


@router.post("/hoca/soru-cevap/{soru_id}/cevap")
def cevapla(soru_id: int, istek: CevapIstegi, arka: BackgroundTasks, kullanici: Kullanici = Depends(KOMISYON_YETKISI),
            db: Session = Depends(db_oturumu)) -> dict:
    sonuc = _calistir(db, lambda: soru_cevap.cevapla(db, kullanici, soru_id, istek.cevap, istek.soru, istek.yayinla))
    arka.add_task(bildirimler.gonder)
    return sonuc


class YayinIstegi(BaseModel):
    yayinda: bool


@router.post("/hoca/soru-cevap/{soru_id}/yayin")
def yayin(soru_id: int, istek: YayinIstegi, _: Kullanici = Depends(KOMISYON_YETKISI),
          db: Session = Depends(db_oturumu)) -> dict:
    return _calistir(db, lambda: soru_cevap.yayin(db, soru_id, istek.yayinda))


@router.post("/hoca/soru-cevap/toplu")
async def toplu(dosya: UploadFile = File(...), yayinla: bool = Form(True),
                kullanici: Kullanici = Depends(KOMISYON_YETKISI), db: Session = Depends(db_oturumu)) -> dict:
    icerik = await dosya.read(EN_BUYUK_TOPLU_MB * 1024 * 1024 + 1)
    if len(icerik) > EN_BUYUK_TOPLU_MB * 1024 * 1024:
        raise _hata(IsKuraliHatasi(413, f"Dosya en çok {EN_BUYUK_TOPLU_MB} MB olabilir."))
    return _calistir(db, lambda: soru_cevap.toplu_yukle(db, kullanici, icerik, dosya.filename or "", yayinla))


@router.get("/hoca/soru-cevap/ornek.csv")
def ornek(_: Kullanici = Depends(KOMISYON_YETKISI)) -> Response:
    metin = ("Soru;Cevap;Yıl\n"
             "Stajımı iki farklı işyerinde yapabilir miyim?;Örnek cevap: komisyonun verdiği cevap buraya yazılır.;2025\n")
    return Response(("\ufeff" + metin).encode("utf-8"), media_type="text/csv",
                    headers={"Content-Disposition": 'attachment; filename="soru-cevap-ornek.csv"'})
