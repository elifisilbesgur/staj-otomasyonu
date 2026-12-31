"""Bildirimler: sitede (üst çubuktaki zil ve "Bildirimler" sayfası) her zaman görünür; kullanıcının seçtiği dış
kanallardan (e-posta; sonra Telegram, Teams, telefon bildirimi) da gider.

Bildirim, durum değişikliğiyle aynı işlemde kaydedilir. Dış kanallara gönderim kayıttan sonra arka planda yapılır
(`gonder`): önce her bildirim için kullanıcının açık kanallarına birer gönderim kaydı açılır, sonra kayıtlar
gönderilir. Gidemeyen kayıt 1, 5, 30 ve 120 dakika sonra yeniden denenir; sonra "hata"da kalır. Gönderim
başarısız olsa da karar etkilenmez, bildirim sitede durur.

Metinlere T.C. kimlik no, belge içeriği ve talebin nedeni yazılmaz.
"""

import logging
from collections.abc import Callable
from datetime import timedelta

from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import Session

from app import kanallar, saat
from app.modeller import KOMISYON, Basvuru, BasvuruDurumu, Bildirim, BildirimGonderimi, Kullanici, Rol
from app.veritabani import OturumYap

gunluk = logging.getLogger("bildirimler")

SAYFA = 20
YENIDEN_DENEME_DK = (1, 5, 30, 120)

# Konular: kullanıcı dış kanaldan hangilerini alacağını seçer. Sitede hepsi görünür.
KATEGORILER = {
    "durum": "Başvurunun durumu (inceleme, onay, ret, sonuç)",
    "duzeltme": "Düzeltme istekleri",
    "hatirlatma": "Süre hatırlatmaları",
    "soru": "Soru-cevap",
    "komisyon": "Komisyona gelen işler (yeni başvuru, talep, liste hatırlatması)",
}
OGRENCI_KATEGORILERI = ("durum", "duzeltme", "hatirlatma", "soru")

METINLER = {
    BasvuruDurumu.incelemede: (
        "Başvurun incelemeye alındı",
        "Karar verilene kadar başvurunu geri çekemez ve değiştiremezsin."),
    BasvuruDurumu.duzeltme_istendi: (
        "Hocan düzeltme istedi",
        "Hocanın notunu oku, istenen kısmı düzelt ve başvurunu yeniden gönder."),
    BasvuruDurumu.onaylandi: ("Başvurun onaylandı", "Listen staj bürosuna gönderilecek. Kabul formunun ıslak imzalı ve kaşeli aslını "
                                  "bölüm sekreterliğine ver."),
    BasvuruDurumu.reddedildi: ("Başvurun reddedildi", "Ret gerekçesi başvurunun sayfasında yazıyor."),
    BasvuruDurumu.eksik_var: (
        "Başvurun sana geri döndü",
        "Staj kurallarında bir değişiklik oldu. Eksikleri tamamlayıp başvurunu yeniden gönder."),
}
KATEGORI = {BasvuruDurumu.duzeltme_istendi: "duzeltme", BasvuruDurumu.eksik_var: "duzeltme"}


# --- yazma ---------------------------------------------------------------------------------


def yaz(db: Session, kullanici_id: int, baslik: str, metin: str, basvuru_id: int | None = None,
        kategori: str = "durum", adres: str | None = None) -> Bildirim:
    bildirim = Bildirim(kullanici_id=kullanici_id, basvuru_id=basvuru_id, baslik=baslik, metin=metin,
                        zaman=saat.simdi(), kategori=kategori, adres=adres)
    db.add(bildirim)
    return bildirim


def _rollere(db: Session, roller: tuple[Rol, ...], baslik: str, metin: str, basvuru_id: int | None,
             adres: str | None) -> None:
    for kullanici_id in db.scalars(select(Kullanici.id).where(Kullanici.rol.in_(roller), Kullanici.aktif)):
        yaz(db, kullanici_id, baslik, metin, basvuru_id, "komisyon", adres)


def komisyona(db: Session, baslik: str, metin: str, basvuru_id: int | None = None, adres: str | None = None) -> None:
    if adres is None and basvuru_id is not None:
        adres = f"/hoca/basvurular/{basvuru_id}"
    _rollere(db, KOMISYON, baslik, metin, basvuru_id, adres)


