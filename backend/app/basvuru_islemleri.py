"""Başvurunun iş kuralları: günler, belge, düzeltme, EK-3, onay, gönderim ve durum.

Uç noktalar (app.basvuru_api) yalnızca bu fonksiyonları çağırır. Her değişiklikten sonra
kontroller yeniden çalışır ve başvurunun durumu yeniden hesaplanır. Her durum geçişi,
yükleme, düzeltme ve onay işlem kaydına kim, ne zaman, neden bilgisiyle yazılır.
"""

from dataclasses import dataclass
from datetime import date, timedelta

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app import ayarlar, bildirimler, saat, sifreleme
from app.form_alanlari import OKUL_BELGELERI, adim_durumlari, katki_isteniyor, okul_belgeleri
from app.gecerli import BELIRSIZ, GecerliBelge, gecerli_belge
from app.kontrol_listesi import donem_maddeleri, sart_ile_duranlar
from app.kontroller import ENGELLEYEN, Baglam, Kontrolcu, MaddeSonucu
from app.modeller import (
    OGRENCIDE_DURUMLAR,
    AkademikTakvim,
    Basvuru,
    BasvuruDurumu,
    Belge,
    BelgeResmi,
    Donem,
    IslemKaydi,
    Izin,
    KontrolSonucuKaydi,
    Kullanici,
    Onay,
    StajTuru,
)
from app.takvim import bahar_butunlemesi_son_gun, takvimi_yukle
from app.tarih import (
    CUMARTESI,
    HAFTA_ICI,
    HAFTA_ICI_VE_CUMARTESI,
    TakvimEksikHatasi,
    basvuru_son_gunu,
    bitis_hesapla,
    donem_ici_baslangic_kontrol,
    ayin_son_gunu_uyarisi,
    ayin_son_gununden_sonra_mi,
    gec_basvuru_mu,
    gerekce_gecerli_mi,
    ilk_staj_gunu,
    okunur_tarih,
    yaz_baslangic_kontrol,
)


class IsKuraliHatasi(Exception):
    """Öğrencinin isteği kurala uymuyor; mesaj öğrenciye gösterilir."""

    def __init__(self, durum_kodu: int, mesaj: str, ayrinti: dict | None = None):
        self.durum_kodu = durum_kodu
        self.ayrinti = ayrinti or {}
        super().__init__(mesaj)


BELGE_TURLERI = ("EK-1", "EK-1A", "EK-2")
STAJ_ADLARI = {StajTuru.yaz.value: "yaz stajı", StajTuru.donem_ici.value: "dönem içi staj"}


def kabul_formu(staj_turu: str) -> str:
    """İşyerinin imzaladığı form: yaz stajında EK-1, dönem içi stajda EK-1A."""
    return "EK-1A" if staj_turu == StajTuru.donem_ici.value else "EK-1"


# EK-3 sütunlarında "kabul formu": başvurunun türüne göre EK-1 ya da EK-1A
KABUL = "kabul"

# EK-3 sütunları (güncel_ayarlar 6. bölüm). A (sıra no) Excel alınırken verilir.
EK3_OGRENCI = [
    ("B", "Adı soyadı", KABUL, "ad_soyad"),
    ("C", "T.C. kimlik no", KABUL, "tc_kimlik_no"),
    ("D", "Bölümü", KABUL, "bolum"),
    ("E", "Öğrenci numarası", KABUL, "ogrenci_no"),
    ("F", "Cep telefonu", KABUL, "telefon"),
    ("G", "Doğum tarihi", KABUL, "dogum_tarihi"),
    ("H", "Cumartesi dahil mi", KABUL, "cumartesi"),
    ("I", "Başlangıç tarihi", KABUL, "staj_baslama"),
    ("J", "Bitiş tarihi", KABUL, "staj_bitis"),
    ("K", "Gün sayısı", KABUL, "gun_sayisi"),
    ("L", "E-posta", KABUL, "eposta"),
    ("M", "Stajın adı", KABUL, "staj_adi"),
]
# Yalnızca EK-2 istenen stajda; diğerlerinde işletme bölümü yoktur.
EK3_ISLETME = [
    ("N", "İşletme adı", KABUL, "isyeri_adi"),
    ("O", "İşletme adresi", "EK-2", "firma_adresi"),
    ("P", "Çalışan sayısı", KABUL, "calisan_sayisi"),
    ("Q", "İlgili kişi telefonu", KABUL, "yetkili_telefon"),
    ("R", "Vergi numarası", "EK-2", "vergi_no"),
    ("S", "Vergi dairesi", "EK-2", "vergi_dairesi"),
    ("T", "Banka adı", "EK-2", "banka_sube"),
    ("U", "IBAN", "EK-2", "iban"),
]

DURUM_METINLERI = {
    "taslak": "Taslak", "eksik_var": "Eksik var", "onay_bekliyor": "Onay bekliyor",
    "komisyonda": "Komisyonda", "incelemede": "İncelemede", "duzeltme_istendi": "Düzeltme istendi", "onaylandi": "Onaylandı",
    "buroda": "Büroda", "stajda": "Stajda", "belgeler_bekleniyor": "Belgeler bekleniyor",
    "degerlendirmede": "Değerlendirmede", "tamamlandi": "Tamamlandı", "basarisiz": "Kabul edilmedi", "reddedildi": "Reddedildi",
    "iptal": "İptal",
}


# --- işlem kaydı ------------------------------------------------------------------


def islem_yaz(
    db: Session, islem: str, *, kullanici_id: int | None, basvuru_id: int | None = None,
    belge_id: int | None = None, eski=None, yeni=None, neden: str | None = None, ayrinti=None,
) -> None:
    db.add(IslemKaydi(
        kullanici_id=kullanici_id, basvuru_id=basvuru_id, belge_id=belge_id, islem=islem,
        eski=None if eski is None else str(eski)[:100], yeni=None if yeni is None else str(yeni)[:100],
        neden=neden, ayrinti=ayrinti, zaman=saat.simdi(),
    ))


# --- dönem ve günler ----------------------------------------------------------------


def donem_bul(db: Session, staj_turu: str, yil: int) -> Donem:
    if staj_turu not in STAJ_ADLARI:
        raise IsKuraliHatasi(422, "Staj türü yaz ya da dönem içi olmalı.")
    donem = db.scalar(select(Donem).where(Donem.yil == yil, Donem.staj_turu == StajTuru(staj_turu)))
    if donem is None:
        raise IsKuraliHatasi(422, f"{yil} {STAJ_ADLARI[staj_turu]} dönemi tanımlı değil.")
    return donem


def yaz_donemi(db: Session, yil: int) -> Donem:
    return donem_bul(db, StajTuru.yaz.value, yil)


def guncel_yaz_yili() -> int:
    """Öğrenciye gösterilen yaz dönemi: eylül bitince sıra sonraki yaza gelir."""
    bugun = saat.bugun()
    return bugun.year if bugun.month <= 9 else bugun.year + 1


def akademik_yil(yil: int) -> str:
    return f"{yil - 1}-{yil}"


