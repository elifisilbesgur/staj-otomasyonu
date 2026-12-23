"""Onaydan sonra iptal ve tarih değişikliği talebi (hocanın 10. isteği; app.talepler)."""

from concurrent.futures import ThreadPoolExecutor
from datetime import date
from threading import Barrier

import pytest
from sqlalchemy import select

from app import saat
from app.modeller import Basvuru, Bildirim, IslemKaydi, Kullanici
from tests.test_basvuru import _hazirlik, basvur, detay, istemci_ac, okuyucu  # noqa: F401
from tests.test_hoca import baskan, buro, danisman, gonderilmis, incelemeye_al, uye
from tests.test_sgk_listesi import indir, listeler
from tests.test_toplu import TOPLU, durum, h, onaylanmis  # noqa: F401

IPTAL = {"tur": "iptal", "neden_turu": "isyeri", "aciklama": "İşyeri stajyer almaktan vazgeçti."}
TARIH = {"tur": "tarih", "neden_turu": "saglik", "aciklama": "Ameliyat olacağım, raporum var.",
         "yeni_baslangic": "2027-07-19"}


def talep(c, bid, istek):
    return c.post(f"/api/basvurular/{bid}/talep", json=istek)


def karar(c, bid, kabul=True, notu=None, talep_id=None):
    if talep_id is None:
        talep_id = c.get(f"/api/hoca/basvurular/{bid}").json()["talepler"][-1]["id"]
    return c.post(f"/api/hoca/basvurular/{bid}/talep-karari", json={"talep_id": talep_id, "kabul": kabul, "notu": notu})


def basliklar(db, eposta):
    db.expire_all()
    return list(db.scalars(select(Bildirim.baslik).join(Kullanici, Kullanici.id == Bildirim.kullanici_id)
                           .where(Kullanici.eposta == eposta).order_by(Bildirim.id)))


@pytest.fixture
def onayli(h, okuyucu):  # noqa: F811
    """5 Temmuz'da başlayan onaylı staj."""
    return onaylanmis("01", okuyucu, h)


# --- talep açma ------------------------------------------------------------------------------


def test_onaylanmadan_talep_acilamaz(okuyucu):  # noqa: F811
    c, bid = gonderilmis("01", okuyucu)
    assert talep(c, bid, IPTAL).status_code == 409 and c.get("/api/talepler").json() == []
    incelemeye_al(baskan(), bid)
    assert talep(c, bid, IPTAL).status_code == 409


@pytest.mark.parametrize("degisen", [
    {"aciklama": ""}, {"aciklama": "-----"}, {"aciklama": "istemiyorum"}, {"neden_turu": ""}, {"neden_turu": "keyfi"},
    {"tur": "silme"},
])
def test_neden_yazmak_zorunlu(onayli, degisen):
    c, bid = onayli
    assert talep(c, bid, {**IPTAL, **degisen}).status_code == 422
    assert c.get("/api/talepler").json()[0]["talepler"] == []


def test_talep_acilinca_basvuru_degismez_komisyona_bildirilir(onayli, db):
    c, bid = onayli
    once = detay(c, bid)
    cevap = talep(c, bid, TARIH)
    assert cevap.status_code == 201, cevap.text
    s = cevap.json()[0]
    assert s["acilabilen"] == [] and s["talepler"][0]["durum"] == "bekliyor"
    assert s["talepler"][0]["yeni_bitis"] == "2027-08-13" and "uyarilar" not in s["talepler"][0]
    assert detay(c, bid) == once
    for eposta in ("baskan@ornek.test", "uye@ornek.test"):
        assert basliklar(db, eposta) == ["Yeni talep: tarih değişikliği"]
    metin = db.scalar(select(Bildirim.metin).where(Bildirim.baslik.like("Yeni talep%")))
    assert "Ameliyat" not in metin and "ağlık" not in metin          # neden bildirimde yazmaz
    assert talep(c, bid, IPTAL).status_code == 409                    # aynı anda tek talep


def test_baskasinin_stajina_talep_acilamaz(onayli, h):  # noqa: F811
    _, bid = onayli
    baska = istemci_ac(2)
    assert talep(baska, bid, IPTAL).status_code == 404
    assert talep(h, bid, IPTAL).status_code == 403