def buroya(db: Session, baslik: str, metin: str, basvuru_id: int | None = None) -> None:
    _rollere(db, (Rol.buro,), baslik, metin, basvuru_id, "/hoca/toplu-islem")


def ekle(db: Session, basvuru: Basvuru, durum: BasvuruDurumu, ek: str = "") -> Bildirim:
    baslik, metin = METINLER[durum]
    return yaz(db, basvuru.ogrenci_id, baslik, f"{metin} {ek}".strip(), basvuru.id, KATEGORI.get(durum, "durum"),
               "/basvurum" if durum in KATEGORI else "/basvurum/sonuc")


# --- kullanıcının ayarları -----------------------------------------------------------------------


def kategoriler(kullanici: Kullanici) -> dict[str, str]:
    if kullanici.rol == Rol.ogrenci:
        return {k: KATEGORILER[k] for k in OGRENCI_KATEGORILERI}
    return KATEGORILER


def ayarlari(kullanici: Kullanici) -> dict:
    """Kanal ve konu seçimleri. Yazılmamış olan açık sayılır."""
    kayitli = kullanici.bildirim_ayarlari or {}
    return {
        "kanallar": {k.ad: bool((kayitli.get("kanallar") or {}).get(k.ad, k.varsayilan)) for k in kanallar.KISISEL},
        "kategoriler": {k: bool((kayitli.get("kategoriler") or {}).get(k, True)) for k in kategoriler(kullanici)},
    }


def ayarlari_gorunum(db: Session, kullanici: Kullanici) -> dict:
    secim = ayarlari(kullanici)
    return {
        **secim,
        "kanal_bilgileri": [
            {"ad": k.ad, "metin": k.metin, "hazir": k.ayarli_mi(), "hedef": k.hedef_metni(db, kullanici),
             "baglanabilir": k.baglanabilir} for k in kanallar.KISISEL],
        # Komisyona: ortak kanallar (Teams) bilgi olarak; kişi seçmez
        "ortak_kanallar": [{"ad": k.ad, "metin": k.metin, "hazir": k.ayarli_mi()} for k in kanallar.ORTAK]
        if kullanici.rol in KOMISYON else [],
        "kategori_adlari": kategoriler(kullanici),
    }


def ayarlari_kaydet(db: Session, kullanici: Kullanici, kanal_secimi: dict[str, bool], kategori_secimi: dict[str, bool]) -> None:
    gecerli_kanal = {k.ad for k in kanallar.KISISEL}
    simdiki = ayarlari(kullanici)
    simdiki["kanallar"].update({k: bool(v) for k, v in kanal_secimi.items() if k in gecerli_kanal})
    simdiki["kategoriler"].update({k: bool(v) for k, v in kategori_secimi.items() if k in kategoriler(kullanici)})
    kullanici.bildirim_ayarlari = simdiki


# --- okuma ---------------------------------------------------------------------------------


def _satir(b: Bildirim) -> dict:
    return {"id": b.id, "baslik": b.baslik, "metin": b.metin, "zaman": b.zaman, "okundu": b.okunma is not None,
            "kategori": b.kategori, "adres": b.adres}


def okunmamis_sayisi(db: Session, kullanici: Kullanici) -> int:
    return db.scalar(select(func.count()).select_from(Bildirim).where(
        Bildirim.kullanici_id == kullanici.id, Bildirim.okunma.is_(None)))


def son_bildirimler(db: Session, kullanici: Kullanici, once: int | None = None, kac: int = SAYFA) -> dict:
    """En yeniden eskiye. once: bu numaradan eskiler (sayfa sayfa okumak için)."""
    sorgu = select(Bildirim).where(Bildirim.kullanici_id == kullanici.id)
    if once is not None:
        sorgu = sorgu.where(Bildirim.id < once)
    liste = db.scalars(sorgu.order_by(Bildirim.id.desc()).limit(kac + 1)).all()
    return {"okunmamis": okunmamis_sayisi(db, kullanici), "bildirimler": [_satir(b) for b in liste[:kac]],
            "devami_var": len(liste) > kac}