def sayilan_gunler(cumartesi: bool, isaretli_gunler: list[int] | None = None) -> frozenset[int]:
    """Haftanın staj günü sayılan günleri. Dönem içi stajda yalnızca EK-1A'da işaretlenen günler."""
    if isaretli_gunler is not None:
        return frozenset(isaretli_gunler)
    return HAFTA_ICI_VE_CUMARTESI if cumartesi else HAFTA_ICI


def basvurunun_gunleri(basvuru: Basvuru) -> frozenset[int]:
    return sayilan_gunler(basvuru.cumartesi, basvuru.isaretli_gunler)


def _isaretli_gunleri_denetle(db: Session, donem: Donem, isaretli: list[int] | None, cumartesi: bool) -> None:
    """Dönem içi staj: haftada en az 3 gün; cumartesi kutusu ile cumartesi sorusunun cevabı aynı."""
    if donem.staj_turu != StajTuru.donem_ici:
        if isaretli is not None:
            raise IsKuraliHatasi(422, "Gün işaretleme yalnızca dönem içi stajda olur.")
        return
    en_az = ayarlar.deger(db, donem.id, "donem_ici_haftalik_en_az_gun")
    gunler = set(isaretli or [])
    if not gunler <= HAFTA_ICI_VE_CUMARTESI:
        raise IsKuraliHatasi(422, "Pazartesiden cumartesiye kadar olan günleri işaretleyebilirsin.")
    if len(gunler) < en_az:
        raise IsKuraliHatasi(422, f"Dönem içi stajda haftada en az {en_az} gün işaretlemelisin.",
                             {"kod": "gun_sayisi_az"})
    if (CUMARTESI in gunler) != cumartesi:
        raise IsKuraliHatasi(422, "Cumartesi günü işaretiyle cumartesi çalışma cevabı aynı olmalı.")


EN_COK_GUN = 60          # Staj Yönergesi madde 5: toplam en çok altmış iş günü


@dataclass(frozen=True)
class StajGunleri:
    bitis: date
    gun_sayisi: int
    gerekce_gerekli: bool          # staj, önerilen günde (pazartesi) başlamıyor
    gun_sayisi_sorunu: str | None  # yazılan gün sayısı kurala uymuyorsa açıklaması


def tamamlanacak_gunler(db: Session, ogrenci_id: int, kacinci_staj: int | None = None,
                        haric_id: int | None = None) -> frozenset[int]:
    """Bir bölümü kabul edilmeyen stajın eksik iş günleri. Bölümün sayfası: eksik günler tamamlanırken
    tam staj (ve en az 10 gün) şartı aranmaz. Aynı staj sonradan kabul edildiyse tamamlanacak gün kalmaz."""
    sorgu = select(Basvuru).where(Basvuru.ogrenci_id == ogrenci_id)
    if kacinci_staj is not None:
        sorgu = sorgu.where(Basvuru.kacinci_staj == kacinci_staj)
    if haric_id is not None:
        sorgu = sorgu.where(Basvuru.id != haric_id)
    basvurular = db.scalars(sorgu).all()
    tamamlanan = {b.kacinci_staj for b in basvurular if b.durum == BasvuruDurumu.tamamlandi.value}
    return frozenset(
        b.gun_sayisi - b.staj_sonu.kabul_gun for b in basvurular
        if b.durum == BasvuruDurumu.basarisiz.value and b.kacinci_staj not in tamamlanan
        and b.staj_sonu is not None and b.staj_sonu.kabul_gun and 0 < b.staj_sonu.kabul_gun < b.gun_sayisi)


def gunleri_hesapla(db: Session, donem: Donem, baslangic: date, cumartesi: bool,
                    isaretli_gunler: list[int] | None = None, gun_sayisi: int | None = None,
                    tamamlama: frozenset[int] = frozenset()) -> StajGunleri:
    """Başlangıç gününü kurallara göre kontrol eder, bitişi hesaplar.

    Hafta sonu, tatil, bütünleme bitmeden başlangıç gibi gerekçeyle de aşılamayan durumlarda hata
    verir; hata uygun ilk günü söyler. gun_sayisi verilmezse kuraldaki süre alınır. tamamlama: öğrencinin
    eksik kalan günleri; bu sayılarla da başvurabilir.
    """
    _isaretli_gunleri_denetle(db, donem, isaretli_gunler, cumartesi)
    kural = ayarlar.deger(db, donem.id, "staj_suresi_is_gunu")
    gun_sayisi = kural if gun_sayisi is None else gun_sayisi
    if not 1 <= gun_sayisi <= EN_COK_GUN:
        raise IsKuraliHatasi(422, f"Gün sayısı 1 ile {EN_COK_GUN} arasında olmalı.", {"kod": "gun_sayisi"})
    gunler = sayilan_gunler(cumartesi, isaretli_gunler)
    takvim = takvimi_yukle(db, donem.id)
    try:
        if donem.staj_turu == StajTuru.donem_ici:
            sonuc = donem_ici_baslangic_kontrol(baslangic, takvim, gunler)
        else:
            butunleme = bahar_butunlemesi_son_gun(db, akademik_yil(donem.yil))
            if butunleme is None:
                raise IsKuraliHatasi(422, "Bahar bütünlemesinin tarihi takvimde yok; staj günü seçilemez.")
            sonuc = yaz_baslangic_kontrol(baslangic, butunleme, takvim, False, gunler)
        engel = [s for s in sonuc.sorunlar if s.kod != "gerekce_gerekli"]
        if engel:
            uygun = engel[0].uygun_ilk_gun
            raise IsKuraliHatasi(422, engel[0].mesaj, {
                "kod": engel[0].kod, "uygun_ilk_gun": uygun.isoformat() if uygun else None,
            })
        bitis = bitis_hesapla(baslangic, takvim, gunler, gun_sayisi)
    except TakvimEksikHatasi as e:
        raise IsKuraliHatasi(422, str(e)) from None
    return StajGunleri(
        bitis, gun_sayisi, baslangic.weekday() != ilk_staj_gunu(gunler),
        None if gun_sayisi == kural or gun_sayisi in tamamlama else
        f"Bir staj {kural} iş günüdür. {gun_sayisi} günle başvuru kaydedilemez." + (
            f" Eksik günlerini tamamlıyorsan {' ya da '.join(str(g) for g in sorted(tamamlama))} gün yazabilirsin."
            if tamamlama else ""))


def _gunleri_dogrula(db: Session, donem: Donem, baslangic: date, cumartesi: bool, isaretli_gunler: list[int] | None,
                     gun_sayisi: int | None, gerekce: str | None,
                     tamamlama: frozenset[int] = frozenset()) -> tuple[StajGunleri, str | None]:
    """Kaydedilecek günler ve gerekçe. Önerilen günde başlayan stajda gerekçe saklanmaz."""
    gunler = gunleri_hesapla(db, donem, baslangic, cumartesi, isaretli_gunler, gun_sayisi, tamamlama)
    if gunler.gun_sayisi_sorunu:
        raise IsKuraliHatasi(422, gunler.gun_sayisi_sorunu, {"kod": "gun_sayisi"})
    if not gunler.gerekce_gerekli:
        return gunler, None
    if not gerekce_gecerli_mi(gerekce):
        raise IsKuraliHatasi(422, "Staj önerilen günde başlamıyor. Neden başka bir gün seçtiğini en az iki "
                                  "kelimeyle açıkla.", {"kod": "gerekce_gerekli"})
    return gunler, gerekce.strip()


