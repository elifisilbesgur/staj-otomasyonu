"""Tarih hesabı testleri.

Beklenen değerler docs/yol_haritası.md 12. bölümden, docs/güncel_ayarlar.md 3. bölümdeki
tablodan ve kullanıcının eklediği testlerden gelir. Bu testler veritabanı gerektirmez.
"""

from dataclasses import replace
from datetime import date

import pytest

from app.modeller import TatilTuru
from app.takvim import yil_tatillerini_hazirla
from app.takvim_verisi import TAM_TATILLER_2027, YARIM_GUNLER_2027
from app.tarih import (
    CARSAMBA,
    HAFTA_ICI,
    HAFTA_ICI_VE_CUMARTESI,
    PAZARTESI,
    SALI,
    Takvim,
    TakvimEksikHatasi,
    basvuru_son_gunu,
    basvuru_zamani_kontrol,
    bitis_hesapla,
    donem_ici_baslangic_kontrol,
    en_erken_baslangic,
    gec_basvuru_mu,
    gerekce_gecerli_mi,
    okunur_tarih,
    sayilmama_nedeni,
    son_teslim,
    yaz_basvuru_donemi,
    yaz_baslangic_kontrol,
)

BUTUNLEME_SON = date(2027, 7, 2)
DONEM = (date(2027, 6, 1), date(2027, 7, 15))


@pytest.fixture
def takvim() -> Takvim:
    return Takvim(
        tam_tatiller=frozenset(g for g, _ in TAM_TATILLER_2027),
        yarim_gunler=frozenset(g for g, _ in YARIM_GUNLER_2027),
        girilen_yillar=frozenset({2027}),
    )


# --- Yol haritası 12. bölüm: tarih testleri ---------------------------------


def test_5_temmuz_baslangic_bitis_2_agustos(takvim):
    assert bitis_hesapla(date(2027, 7, 5), takvim) == date(2027, 8, 2)


def test_5_temmuz_cumartesi_calisiliyor_bitis_28_temmuz(takvim):
    assert bitis_hesapla(date(2027, 7, 5), takvim, HAFTA_ICI_VE_CUMARTESI) == date(2027, 7, 28)


def test_9_agustos_baslangic_bitis_6_eylul(takvim):
    assert bitis_hesapla(date(2027, 8, 9), takvim) == date(2027, 9, 6)


def test_28_haziran_bütünleme_haftası_basvuru_durur(takvim):
    sonuc = yaz_baslangic_kontrol(date(2027, 6, 28), BUTUNLEME_SON, takvim)
    assert sonuc.basvuru_durur
    assert "butunleme_bitmedi" in sonuc.kodlar()
    assert "5 Temmuz 2027 Pazartesi" in sonuc.sorunlar[0].mesaj


def test_6_temmuz_sali_gerekcesiz_durur(takvim):
    sonuc = yaz_baslangic_kontrol(date(2027, 7, 6), BUTUNLEME_SON, takvim, gerekceli=False)
    assert sonuc.basvuru_durur
    assert sonuc.kodlar() == {"gerekce_gerekli"}


def test_6_temmuz_sali_gerekceli_bitis_3_agustos(takvim):
    sonuc = yaz_baslangic_kontrol(date(2027, 7, 6), BUTUNLEME_SON, takvim, gerekceli=True)
    assert sonuc.uygun
    assert bitis_hesapla(date(2027, 7, 6), takvim) == date(2027, 8, 3)


def test_30_agustos_resmi_tatil_basvuru_durur(takvim):
    sonuc = yaz_baslangic_kontrol(date(2027, 8, 30), BUTUNLEME_SON, takvim)
    assert sonuc.basvuru_durur
    assert sonuc.kodlar() == {"is_gunu_degil"}
    assert sonuc.sorunlar[0].uygun_ilk_gun == date(2027, 9, 6)


def test_butunleme_2_temmuz_en_erken_5_temmuz():
    assert en_erken_baslangic(BUTUNLEME_SON) == date(2027, 7, 5)


def test_yaz_basvurusu_1_haziran_15_temmuz():
    assert yaz_basvuru_donemi(2027) == DONEM