def okundu_isaretle(db: Session, kullanici: Kullanici, en_son_id: int) -> None:
    """Ekranda görünen son bildirime kadar; o sırada gelen yenisi okunmamış kalır."""
    db.execute(update(Bildirim).where(
        Bildirim.kullanici_id == kullanici.id, Bildirim.okunma.is_(None), Bildirim.id <= en_son_id,
    ).values(okunma=saat.simdi()))


# --- dış kanallara gönderim --------------------------------------------------------------------


def _ortak_kanal_alicisi(db: Session) -> int | None:
    return db.scalar(select(func.min(Kullanici.id)).where(Kullanici.rol.in_(KOMISYON), Kullanici.aktif))


def _dagit(db: Session) -> bool:
    """Sıradaki bir bildirim için gönderim kayıtlarını açar. Sırada bildirim kalmadıysa False."""
    bildirim = db.scalar(select(Bildirim).where(Bildirim.dagitim.is_(None))
                         .order_by(Bildirim.id).limit(1).with_for_update(skip_locked=True))
    if bildirim is None:
        return False
    alici = db.get(Kullanici, bildirim.kullanici_id)
    secim = ayarlari(alici)
    if alici.aktif and secim["kategoriler"].get(bildirim.kategori, True):
        for kanal in kanallar.KISISEL:
            # Bağlanması gereken kanal (Telegram, telefon) yalnızca bağlıysa
            if secim["kanallar"][kanal.ad] and (not kanal.baglanabilir or kanal.hedef_metni(db, alici)):
                db.add(BildirimGonderimi(bildirim_id=bildirim.id, kanal=kanal.ad, durum="bekliyor", deneme=0))
    if bildirim.kategori == "komisyon" and alici.id == _ortak_kanal_alicisi(db):
        # Aynı olay her komisyon üyesine ayrı bildirim olarak yazılır; ortak kanala bir kez gider
        for kanal in kanallar.ORTAK:
            if kanal.ayarli_mi():
                db.add(BildirimGonderimi(bildirim_id=bildirim.id, kanal=kanal.ad, durum="bekliyor", deneme=0))
    bildirim.dagitim = saat.simdi()
    db.commit()
    return True


def _gonderim_yap(db: Session) -> bool:
    simdi = saat.simdi()
    kayit = db.scalar(select(BildirimGonderimi).where(
        BildirimGonderimi.durum == "bekliyor",
        or_(BildirimGonderimi.sonraki_deneme.is_(None), BildirimGonderimi.sonraki_deneme <= simdi),
    ).order_by(BildirimGonderimi.id).limit(1).with_for_update(skip_locked=True))
    if kayit is None:
        return False
    bildirim = kayit.bildirim
    alici = db.get(Kullanici, bildirim.kullanici_id)
    kanal = kanallar.bul(kayit.kanal)
    kayit.deneme += 1
    try:
        gitti = kanal is not None and kanal.gonder(db, alici, bildirim)
        kayit.durum, kayit.hata, kayit.sonraki_deneme = ("gonderildi" if gitti else "gonderilmedi"), None, None
    except kanallar.KanalHatasi as e:
        gunluk.warning("Bildirim %s %s ile gönderilemedi (%s. deneme): %s", bildirim.id, kayit.kanal, kayit.deneme, e)
        kayit.hata = str(e)[:200]
        if kayit.deneme > len(YENIDEN_DENEME_DK):
            kayit.durum, kayit.sonraki_deneme = "hata", None
        else:
            kayit.sonraki_deneme = simdi + timedelta(minutes=YENIDEN_DENEME_DK[kayit.deneme - 1])
    db.commit()
    return True


def gonder(oturum_yap: Callable[[], Session] = OturumYap) -> None:
    """Sıradaki bildirimleri dağıtır ve zamanı gelen gönderimleri yapar. Aynı anda çalışan iki tur aynısını almaz."""
    with oturum_yap() as db:
        while _dagit(db):
            pass
        while _gonderim_yap(db):
            pass


# Eski ad: kararlardan sonra arka planda çağrılır.
epostalari_gonder = gonder
