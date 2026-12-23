"""Adım adım başvurunun taslağı: öğrencinin yazdıkları nasıl saklanır, başvuruya nasıl bağlanır.

1-3. adımlar (bilgiler, işyeri, yetkili) her değişiklikte kaydedilir; eksik ya da yanlış olması kaydı
durdurmaz. 4. adımda staj tarihleri seçilince başvuru açılır ve form ona bağlanır; o zamana kadar
taslağı yalnızca öğrenci görür. Başvuru gönderilince form da kilitlenir.
"""

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import basvuru_islemleri as bi, saat
from app.form_alanlari import (
    ADIM_ADLARI, ADIMLAR, ALAN, ALANLAR, DERS_DURUMLARI, DEVAM, EN_UZUN, adim_durumlari, kacinci_staj,
)
from app.modeller import OGRENCIDE_DURUMLAR, Basvuru, BasvuruDurumu, BasvuruFormu, Kullanici, StajTuru
from app.sifreleme import GIZLI, gizle, hassas_mi
from app.tarih import GUN_ADLARI, HAFTA_ICI_VE_CUMARTESI


def guncel_basvuru(db: Session, ogrenci: Kullanici) -> Basvuru | None:
    return db.scalar(select(Basvuru).where(
        Basvuru.ogrenci_id == ogrenci.id, Basvuru.durum != BasvuruDurumu.iptal.value,
    ).order_by(Basvuru.id.desc()).limit(1))


def acik_taslak(db: Session, ogrenci: Kullanici) -> BasvuruFormu | None:
    """Tarihleri henüz seçilmemiş taslak; öğrencinin en çok bir tane olur."""
    return db.scalar(select(BasvuruFormu).where(
        BasvuruFormu.ogrenci_id == ogrenci.id, BasvuruFormu.basvuru_id.is_(None),
    ).order_by(BasvuruFormu.id.desc()).limit(1))


def yeni_baslatabilir_mi(db: Session, ogrenci: Kullanici) -> bool:
    """Elinde süren bir başvuru ya da taslak varken ikincisi açılmaz."""
    basvuru = guncel_basvuru(db, ogrenci)
    return acik_taslak(db, ogrenci) is None and (
        basvuru is None or BasvuruDurumu(basvuru.durum) not in OGRENCIDE_DURUMLAR)


def baslat(db: Session, ogrenci: Kullanici) -> BasvuruFormu:
    """Yeni taslak açar. Süren taslak varsa onu, süren başvuru varsa onun formunu döndürür."""
    if ogrenci.profil_eksik:
        raise bi.IsKuraliHatasi(409, "Önce ad soyad, öğrenci numarası ve telefon bilgilerini doldur.")
    # Aynı anda iki istek gelirse ikincisi bekler; öğrencinin iki taslağı olmaz.
    db.refresh(ogrenci, with_for_update=True)
    taslak = acik_taslak(db, ogrenci)
    if taslak is not None:
        return taslak
    basvuru = guncel_basvuru(db, ogrenci)
    suren = basvuru is not None and BasvuruDurumu(basvuru.durum) in OGRENCIDE_DURUMLAR
    if suren and basvuru.form is not None:
        return basvuru.form
    form = BasvuruFormu(ogrenci_id=ogrenci.id, basvuru_id=basvuru.id if suren else None,
                        bilgiler={"telefon": ogrenci.telefon}, guncelleme=saat.simdi())
    db.add(form)
    db.flush()
    if suren:
        db.refresh(basvuru, ["form"])
    return form


def _deger(anahtar: str, yeni, eski):
    alan = ALAN[anahtar]
    if yeni is None:
        return None
    if alan.secim:
        if not isinstance(yeni, bool):
            raise bi.IsKuraliHatasi(422, f"{alan.etiket}: evet ya da hayır seç.")
        return yeni
    metin = str(yeni).strip()
    if len(metin) > EN_UZUN:
        raise bi.IsKuraliHatasi(422, f"{alan.etiket} çok uzun.")
    if hassas_mi(anahtar) and GIZLI in metin:
        # Ekrana gizlenmiş giden değer aynen dönerse değişmemiştir.
        if metin == gizle(anahtar, eski):
            return eski
        raise bi.IsKuraliHatasi(422, f"{alan.etiket}: gizlenmiş numarayı değiştirmek için tamamını yeniden yaz.")
    return metin or None


def kaydet(db: Session, form: BasvuruFormu, ogrenci: Kullanici, adim: str, gelen: dict) -> BasvuruFormu:
    """Bir adımda yazılanları saklar. Yalnızca gönderilen alanlar değişir."""
    if adim not in ADIMLAR:
        raise bi.IsKuraliHatasi(404, "Böyle bir adım yok.")
    yabanci = [a for a in gelen if a not in ALAN or ALAN[a].adim != adim]
    if yabanci:
        raise bi.IsKuraliHatasi(422, f"Bu adımda olmayan bilgi: {', '.join(sorted(yabanci))}.")
    if form.basvuru is not None:
        bi.degistirilebilir_mi(form.basvuru, adim)
    eski = dict(form.bilgiler or {})
    yeni = {**eski, **{a: _deger(a, d, eski.get(a)) for a, d in gelen.items()}}
    degisen = sorted(a for a in yeni if yeni.get(a) != eski.get(a))
    if not degisen:
        return form
    form.bilgiler = yeni
    form.guncelleme = saat.simdi()
    db.flush()
    if form.basvuru is not None:
        form.basvuru.kacinci_staj = kacinci_staj(yeni)
        # Değerler yazılmaz, yalnızca hangi bilginin değiştiği yazılır.
        bi.islem_yaz(db, "form_degisti", kullanici_id=ogrenci.id, basvuru_id=form.basvuru_id,
                     ayrinti={"alanlar": degisen})
        bi.onay_sifirla(db, form.basvuru, ogrenci.id, "Başvuru bilgileri değişti.")
        bi.yeniden_kontrol(db, form.basvuru, ogrenci.id, "Başvuru bilgileri değişti.")
    return form


