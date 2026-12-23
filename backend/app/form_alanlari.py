"""Başvuru formunun alanları: hangi adımda sorulur, zorunlu mu, doğru yazılmış mı (hocanın 5. isteği).

Bu modül veritabanına bağlı değildir; yalnızca öğrencinin yazdıklarına bakar. Yanlış ya da eksik
bilgi de taslakta saklanır, ama adım "tamam" sayılmaz ve resmî form indirilemez.
"""

import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date

from app import saat
from app.dogrulama import iban_gecerli, sgk_no_gecerli, tc_gecerli, vergi_no_gecerli
from app.ek1_bicim import cep_telefonu_mu, eposta_gecerli, telefon_gecerli, yetkili_adi_gecerli
from app.okuma_denemesi.karsilastirma import tutar_coz

BILGILER, ISYERI, YETKILI, TARIHLER = "bilgiler", "isyeri", "yetkili", "tarihler"
ADIMLAR = {BILGILER: "Bilgilerin", ISYERI: "İşyeri", YETKILI: "Yetkili"}
ADIM_ADLARI = {**ADIMLAR, TARIHLER: "Staj tarihleri"}
EN_UZUN = 300

MUHENDIS_YOK = ("Sorumlu mühendis olmayan işyerinde staj yapılamaz. İşyerinde bilgisayar ya da yazılım mühendisi "
                "veya o alanda çalışan başka daldan bir sorumlu mühendis bulunmalı.")


@dataclass(frozen=True)
class FormAlani:
    anahtar: str
    etiket: str
    adim: str
    # Yanlışsa öğrenciye yazılacak açıklama, doğruysa None. İkinci girdi formun tamamıdır.
    denetle: Callable[[str, dict], str | None] = lambda deger, form: None
    # Bu alan bu başvuruda soruluyor mu? Sorulmayan alan ne zorunludur ne de denetlenir.
    sorulur: Callable[[dict], bool] = lambda form: True
    zorunlu: bool = True
    secim: bool = False             # evet / hayır sorusu: True ya da False


def ucret_var(form: dict) -> bool:
    return form.get("ucret_alacak") is True


def katki_isteniyor(form: dict) -> bool:
    """İşyeri ücretin bir kısmını devletten isteyecek: EK-2 gerekir. Ücret yoksa katkı da yoktur."""
    return ucret_var(form) and form.get("devlet_katkisi") is True


# Dönem içi stajda öğrencinin durumu (hocanın 7. isteği) ve buna göre yüklenecek okul belgeleri.
DEVAM, MEZUN = "devam", "mezun"
DERS_DURUMLARI = {DEVAM: "Dersleri devam ediyor", MEZUN: "Derslerini bitirmiş, mezun durumda"}
# Belge türü (belgeler.tur) -> ekranda görünen adı. Bu belgeler yapay zekâya gönderilmez, komisyon bakar.
OKUL_BELGELERI = {"PROGRAM": "Ders programı", "TRANSKRIPT": "Transkript"}


def okul_belgeleri(form: dict | None) -> list[str]:
    """Öğrencinin durumuna göre yüklemesi gereken okul belgeleri; durum seçilmediyse boş."""
    return {DEVAM: ["PROGRAM", "TRANSKRIPT"], MEZUN: ["TRANSKRIPT"]}.get((form or {}).get("ders_durumu"), [])


def kacinci_staj(form: dict) -> int:
    return 2 if form.get("onceki_staj_var") is True else 1


def _tc(deger: str, _: dict) -> str | None:
    return None if tc_gecerli(deger) else "T.C. kimlik numarası geçerli değil. 11 haneyi kontrol et."


def _dogum(deger: str, _: dict) -> str | None:
    try:
        gun = date.fromisoformat(deger)
    except ValueError:
        return "Doğum tarihini gün, ay ve yıl olarak seç."
    return None if date(1900, 1, 1) < gun < saat.bugun() else "Doğum tarihi geçerli değil."


def _cep(deger: str, _: dict) -> str | None:
    return None if cep_telefonu_mu(deger) else "Cep telefonunu 5 ile başlayan 10 hane olarak yaz."