def bitisi_yenile(db: Session, basvuru: Basvuru, kullanici_id: int | None, neden: str) -> bool:
    """Tatiller ya da sayım ayarı değişince kayıtlı bitişi yeniden hesaplar. Bitiş değiştiyse True."""
    try:
        bitis = bitis_hesapla(basvuru.baslangic, takvimi_yukle(db, basvuru.donem_id), basvurunun_gunleri(basvuru),
                              basvuru.gun_sayisi)
    except TakvimEksikHatasi as e:
        raise IsKuraliHatasi(409, f"Bu değişiklik yapılamaz: süren bir başvuru {e.yil} yılının tatillerine bakıyor.") from None
    if bitis == basvuru.bitis:
        return False
    islem_yaz(db, "bitis_degisti", kullanici_id=kullanici_id, basvuru_id=basvuru.id,
              eski=basvuru.bitis.isoformat(), yeni=bitis.isoformat(), neden=neden)
    basvuru.bitis = bitis
    db.flush()
    onay_sifirla(db, basvuru, kullanici_id, neden)
    return True


def _sirali(gunler: list[int] | None) -> list[int] | None:
    return None if gunler is None else sorted(set(gunler))


def basvuru_olustur(
    db: Session, ogrenci: Kullanici, staj_turu: str, kacinci_staj: int, baslangic: date, cumartesi: bool,
    gerekce: str | None = None, *, isaretli_gunler: list[int] | None = None, gun_sayisi: int | None = None,
) -> Basvuru:
    if ogrenci.profil_eksik:
        raise IsKuraliHatasi(409, "Önce ad soyad, öğrenci numarası ve telefon bilgilerini doldur.")
    donem = donem_bul(db, staj_turu, baslangic.year)
    _kacinci_kontrol(db, donem, kacinci_staj)
    gunler, gerekce = _gunleri_dogrula(db, donem, baslangic, cumartesi, isaretli_gunler, gun_sayisi, gerekce,
                                       tamamlanacak_gunler(db, ogrenci.id, kacinci_staj))
    basvuru = Basvuru(
        donem_id=donem.id, ogrenci_id=ogrenci.id, staj_turu=staj_turu, kacinci_staj=kacinci_staj,
        baslangic=baslangic, bitis=gunler.bitis, gun_sayisi=gunler.gun_sayisi, baslangic_gerekcesi=gerekce,
        cumartesi=cumartesi, isaretli_gunler=_sirali(isaretli_gunler),
        durum=BasvuruDurumu.taslak.value,
    )
    db.add(basvuru)
    db.flush()
    islem_yaz(db, "basvuru_olusturuldu", kullanici_id=ogrenci.id, basvuru_id=basvuru.id,
              yeni=BasvuruDurumu.taslak.value, ayrinti={"baslangic": baslangic.isoformat(),
                                                       "bitis": gunler.bitis.isoformat(), "cumartesi": cumartesi})
    yeniden_kontrol(db, basvuru, ogrenci.id, "Başvuru oluşturuldu.")
    return basvuru


# Komisyonun kendi yetkisiyle verdiği izinler; öğrenciye giden veride yer almaz.
KOMISYON_IZINLERI = frozenset({"gec_basvuru", "sure_esnetme"})


def komisyon_izni_ver(db: Session, basvuru: Basvuru, uye: Kullanici, tur: str, gerekce: str) -> Izin:
    """Komisyon üyesinin süreyle ilgili yetkisi. Kim, ne zaman, neden bilgisi işlem kaydına yazılır."""
    izin = Izin(basvuru_id=basvuru.id, ogrenci_id=basvuru.ogrenci_id, tur=tur, durum="onaylandi",
                aciklama=gerekce, cevaplayan_id=uye.id, cevap_zamani=saat.simdi())
    db.add(izin)
    islem_yaz(db, tur, kullanici_id=uye.id, basvuru_id=basvuru.id, yeni="onaylandi", neden=gerekce)
    db.flush()
    return izin


def _izin_var(db: Session, basvuru: Basvuru, tur: str) -> bool:
    return db.scalar(select(Izin.id).where(
        Izin.basvuru_id == basvuru.id, Izin.tur == tur, Izin.durum == "onaylandi").limit(1)) is not None


def sure_esnetildi_mi(db: Session, basvuru: Basvuru) -> bool:
    return _izin_var(db, basvuru, "sure_esnetme")


def donem_acilabilir_mi(db: Session, basvuru: Basvuru) -> bool:
    """Komisyon, dönem kapandıktan sonra bu öğrencinin başvurusunu açabilir mi?"""
    return (BasvuruDurumu(basvuru.durum) in OGRENCIDE_DURUMLAR and basvuru.ilk_gonderim_gunu is None
            and donem_kapandi_mi(db, basvuru.donem) and not _izin_var(db, basvuru, "gec_basvuru"))


# --- süre kuralı --------------------------------------------------------------------


def _kural_acik(db: Session, donem_id: int, no: int) -> bool:
    madde = donem_maddeleri(db, donem_id).get(no)
    return madde is not None and (madde.acik or madde.sabit)


def ayin_son_gunu(db: Session, donem: Donem) -> int | None:
    """Dönem içi stajda ayın kaçına kadar başvurulur; yaz stajında ve ayar kapalıysa None."""
    if donem.staj_turu != StajTuru.donem_ici:
        return None
    return ayarlar.deger_ya_da_varsayilan(db, donem.id, "donem_ici_ayin_son_gunu")


def sure_uyarisi(db: Session, donem: Donem, baslangic: date, basvuru_gunu: date) -> str | None:
    """Başvuru geç kaldıysa öğrencinin göreceği açıklama; zamanındaysa None."""
    parcalar = []
    en_az = ayarlar.deger(db, donem.id, "teslim_en_az_gun_once")
    if _kural_acik(db, donem.id, 54) and gec_basvuru_mu(baslangic, basvuru_gunu, en_az):
        parcalar.append(f"Başvuru, staj başlamadan en az {en_az} gün önce yapılmalı. {okunur_tarih(baslangic)} günü "
                        f"başlayan staj için son gün {okunur_tarih(basvuru_son_gunu(baslangic, en_az))} idi.")
    son_gun = ayin_son_gunu(db, donem)
    if ayin_son_gununden_sonra_mi(basvuru_gunu, son_gun):
        parcalar.append(ayin_son_gunu_uyarisi(basvuru_gunu, son_gun))
    return " ".join(parcalar) or None


def basvuru_sure_uyarisi(db: Session, basvuru: Basvuru) -> str | None:
    return sure_uyarisi(db, basvuru.donem, basvuru.baslangic, basvuru.ilk_gonderim_gunu or saat.bugun())


def son_kabul_gunu(db: Session, donem: Donem) -> date | None:
    """Sistemin başvuru aldığı son gün: öğrenciye yazılan son gün ve ayardaki ek gün."""
    if donem.kapanis is None:
        return None
    return donem.kapanis + timedelta(days=ayarlar.deger(db, donem.id, "kapanis_ek_gun"))