def _ders_bilgileri(donem_ici: bool, durum: str | None, ders_gunleri: list[int] | None, beyan: bool) -> dict:
    """Dönem içi stajda öğrencinin durumu. Yaz stajında sorulmaz, önceden yazılan silinir.

    Dersi devam eden öğrenci ders günlerini işaretler ve staj günlerinde devam zorunluluğu olan dersi
    bulunmadığını beyan eder. Ders günüyle çakışma kaydı durdurmaz; ekranda uyarılır, komisyona işaretlenir."""
    if not donem_ici:
        return {"ders_durumu": None, "ders_gunleri": None, "ders_beyani": None}
    if durum not in DERS_DURUMLARI:
        raise bi.IsKuraliHatasi(422, "Dönem içi stajda derslerinin durumunu seçmelisin.", {"kod": "ders_durumu"})
    if durum != DEVAM:
        return {"ders_durumu": durum, "ders_gunleri": None, "ders_beyani": None}
    gunler = sorted(set(ders_gunleri or []))
    if not gunler or not set(gunler) <= HAFTA_ICI_VE_CUMARTESI:
        raise bi.IsKuraliHatasi(422, "Ders programına bakıp dersin olan günleri işaretle.", {"kod": "ders_gunleri"})
    if not beyan:
        raise bi.IsKuraliHatasi(422, "Dönem içi stajda, işaretlediğin günlerde devam zorunluluğu olan dersin "
                                     "olmadığını onaylamalısın.", {"kod": "ders_beyani"})
    return {"ders_durumu": durum, "ders_gunleri": gunler, "ders_beyani": True}


def tarihleri_kaydet(
    db: Session, form: BasvuruFormu, ogrenci: Kullanici, staj_turu: str, baslangic: date, cumartesi: bool,
    isaretli_gunler: list[int] | None, gerekce: str | None, ders_beyani: bool = False,
    gun_sayisi: int | None = None, ders_durumu: str | None = None, ders_gunleri: list[int] | None = None,
) -> Basvuru:
    """4. adım: ilk kayıtta başvuru açılır, sonrakilerde günleri değişir."""
    donem_ici = staj_turu == StajTuru.donem_ici.value
    form.bilgiler = {**(form.bilgiler or {}), **_ders_bilgileri(donem_ici, ders_durumu, ders_gunleri, ders_beyani)}
    form.guncelleme = saat.simdi()
    kacinci = kacinci_staj(form.bilgiler or {})
    if form.basvuru is not None:
        return bi.gunleri_degistir(db, form.basvuru, ogrenci, kacinci, baslangic, cumartesi, gerekce,
                                   staj_turu=staj_turu, isaretli_gunler=isaretli_gunler, gun_sayisi=gun_sayisi)
    basvuru = bi.basvuru_olustur(db, ogrenci, staj_turu, kacinci, baslangic, cumartesi, gerekce,
                                 isaretli_gunler=isaretli_gunler, gun_sayisi=gun_sayisi)
    form.basvuru_id = basvuru.id
    db.flush()
    db.refresh(form, ["basvuru"])
    db.refresh(basvuru, ["form"])
    bi.yeniden_kontrol(db, basvuru, ogrenci.id, "Başvuru bilgileri eklendi.")
    return basvuru


def gorunum(form: BasvuruFormu) -> dict:
    """Öğrencinin ekranına giden form. TC ve IBAN gizlenmiş gider."""
    bilgiler = form.bilgiler or {}
    return {
        "id": form.id, "basvuru_id": form.basvuru_id, "guncelleme": form.guncelleme,
        "bilgiler": {a.anahtar: gizle(a.anahtar, bilgiler.get(a.anahtar)) for a in ALANLAR},
        "adimlar": [{
            "adim": d.adim, "tamam": d.tamam, "hatalar": d.hatalar,
            "baslandi": any(bilgiler.get(a.anahtar) not in (None, "") for a in ALANLAR if a.adim == d.adim),
            "eksikler": [{"alan": a, "etiket": ALAN[a].etiket} for a in d.eksikler],
        } for d in adim_durumlari(bilgiler)],
    }


def okunur_bilgiler(form: BasvuruFormu | None) -> list[dict]:
    """Komisyonun gördüğü liste: öğrencinin yazdıkları, adım adım. Sorulmayan alanlar yer almaz."""
    if form is None:
        return []
    bilgiler = form.bilgiler or {}

    def metin(a) -> str | None:
        deger = bilgiler.get(a.anahtar)
        if a.secim:
            return "Evet" if deger else "Hayır"
        if a.anahtar == "ders_durumu":
            return DERS_DURUMLARI.get(deger, deger)
        if a.anahtar == "ders_gunleri":
            return ", ".join(GUN_ADLARI[g] for g in deger)
        if a.anahtar == "dogum_tarihi" and deger:
            try:
                return date.fromisoformat(deger).strftime("%d.%m.%Y")
            except ValueError:
                return deger
        return gizle(a.anahtar, deger)

    return [{"adim": ADIM_ADLARI[a.adim], "alan": a.anahtar, "etiket": a.etiket, "deger": metin(a)}
            for a in ALANLAR if a.sorulur(bilgiler)]