def yabanci_telefon_mu(deger: str | None) -> bool:
    """Ülke koduyla (+49 ... ya da 0049 ...) yazılmış, en az 7 haneli numara."""
    metin = re.sub(r"[\s\-().]", "", deger or "")
    return re.fullmatch(r"(\+|00)\d{7,15}", metin) is not None


def _telefon(deger: str, form: dict) -> str | None:
    if telefon_gecerli(deger):
        return None
    if form.get("yurt_disi") is True:
        return None if yabanci_telefon_mu(deger) else "Numarayı ülke koduyla yaz (ör. +49 30 123456)."
    return "Telefonu alan koduyla 10 hane olarak yaz; kısa ve dahili numara olmaz."


def _eposta(deger: str, _: dict) -> str | None:
    return None if eposta_gecerli(deger) else "E-posta adresi geçerli değil."


def _sayi(deger: str, _: dict) -> str | None:
    return None if re.fullmatch(r"\d{1,6}", deger) and int(deger) > 0 else "Sıfırdan büyük bir sayı yaz."


def _muhendis_sayisi(deger: str, _: dict) -> str | None:
    if not re.fullmatch(r"\d{1,6}", deger):
        return "Mühendis sayısını rakamla yaz."
    return None if int(deger) > 0 else MUHENDIS_YOK


def _ad(deger: str, _: dict) -> str | None:
    return None if yetkili_adi_gecerli(deger) else "Adı ve soyadı harflerle yaz (Dr. gibi unvan olabilir)."


def _ucret(deger: str, _: dict) -> str | None:
    tutar = tutar_coz(deger)
    return None if tutar is not None and tutar > 0 else "Ücreti rakamla yaz (ör. 8500)."


def _vergi(deger: str, _: dict) -> str | None:
    return None if vergi_no_gecerli(deger) else "Vergi numarası geçerli değil. 10 haneyi kontrol et."


def _sgk(deger: str, _: dict) -> str | None:
    return None if sgk_no_gecerli(deger) else "İşyeri SGK sicil numarası 26 hanedir."


def _iban(deger: str, _: dict) -> str | None:
    return None if iban_gecerli(deger) else "IBAN geçerli değil. TR ile başlayan 26 karakteri kontrol et."


def _yabanci_kimlik(form: dict) -> bool:
    return re.sub(r"\s", "", str(form.get("tc_kimlik_no") or "")).startswith("99")


