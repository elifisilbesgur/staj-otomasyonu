"""Komisyonun incelemesi (hocanın 8. isteği): incelemeye alma, geri çekme, kilit, kısmi düzeltme, bildirimler."""

from concurrent.futures import ThreadPoolExecutor
from datetime import date
from threading import Barrier

import pytest
from sqlalchemy import select

from app import bildirimler, eposta, saat
from app.modeller import Basvuru, Bildirim, BildirimGonderimi, IslemKaydi, Kullanici
from tests.test_basvuru import (
    FORMLAR, _hazirlik, detay, okuyucu, onayla_gonder, ornek_basvuru, yukle_dosya,  # noqa: F401
)
from tests.test_basvuru_formu import DONEM_ICI, EK1A, FORM_10, adim, doldur, form_yukle, okul_yukle
from tests.test_hoca import baskan, buro, danisman, gonderilmis, incelemeye_al, karar_ver, uye
from tests.test_panel import donem_id, h, kaydet  # noqa: F401

PDF = b"%PDF-1.4"
GUNLER = {"kacinci_staj": 1, "baslangic": "2027-07-12", "cumartesi": False}


def geri_cek(c, bid):
    return c.post(f"/api/basvurular/{bid}/geri-cek")


def bildirim_listesi(c):
    return c.get("/api/bildirimler").json()


@pytest.fixture
def donem_ici(okuyucu):  # noqa: F811
    """Gönderilmiş dönem içi başvuru; bütün adımları dolu."""
    from app import okuma_isi

    c, fid, b = doldur(4, FORM_10, DONEM_ICI)
    okul_yukle(c, b["id"], "PROGRAM", "TRANSKRIPT")
    assert form_yukle(c, b["id"], (FORMLAR / EK1A).read_bytes()).status_code == 202
    okuma_isi.bekleyenleri_isle(okuyucu=okuyucu)
    assert onayla_gonder(c, b["id"]).status_code == 200
    return c, fid, b["id"]


# --- geri çekme ---------------------------------------------------------------------------


def test_incelemeden_once_geri_ceker_degistirir_yeniden_gonderir(okuyucu):  # noqa: F811
    c, bid = gonderilmis("01", okuyucu)
    d = detay(c, bid)
    assert d["geri_cekilebilir"] and "yeniden gönderdiğin gün" in d["geri_cekme_uyarisi"] and d["acik_kisimlar"] == []
    assert c.put(f"/api/basvurular/{bid}/gunler", json=GUNLER).status_code == 409        # önce geri çekmeli
    d = geri_cek(c, bid).json()
    assert d["durum"] == "onay_bekliyor" and d["gonderim_zamani"] is None and not d["geri_cekilebilir"]
    assert c.put(f"/api/basvurular/{bid}/gunler", json=GUNLER).status_code == 200
    assert c.put(f"/api/basvurular/{bid}/gunler", json={**GUNLER, "baslangic": "2027-07-05"}).status_code == 200
    assert onayla_gonder(c, bid).status_code == 200
    gecmis = baskan().get(f"/api/hoca/basvurular/{bid}").json()["gecmis"]
    assert any(g["neden"] == "Öğrenci başvurusunu geri çekti." and g["eski"] == "Komisyonda" for g in gecmis)


def test_geri_cekince_sure_yeni_gonderime_gore(okuyucu, db):  # noqa: F811
    c, bid = gonderilmis("01", okuyucu)
    saat.bugunu_ayarla(date(2027, 6, 30))            # 5 Temmuz'a 5 gün var
    assert detay(c, bid)["sure_uyarisi"] is None
    assert geri_cek(c, bid).json()["sure_uyarisi"]
    assert onayla_gonder(c, bid).status_code == 200
    assert db.get(Basvuru, bid).ilk_gonderim_gunu == date(2027, 6, 30)


def test_sure_bittiyse_geri_cekmeden_once_uyarilir(okuyucu):  # noqa: F811
    c, bid = gonderilmis("01", okuyucu)
    saat.bugunu_ayarla(date(2027, 7, 20))
    assert "yeniden gönderemezsin" in detay(c, bid)["geri_cekme_uyarisi"]


