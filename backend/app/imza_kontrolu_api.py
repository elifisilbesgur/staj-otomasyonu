"""İmza ve kaşe kontrolünü komisyonun yeniden başlatması (app.imza_kontrolu).

- POST /api/hoca/belgeler/{id}/imza-kontrolu: kontrolü şimdi yeniden yapar (ör. servis çalışmadıysa)
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import imza_kontrolu
from app.hoca_api import KOMISYON_YETKISI
from app.modeller import Belge, Kullanici
from app.okuma.yapay_zeka import YapayZeka, imza_yapay_zekasi_olustur
from app.veritabani import db_oturumu

router = APIRouter(prefix="/api/hoca")


def kontrolcu() -> YapayZeka | None:
    """Testlerde app.dependency_overrides ile değiştirilir."""
    return imza_yapay_zekasi_olustur()


@router.post("/belgeler/{belge_id}/imza-kontrolu")
def yeniden(belge_id: int, _: Kullanici = Depends(KOMISYON_YETKISI), db: Session = Depends(db_oturumu),
            yz: YapayZeka | None = Depends(kontrolcu)) -> dict:
    belge = db.get(Belge, belge_id)
    if belge is None or belge.tur not in imza_kontrolu.KONTROL_EDILEN_TURLER:
        raise HTTPException(404, {"mesaj": "Bu belgede imza kontrolü yapılmaz."})
    imza_kontrolu.kontrol_et(db, belge, yz)
    db.commit()
    return imza_kontrolu.gorunum(belge)