def donem_acik_mi(db: Session, donem: Donem) -> bool:
    if donem.staj_turu == StajTuru.donem_ici and donem.acilis is None and donem.kapanis is None:
        return True          # dönem içi başvurunun son günü yok: staj başlamadan yapılır
    son = son_kabul_gunu(db, donem)
    return donem.acilis is not None and son is not None and donem.acilis <= saat.bugun() <= son


def donem_kapandi_mi(db: Session, donem: Donem) -> bool:
    son = son_kabul_gunu(db, donem)
    return son is not None and saat.bugun() > son


def hoca_notu(db: Session, basvuru: Basvuru) -> str | None:
    """Hoca düzeltme istediyse ya da reddettiyse yazdığı gerekçe (öğrenci ekranında görünür)."""
    if basvuru.durum not in (BasvuruDurumu.duzeltme_istendi.value, BasvuruDurumu.reddedildi.value):
        return None
    return db.scalar(select(IslemKaydi.neden).where(
        IslemKaydi.basvuru_id == basvuru.id, IslemKaydi.islem == "durum", IslemKaydi.yeni == basvuru.durum,
        IslemKaydi.kullanici_id != basvuru.ogrenci_id,       # düzeltip gönderdiğini geri çeken öğrencinin kaydı not değildir
    ).order_by(IslemKaydi.id.desc()).limit(1))


def _kacinci_kontrol(db: Session, donem: Donem, kacinci: int) -> None:
    en_cok = ayarlar.deger(db, donem.id, "zorunlu_staj_sayisi")
    if not 1 <= kacinci <= en_cok:
        raise IsKuraliHatasi(422, f"Kaçıncı staj 1 ile {en_cok} arasında olmalı.")


def gunleri_degistir(
    db: Session, basvuru: Basvuru, ogrenci: Kullanici, kacinci_staj: int, baslangic: date, cumartesi: bool,
    gerekce: str | None = None, *, staj_turu: str | None = None, isaretli_gunler: list[int] | None = None,
    gun_sayisi: int | None = None,
) -> Basvuru:
    """staj_turu verilmezse tür değişmez. Tür değişince istenen kabul formu da değişir (EK-1 / EK-1A)."""
    degistirilebilir_mi(basvuru, "tarihler")
    staj_turu = staj_turu or basvuru.staj_turu
    donem = basvuru.donem
    if baslangic.year != donem.yil or staj_turu != donem.staj_turu.value:
        donem = donem_bul(db, staj_turu, baslangic.year)
    _kacinci_kontrol(db, donem, kacinci_staj)
    gunler, gerekce = _gunleri_dogrula(db, donem, baslangic, cumartesi, isaretli_gunler, gun_sayisi, gerekce,
                                       tamamlanacak_gunler(db, ogrenci.id, kacinci_staj, haric_id=basvuru.id))
    eski = f"{basvuru.baslangic.isoformat()} {basvuru.bitis.isoformat()} cmt:{basvuru.cumartesi}"
    basvuru.donem_id, basvuru.staj_turu, basvuru.kacinci_staj = donem.id, staj_turu, kacinci_staj
    basvuru.isaretli_gunler = _sirali(isaretli_gunler)
    basvuru.baslangic, basvuru.bitis, basvuru.cumartesi = baslangic, gunler.bitis, cumartesi
    basvuru.gun_sayisi, basvuru.baslangic_gerekcesi = gunler.gun_sayisi, gerekce
    db.flush()
    db.refresh(basvuru, ["donem"])
    islem_yaz(db, "gunler_degisti", kullanici_id=ogrenci.id, basvuru_id=basvuru.id, eski=eski,
              yeni=f"{baslangic.isoformat()} {gunler.bitis.isoformat()} cmt:{cumartesi}")
    onay_sifirla(db, basvuru, ogrenci.id, "Staj günleri değişti.")
    yeniden_kontrol(db, basvuru, ogrenci.id, "Staj günleri değişti.")
    return basvuru


# Komisyonun düzeltilmesini isteyebileceği kısımlar: başvuru adımları
KISIMLAR = {"bilgiler": "Bilgilerin", "isyeri": "İşyeri", "yetkili": "Yetkili", "tarihler": "Staj tarihleri",
            "okul": "Okul belgeleri", "form": "İmzalı form"}
FORMA_BASILAN = {"bilgiler", "isyeri", "yetkili", "tarihler"}


def basvurunun_kisimlari(basvuru: Basvuru) -> list[str]:
    """Yaz stajında okul belgeleri, adımları doldurulmamış eski başvuruda yazılı adımlar yoktur."""
    yok = set() if basvuru.staj_turu == StajTuru.donem_ici.value else {"okul"}
    if basvuru.form is None:
        yok |= FORMA_BASILAN - {"tarihler"}
    return [k for k in KISIMLAR if k not in yok]


def acik_kisimlar(basvuru: Basvuru) -> list[str]:
    """Öğrencinin şu an değiştirebildiği kısımlar. Düzeltme istenmişse yalnızca istenenler ve onlara bağlı olanlar:
    formda yazan bir bilgi değişince imzalı form, tarihler değişince okul belgeleri de yenilenebilmelidir."""
    durum = BasvuruDurumu(basvuru.durum)
    if durum not in OGRENCIDE_DURUMLAR:
        return []
    hepsi = basvurunun_kisimlari(basvuru)
    if durum != BasvuruDurumu.duzeltme_istendi or basvuru.duzeltme_kisimlari is None:
        return hepsi
    acik = set(basvuru.duzeltme_kisimlari)
    if acik & FORMA_BASILAN:
        acik.add("form")
    if "tarihler" in acik:
        acik.add("okul")
    return [k for k in hepsi if k in acik]


def degistirilebilir_mi(basvuru: Basvuru, kisim: str | None = None) -> None:
    """Başvuru öğrencide mi; kisim verildiyse o kısım düzeltmeye açık mı?"""
    durum = BasvuruDurumu(basvuru.durum)
    if durum == BasvuruDurumu.incelemede:
        raise IsKuraliHatasi(409, "Başvurun inceleniyor; karar verilene kadar değişiklik yapamazsın.", {"kod": "kilitli"})
    if durum == BasvuruDurumu.komisyonda:
        raise IsKuraliHatasi(409, "Başvuru gönderildi. Değiştirmek için önce başvurunu geri çek.", {"kod": "kilitli"})
    if durum not in OGRENCIDE_DURUMLAR:
        raise IsKuraliHatasi(409, "Başvuru gönderildi; artık değişiklik yapamazsın.", {"kod": "kilitli"})
    acik = acik_kisimlar(basvuru)
    if kisim is not None and kisim not in acik:
        raise IsKuraliHatasi(409, "Hocan yalnızca şu kısımların düzeltilmesini istedi: "
                                  f"{', '.join(KISIMLAR[k] for k in acik)}.", {"kod": "kisim_kapali"})