def test_baskasinin_basvurusu_geri_cekilemez(okuyucu):  # noqa: F811
    c, bid = gonderilmis("01", okuyucu)
    baska, _ = ornek_basvuru("05", okuyucu)
    assert geri_cek(baska, bid).status_code == 404
    assert geri_cek(baskan(), bid).status_code == 403
    assert detay(c, bid)["durum"] == "komisyonda"


# --- incelemeye alma ve kilit ----------------------------------------------------------------


def test_incelemeye_alan_ve_zamani_kaydedilir_ogrenciye_bildirim_gider(okuyucu, db):  # noqa: F811
    c, bid = gonderilmis("01", okuyucu)
    b = uye()
    d = b.get(f"/api/hoca/basvurular/{bid}").json()
    assert d["incelemeye_alabilir"] and not d["karar_verebilir"]
    d = incelemeye_al(b, bid).json()
    assert d["durum"] == "incelemede" and d["karar_verebilir"] and not d["incelemeye_alabilir"]
    assert d["inceleyen"] == "Komisyon Üyesi (deneme)" and d["inceleme_zamani"]
    kayit = db.scalar(select(IslemKaydi).where(IslemKaydi.basvuru_id == bid, IslemKaydi.yeni == "incelemede"))
    assert db.get(Kullanici, kayit.kullanici_id).eposta == "uye@ornek.test" and kayit.zaman

    liste = b.get("/api/hoca/basvurular", params={"sekme": "incelenen"}).json()
    assert [(x["id"], x["inceleyen"]) for x in liste["basvurular"]] == [(bid, "Komisyon Üyesi (deneme)")]
    gelen = bildirim_listesi(c)
    assert gelen["okunmamis"] == 1 and gelen["bildirimler"][0]["baslik"] == "Başvurun incelemeye alındı"
    assert incelemeye_al(baskan(), bid).status_code == 409          # ikinci üye yeniden alamaz
    assert bildirim_listesi(c)["okunmamis"] == 1


def test_incelemedeyken_hicbir_sey_degismez(donem_ici):
    c, fid, bid = donem_ici
    assert incelemeye_al(baskan(), bid).status_code == 200
    once = detay(c, bid)
    assert once["acik_kisimlar"] == [] and not once["geri_cekilebilir"]
    istekler = [
        geri_cek(c, bid),
        c.put(f"/api/basvurular/{bid}/gunler", json=GUNLER),
        adim(c, fid, "bilgiler", {"telefon": "0555 000 00 99"}),
        adim(c, fid, "isyeri", {"isyeri_adi": "Başka Uydurma A.Ş."}),
        adim(c, fid, "yetkili", {"yetkili_ad": "Başka Kişi"}),
        adim(c, fid, "tarihler", DONEM_ICI),
        form_yukle(c, bid, PDF),
        *[yukle_dosya(c, bid, tur, PDF) for tur in ("EK-1A", "EK-2", "PROGRAM", "TRANSKRIPT")],
        c.put(f"/api/basvurular/{bid}/duzeltme", json={"belge": "EK-1A", "alan": "ad_soyad", "deger": "Başka Ad"}),
        c.post(f"/api/basvurular/{bid}/onay"),
        c.post(f"/api/basvurular/{bid}/gonder"),
    ]
    assert [x.status_code for x in istekler] == [409] * len(istekler)
    assert all("incele" in x.json()["detail"]["mesaj"] for x in istekler)
    belge = once["belgeler"]["EK-1A"]["id"]
    assert c.delete(f"/api/belgeler/{belge}").status_code == 405     # belge silme ucu yoktur
    assert detay(c, bid) == once


def test_karar_yalnizca_incelemeye_alinan_basvuruya(okuyucu):  # noqa: F811
    _, bid = gonderilmis("01", okuyucu)
    b = baskan()
    for istek in ({"karar": "onayla"}, {"karar": "reddet", "gerekce": "x"},
                  {"karar": "duzeltme", "gerekce": "x", "kisimlar": ["form"]}):
        assert b.post(f"/api/hoca/basvurular/{bid}/karar", json=istek).status_code == 409


