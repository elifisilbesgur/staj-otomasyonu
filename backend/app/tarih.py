"""Staj tarih hesapları.

Bu modül veritabanına bağlı değildir: takvimi (tatiller, yarım günler) dışarıdan alır,
yalnızca hesap yapar. Böylece her kural tek başına test edilebilir.

Kurallar docs/güncel_ayarlar.md dosyasındaki 1. ve 2. bölümlerden gelir.
"""

from __future__ import annotations

import calendar
import re
from dataclasses import dataclass, field
from datetime import date, timedelta

# Haftanın günleri, Python'daki gibi: pazartesi 0, pazar 6
PAZARTESI, SALI, CARSAMBA, PERSEMBE, CUMA, CUMARTESI, PAZAR = range(7)

HAFTA_ICI = frozenset({PAZARTESI, SALI, CARSAMBA, PERSEMBE, CUMA})
HAFTA_ICI_VE_CUMARTESI = HAFTA_ICI | {CUMARTESI}


class TakvimEksikHatasi(Exception):
    """Tatilleri girilmemiş bir yıl için hesap yapılamaz (güncel_ayarlar 14. bölüm)."""

    def __init__(self, yil: int):
        self.yil = yil
        super().__init__(
            f"{yil} yılının resmi tatilleri girilmemiş. Tarih hesaplanamaz; "
            "önce yönetim panelinden takvimi girin."
        )


@dataclass(frozen=True)
class Takvim:
    """Hesapta kullanılan tatil bilgisi."""

    tam_tatiller: frozenset[date]
    yarim_gunler: frozenset[date]
    girilen_yillar: frozenset[int]
    # Yönetim panelindeki "Yarım günleri say" ayarı: açıksa arife gibi günler tam gün sayılır
    yarim_gun_sayilir: bool = False
    adlar: dict[date, str] = field(default_factory=dict)

    def yili_kontrol_et(self, gun: date) -> None:
        if gun.year not in self.girilen_yillar:
            raise TakvimEksikHatasi(gun.year)

    def tatil_mi(self, gun: date) -> bool:
        """Resmî tatil mi ya da sayılmayan yarım gün mü?"""
        self.yili_kontrol_et(gun)
        return gun in self.tam_tatiller or (gun in self.yarim_gunler and not self.yarim_gun_sayilir)


# Bir günün sayılmama nedenleri ve öğrenciye yazılan başlığı, ekrandaki sırayla
SAYILMAMA_NEDENLERI = {
    "tatil": "Resmî tatil",
    "yarim_gun": "Yarım gün",
    "cumartesi": "Cumartesi, çalışacağını işaretlemedin",
    "calisilmayan": "Seçmediğin günler",
    "pazar": "Pazar, hiçbir stajda sayılmaz",
}


def sayilmama_nedeni(gun: date, takvim: Takvim, sayilan_gunler: frozenset[int]) -> str | None:
    """Gün staj gününden sayılmıyorsa nedeni (SAYILMAMA_NEDENLERI), sayılıyorsa None.

    Zaten çalışılmayan güne denk gelen tatil bitişi değiştirmez; o günün nedeni tatil değil,
    haftanın o gününde çalışılmamasıdır.
    """
    takvim.yili_kontrol_et(gun)
    if gun.weekday() == PAZAR:
        return "pazar"
    if gun.weekday() not in sayilan_gunler:
        return "cumartesi" if gun.weekday() == CUMARTESI else "calisilmayan"
    if gun in takvim.tam_tatiller:
        return "tatil"
    if takvim.tatil_mi(gun):
        return "yarim_gun"
    return None


def sayilir_mi(gun: date, takvim: Takvim, sayilan_gunler: frozenset[int]) -> bool:
    """Bu gün staj gününden sayılır mı?"""
    return sayilmama_nedeni(gun, takvim, sayilan_gunler) is None


def bitis_hesapla(
    baslangic: date,
    takvim: Takvim,
    sayilan_gunler: frozenset[int] = HAFTA_ICI,
    gun_sayisi: int = 20,
) -> date:
    """Başlangıçtan itibaren gun_sayisi kadar staj günü sayar, son günü döndürür.

    sayilan_gunler:
      - yaz stajı: HAFTA_ICI, cumartesi çalışılıyorsa HAFTA_ICI_VE_CUMARTESI
      - dönem içi staj: EK-1A'da işaretli günler
    """
    if gun_sayisi < 1:
        raise ValueError("Gün sayısı en az 1 olmalı.")
    if not (sayilan_gunler - {PAZAR}):
        raise ValueError("Sayılacak en az bir gün seçilmeli.")

    sayilan = 0
    gun = baslangic
    while True:
        if sayilir_mi(gun, takvim, sayilan_gunler):
            sayilan += 1
            if sayilan == gun_sayisi:
                return gun
        gun += timedelta(days=1)


def en_erken_baslangic(butunleme_son_gun: date) -> date:
    """Bütünleme bittikten sonraki ilk pazartesi (sabit kural 2)."""
    gun = butunleme_son_gun + timedelta(days=1)
    while gun.weekday() != PAZARTESI:
        gun += timedelta(days=1)
    return gun