@pytest.mark.parametrize("yeni, parca", [
    (None, "seç"), ("2027-07-05", "aynı"), ("2027-05-31", "bugünden sonra"), ("2027-06-28", "bütünleme"),
    ("2027-08-30", "Zafer"), ("2027-07-24", ""), ("2028-07-10", "2027 yılı"), ("2027-07-21", "önerilen günde değil"),
])
def test_yeni_tarih_basvuru_kurallarina_uymali(onayli, yeni, parca):
    c, bid = onayli
    cevap = talep(c, bid, {**TARIH, "yeni_baslangic": yeni})
    assert cevap.status_code == 422 and parca.lower() in cevap.json()["detail"]["mesaj"].lower(), cevap.text


def test_pazartesi_disinda_gerekceyle_olur(onayli):
    c, bid = onayli
    cevap = talep(c, bid, {**TARIH, "yeni_baslangic": "2027-07-21", "baslangic_gerekcesi": "İşyeri çarşamba açılıyor."})
    assert cevap.status_code == 201 and cevap.json()[0]["talepler"][0]["baslangic_gerekcesi"]


def test_diger_stajla_cakisamaz(onayli):
    c, bid = onayli
    assert basvur(c, date(2027, 8, 9), kacinci=2).status_code == 201
    cevap = talep(c, bid, TARIH)
    assert cevap.status_code == 422 and "çakışıyor" in cevap.json()["detail"]["mesaj"]


def test_staj_baslayinca_yalnizca_iptal_bitince_hicbiri(onayli):
    c, bid = onayli
    saat.bugunu_ayarla(date(2027, 7, 5))
    assert c.get("/api/talepler").json()[0]["acilabilen"] == ["iptal"]
    assert talep(c, bid, TARIH).status_code == 409
    saat.bugunu_ayarla(date(2027, 8, 20))
    assert talep(c, bid, IPTAL).status_code == 409


def test_ayni_anda_iki_talepten_biri_gecer(onayli):
    c, bid = onayli
    basla = Barrier(2)

    def calistir(istek):
        basla.wait()
        return talep(c, bid, istek).status_code

    with ThreadPoolExecutor(2) as havuz:
        assert sorted(havuz.map(calistir, (IPTAL, TARIH))) == [201, 409]


def test_ogrenci_talebini_geri_alir(onayli, h):  # noqa: F811
    c, bid = onayli
    talep(c, bid, IPTAL)
    s = c.post(f"/api/basvurular/{bid}/talep/geri-al").json()[0]
    assert s["talepler"][0]["durum"] == "geri_alindi" and s["acilabilen"] == ["tarih", "iptal"]
    assert karar(h, bid).status_code == 409
    assert c.post(f"/api/basvurular/{bid}/talep/geri-al").status_code == 409


# --- karar ----------------------------------------------------------------------------------


def test_iptal_kabul_edilince_basvuru_iptal_olur(onayli, h, db):  # noqa: F811
    c, bid = onayli
    talep(c, bid, IPTAL)
    d = karar(h, bid).json()
    assert d["durum"] == "iptal" and not d["talebe_karar_verebilir"] and d["talepler"][0]["cevaplayan"]
    assert listeler(h) == [] and basliklar(db, "ogrenci1@ornek.test")[-1] == "Stajın iptal edildi"
    assert basliklar(db, "buro@ornek.test") == []                     # liste büroya hiç gitmemişti
    f = c.get("/api/basvuru-formu").json()
    assert f["basvuru"] is None and f["yeni_baslatabilir"]
    assert c.get("/api/talepler").json()[0]["talepler"][0]["durum_metni"] == "Kabul edildi"
    assert basvur(c, date(2027, 7, 12)).status_code == 201