@pytest.mark.parametrize("gun, ek_gun, uygun", [
    (date(2027, 5, 31), 1, False), (date(2027, 6, 1), 1, True), (date(2027, 7, 15), 1, True),
    (date(2027, 7, 16), 1, True), (date(2027, 7, 17), 1, False), (date(2027, 7, 16), 0, False),
])
def test_basvuru_zamani(gun, ek_gun, uygun):
    sonuc = basvuru_zamani_kontrol(gun, *DONEM, ek_gun)
    assert sonuc.uygun is uygun and sonuc.kodlar() == (set() if uygun else {"donem_kapali"})


def test_17_temmuzda_komisyon_actiysa_kabul():
    assert basvuru_zamani_kontrol(date(2027, 7, 17), *DONEM, 1, ozel_izin=True).uygun


@pytest.mark.parametrize("gun, gec", [
    (date(2027, 6, 24), False), (date(2027, 6, 25), False), (date(2027, 6, 26), True),
])
def test_stajdan_10_takvim_gunu_once(gun, gec):
    assert basvuru_son_gunu(date(2027, 7, 5), 10) == date(2027, 6, 25)
    assert gec_basvuru_mu(date(2027, 7, 5), gun, 10) is gec


# --- güncel_ayarlar 3. bölüm: aynı dönemde başvuranların tarihleri ----------


@pytest.mark.parametrize(
    "baslangic, bitis, cumartesili_bitis, teslim",
    [
        (date(2027, 7, 5), date(2027, 8, 2), date(2027, 7, 28), date(2027, 10, 2)),
        (date(2027, 7, 12), date(2027, 8, 9), date(2027, 8, 4), date(2027, 10, 9)),
        (date(2027, 7, 19), date(2027, 8, 13), date(2027, 8, 10), date(2027, 10, 13)),
        (date(2027, 7, 26), date(2027, 8, 20), date(2027, 8, 17), date(2027, 10, 20)),
        (date(2027, 8, 2), date(2027, 8, 27), date(2027, 8, 24), date(2027, 10, 27)),
        (date(2027, 8, 9), date(2027, 9, 6), date(2027, 9, 1), date(2027, 11, 6)),
    ],
)
def test_guncel_ayarlar_tarih_tablosu(takvim, baslangic, bitis, cumartesili_bitis, teslim):
    assert bitis_hesapla(baslangic, takvim) == bitis
    assert bitis_hesapla(baslangic, takvim, HAFTA_ICI_VE_CUMARTESI) == cumartesili_bitis
    assert son_teslim(bitis) == teslim


# --- Kullanıcının eklediği testler ------------------------------------------


def test_25_ekim_hafta_ici_bitis_23_kasim(takvim):
    # 28 Ekim yarım gün, 29 Ekim resmi tatil: ikisi de sayılmaz.
    assert bitis_hesapla(date(2027, 10, 25), takvim, HAFTA_ICI) == date(2027, 11, 23)


def test_ek1a_1_mart_pazartesi_sali_carsamba_bitis_20_nisan(takvim):
    gunler = frozenset({PAZARTESI, SALI, CARSAMBA})
    assert bitis_hesapla(date(2027, 3, 1), takvim, gunler) == date(2027, 4, 20)


def test_ek1a_isaretli_cumartesi_sayilir(takvim):
    # Pzt-Salı-Çarş-Cmt işaretli, 1 Mart'tan 4 gün: 1, 2, 3 ve 6 Mart (cumartesi).
    gunler = frozenset({PAZARTESI, SALI, CARSAMBA, 5})
    assert bitis_hesapla(date(2027, 3, 1), takvim, gunler, gun_sayisi=4) == date(2027, 3, 6)
    # Cumartesi işaretli değilse 6 Mart sayılmaz; sıradaki gün 8 Mart yarım gün, 9-10 tatil.
    gunler = frozenset({PAZARTESI, SALI, CARSAMBA})
    assert bitis_hesapla(date(2027, 3, 1), takvim, gunler, gun_sayisi=4) == date(2027, 3, 15)


