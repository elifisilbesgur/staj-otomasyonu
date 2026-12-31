"""Onaydan sonra iptal ve tarih değişikliği talebi (hocanın isteği, 23 Aralık 2026).

Öğrenci, onaylanmış stajı için talep açar; işyerinden kaynaklı, sağlık ya da başka çok geçerli bir neden yazması
zorunludur. Başvuru, komisyon karar verene kadar aynen kalır. Kararı komisyon üyelerinden biri verir:

- İptal kabul edilirse başvuru "İptal" olur, öğrenci yeni başvuru yapabilir.
- Tarih değişikliği kabul edilirse yeni başlangıç ve sistemin hesapladığı bitiş yazılır. SGK girişi eski tarihle
  istenmiş olabileceği için başvuru "Onaylandı" durumuna döner ve yeni haftasının SGK listesine girer.
- Listesi büroya iletilmiş başvuruda kabul edilen talep staj bürosuna da bildirilir.
"""

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import ayarlar, bildirimler, saat, sgk_listesi
from app.basvuru_islemleri import IsKuraliHatasi, durum_degistir, gunleri_hesapla, islem_yaz, sure_uyarisi
from app.modeller import AkademikTakvim, Basvuru, BasvuruDurumu, Kullanici, StajTuru, Talep
from app.tarih import gerekce_gecerli_mi, okunur_tarih

IPTAL, TARIH = "iptal", "tarih"
TURLER = {IPTAL: "İptal", TARIH: "Tarih değişikliği"}
NEDENLER = {"isyeri": "İşyerinden kaynaklı", "saglik": "Sağlık", "diger": "Başka geçerli bir neden"}
DURUMLAR = {"bekliyor": "Karar bekliyor", "onaylandi": "Kabul edildi", "reddedildi": "Kabul edilmedi",
            "geri_alindi": "Geri alındı"}
TALEP_DURUMLARI = {BasvuruDurumu.onaylandi.value, BasvuruDurumu.buroda.value, BasvuruDurumu.stajda.value}
BUROYA_GIDEN = {BasvuruDurumu.buroda.value, BasvuruDurumu.stajda.value}


def bekleyen(basvuru: Basvuru) -> Talep | None:
    return next((t for t in basvuru.talepler if t.durum == "bekliyor"), None)


def acilabilen_turler(basvuru: Basvuru) -> list[str]:
    """Başlamış stajın tarihi değişmez; iptal stajın son gününe kadar istenebilir."""
    if basvuru.durum not in TALEP_DURUMLARI or bekleyen(basvuru) is not None:
        return []
    bugun = saat.bugun()
    turler = [TARIH] if bugun < basvuru.baslangic else []
    return turler + ([IPTAL] if bugun <= basvuru.bitis else [])


def _yeni_gunler(db: Session, basvuru: Basvuru, baslangic: date | None, gerekce: str | None) -> tuple[date, str | None]:
    """Yeni başlangıcı başvurudaki kurallarla denetler; bitişi ve gerekiyorsa gerekçeyi döndürür."""
    if baslangic is None:
        raise IsKuraliHatasi(422, "Yeni başlangıç tarihini seç.")
    if baslangic == basvuru.baslangic:
        raise IsKuraliHatasi(422, "Yeni tarih şimdiki başlangıçla aynı.")
    if baslangic <= saat.bugun():
        raise IsKuraliHatasi(422, "Yeni başlangıç bugünden sonra olmalı.")
    donem = basvuru.donem
    if baslangic.year != donem.yil:
        raise IsKuraliHatasi(422, f"Tarih yalnızca {donem.yil} yılı içinde değişir. Başka bir yıl için iptal isteyip "
                                  "yeni başvuru yap.")
    gunler = gunleri_hesapla(db, donem, baslangic, basvuru.cumartesi, basvuru.isaretli_gunler, basvuru.gun_sayisi,
                              frozenset({basvuru.gun_sayisi}))
    if gunler.gerekce_gerekli and not gerekce_gecerli_mi(gerekce):
        raise IsKuraliHatasi(422, "Yeni tarih önerilen günde değil. Neden o gün başlayacağını en az iki kelimeyle "
                                  "açıkla.", {"kod": "gerekce_gerekli"})
    if donem.staj_turu == StajTuru.yaz:
        guz = db.scalar(select(AkademikTakvim.baslangic).where(
            AkademikTakvim.akademik_yil == f"{donem.yil}-{donem.yil + 1}", AkademikTakvim.olay == "guz_yariyili"))
        if guz is not None and gunler.bitis >= guz:
            raise IsKuraliHatasi(422, f"Bu tarihle staj {okunur_tarih(gunler.bitis)} günü biter; güz dersleri "
                                      f"{okunur_tarih(guz)} başlıyor. Daha erken bir gün seç.")
    cakisan = db.scalar(select(Basvuru).where(
        Basvuru.ogrenci_id == basvuru.ogrenci_id, Basvuru.id != basvuru.id,
        Basvuru.durum.notin_((BasvuruDurumu.iptal.value, BasvuruDurumu.reddedildi.value)),
        Basvuru.baslangic <= gunler.bitis, Basvuru.bitis >= baslangic).limit(1))
    if cakisan is not None:
        raise IsKuraliHatasi(422, f"Yeni tarih, {okunur_tarih(cakisan.baslangic)} - {okunur_tarih(cakisan.bitis)} "
                                  "tarihli diğer stajınla çakışıyor.")
    return gunler.bitis, gerekce.strip() if gunler.gerekce_gerekli else None