def geri_cek(db: Session, basvuru: Basvuru, ogrenci: Kullanici) -> Basvuru:
    """Öğrenci, komisyon incelemeye almadan başvurusunu geri çeker ve değiştirebilir.

    Yeni gönderim yeni başvuru sayılır, süre kuralı o güne bakar. Düzeltme isteğine cevap olarak gönderdiğini
    geri çekerse düzeltmeye döner: yine yalnızca istenen kısım açıktır, ilk gönderim günü korunur."""
    if basvuru.durum == BasvuruDurumu.incelemede.value:
        raise IsKuraliHatasi(409, "Başvurun incelemeye alındı; artık geri çekemezsin.", {"kod": "kilitli"})
    if basvuru.durum != BasvuruDurumu.komisyonda.value:
        raise IsKuraliHatasi(409, "Yalnızca gönderilmiş ve henüz incelemeye alınmamış başvuru geri çekilir.")
    neden = "Öğrenci başvurusunu geri çekti."
    basvuru.gonderim_zamani = None
    if basvuru.duzeltme_kisimlari is not None:
        durum_degistir(db, basvuru, BasvuruDurumu.duzeltme_istendi, ogrenci.id, neden)
    else:
        basvuru.ilk_gonderim_gunu = None
        durum_degistir(db, basvuru, BasvuruDurumu.onay_bekliyor, ogrenci.id, neden)
    yeniden_kontrol(db, basvuru, ogrenci.id, neden)
    return basvuru


# --- komisyonun incelemesi ---------------------------------------------------------


def incelemeye_al(db: Session, basvuru: Basvuru, uye: Kullanici) -> None:
    """Bu andan sonra öğrenci başvurusunu geri çekemez ve değiştiremez."""
    if basvuru.durum == BasvuruDurumu.incelemede.value:
        raise IsKuraliHatasi(409, "Bu başvuru zaten incelemeye alınmış.")
    if basvuru.durum != BasvuruDurumu.komisyonda.value:
        raise IsKuraliHatasi(409, f"Bu başvuru şu an \"{DURUM_METINLERI[basvuru.durum]}\" durumunda; incelemeye alınamaz.")
    basvuru.inceleyen_id, basvuru.inceleme_zamani = uye.id, saat.simdi()
    durum_degistir(db, basvuru, BasvuruDurumu.incelemede, uye.id, "Başvuru incelemeye alındı.")
    bildirimler.ekle(db, basvuru, BasvuruDurumu.incelemede)
    db.flush()
    db.refresh(basvuru, ["inceleyen"])


def duzeltme_iste(db: Session, basvuru: Basvuru, uye: Kullanici, kisimlar: list[str], gerekce: str) -> None:
    """Öğrenciye yalnızca seçilen kısımları açar. Öğrencideki istek de değiştirilebilir (unutulan kısım)."""
    gecerli = basvurunun_kisimlari(basvuru)
    if not kisimlar or not set(kisimlar) <= set(gecerli):
        raise IsKuraliHatasi(422, "Öğrencinin düzelteceği en az bir kısım seç.")
    basvuru.duzeltme_kisimlari = [k for k in gecerli if k in kisimlar]
    adlar = ", ".join(KISIMLAR[k] for k in basvuru.duzeltme_kisimlari)
    islem_yaz(db, "durum", kullanici_id=uye.id, basvuru_id=basvuru.id, eski=basvuru.durum,
              yeni=BasvuruDurumu.duzeltme_istendi.value, neden=gerekce, ayrinti={"kisimlar": basvuru.duzeltme_kisimlari})
    basvuru.durum = BasvuruDurumu.duzeltme_istendi.value
    bildirimler.ekle(db, basvuru, BasvuruDurumu.duzeltme_istendi, f"İstenen: {adlar}.")
    db.flush()


# --- belgeler ---------------------------------------------------------------------


def gecerli_belgeler(basvuru: Basvuru) -> dict[str, Belge]:
    """Her türde son yüklenen belge geçerlidir; eskiler silinmez."""
    sonuc: dict[str, Belge] = {}
    for belge in sorted(basvuru.belgeler, key=lambda b: b.id):
        sonuc[belge.tur] = belge
    return sonuc


def belge_ekle(
    db: Session, basvuru: Basvuru, ogrenci: Kullanici, tur: str, dosya_adi: str, ozgun_ad: str | None,
    ozet: str, mime: str, boyut: int, resimler: list[dict] | None = None,
) -> Belge:
    """resimler: PDF içinde ayrı resim olarak eklenmiş görüntüler (app.pdf_inceleme); None: incelenmedi.
    Okul belgeleri okunmaz; okuma kuyruğuna girmesin diye "okundu" yazılır."""
    ad = OKUL_BELGELERI.get(tur, tur)
    belge = Belge(
        basvuru_id=basvuru.id, tur=tur, dosya_adi=dosya_adi, ozgun_ad=ozgun_ad, ozet=ozet,
        mime_turu=mime, boyut=boyut, yukleyen_id=ogrenci.id, yukleme=saat.simdi(), yukleme_gunu=saat.bugun(),
        okuma_durumu="okundu" if tur in OKUL_BELGELERI else "sirada", pdf_incelendi=resimler is not None,
    )
    db.add(belge)
    db.flush()
    for r in resimler or []:
        db.add(BelgeResmi(belge_id=belge.id, sayfa=r["sayfa"], ozet=r["ozet"], oran=r["oran"]))
    db.flush()
    db.refresh(basvuru, ["belgeler"])
    islem_yaz(db, "belge_yuklendi", kullanici_id=ogrenci.id, basvuru_id=basvuru.id, belge_id=belge.id,
              yeni=tur, ayrinti={"boyut": boyut, "tur": mime})
    onay_sifirla(db, basvuru, ogrenci.id, f"{ad} yeniden yüklendi.")
    yeniden_kontrol(db, basvuru, ogrenci.id, f"{ad} yüklendi.")
    return belge


def belge_yuklenebilir_mi(db: Session, basvuru: Basvuru, tur: str) -> None:
    degistirilebilir_mi(basvuru)
    kabul = kabul_formu(basvuru.staj_turu)
    if tur in OKUL_BELGELERI:
        if basvuru.staj_turu != StajTuru.donem_ici.value:
            raise IsKuraliHatasi(422, f"{OKUL_BELGELERI[tur]} yalnızca dönem içi stajda istenir.")
        if tur not in okul_belgeleri(form_bilgileri(basvuru)):
            raise IsKuraliHatasi(422, f"{OKUL_BELGELERI[tur]} seçtiğin duruma göre istenmiyor.")
        degistirilebilir_mi(basvuru, "okul")
        return
    if tur not in (kabul, "EK-2"):
        raise IsKuraliHatasi(422, f"Bu başvuruda {kabul} ya da EK-2 yüklenir.")
    degistirilebilir_mi(basvuru, "form")
    if tur == "EK-2" and not ayarlar.acik_mi(db, basvuru.donem_id, "ek2"):
        raise IsKuraliHatasi(409, "Bu dönemde EK-2 istenmiyor.")


# --- düzeltme ---------------------------------------------------------------------