@pytest.mark.parametrize("baslangic", [date(2027, 7, 1), date(2027, 6, 29)])
def test_gerekce_olsa_bile_butunleme_bitmeden_baslayamaz(takvim, baslangic):
    sonuc = yaz_baslangic_kontrol(baslangic, BUTUNLEME_SON, takvim, gerekceli=True)
    assert sonuc.basvuru_durur
    assert "butunleme_bitmedi" in sonuc.kodlar()


@pytest.mark.parametrize("baslangic", [date(2027, 7, 10), date(2027, 7, 11)])
def test_gerekce_olsa_bile_hafta_sonu_yaz_staji_baslayamaz(takvim, baslangic):
    sonuc = yaz_baslangic_kontrol(baslangic, BUTUNLEME_SON, takvim, gerekceli=True)
    assert sonuc.basvuru_durur
    assert sonuc.kodlar() == {"hafta_sonu"}


# --- Ek kontroller -----------------------------------------------------------


def test_donem_ici_butunleme_kuralinin_disinda(takvim):
    assert donem_ici_baslangic_kontrol(date(2027, 3, 1), takvim, HAFTA_ICI).uygun
    assert donem_ici_baslangic_kontrol(date(2027, 3, 2), takvim, HAFTA_ICI).kodlar() == {"gerekce_gerekli"}
    assert donem_ici_baslangic_kontrol(date(2027, 3, 2), takvim, HAFTA_ICI, gerekceli=True).uygun


# --- Başlangıç, o stajda iş günü sayılan bir gün olmalı ----------------------


@pytest.mark.parametrize("gerekce, uygun_gun", [(False, date(2027, 3, 15)), (True, date(2027, 3, 12))])
def test_8_mart_yarim_gun_gerekceyle_de_reddedilir(takvim, gerekce, uygun_gun):
    sonuc = donem_ici_baslangic_kontrol(date(2027, 3, 8), takvim, HAFTA_ICI, gerekceli=gerekce)
    assert sonuc.basvuru_durur
    assert sonuc.kodlar() == {"is_gunu_degil"}
    # Gerekçesiz: ilk çalışılan pazartesi. Gerekçeli: ilk iş günü (9-11 Mart bayram).
    assert sonuc.sorunlar[0].uygun_ilk_gun == uygun_gun
    assert okunur_tarih(uygun_gun) in sonuc.sorunlar[0].mesaj


@pytest.mark.parametrize("gerekce", [False, True])
def test_9_mart_resmi_tatil_gerekceyle_de_reddedilir(takvim, gerekce):
    # 9 Mart 2027 Ramazan Bayramı (9-11 Mart). Kural gereği gerekçeyle de kabul edilmez.
    sonuc = donem_ici_baslangic_kontrol(date(2027, 3, 9), takvim, HAFTA_ICI, gerekceli=gerekce)
    assert sonuc.kodlar() == {"is_gunu_degil"}


def test_salı_gerekcesiz_reddedilir_gerekceyle_gecer(takvim):
    gerekcesiz = donem_ici_baslangic_kontrol(date(2027, 3, 16), takvim, HAFTA_ICI)
    assert gerekcesiz.kodlar() == {"gerekce_gerekli"}
    assert gerekcesiz.sorunlar[0].uygun_ilk_gun == date(2027, 3, 22)
    assert donem_ici_baslangic_kontrol(date(2027, 3, 16), takvim, HAFTA_ICI, gerekceli=True).uygun


def test_ek1a_isaretsiz_gun_gerekceyle_de_reddedilir(takvim):
    gunler = frozenset({PAZARTESI, SALI, CARSAMBA})
    # 4 Mart perşembe işaretli değil. Sonraki uygun gün: 5 Mart cuma işaretsiz,
    # 8 Mart yarım gün, 9-10 Mart bayram, 15 Mart pazartesi.
    sonuc = donem_ici_baslangic_kontrol(date(2027, 3, 4), takvim, gunler, gerekceli=True)
    assert sonuc.kodlar() == {"is_gunu_degil"}
    assert sonuc.sorunlar[0].uygun_ilk_gun == date(2027, 3, 15)