def test_tarih_kabul_edilince_yeni_haftanin_listesine_girer(onayli, h, db):  # noqa: F811
    c, bid = onayli
    indir(h)
    b = buro()
    assert b.post(f"{TOPLU}/basvurular/{bid}/sgk").status_code == 200
    assert durum(db, bid) == "stajda"
    talep(c, bid, TARIH)
    assert karar(uye(), bid).status_code == 200
    d = detay(c, bid)
    assert (d["durum"], d["baslangic"], d["bitis"]) == ("onaylandi", "2027-07-19", "2027-08-13")
    assert [(x["hafta"], x["iletilmeyen"]) for x in listeler(h)] == [("2027-07-19", 1)]
    assert basliklar(db, "buro@ornek.test") == ["Staj tarihi değişti"]
    assert basliklar(db, "ogrenci1@ornek.test")[-1] == "Staj tarihin değişti"

    import io

    from openpyxl import load_workbook
    sayfa = load_workbook(io.BytesIO(indir(h, "2027-07-19").content)).worksheets[0]
    assert (sayfa["I3"].value, sayfa["J3"].value, sayfa["K3"].value) == ("19.07.2027", "13.08.2027", 20)
    assert b.get(TOPLU).json()["basvurular"][0]["sgk_isaretlenebilir"]


def test_talep_kabul_edilmezse_basvuru_aynen_kalir(onayli, h, db):  # noqa: F811
    c, bid = onayli
    talep(c, bid, TARIH)
    assert karar(h, bid, kabul=False, notu="  ").status_code == 422
    assert karar(h, bid, kabul=False, notu="Raporunu komisyona getir.").status_code == 200
    d, s = detay(c, bid), c.get("/api/talepler").json()[0]
    assert (d["durum"], d["baslangic"]) == ("onaylandi", "2027-07-05")
    assert s["talepler"][0]["cevap_notu"] == "Raporunu komisyona getir." and "cevaplayan" not in s["talepler"][0]
    assert s["acilabilen"] == ["tarih", "iptal"] and karar(h, bid).status_code == 409
    kayit = db.scalar(select(IslemKaydi).where(IslemKaydi.islem == "talep_karari"))
    assert kayit.kullanici_id and kayit.yeni == "reddedildi"


def test_yeni_tarih_gectiyse_kabul_edilemez(onayli, h):  # noqa: F811
    c, bid = onayli
    talep(c, bid, TARIH)
    saat.bugunu_ayarla(date(2027, 7, 19))
    assert karar(h, bid).status_code == 422 and detay(c, bid)["baslangic"] == "2027-07-05"


def test_karar_ekrandaki_talebe_verilir(onayli, h):  # noqa: F811
    c, bid = onayli
    talep(c, bid, IPTAL)
    eski = h.get(f"/api/hoca/basvurular/{bid}").json()["talepler"][0]["id"]
    c.post(f"/api/basvurular/{bid}/talep/geri-al")
    talep(c, bid, TARIH)
    assert karar(h, bid, talep_id=eski).status_code == 409 and detay(c, bid)["durum"] == "onaylandi"


def test_komisyon_talepleri_ayri_gorur_gec_talep_isaretlenir(onayli, h):  # noqa: F811
    c, bid = onayli
    indir(h)
    saat.bugunu_ayarla(date(2027, 7, 3))
    talep(c, bid, {**TARIH, "yeni_baslangic": "2027-07-12"})
    liste = h.get("/api/hoca/basvurular", params={"sekme": "talep"}).json()
    assert liste["talep_sayisi"] == 1 and [b["id"] for b in liste["basvurular"]] == [bid]
    assert "Tarih değişikliği talebi var" in liste["basvurular"][0]["dikkat"]
    uyarilar = " ".join(h.get(f"/api/hoca/basvurular/{bid}").json()["talepler"][0]["uyarilar"])
    assert "2 gün kala" in uyarilar and "en az 10 gün" in uyarilar and "büroya iletildi" in uyarilar
    assert listeler(h)[0]["talep_bekleyen"] == 1


@pytest.mark.parametrize("istemci", [danisman, buro])
def test_nedeni_yalnizca_komisyon_gorur(onayli, istemci):
    c, bid = onayli
    talep(c, bid, TARIH)
    g = istemci()
    d = g.get(f"/api/hoca/basvurular/{bid}")
    assert "Ameliyat" not in d.text and "saglik" not in d.text and "Sağlık" not in d.text
    assert not d.json()["talebe_karar_verebilir"]
    assert karar(g, bid).status_code == 403