def test_incelemeye_yalnizca_komisyon_alir(okuyucu):  # noqa: F811
    c, bid = gonderilmis("01", okuyucu)
    for istemci in (c, danisman(), buro()):
        assert incelemeye_al(istemci, bid).status_code == 403
    _, taslak = ornek_basvuru("05", okuyucu)
    assert incelemeye_al(baskan(), taslak).status_code == 409


def test_ayni_anda_geri_cekme_ve_incelemeye_almada_biri_gecer(okuyucu, db):  # noqa: F811
    c, bid = gonderilmis("01", okuyucu)
    b, basla = baskan(), Barrier(2)

    def calistir(is_):
        basla.wait()
        return is_().status_code

    with ThreadPoolExecutor(2) as havuz:
        kodlar = list(havuz.map(calistir, (lambda: geri_cek(c, bid), lambda: incelemeye_al(b, bid))))
    assert sorted(kodlar) == [200, 409]
    assert db.get(Basvuru, bid).durum == ("onay_bekliyor" if kodlar[0] == 200 else "incelemede")


# --- kısmi düzeltme ---------------------------------------------------------------------------


def test_duzeltmede_kisim_secilmeli(okuyucu):  # noqa: F811
    _, bid = gonderilmis("01", okuyucu)
    b = baskan()
    for kisimlar in ([], ["okul"], ["baska"]):       # yaz stajında okul belgeleri yoktur
        cevap = karar_ver(b, bid, {"karar": "duzeltme", "gerekce": "Düzelt.", "kisimlar": kisimlar})
        assert cevap.status_code == 422 and "kısım" in cevap.json()["detail"]


def test_yalnizca_istenen_kisim_duzenlenir(donem_ici):
    c, fid, bid = donem_ici
    karar_ver(baskan(), bid, {"karar": "duzeltme", "gerekce": "Transkript okunmuyor.", "kisimlar": ["okul"]})
    d = detay(c, bid)
    assert d["durum"] == "duzeltme_istendi" and d["duzeltme_kisimlari"] == d["acik_kisimlar"] == ["okul"]
    kapali = [
        adim(c, fid, "bilgiler", {"telefon": "0555 000 00 99"}), adim(c, fid, "isyeri", {"isyeri_adi": "Başka A.Ş."}),
        adim(c, fid, "yetkili", {"yetkili_ad": "Başka Kişi"}), adim(c, fid, "tarihler", DONEM_ICI),
        form_yukle(c, bid, PDF), yukle_dosya(c, bid, "EK-1A", PDF),
        c.put(f"/api/basvurular/{bid}/duzeltme", json={"belge": "EK-1A", "alan": "ad_soyad", "deger": "Başka Ad"}),
    ]
    assert [x.status_code for x in kapali] == [409] * len(kapali)
    assert all("Okul belgeleri" in x.json()["detail"]["mesaj"] for x in kapali)
    okul_yukle(c, bid, "TRANSKRIPT")
    assert onayla_gonder(c, bid).status_code == 200
    assert detay(c, bid)["durum"] == "komisyonda"


@pytest.mark.parametrize("istenen, acik", [
    ("isyeri", ["isyeri", "form"]), ("tarihler", ["tarihler", "okul", "form"]), ("form", ["form"]),
])
def test_bagli_kisimlar_da_acilir(donem_ici, istenen, acik):
    c, fid, bid = donem_ici
    karar_ver(baskan(), bid, {"karar": "duzeltme", "gerekce": "Düzelt.", "kisimlar": [istenen]})
    assert detay(c, bid)["acik_kisimlar"] == acik
    assert adim(c, fid, "yetkili", {"yetkili_ad": "Başka Kişi"}).status_code == 409


def test_duzeltip_gonderdigini_geri_cekince_yine_yalnizca_istenen_acik(donem_ici, db):
    c, _, bid = donem_ici
    karar_ver(baskan(), bid, {"karar": "duzeltme", "gerekce": "Transkript okunmuyor.", "kisimlar": ["okul"]})
    assert c.post(f"/api/basvurular/{bid}/gonder").status_code == 200
    ilk = db.get(Basvuru, bid).ilk_gonderim_gunu
    assert detay(c, bid)["geri_cekme_uyarisi"] is None
    d = geri_cek(c, bid).json()
    assert d["durum"] == "duzeltme_istendi" and d["acik_kisimlar"] == ["okul"]
    assert d["hoca_notu"] == "Transkript okunmuyor."
    db.expire_all()
    assert db.get(Basvuru, bid).ilk_gonderim_gunu == ilk


