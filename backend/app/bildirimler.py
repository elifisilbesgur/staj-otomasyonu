"""Bildirimler: öğrencinin ana sayfasında, komisyonun ve büronun "Başvurular" sayfasında görünür; e-posta sunucusu
ayarlıysa e-postayla da gider.

Bildirim, durum değişikliğiyle aynı işlemde kaydedilir; e-posta kayıttan sonra arka planda gönderilir.
E-posta gidemezse karar etkilenmez, bildirim ana sayfada durur. Metinlere T.C. kimlik no, belge
içeriği ve talebin nedeni yazılmaz.
"""

import logging
from collections.abc import Callable

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app import eposta, saat
from app.modeller import KOMISYON, Basvuru, BasvuruDurumu, Bildirim, Kullanici, Rol
from app.veritabani import OturumYap

gunluk = logging.getLogger("bildirimler")

SON_KAC = 10

METINLER = {
    BasvuruDurumu.incelemede: (
        "Başvurun incelemeye alındı",
        "Karar verilene kadar başvurunu geri çekemez ve değiştiremezsin."),
    BasvuruDurumu.duzeltme_istendi: (
        "Hocan düzeltme istedi",
        "Hocanın notunu oku, istenen kısmı düzelt ve başvurunu yeniden gönder."),
    BasvuruDurumu.onaylandi: ("Başvurun onaylandı", "Listen staj bürosuna gönderilecek."),
    BasvuruDurumu.reddedildi: ("Başvurun reddedildi", "Ret gerekçesi başvurunun sayfasında yazıyor."),
    BasvuruDurumu.eksik_var: (
        "Başvurun sana geri döndü",
        "Staj kurallarında bir değişiklik oldu. Eksikleri tamamlayıp başvurunu yeniden gönder."),
}


def yaz(db: Session, kullanici_id: int, baslik: str, metin: str, basvuru_id: int | None = None) -> Bildirim:
    bildirim = Bildirim(kullanici_id=kullanici_id, basvuru_id=basvuru_id, baslik=baslik, metin=metin,
                        zaman=saat.simdi(), eposta_durumu="bekliyor")
    db.add(bildirim)
    return bildirim


def _rollere(db: Session, roller: tuple[Rol, ...], baslik: str, metin: str, basvuru_id: int | None) -> None:
    for kullanici_id in db.scalars(select(Kullanici.id).where(Kullanici.rol.in_(roller), Kullanici.aktif)):
        yaz(db, kullanici_id, baslik, metin, basvuru_id)


def komisyona(db: Session, baslik: str, metin: str, basvuru_id: int | None = None) -> None:
    _rollere(db, KOMISYON, baslik, metin, basvuru_id)


def buroya(db: Session, baslik: str, metin: str, basvuru_id: int | None = None) -> None:
    _rollere(db, (Rol.buro,), baslik, metin, basvuru_id)


def ekle(db: Session, basvuru: Basvuru, durum: BasvuruDurumu, ek: str = "") -> Bildirim:
    baslik, metin = METINLER[durum]
    return yaz(db, basvuru.ogrenci_id, baslik, f"{metin} {ek}".strip(), basvuru.id)


def son_bildirimler(db: Session, kullanici: Kullanici) -> dict:
    liste = db.scalars(select(Bildirim).where(Bildirim.kullanici_id == kullanici.id)
                       .order_by(Bildirim.id.desc()).limit(SON_KAC)).all()
    okunmamis = db.scalar(select(func.count()).select_from(Bildirim).where(
        Bildirim.kullanici_id == kullanici.id, Bildirim.okunma.is_(None)))
    return {"okunmamis": okunmamis, "bildirimler": [
        {"id": b.id, "baslik": b.baslik, "metin": b.metin, "zaman": b.zaman, "okundu": b.okunma is not None}
        for b in liste]}


def okundu_isaretle(db: Session, kullanici: Kullanici, en_son_id: int) -> None:
    """Ekranda görünen son bildirime kadar; o sırada gelen yenisi okunmamış kalır."""
    db.execute(update(Bildirim).where(
        Bildirim.kullanici_id == kullanici.id, Bildirim.okunma.is_(None), Bildirim.id <= en_son_id,
    ).values(okunma=saat.simdi()))


def epostalari_gonder(oturum_yap: Callable[[], Session] = OturumYap) -> None:
    """Bekleyen e-postaları gönderir. Her biri bir kez denenir; aynı anda çalışan iki tur aynısını almaz."""
    while True:
        with oturum_yap() as db:
            bildirim = db.scalar(select(Bildirim).where(Bildirim.eposta_durumu == "bekliyor")
                                 .order_by(Bildirim.id).limit(1).with_for_update(skip_locked=True))
            if bildirim is None:
                return
            alici = db.get(Kullanici, bildirim.kullanici_id)
            try:
                gitti = eposta.gonder(alici.eposta, f"Staj: {bildirim.baslik}",
                                      f"{bildirim.metin}\n\nAyrıntı için staj sistemine giriş yap.")
                bildirim.eposta_durumu = "gonderildi" if gitti else "gonderilmedi"
            except eposta.EpostaHatasi as e:
                gunluk.warning("Bildirim %s e-postayla gönderilemedi: %s", bildirim.id, e)
                bildirim.eposta_durumu = "hata"
            db.commit()