def test_yaz_cumartesi_calisilsa_da_cumartesi_baslanamaz(takvim):
    sonuc = yaz_baslangic_kontrol(
        date(2027, 7, 10), BUTUNLEME_SON, takvim, gerekceli=True, sayilan_gunler=HAFTA_ICI_VE_CUMARTESI
    )
    assert sonuc.kodlar() == {"hafta_sonu"}
    assert sonuc.sorunlar[0].uygun_ilk_gun == date(2027, 7, 12)


def test_yaz_tatile_denk_gelen_gerekceli_gun_reddedilir(takvim):
    # 15 Temmuz 2027 perşembe resmi tatil.
    sonuc = yaz_baslangic_kontrol(date(2027, 7, 15), BUTUNLEME_SON, takvim, gerekceli=True)
    assert sonuc.kodlar() == {"is_gunu_degil"}
    assert sonuc.sorunlar[0].uygun_ilk_gun == date(2027, 7, 16)


def test_tatili_girilmemis_yil_hesaplanmaz(takvim):
    # 14 Aralık 2027'den 20 gün 2028'e taşar; 2028 tatilleri girilmedi.
    with pytest.raises(TakvimEksikHatasi) as hata:
        bitis_hesapla(date(2027, 12, 13), takvim)
    assert hata.value.yil == 2028


def test_son_teslim_ay_sonu_tasmasi():
    assert son_teslim(date(2027, 12, 31)) == date(2028, 2, 29)


# --- Sayılmama nedeni, yarım günler, gerekçe -----------------------------------------


@pytest.mark.parametrize("gun, gunler, neden", [
    (date(2027, 7, 15), HAFTA_ICI, "tatil"),
    (date(2027, 10, 28), HAFTA_ICI, "yarim_gun"),
    (date(2027, 7, 10), HAFTA_ICI, "cumartesi"),
    (date(2027, 7, 10), HAFTA_ICI_VE_CUMARTESI, None),
    (date(2027, 7, 11), HAFTA_ICI_VE_CUMARTESI, "pazar"),
    (date(2027, 3, 4), frozenset({PAZARTESI, SALI, CARSAMBA}), "calisilmayan"),
    (date(2027, 5, 1), HAFTA_ICI, "cumartesi"),             # tatil ama zaten çalışılmayan cumartesi
    (date(2027, 5, 1), HAFTA_ICI_VE_CUMARTESI, "tatil"),
])
def test_gun_neden_sayilmaz(takvim, gun, gunler, neden):
    assert sayilmama_nedeni(gun, takvim, gunler) == neden


def test_yarim_gun_sayilirsa_bitis_bir_gun_one_gelir(takvim):
    gunler = frozenset({PAZARTESI, SALI, CARSAMBA})
    sayan = replace(takvim, yarim_gun_sayilir=True)
    assert bitis_hesapla(date(2027, 3, 1), takvim, gunler) == date(2027, 4, 20)
    assert bitis_hesapla(date(2027, 3, 1), sayan, gunler) == date(2027, 4, 19)
    assert donem_ici_baslangic_kontrol(date(2027, 3, 8), sayan, HAFTA_ICI).uygun


@pytest.mark.parametrize("metin, gecerli", [
    ("İşyeri salı günü açılıyor.", True), ("İşyeri kapalı", True), (None, False), ("", False), ("   ", False),
    ("-----------", False), ("aaaa bbbb cccc", False), ("olmuyor", False), ("1234567 89012", False),
])
def test_gerekce_gecerli_mi(metin, gecerli):
    assert gerekce_gecerli_mi(metin) is gecerli


def test_hazirlanan_2027_elle_girilen_listeyle_ayni():
    hazir = yil_tatillerini_hazirla(2027, date(2027, 3, 9), date(2027, 5, 16))
    assert {g for g, t, _ in hazir if t == TatilTuru.tam} == {g for g, _ in TAM_TATILLER_2027}
    assert {g for g, t, _ in hazir if t == TatilTuru.yarim} == {g for g, _ in YARIM_GUNLER_2027}
    assert next(ad for g, _, ad in hazir if g == date(2027, 5, 19)) == "Kurban Bayramı, Gençlik ve Spor Bayramı"