def test_ogrencideki_duzeltme_istegi_degistirilir(donem_ici):
    c, _, bid = donem_ici
    b = baskan()
    karar_ver(b, bid, {"karar": "duzeltme", "gerekce": "Transkript eski.", "kisimlar": ["okul"]})
    d = karar_ver(b, bid, {"karar": "duzeltme", "gerekce": "Transkript eski, kaşe de yok.", "kisimlar": ["okul", "form"]}).json()
    assert d["duzeltme_degistirilebilir"] and not d["karar_verebilir"]
    d = detay(c, bid)
    assert d["acik_kisimlar"] == ["okul", "form"] and d["hoca_notu"] == "Transkript eski, kaşe de yok."
    assert karar_ver(b, bid, {"karar": "onayla"}).status_code == 409


def test_kural_degisince_incelemedeki_basvuru_ogrenciye_doner(okuyucu, h, donem_id):  # noqa: F811
    c, bid = gonderilmis("01", okuyucu)
    assert incelemeye_al(h, bid).status_code == 200
    kaydet(h, donem_id, "takvim", "bahar_butunlemesi", {"baslangic": "2027-07-01", "bitis": "2027-07-10"})
    d = detay(c, bid)
    assert d["durum"] == "eksik_var" and "tarihler" in d["acik_kisimlar"]
    assert bildirim_listesi(c)["bildirimler"][0]["baslik"] == "Başvurun sana geri döndü"


# --- bildirimler -------------------------------------------------------------------------------


def test_her_karar_bildirilir_ve_okundu_isaretlenir(okuyucu):  # noqa: F811
    c, bid = gonderilmis("01", okuyucu)
    karar_ver(baskan(), bid, {"karar": "duzeltme", "gerekce": "Kaşe yok.", "kisimlar": ["form"]})
    gelen = bildirim_listesi(c)
    assert [b["baslik"] for b in gelen["bildirimler"]] == ["Hocan düzeltme istedi", "Başvurun incelemeye alındı"]
    assert "İstenen: İmzalı form." in gelen["bildirimler"][0]["metin"]
    ilk = gelen["bildirimler"][1]["id"]
    assert c.post("/api/bildirimler/okundu", json={"en_son_id": ilk}).json()["okunmamis"] == 1
    assert c.post("/api/bildirimler/okundu", json={"en_son_id": gelen["bildirimler"][0]["id"]}).json()["okunmamis"] == 0
    assert bildirim_listesi(danisman())["bildirimler"] == []


def test_eposta_gonderilir_hatasi_karari_bozmaz(okuyucu, db, monkeypatch):  # noqa: F811
    c, bid = gonderilmis("01", okuyucu)
    giden = []
    monkeypatch.setattr(eposta, "ayarli_mi", lambda: True)
    monkeypatch.setattr(eposta, "gonder", lambda *a: giden.append(a) or True)
    b = baskan()
    incelemeye_al(b, bid)
    assert giden[-1][:2] == ("ogrenci1@ornek.test", "Staj: Başvurun incelemeye alındı")

    def bozuk(*_):
        raise eposta.EpostaHatasi("ConnectionError")

    monkeypatch.setattr(eposta, "gonder", bozuk)
    assert karar_ver(b, bid, {"karar": "onayla"}).json()["durum"] == "onaylandi"
    durumlar = db.execute(select(BildirimGonderimi.durum, BildirimGonderimi.sonraki_deneme).order_by(BildirimGonderimi.id)).all()
    assert [d for d, _ in durumlar] == ["gonderildi", "bekliyor"] and durumlar[1][1] is not None     # yeniden denenecek
    assert bildirim_listesi(c)["bildirimler"][0]["baslik"] == "Başvurun onaylandı"
