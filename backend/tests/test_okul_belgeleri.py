"""Dönem içi stajda öğrencinin durumu, ders programı ve transkript (hocanın 7. isteği)."""

import pytest
from sqlalchemy import select

from app import belge_dosyasi, okuma_isi
from app.modeller import IslemKaydi, Okuma
from tests.test_basvuru import detay, engelleyen_maddeler, istemci_ac, onayla_gonder
from tests.test_basvuru_formu import (  # noqa: F401  (_hazirlik ve okuyucu fixture olarak kullanılır)
    DONEM_ICI, EK1A, FORM_02, FORM_10, FORMLAR, YAZ_02, _hazirlik, adim, doldur, form_yukle, okul_yukle, okuyucu,
)

MEZUN = {**{k: v for k, v in DONEM_ICI.items() if not k.startswith("ders_")}, "ders_durumu": "mezun"}


def kontrol(d, no):
    return next((k for k in d["kontroller"] if k["no"] == no), None)


def imzali_form(c, bid, okuyucu):  # noqa: F811
    assert form_yukle(c, bid, (FORMLAR / EK1A).read_bytes()).status_code == 202
    okuma_isi.bekleyenleri_isle(okuyucu=okuyucu)


@pytest.mark.parametrize("degisen, kod", [
    ({"ders_durumu": None}, "ders_durumu"), ({"ders_durumu": "belirsiz"}, "ders_durumu"),
    ({"ders_gunleri": None}, "ders_gunleri"), ({"ders_gunleri": []}, "ders_gunleri"), ({"ders_gunleri": [6]}, "ders_gunleri"),
    ({"ders_beyani": False}, "ders_beyani"),
])
def test_durum_ders_gunleri_ve_beyan_zorunlu(degisen, kod):
    c, fid, _ = doldur(4, FORM_10, None)
    cevap = adim(c, fid, "tarihler", {**DONEM_ICI, **degisen})
    assert cevap.status_code == 422 and cevap.json()["detail"]["kod"] == kod
    assert c.get("/api/basvuru-formu").json()["basvuru"] is None


def test_mezun_ogrenciden_yalnizca_transkript_istenir(okuyucu):  # noqa: F811
    c, _, b = doldur(4, FORM_10, MEZUN)
    assert [x["tur"] for x in b["okul_belgeleri"]] == ["TRANSKRIPT"]
    assert kontrol(b, 58) is None
    cevap = c.post(f"/api/basvurular/{b['id']}/belgeler/PROGRAM", files={"dosya": ("p.pdf", b"%PDF-1.4", "application/pdf")})
    assert cevap.status_code == 422
    okul_yukle(c, b["id"], "TRANSKRIPT")
    imzali_form(c, b["id"], okuyucu)
    assert detay(c, b["id"])["durum"] == "onay_bekliyor"
    assert onayla_gonder(c, b["id"]).status_code == 200


def test_eksik_belgeyle_gonderilemez(okuyucu):  # noqa: F811
    c, _, b = doldur(4, FORM_10, DONEM_ICI)
    bid = b["id"]
    assert [x["ad"] for x in b["okul_belgeleri"]] == ["Ders programı", "Transkript"]
    imzali_form(c, bid, okuyucu)
    d = detay(c, bid)
    assert d["durum"] == "eksik_var" and engelleyen_maddeler(d) == {57} and not d["gonderilebilir"]
    assert "ders programı, transkript" in kontrol(d, 57)["mesaj"]
    okul_yukle(c, bid, "PROGRAM")
    assert "transkript" in kontrol(detay(c, bid), 57)["mesaj"] and "program" not in kontrol(detay(c, bid), 57)["mesaj"]
    cevap = onayla_gonder(c, bid)
    assert cevap.status_code == 409 and any("transkript" in e for e in cevap.json()["detail"]["engeller"])
    okul_yukle(c, bid, "TRANSKRIPT")
    assert onayla_gonder(c, bid).status_code == 200