def duzelt(db: Session, basvuru: Basvuru, ogrenci: Kullanici, tur: str, alan: str, deger: str | None) -> None:
    """Öğrenci "yanlış okunmuş" deyip doğrusunu yazar ya da "formumda var" der.

    deger None ise düzeltme geri alınır. Okunan değer her zaman saklı kalır; düzeltilen
    bilgi yeniden kontrol edilir ve hocaya okunan değerle birlikte işaretli gider.
    """
    from app.gecerli import duzeltilebilir_alanlar, duzeltilebilir_isaretler

    degistirilebilir_mi(basvuru, "form")
    belge = gecerli_belgeler(basvuru).get(tur)
    if belge is None:
        raise IsKuraliHatasi(404, f"{tur} yüklenmemiş.")
    gb = gecerli_belge(belge, _esik(db, basvuru))
    if gb.okunuyor is None:
        raise IsKuraliHatasi(409, f"{tur} henüz okunmadı.")
    if not gb.okunuyor:
        raise IsKuraliHatasi(409, f"{tur} okunamadı; düzeltme yerine net bir belge yükle.")
    isaret_mi = alan in duzeltilebilir_isaretler(tur)
    if not isaret_mi and alan not in duzeltilebilir_alanlar(tur):
        raise IsKuraliHatasi(422, f"{tur} belgesinde '{alan}' adlı bir bilgi yok.")
    if deger is not None:
        deger = deger.strip()
        if isaret_mi and deger != "var":
            raise IsKuraliHatasi(422, "İmza ve kaşe için yalnızca \"formumda var\" denebilir.")
        if not deger:
            raise IsKuraliHatasi(422, "Doğru değeri yaz.")
        if len(deger) > 300:
            raise IsKuraliHatasi(422, "Değer çok uzun.")
        if sifreleme.hassas_mi(alan) and sifreleme.GIZLI in deger:
            raise IsKuraliHatasi(422, "Gizlenmiş numara kaydedilemez; numaranın tamamını yaz.")

    okuma = belge.okuma
    duzeltmeler = dict(okuma.duzeltmeler or {})
    eski = duzeltmeler.get(alan, {}).get("deger")
    okunan = gb.isaretler[alan].okunan if isaret_mi else gb.alanlar[alan].okunan
    if deger is None:
        duzeltmeler.pop(alan, None)
    else:
        duzeltmeler[alan] = {"deger": deger, "zaman": saat.simdi().isoformat()}
    okuma.duzeltmeler = duzeltmeler        # JSON alanı yeni nesneyle değişince kaydedilir
    ayrinti = {"belge": tur, "alan": alan, "okunan": okunan}
    eski_kayit, yeni_kayit = eski, deger
    if sifreleme.hassas_mi(alan):
        # TC ve IBAN işlem kaydına gizlenmiş yazılır; tam değer şifreli saklanır.
        ayrinti["sifreli"] = {"eski": sifreleme.sifrele(eski), "yeni": sifreleme.sifrele(deger),
                              "okunan": sifreleme.sifrele(okunan)}
        ayrinti["okunan"] = sifreleme.gizle(alan, okunan)
        eski_kayit, yeni_kayit = sifreleme.gizle(alan, eski), sifreleme.gizle(alan, deger)
    islem_yaz(db, "duzeltme" if deger is not None else "duzeltme_geri_alindi", kullanici_id=ogrenci.id,
              basvuru_id=basvuru.id, belge_id=belge.id, eski=eski_kayit, yeni=yeni_kayit, ayrinti=ayrinti)
    onay_sifirla(db, basvuru, ogrenci.id, f"{tur} bilgisi düzeltildi.")
    yeniden_kontrol(db, basvuru, ogrenci.id, f"{tur} bilgisi düzeltildi.")


# --- bağlam, kontroller ve durum -----------------------------------------------------


def _esik(db: Session, basvuru: Basvuru) -> float:
    return ayarlar.deger(db, basvuru.donem_id, "belge_okunamadi_esik_yuzde")


@dataclass
class Durum:
    ek1: GecerliBelge | None          # kabul formu: yaz stajında EK-1, dönem içi stajda EK-1A
    ek2: GecerliBelge | None
    sonuclar: list[MaddeSonucu]
    gecerli_onay: Onay | None
    ek2_istenir: bool = True          # panelde EK-2 şartı açık mı
    kabul: str = "EK-1"
    ek2_secildi: bool | None = None   # öğrencinin başvuru adımındaki seçimi; adımları doldurmadıysa None

    @property
    def ek2_gerekli(self) -> bool:
        """EK-2, işyeri ücretin bir kısmını devletten isteyecekse gerekir (form notu ve hocanın 5. isteği).
        Başvuru adımlarını doldurmamış eski başvuruda EK-1'deki ücret cevabına bakılır."""
        return self.ek2_istenir and (ucretli_mi(self.ek1) if self.ek2_secildi is None else self.ek2_secildi)


def form_bilgileri(basvuru: Basvuru) -> dict | None:
    return None if basvuru.form is None else basvuru.form.bilgiler or {}


def gecerli_onay(db: Session, basvuru: Basvuru) -> Onay | None:
    return db.scalar(select(Onay).where(Onay.basvuru_id == basvuru.id, Onay.gecerli.is_(True))
                     .order_by(Onay.id.desc()))


def _resim_bulgulari(db: Session, basvuru: Basvuru, belgeler: list[GecerliBelge]) -> tuple[dict, dict]:
    """Belge türüne göre: PDF'de ayrı eklenmiş resim sayısı ve bunlardan başka öğrencinin
    belgesinde birebir bulunanların sayısı (app.pdf_inceleme)."""
    resimler, tekrarlar = {}, {}
    for gb in belgeler:
        ozetler = {r.ozet for r in gb.belge.resimler}
        resimler[gb.tur] = len(gb.belge.resimler)
        if not ozetler:
            tekrarlar[gb.tur] = 0
            continue
        baskalari = db.scalars(
            select(BelgeResmi.ozet).join(Belge, Belge.id == BelgeResmi.belge_id)
            .join(Basvuru, Basvuru.id == Belge.basvuru_id)
            .where(BelgeResmi.ozet.in_(ozetler), Basvuru.ogrenci_id != basvuru.ogrenci_id)
        ).all()
        tekrarlar[gb.tur] = len(set(baskalari))
    return resimler, tekrarlar