def ac(db: Session, basvuru: Basvuru, ogrenci: Kullanici, tur: str, neden_turu: str, aciklama: str,
       yeni_baslangic: date | None = None, baslangic_gerekcesi: str | None = None) -> Talep:
    if tur not in TURLER:
        raise IsKuraliHatasi(422, "Talep iptal ya da tarih değişikliği olmalı.")
    if bekleyen(basvuru) is not None:
        raise IsKuraliHatasi(409, "Karar bekleyen bir talebin var. Yenisi için önce onu geri al.")
    if tur not in acilabilen_turler(basvuru):
        if basvuru.durum not in TALEP_DURUMLARI:
            raise IsKuraliHatasi(409, "Talep yalnızca onaylanmış staj için açılır.")
        raise IsKuraliHatasi(409, "Stajın başladığı için tarihi değiştirilemez." if tur == TARIH
                             else "Stajın bittiği için iptal edilemez.")
    if neden_turu not in NEDENLER:
        raise IsKuraliHatasi(422, "Talebinin nedenini seç.")
    if not gerekce_gecerli_mi(aciklama):
        raise IsKuraliHatasi(422, "Nedenini en az iki kelimeyle açıkla.")
    talep = Talep(basvuru_id=basvuru.id, tur=tur, neden_turu=neden_turu, aciklama=aciklama.strip(),
                  eski_baslangic=basvuru.baslangic, eski_bitis=basvuru.bitis, durum="bekliyor",
                  zaman=saat.simdi(), gun=saat.bugun())
    if tur == TARIH:
        talep.yeni_baslangic = yeni_baslangic
        talep.yeni_bitis, talep.baslangic_gerekcesi = _yeni_gunler(db, basvuru, yeni_baslangic, baslangic_gerekcesi)
    db.add(talep)
    db.flush()
    db.refresh(basvuru, ["talepler"])
    islem_yaz(db, "talep_acildi", kullanici_id=ogrenci.id, basvuru_id=basvuru.id, yeni=tur,
              ayrinti={"talep": talep.id})
    ad = ogrenci.ad_soyad or ogrenci.ogrenci_no
    bildirimler.komisyona(db, f"Yeni talep: {TURLER[tur].lower() if tur == TARIH else 'staj iptali'}", (
        f"{ad}, {okunur_tarih(basvuru.baslangic)} günü başlayacak stajı için talep gönderdi. Nedenini "
        "\"Başvurular\" sayfasının \"Talepler\" sekmesinden okuyup karar ver."), basvuru.id)
    return talep


def geri_al(db: Session, basvuru: Basvuru, ogrenci: Kullanici) -> Talep:
    talep = bekleyen(basvuru)
    if talep is None:
        raise IsKuraliHatasi(409, "Karar bekleyen bir talebin yok.")
    talep.durum = "geri_alindi"
    islem_yaz(db, "talep_geri_alindi", kullanici_id=ogrenci.id, basvuru_id=basvuru.id, yeni=talep.tur,
              ayrinti={"talep": talep.id})
    return talep