def test_okul_belgesi_yapay_zekaya_gitmez(okuyucu, db):  # noqa: F811
    c, _, b = doldur(4, FORM_10, DONEM_ICI)
    okul_yukle(c, b["id"], "PROGRAM", "TRANSKRIPT")
    assert okuma_isi.bekleyenleri_isle(okuyucu=okuyucu) == 0
    assert db.scalars(select(Okuma)).all() == []


def test_ders_gunu_cakismasi_durdurmaz_komisyona_isaretlenir(okuyucu):  # noqa: F811
    c, _, b = doldur(4, FORM_10, {**DONEM_ICI, "ders_gunleri": [1, 2, 4]})
    k58 = kontrol(b, 58)
    assert k58["sonuc"] == "hocaya_duser" and k58["dikkat"] and "salı, çarşamba" in k58["mesaj"] and "cuma" not in k58["mesaj"]
    okul_yukle(c, b["id"], "PROGRAM", "TRANSKRIPT")
    imzali_form(c, b["id"], okuyucu)
    assert onayla_gonder(c, b["id"]).status_code == 200


def test_cakisma_yoksa_isaretlenmez():
    _, _, b = doldur(4, FORM_10, DONEM_ICI)
    assert kontrol(b, 58)["sonuc"] == "gecti"


def test_yaz_stajinda_sorulmaz():
    c, fid, b = doldur(2, FORM_02, {**YAZ_02, "ders_durumu": "mezun", "ders_gunleri": [1]})
    assert b["okul_belgeleri"] == [] and kontrol(b, 57) is None and kontrol(b, 58) is None
    assert c.get("/api/basvuru-formu").json()["form"]["bilgiler"]["ders_durumu"] is None
    cevap = c.post(f"/api/basvurular/{b['id']}/belgeler/TRANSKRIPT", files={"dosya": ("t.pdf", b"%PDF-1.4", "application/pdf")})
    assert cevap.status_code == 422


def test_adimlari_doldurmadan_acilan_donem_ici_basvuru_da_gonderilemez():
    c = istemci_ac(4)
    cevap = c.post("/api/basvurular", json={"staj_turu": "donem_ici", "kacinci_staj": 1, "baslangic": "2027-06-14",
                                            "isaretli_gunler": [0, 1, 2]})
    assert cevap.status_code == 201 and 57 in engelleyen_maddeler(cevap.json())


def test_belgeleri_komisyon_acar_danisman_ve_baska_ogrenci_acamaz(okuyucu, db):  # noqa: F811
    c, _, b = doldur(4, FORM_10, DONEM_ICI)
    okul_yukle(c, b["id"], "PROGRAM", "TRANSKRIPT")
    imzali_form(c, b["id"], okuyucu)
    onayla_gonder(c, b["id"])
    uye = istemci_ac(eposta="uye@ornek.test")
    d = uye.get(f"/api/hoca/basvurular/{b['id']}").json()
    assert [x["belge"]["mime_turu"] for x in d["okul_belgeleri"]] == ["application/pdf"] * 2
    yazilan = {x["alan"]: x["deger"] for x in d["form_bilgileri"]}
    assert yazilan["ders_durumu"] == "Dersleri devam ediyor" and yazilan["ders_gunleri"] == "Perşembe, Cuma"
    transkript = d["okul_belgeleri"][1]["belge"]["id"]
    adres = f"/api/belgeler/{transkript}/dosya"
    assert uye.get(adres).status_code == 200 and c.get(adres).status_code == 200
    assert db.scalar(select(IslemKaydi.id).where(IslemKaydi.islem == "belge_acildi", IslemKaydi.belge_id == transkript).limit(1))
    assert istemci_ac(eposta="danisman@ornek.test").get(adres).status_code == 403
    assert istemci_ac(1).get(adres).status_code == 404