def _baglam(db: Session, basvuru: Basvuru, ek1, ek2, onay) -> Baglam:
    donem = basvuru.donem
    yil = donem.yil
    guz = db.scalar(select(AkademikTakvim).where(
        AkademikTakvim.akademik_yil == f"{yil}-{yil + 1}", AkademikTakvim.olay == "guz_yariyili"
    ))
    izinler = db.scalars(select(Izin).where(Izin.basvuru_id == basvuru.id, Izin.durum == "onaylandi")).all()
    digerleri = db.scalars(select(Basvuru).where(
        Basvuru.ogrenci_id == basvuru.ogrenci_id, Basvuru.id != basvuru.id,
        Basvuru.durum.notin_((BasvuruDurumu.iptal.value, BasvuruDurumu.reddedildi.value)),
    )).all()
    ogrenci = basvuru.ogrenci
    asgari = ayarlar.deger(db, donem.id, "net_asgari_ucret")
    resimler, tekrarlar = _resim_bulgulari(db, basvuru, [gb for gb in (ek1, ek2) if gb is not None])
    return Baglam(
        kacinci_staj=basvuru.kacinci_staj, baslangic=basvuru.baslangic, bitis=basvuru.bitis,
        cumartesi=basvuru.cumartesi, staj_turu=basvuru.staj_turu, sayilan_gunler=basvurunun_gunleri(basvuru),
        haftalik_en_az_gun=ayarlar.deger(db, donem.id, "donem_ici_haftalik_en_az_gun"),
        form=form_bilgileri(basvuru), hesap_ad=ogrenci.ad_soyad, hesap_no=ogrenci.ogrenci_no,
        ek1=ek1, ek2=ek2, takvim=takvimi_yukle(db, donem.id),
        butunleme_son_gun=bahar_butunlemesi_son_gun(db, akademik_yil(yil)),
        guz_baslangic=guz.baslangic if guz else None, bugun=saat.bugun(),
        acilis=donem.acilis, kapanis=donem.kapanis,
        kapanis_ek_gun=ayarlar.deger(db, donem.id, "kapanis_ek_gun"),
        ilk_gonderim_gunu=basvuru.ilk_gonderim_gunu,
        gec_basvuru_izni=any(i.tur == "gec_basvuru" for i in izinler),
        baslangic_gerekcesi=basvuru.baslangic_gerekcesi,
        cakisan_basvurular=[(d.baslangic, d.bitis) for d in digerleri
                            if d.baslangic <= basvuru.bitis and basvuru.baslangic <= d.bitis],
        gun_sayisi=basvuru.gun_sayisi,
        form_surumleri=ayarlar.deger(db, donem.id, "form_surumleri") or {},
        ek2_istenir_mi=ayarlar.acik_mi(db, donem.id, "ek2"),
        net_asgari_ucret=None if asgari in (None, "") else float(asgari),
        ucret_alt_sinir_yuzde=ayarlar.deger(db, donem.id, "ucret_alt_sinir_yuzde"),
        onay_kutusu_acik=ayarlar.acik_mi(db, donem.id, "ek3_onay_kutusu"),
        gecerli_onay=onay is not None,
        teslim_en_az_gun=ayarlar.deger(db, donem.id, "teslim_en_az_gun_once"),
        ayin_son_gunu=ayin_son_gunu(db, donem),
        pdf_resimleri=resimler,
        tekrar_eden_resimler=tekrarlar,
        yuklenen_turler=frozenset(gecerli_belgeler(basvuru)),
        sartla_duran=frozenset(sart_ile_duranlar(db, donem.id)),
    )


def durum_hesapla(db: Session, basvuru: Basvuru, gonderim: bool = False) -> Durum:
    belgeler = gecerli_belgeler(basvuru)
    esik = _esik(db, basvuru)
    kabul = kabul_formu(basvuru.staj_turu)
    form = form_bilgileri(basvuru)
    ek2_secildi = None if form is None else katki_isteniyor(form)
    ek1 = gecerli_belge(belgeler[kabul], esik) if kabul in belgeler else None
    # Öğrenci EK-2 seçimini kaldırdıysa önceden yüklediği EK-2 hesaba katılmaz.
    ek2 = gecerli_belge(belgeler["EK-2"], esik) if "EK-2" in belgeler and ek2_secildi is not False else None
    onay = gecerli_onay(db, basvuru)
    baglam = _baglam(db, basvuru, ek1, ek2, onay)
    sonuclar = Kontrolcu(baglam, donem_maddeleri(db, basvuru.donem_id), gonderim).calistir()
    return Durum(ek1, ek2, sonuclar, onay, baglam.ek2_istenir_mi, kabul, ek2_secildi)


def _okuma_bitti(gb: GecerliBelge | None) -> bool:
    return gb is not None and (gb.okunuyor is not None or gb.okuma_durumu == "hata")


def yeniden_kontrol(db: Session, basvuru: Basvuru, kullanici_id: int | None, neden: str,
                    gonderim: bool = False) -> Durum:
    """Kontrolleri çalıştırır, sonuçları kaydeder, öğrencideki başvurunun durumunu günceller."""
    durum = durum_hesapla(db, basvuru, gonderim)
    db.execute(delete(KontrolSonucuKaydi).where(KontrolSonucuKaydi.basvuru_id == basvuru.id))
    for s in durum.sonuclar:
        db.add(KontrolSonucuKaydi(
            basvuru_id=basvuru.id, madde_no=s.no, sonuc=s.sonuc, mesaj=s.mesaj, alanlar=s.alanlar,
            duzeltilebilir=s.duzeltilebilir, dikkat=s.dikkat, zaman=saat.simdi(),
        ))

    simdiki = BasvuruDurumu(basvuru.durum)
    if simdiki in OGRENCIDE_DURUMLAR and simdiki != BasvuruDurumu.duzeltme_istendi:
        hazir = _okuma_bitti(durum.ek1) and (durum.ek2 is None or _okuma_bitti(durum.ek2))
        engel = [s for s in durum.sonuclar if s.sonuc in ENGELLEYEN and s.no != 33]
        if not hazir:
            yeni = BasvuruDurumu.taslak
        elif engel or form_eksikleri(basvuru):
            yeni = BasvuruDurumu.eksik_var
        else:
            yeni = BasvuruDurumu.onay_bekliyor
        durum_degistir(db, basvuru, yeni, kullanici_id, neden)
    db.flush()
    return durum


def form_eksikleri(basvuru: Basvuru) -> list[str]:
    """Başvuru adımlarında (1-3) eksik ya da yanlış kalanlar; öğrenciye olduğu gibi yazılır."""
    form = form_bilgileri(basvuru)
    return [] if form is None else [d.ozet() for d in adim_durumlari(form) if not d.tamam]


def durum_degistir(db: Session, basvuru: Basvuru, yeni: BasvuruDurumu, kullanici_id: int | None,
                   neden: str) -> None:
    if basvuru.durum == yeni.value:
        return
    islem_yaz(db, "durum", kullanici_id=kullanici_id, basvuru_id=basvuru.id, eski=basvuru.durum,
              yeni=yeni.value, neden=neden)
    basvuru.durum = yeni.value


# --- EK-3 -------------------------------------------------------------------------


def ucretli_mi(ek1: GecerliBelge | None) -> bool:
    if not (ek1 and ek1.kullanilabilir):
        return False
    return (ek1.deger("ucret_aliyor_mu") or "").strip().upper().startswith("E")