# Yaz stajı başvurusunun her yılki tarihleri (güncel_ayarlar 3. bölüm). Dönem açılırken yazılır;
# komisyon panelden değiştirebilir.
YAZ_BASVURU_ACILIS = (6, 1)
YAZ_BASVURU_SON_GUN = (7, 15)


def yaz_basvuru_donemi(yil: int) -> tuple[date, date]:
    """Yaz stajı başvurusunun açılışı ve öğrenciye yazılan son günü."""
    return date(yil, *YAZ_BASVURU_ACILIS), date(yil, *YAZ_BASVURU_SON_GUN)


def basvuru_son_gunu(baslangic: date, en_az_gun: int) -> date:
    """Stajdan en az en_az_gun takvim günü önce başvurmuş sayılmak için son gün."""
    return baslangic - timedelta(days=en_az_gun)


def gec_basvuru_mu(baslangic: date, basvuru_gunu: date, en_az_gun: int) -> bool:
    """Başvuru stajdan en az en_az_gun takvim günü önce yapılmadıysa geçtir (tam o gün geç sayılmaz)."""
    return basvuru_gunu > basvuru_son_gunu(baslangic, en_az_gun)


def ay_ekle(gun: date, ay: int) -> date:
    """Tarihe ay ekler. Ayın o günü yoksa (ör. 31 Kasım) ayın son günü alınır."""
    toplam = gun.month - 1 + ay
    yil, ay_no = gun.year + toplam // 12, toplam % 12 + 1
    son_gun = calendar.monthrange(yil, ay_no)[1]
    return date(yil, ay_no, min(gun.day, son_gun))


def son_teslim(bitis: date, teslim_suresi_ay: int = 2) -> date:
    """Defter ve sicil fişinin son teslim günü: bitişten sonra teslim süresi kadar ay."""
    return ay_ekle(bitis, teslim_suresi_ay)


# --- Başlangıç kontrolleri ---------------------------------------------------


@dataclass(frozen=True)
class Sorun:
    kod: str
    mesaj: str
    basvuru_durur: bool = True
    uygun_ilk_gun: date | None = None


@dataclass
class KontrolSonucu:
    sorunlar: list[Sorun] = field(default_factory=list)

    @property
    def uygun(self) -> bool:
        return not self.sorunlar

    @property
    def basvuru_durur(self) -> bool:
        return any(s.basvuru_durur for s in self.sorunlar)

    def kodlar(self) -> set[str]:
        return {s.kod for s in self.sorunlar}


AY_ADLARI = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos",
             "Eylül", "Ekim", "Kasım", "Aralık"]
GUN_ADLARI = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]


def okunur_tarih(gun: date) -> str:
    """Örnek: 16 Mart 2027 Salı"""
    return f"{gun.day} {AY_ADLARI[gun.month - 1]} {gun.year} {GUN_ADLARI[gun.weekday()]}"


def ilk_staj_gunu(sayilan_gunler: frozenset[int]) -> int:
    """Stajın gerekçe yazmadan başlayabileceği haftanın günü: pazartesi. Dönem içi stajda pazartesi işaretli
    değilse haftanın işaretli ilk günü."""
    return min(sayilan_gunler - {PAZAR}, default=PAZARTESI)


def _baslanabilir_mi(gun: date, takvim: Takvim, sayilan_gunler: frozenset[int], gerekceli: bool) -> bool:
    if gun.weekday() in (CUMARTESI, PAZAR):
        return False
    if not sayilir_mi(gun, takvim, sayilan_gunler):
        return False
    return gun.weekday() == ilk_staj_gunu(sayilan_gunler) or gerekceli


def uygun_ilk_gun(
    baslangic: date,
    takvim: Takvim,
    sayilan_gunler: frozenset[int],
    gerekceli: bool,
    en_erken: date | None = None,
) -> date | None:
    """Seçilen günden sonraki, başlanabilecek ilk gün.

    Bir yıl içinde bulunamazsa ya da takvimi girilmemiş yıla taşarsa None döner.
    """
    gun = baslangic + timedelta(days=1)
    if en_erken is not None and gun < en_erken:
        gun = en_erken
    for _ in range(366):
        try:
            if _baslanabilir_mi(gun, takvim, sayilan_gunler, gerekceli):
                return gun
        except TakvimEksikHatasi:
            return None
        gun += timedelta(days=1)
    return None


EN_KISA_GEREKCE = 10


def gerekce_gecerli_mi(metin: str | None) -> bool:
    """Boş, "-----" ya da "aaaa bbbb" gibi geçiştirilmiş yazıyı eler: en az iki kelime ve beş farklı harf
    ister. Gerekçenin yeterli olup olmadığına komisyon karar verir."""
    metin = (metin or "").strip()
    kelimeler = re.findall(r"[^\W\d_]{2,}", metin)
    return (len(metin) >= EN_KISA_GEREKCE and len(kelimeler) >= 2
            and len(set("".join(kelimeler).lower())) >= 5)