def karar_ver(db: Session, basvuru: Basvuru, uye: Kullanici, talep_id: int, kabul: bool, notu: str | None) -> Talep:
    talep = bekleyen(basvuru)
    if talep is None or talep.id != talep_id:
        raise IsKuraliHatasi(409, "Bu talep artık karar beklemiyor.")
    notu = (notu or "").strip() or None
    if not kabul and notu is None:
        raise IsKuraliHatasi(422, "Talebi neden kabul etmediğini yaz; öğrenci bunu görecek.")
    if kabul:
        if basvuru.durum not in TALEP_DURUMLARI:
            raise IsKuraliHatasi(409, "Bu başvuru artık onaylı değil; talep kabul edilemez.")
        _uygula(db, basvuru, uye, talep)
    talep.durum = "onaylandi" if kabul else "reddedildi"
    talep.cevaplayan_id, talep.cevap_zamani, talep.cevap_notu = uye.id, saat.simdi(), notu
    islem_yaz(db, "talep_karari", kullanici_id=uye.id, basvuru_id=basvuru.id, eski=talep.tur, yeni=talep.durum,
              neden=notu, ayrinti={"talep": talep.id})
    _ogrenciye_bildir(db, basvuru, talep)
    db.flush()
    db.refresh(talep, ["cevaplayan"])
    return talep


def _uygula(db: Session, basvuru: Basvuru, uye: Kullanici, talep: Talep) -> None:
    buroda = basvuru.durum in BUROYA_GIDEN
    kim = f"{basvuru.ogrenci.ad_soyad} ({basvuru.ogrenci.ogrenci_no})"
    if talep.tur == IPTAL:
        durum_degistir(db, basvuru, BasvuruDurumu.iptal, uye.id, "Öğrencinin iptal talebi kabul edildi.")
        if buroda:
            bildirimler.buroya(db, "Staj iptal edildi", (
                f"{kim} stajı yapmayacak. {okunur_tarih(basvuru.baslangic)} başlangıçlı SGK girişini yapma; "
                "yaptıysan iptal et."), basvuru.id)
        return
    # Talepten sonra tatiller ya da öğrencinin diğer stajı değişmiş olabilir; tarih yeniden hesaplanır
    talep.yeni_bitis, _ = _yeni_gunler(db, basvuru, talep.yeni_baslangic, talep.baslangic_gerekcesi)
    basvuru.baslangic, basvuru.bitis = talep.yeni_baslangic, talep.yeni_bitis
    basvuru.baslangic_gerekcesi = talep.baslangic_gerekcesi
    islem_yaz(db, "gunler_degisti", kullanici_id=uye.id, basvuru_id=basvuru.id,
              eski=f"{talep.eski_baslangic.isoformat()} {talep.eski_bitis.isoformat()}",
              yeni=f"{basvuru.baslangic.isoformat()} {basvuru.bitis.isoformat()}",
              neden="Öğrencinin tarih değişikliği talebi kabul edildi.")
    durum_degistir(db, basvuru, BasvuruDurumu.onaylandi, uye.id,
                   "Staj tarihi değişti; yeni haftasının SGK listesiyle büroya yeniden iletilecek.")
    if buroda:
        bildirimler.buroya(db, "Staj tarihi değişti", (
            f"{kim} için {okunur_tarih(talep.eski_baslangic)} başlangıçlı SGK girişini yapma; yaptıysan düzelt. "
            f"Staj {okunur_tarih(basvuru.baslangic)} - {okunur_tarih(basvuru.bitis)} arasında yapılacak, yeni "
            "liste komisyondan gelecek."), basvuru.id)