ALANLAR: tuple[FormAlani, ...] = (
    FormAlani("tc_kimlik_no", "T.C. kimlik no", BILGILER, _tc),
    FormAlani("uyruk", "Uyruğun", BILGILER, sorulur=_yabanci_kimlik),
    FormAlani("dogum_tarihi", "Doğum tarihi", BILGILER, _dogum),
    FormAlani("telefon", "Cep telefonu", BILGILER, _cep),
    FormAlani("onceki_staj_var", "Daha önce kabul edilen stajın var mı", BILGILER, secim=True),
    FormAlani("onceki_stajlar", "Önceki stajın türü ve gün sayısı", BILGILER,
              sorulur=lambda f: f.get("onceki_staj_var") is True),

    FormAlani("yurt_disi", "Staj yurt dışında", ISYERI, secim=True, zorunlu=False),
    FormAlani("isyeri_adi", "Firma adı", ISYERI),
    FormAlani("faaliyet_alani", "Faaliyet alanı", ISYERI),
    FormAlani("isyeri_telefon", "İşyeri telefonu", ISYERI, _telefon),
    FormAlani("faks", "Faks", ISYERI, _telefon, zorunlu=False),
    FormAlani("isyeri_eposta", "İşyeri e-postası", ISYERI, _eposta),
    FormAlani("isyeri_adresi", "İşyeri adresi", ISYERI),
    FormAlani("calisan_sayisi", "Çalışan sayısı", ISYERI, _sayi),
    FormAlani("sorumlu_muhendis_var", "İşyerinde sorumlu mühendis var mı", ISYERI, secim=True),
    FormAlani("muhendis_sayisi", "Mühendis sayısı", ISYERI, _muhendis_sayisi,
              sorulur=lambda f: f.get("sorumlu_muhendis_var") is not False),
    FormAlani("muhendis_alanlari", "Mühendislerin alanları", ISYERI,
              sorulur=lambda f: f.get("sorumlu_muhendis_var") is not False),
    FormAlani("sorumlu_muhendis_ad", "Sorumlu mühendisin adı soyadı", ISYERI, _ad,
              sorulur=lambda f: f.get("sorumlu_muhendis_var") is not False),
    FormAlani("sorumlu_muhendis_unvan", "Sorumlu mühendisin unvanı", ISYERI,
              sorulur=lambda f: f.get("sorumlu_muhendis_var") is not False),
    FormAlani("ucret_alacak", "İşyeri staj ücreti ödeyecek", ISYERI, secim=True, zorunlu=False),
    FormAlani("devlet_katkisi", "İşyeri ücretin bir kısmını devletten isteyecek (EK-2)", ISYERI, secim=True,
              sorulur=ucret_var, zorunlu=False),
    FormAlani("ucret", "Ödenecek ücret", ISYERI, _ucret, sorulur=katki_isteniyor),
    FormAlani("vergi_no", "Vergi numarası", ISYERI, _vergi, sorulur=katki_isteniyor),
    FormAlani("vergi_dairesi", "Vergi dairesi", ISYERI, sorulur=katki_isteniyor),
    FormAlani("sgk_no", "İşyeri SGK sicil numarası", ISYERI, _sgk, sorulur=katki_isteniyor),
    FormAlani("banka_sube", "Banka ve şube", ISYERI, sorulur=katki_isteniyor),
    FormAlani("iban", "IBAN", ISYERI, _iban, sorulur=katki_isteniyor),

    FormAlani("yetkili_ad", "Yetkilinin adı soyadı", YETKILI, _ad),
    FormAlani("yetkili_unvan", "Yetkilinin unvanı", YETKILI),
    FormAlani("yetkili_eposta", "Yetkilinin e-postası", YETKILI, _eposta),
    FormAlani("yetkili_telefon", "Yetkilinin telefonu", YETKILI, _telefon),

    # 4. adımda, yalnızca dönem içi stajda sorulur; tarihlerle birlikte kaydedilir.
    FormAlani("ders_durumu", "Derslerinin durumu", TARIHLER, sorulur=lambda f: f.get("ders_durumu") is not None),
    FormAlani("ders_gunleri", "Dersi olan günler", TARIHLER, sorulur=lambda f: f.get("ders_gunleri") is not None),
    FormAlani("ders_beyani", "İşaretli günlerde devam zorunluluğu olan dersi yok", TARIHLER, secim=True,
              sorulur=lambda f: f.get("ders_beyani") is not None),
)
ALAN = {a.anahtar: a for a in ALANLAR}


@dataclass
class AdimDurumu:
    adim: str
    eksikler: list[str]              # boş kalan zorunlu alanların anahtarları
    hatalar: dict[str, str]          # yanlış yazılmış alan -> açıklama

    @property
    def tamam(self) -> bool:
        return not self.eksikler and not self.hatalar

    def ozet(self) -> str:
        """Gönderim engellerinde yazacak cümle."""
        parcalar = []
        if self.eksikler:
            parcalar.append("boş: " + ", ".join(ALAN[a].etiket for a in self.eksikler))
        if self.hatalar:
            parcalar.append("düzelt: " + ", ".join(ALAN[a].etiket for a in self.hatalar))
        return f"{ADIMLAR[self.adim]} adımı tamam değil ({'; '.join(parcalar)})."


def adim_durumu(form: dict, adim: str) -> AdimDurumu:
    durum = AdimDurumu(adim, [], {})
    for a in ALANLAR:
        if a.adim != adim or not a.sorulur(form):
            continue
        deger = form.get(a.anahtar)
        if deger is None or deger == "":
            if a.zorunlu:
                durum.eksikler.append(a.anahtar)
        elif a.anahtar == "sorumlu_muhendis_var" and deger is False:
            durum.hatalar[a.anahtar] = MUHENDIS_YOK
        elif not a.secim and (sorun := a.denetle(str(deger), form)):
            durum.hatalar[a.anahtar] = sorun
    return durum


def adim_durumlari(form: dict) -> list[AdimDurumu]:
    return [adim_durumu(form, adim) for adim in ADIMLAR]