def _oneri(gun: date | None) -> str:
    return f" Uygun ilk gün: {okunur_tarih(gun)}." if gun else ""


def _neden_metni(gun: date, takvim: Takvim, sayilan_gunler: frozenset[int]) -> str:
    neden = sayilmama_nedeni(gun, takvim, sayilan_gunler)
    if neden in ("tatil", "yarim_gun"):
        return takvim.adlar.get(gun) or SAYILMAMA_NEDENLERI[neden].lower()
    return "seçmediğin gün"


def _gun_kurallari(
    baslangic: date,
    takvim: Takvim,
    sayilan_gunler: frozenset[int],
    gerekceli: bool,
    en_erken: date | None = None,
) -> list[Sorun]:
    """Başlangıç gününün kuralları.

    - Stajın pazartesi başlaması önerilir; başka bir hafta içi gün için gerekçe yazılır (kural 2 ve 3).
      Dönem içi stajda pazartesi işaretli değilse o haftanın işaretli ilk günü önerilir.
    - Başlangıç, o stajda iş günü sayılan bir gün olmalıdır. Hafta sonu, resmî tatil, sayılmayan yarım
      gün ve o stajda çalışılmayan günler gerekçeyle de kabul edilmez.
    """
    def sorun(kod: str, mesaj: str, izinle: bool) -> Sorun:
        oneri = uygun_ilk_gun(baslangic, takvim, sayilan_gunler, izinle, en_erken)
        return Sorun(kod, mesaj + _oneri(oneri), uygun_ilk_gun=oneri)

    if baslangic.weekday() in (CUMARTESI, PAZAR):
        return [sorun("hafta_sonu", "Staj hafta sonu başlayamaz; gerekçe yazmak bunu değiştirmez.", gerekceli)]
    if not sayilir_mi(baslangic, takvim, sayilan_gunler):
        return [sorun(
            "is_gunu_degil",
            f"{okunur_tarih(baslangic)} bu stajda iş günü sayılmıyor ({_neden_metni(baslangic, takvim, sayilan_gunler)}); "
            "gerekçe yazmak bunu değiştirmez.",
            gerekceli,
        )]
    ilk = ilk_staj_gunu(sayilan_gunler)
    if baslangic.weekday() != ilk and not gerekceli:
        kural = ("Stajın pazartesi başlaması önerilir." if ilk == PAZARTESI else
                 f"Stajın, haftanın işaretli ilk günü ({GUN_ADLARI[ilk].lower()}) başlaması önerilir.")
        return [sorun("gerekce_gerekli", f"{kural} Başka bir gün için gerekçeni yaz.", False)]
    return []


def yaz_baslangic_kontrol(
    baslangic: date,
    butunleme_son_gun: date,
    takvim: Takvim,
    gerekceli: bool = False,
    sayilan_gunler: frozenset[int] = HAFTA_ICI,
) -> KontrolSonucu:
    """Yaz stajının başlangıç gününü kontrol eder (kontrol 15 ve 19).

    sayilan_gunler: cumartesi çalışılıyorsa HAFTA_ICI_VE_CUMARTESI.
    """
    en_erken = butunleme_son_gun + timedelta(days=1)
    sonuc = KontrolSonucu()
    if baslangic <= butunleme_son_gun:
        oneri = uygun_ilk_gun(baslangic, takvim, sayilan_gunler, gerekceli, en_erken)
        sonuc.sorunlar.append(Sorun(
            "butunleme_bitmedi",
            "Yaz stajı bahar bütünlemesi bitmeden başlayamaz; gerekçe yazmak bunu değiştirmez."
            + _oneri(oneri),
            uygun_ilk_gun=oneri,
        ))
    sonuc.sorunlar.extend(_gun_kurallari(baslangic, takvim, sayilan_gunler, gerekceli, en_erken))
    return sonuc


def donem_ici_baslangic_kontrol(
    baslangic: date,
    takvim: Takvim,
    sayilan_gunler: frozenset[int],
    gerekceli: bool = False,
) -> KontrolSonucu:
    """Dönem içi staj bütünleme kuralının dışındadır; diğer başlangıç kuralları geçerlidir.

    sayilan_gunler: EK-1A'da işaretli günler.
    """
    return KontrolSonucu(_gun_kurallari(baslangic, takvim, sayilan_gunler, gerekceli))


def basvuru_zamani_kontrol(
    gonderim: date,
    acilis: date,
    kapanis: date,
    ek_gun: int = 0,
    ozel_izin: bool = False,
) -> KontrolSonucu:
    """Başvuru dönemin içinde mi yapıldı? Açılış ve kapanış günleri dahildir (kontrol 18).

    kapanis öğrenciye yazılan son gündür; sistem ek_gun gün daha başvuru alır.
    """
    if acilis <= gonderim <= kapanis + timedelta(days=ek_gun) or ozel_izin:
        return KontrolSonucu()
    return KontrolSonucu([Sorun(
        "donem_kapali",
        "Başvuru dönemi dışında gönderildi.",
    )])