def _ogrenciye_bildir(db: Session, basvuru: Basvuru, talep: Talep) -> None:
    if talep.durum == "reddedildi":
        baslik = "Talebin kabul edilmedi"
        metin = "Stajın onaylanan tarihlerle sürüyor. Komisyonun notu başvurunun sayfasında yazıyor."
    elif talep.tur == IPTAL:
        baslik, metin = "Stajın iptal edildi", "İptal talebin kabul edildi. İstersen yeni bir başvuru yapabilirsin."
    else:
        baslik = "Staj tarihin değişti"
        metin = f"Yeni tarihlerin: {okunur_tarih(basvuru.baslangic)} - {okunur_tarih(basvuru.bitis)}."
    bildirimler.yaz(db, basvuru.ogrenci_id, baslik, metin, basvuru.id)


# --- görünüm --------------------------------------------------------------------------------


def _uyarilar(db: Session, talep: Talep) -> list[str]:
    """Bekleyen talepte komisyonun bakması gerekenler; hiçbiri kararı engellemez."""
    if talep.durum != "bekliyor":
        return []
    basvuru, uyarilar = talep.basvuru, []
    en_az = ayarlar.deger(db, basvuru.donem_id, "talep_en_az_gun_once")
    kalan = (talep.eski_baslangic - talep.gun).days
    if kalan < en_az:
        uyarilar.append("Talep staj başladıktan sonra yapıldı." if kalan <= 0 else
                        f"Talep, staja {kalan} gün kala yapıldı; en az {en_az} gün önce yapılmalıydı.")
    if basvuru.durum in BUROYA_GIDEN:
        uyarilar.append("SGK bilgileri büroya iletildi; kabul edersen büroya da bildirilir.")
    if talep.tur == TARIH:
        gec = sure_uyarisi(db, basvuru.donem, talep.yeni_baslangic, talep.gun)
        if gec:
            uyarilar.append(f"Yeni tarih için: {gec}")
        son_gun = sgk_listesi.son_hazirlik_gunu(sgk_listesi.pazartesi(talep.yeni_baslangic))
        if saat.bugun() > son_gun:
            uyarilar.append(f"Yeni haftanın SGK listesi {okunur_tarih(son_gun)} günü hazır olmalıydı.")
    return uyarilar


def gorunum(db: Session, talep: Talep, komisyona: bool = False) -> dict:
    """Kararı hangi üyenin verdiği yalnızca görevlilere gider."""
    veri = {
        "id": talep.id, "tur": talep.tur, "tur_metni": TURLER[talep.tur],
        "neden_turu": talep.neden_turu, "neden": NEDENLER[talep.neden_turu], "aciklama": talep.aciklama,
        "eski_baslangic": talep.eski_baslangic, "eski_bitis": talep.eski_bitis,
        "yeni_baslangic": talep.yeni_baslangic, "yeni_bitis": talep.yeni_bitis,
        "baslangic_gerekcesi": talep.baslangic_gerekcesi,
        "durum": talep.durum, "durum_metni": DURUMLAR[talep.durum], "zaman": talep.zaman,
        "cevap_zamani": talep.cevap_zamani, "cevap_notu": talep.cevap_notu,
    }
    if komisyona:
        veri["cevaplayan"] = talep.cevaplayan and (talep.cevaplayan.ad_soyad or talep.cevaplayan.eposta)
        veri["uyarilar"] = _uyarilar(db, talep)
    return veri


def ogrencinin_stajlari(db: Session, ogrenci: Kullanici) -> list[dict]:
    """Talep açılabilen ya da daha önce talebi olmuş başvurular, yenisi önce."""
    basvurular = db.scalars(select(Basvuru).where(Basvuru.ogrenci_id == ogrenci.id).order_by(Basvuru.id.desc()))
    return [{
        "basvuru_id": b.id, "staj_turu": b.staj_turu, "kacinci_staj": b.kacinci_staj, "baslangic": b.baslangic,
        "bitis": b.bitis, "cumartesi": b.cumartesi, "isaretli_gunler": b.isaretli_gunler, "gun_sayisi": b.gun_sayisi,
        "durum": b.durum, "acilabilen": acilabilen_turler(b),
        "en_az_gun": ayarlar.deger(db, b.donem_id, "talep_en_az_gun_once"),
        "gec": (b.baslangic - saat.bugun()).days < ayarlar.deger(db, b.donem_id, "talep_en_az_gun_once"),
        "talepler": [gorunum(db, t) for t in reversed(b.talepler)],
    } for b in basvurular if b.talepler or acilabilen_turler(b)]