def ek3_olustur(durum: Durum) -> dict:
    """EK-3'ü geçerli değerlerden oluşturur. Belirsiz alan boş ve sarı gelir."""
    # İşletme bölümü ücrete devlet katkısı içindir; EK-2 istenmeyen stajda boş kalır.
    ucretli = ucretli_mi(durum.ek1) if durum.ek2_secildi is None else durum.ek2_secildi

    def hucre(sutun, baslik, tur, alan) -> dict:
        gb = durum.ek1 if tur == KABUL else durum.ek2
        if tur == KABUL:
            tur = durum.kabul
        if not (gb and gb.kullanilabilir) or alan not in gb.alanlar:
            # EK-2 şartı kapalıysa EK-2'den gelen hücreler boş kalır, beklenmez
            istenmez = tur == "EK-2" and not durum.ek2_istenir
            return {"sutun": sutun, "baslik": baslik, "belge": tur, "alan": alan, "deger": None,
                    "okunan": None, "sari": False, "duzeltildi": False, "belge_hazir": istenmez}
        a = gb.alanlar[alan]
        return {"sutun": sutun, "baslik": baslik, "belge": tur, "alan": alan, "deger": a.deger,
                "okunan": a.okunan, "sari": a.durum == BELIRSIZ, "duzeltildi": a.duzeltildi,
                "belge_hazir": True}

    ogrenci = [hucre(*s) for s in EK3_OGRENCI]
    isletme = [hucre(*s) for s in EK3_ISLETME] if ucretli else []
    hepsi = ogrenci + isletme
    return {
        "ucretli": ucretli,
        "ogrenci_bilgileri": ogrenci,
        "isletme_bilgileri": isletme,         # ücretsiz stajda boş liste
        "sari_alanlar": [h["sutun"] for h in hepsi if h["sari"]],
        "tamam": all(h["belge_hazir"] for h in hepsi) and not any(h["sari"] for h in hepsi),
    }


def _ek3_ozeti(ek3: dict) -> list[list]:
    return [[h["sutun"], h["deger"]] for h in ek3["ogrenci_bilgileri"] + ek3["isletme_bilgileri"]]


# --- onay ve gönderim ---------------------------------------------------------------


def onay_sifirla(db: Session, basvuru: Basvuru, kullanici_id: int | None, neden: str) -> None:
    onay = gecerli_onay(db, basvuru)
    if onay is None:
        return
    onay.gecerli = False
    onay.sifirlanma_zamani = saat.simdi()
    onay.sifirlanma_nedeni = neden
    islem_yaz(db, "onay_sifirlandi", kullanici_id=kullanici_id, basvuru_id=basvuru.id, neden=neden)
    db.flush()


def onayla(db: Session, basvuru: Basvuru, ogrenci: Kullanici) -> Onay:
    degistirilebilir_mi(basvuru)
    durum = durum_hesapla(db, basvuru)
    if not _okuma_bitti(durum.ek1) or (durum.ek2 is not None and not _okuma_bitti(durum.ek2)):
        raise IsKuraliHatasi(409, "Belgeler okunmadan EK-3 onaylanamaz.")
    ek3 = ek3_olustur(durum)
    if ek3["sari_alanlar"]:
        raise IsKuraliHatasi(409, "Sarı alanları formuna bakıp doldurmadan onaylayamazsın.",
                             {"sari_alanlar": ek3["sari_alanlar"]})
    if not ek3["tamam"]:
        raise IsKuraliHatasi(409, "EK-3 için gereken belgeler henüz tamam değil.")
    onay_sifirla(db, basvuru, ogrenci.id, "Yeniden onaylandı.")
    onay = Onay(
        basvuru_id=basvuru.id, ogrenci_id=ogrenci.id, zaman=saat.simdi(), bilgiler=_ek3_ozeti(ek3),
        belge_idleri={t: b.id for t, b in gecerli_belgeler(basvuru).items()}, gecerli=True,
    )
    db.add(onay)
    db.flush()
    islem_yaz(db, "onay", kullanici_id=ogrenci.id, basvuru_id=basvuru.id, neden="EK-3 okundu, onaylandı.")
    yeniden_kontrol(db, basvuru, ogrenci.id, "EK-3 onaylandı.")
    return onay


def gonderim_engelleri(db: Session, basvuru: Basvuru, durum: Durum) -> list[str]:
    """Gönderimi engelleyen her şey; boşsa gönderilebilir. Hepsi sunucuda hesaplanır."""
    if BasvuruDurumu(basvuru.durum) not in OGRENCIDE_DURUMLAR:
        return ["Başvuru zaten gönderildi."]
    engeller = form_eksikleri(basvuru)
    if durum.ek1 is None:
        engeller.append(f"{durum.kabul} yüklenmedi.")
    elif not _okuma_bitti(durum.ek1) or (durum.ek2 is not None and not _okuma_bitti(durum.ek2)):
        engeller.append("Belgeler henüz okunuyor.")
    ek3 = ek3_olustur(durum)
    if durum.ek1 is not None and ek3["sari_alanlar"]:
        engeller.append("EK-3'te sarı alanlar dolmadı: " + ", ".join(ek3["sari_alanlar"]) + ".")
    for s in durum.sonuclar:
        if s.sonuc in ENGELLEYEN:
            engeller.append(f"{s.no}. madde: {s.mesaj}")
    return engeller


def gonder(db: Session, basvuru: Basvuru, ogrenci: Kullanici) -> Basvuru:
    degistirilebilir_mi(basvuru)
    onay = gecerli_onay(db, basvuru)
    if onay is not None:
        # Onay, o anki bilgilerle kaydedildi; bilgi ya da belge değiştiyse geçersizdir.
        durum = durum_hesapla(db, basvuru)
        belge_idleri = {t: b.id for t, b in gecerli_belgeler(basvuru).items()}
        if onay.bilgiler != _ek3_ozeti(ek3_olustur(durum)) or onay.belge_idleri != belge_idleri:
            onay_sifirla(db, basvuru, ogrenci.id, "Onaydan sonra bilgiler değişti.")
    durum = yeniden_kontrol(db, basvuru, ogrenci.id, "Gönderim denendi.", gonderim=True)
    engeller = gonderim_engelleri(db, basvuru, durum)
    if engeller:
        db.commit()
        raise IsKuraliHatasi(409, "Başvuru gönderilemedi.", {"engeller": engeller})
    basvuru.gonderim_zamani = saat.simdi()
    basvuru.ilk_gonderim_gunu = basvuru.ilk_gonderim_gunu or saat.bugun()
    durum_degistir(db, basvuru, BasvuruDurumu.komisyonda, ogrenci.id, "Öğrenci başvuruyu gönderdi.")
    return basvuru


def hocaya_isaretli(durum: Durum) -> bool:
    """Öğrencinin düzelttiği bilgi ya da dikkat isteyen madde varsa başvuru hocaya işaretli gider.

    Her başvuruda rutin olarak bakılan maddeler (10, güz takvimi yoksa 20, asgari ücret yoksa 31)
    tek başına işaret sayılmaz."""
    for gb in (durum.ek1, durum.ek2):
        if gb and (any(a.duzeltildi for a in gb.alanlar.values()) or any(i.duzeltildi for i in gb.isaretler.values())):
            return True
    return any(s.dikkat for s in durum.sonuclar)


def duzeltilen_bilgiler(durum: Durum) -> list[dict]:
    cikti = []
    for gb in (durum.ek1, durum.ek2):
        if not gb:
            continue
        cikti += [{"belge": gb.tur, "alan": a.anahtar, "okunan": a.okunan, "duzeltilen": a.deger}
                  for a in gb.alanlar.values() if a.duzeltildi]
        cikti += [{"belge": gb.tur, "alan": i.anahtar, "okunan": i.okunan, "duzeltilen": i.deger}
                  for i in gb.isaretler.values() if i.duzeltildi]
    return cikti

