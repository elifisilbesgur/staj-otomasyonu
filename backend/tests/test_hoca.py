"""Hoca ekranlarının arka ucu (app.hoca_api): roller, başvuru listesi, inceleme, karar.

Kararlar (18 Aralık 2026): danışman ve staj bürosu salt okunur görür, belge açamaz; karar ve
izin yalnızca komisyon üyelerinde. Öğrenci hoca uçlarına giremez.
"""

from concurrent.futures import ThreadPoolExecutor
from datetime import date
from threading import Barrier

import pytest
from sqlalchemy import select

from app import saat
from app.modeller import IslemKaydi
from tests.test_basvuru import (  # noqa: F401
    _hazirlik, basvur, detay, istemci_ac, okuyucu, onayla_gonder, ornek_basvuru,
)

TC_01 = "10000071368"


def baskan():
    return istemci_ac(eposta="baskan@ornek.test")


def uye():
    return istemci_ac(eposta="uye@ornek.test")


def danisman():
    return istemci_ac(eposta="danisman@ornek.test")


def buro():
    return istemci_ac(eposta="buro@ornek.test")


def gonderilmis(no, okuyucu, ek2=False):
    c, bid = ornek_basvuru(no, okuyucu, ek2)
    cevap = onayla_gonder(c, bid)
    assert cevap.status_code == 200, cevap.text
    return c, bid


# --- roller -------------------------------------------------------------------------


@pytest.mark.parametrize("eposta, metin", [
    ("ogrenci1@ornek.test", "Öğrenci"),
    ("baskan@ornek.test", "Komisyon başkanı"),
    ("uye@ornek.test", "Komisyon üyesi"),
    ("danisman@ornek.test", "Danışman"),
    ("buro@ornek.test", "Staj bürosu"),
])
def test_rol_metni(eposta, metin):
    assert istemci_ac(eposta=eposta).get("/api/ben").json()["rol_metni"] == metin


@pytest.mark.parametrize("yontem, yol", [
    ("get", "/api/hoca/basvurular"),
    ("get", "/api/hoca/basvurular/1"),
    ("post", "/api/hoca/basvurular/1/karar"),
])
def test_ogrenci_hoca_uclarina_giremez(yontem, yol):
    c = istemci_ac(1)
    cevap = getattr(c, yontem)(yol, **({"json": {"karar": "onayla"}} if yontem == "post" else {}))
    assert cevap.status_code == 403


@pytest.mark.parametrize("istemci", [danisman, buro])
def test_danisman_ve_buro_listeyi_gorur_karar_veremez(istemci, okuyucu):
    _, bid = gonderilmis("01", okuyucu)
    c = istemci()
    liste = c.get("/api/hoca/basvurular").json()
    assert [b["id"] for b in liste["basvurular"]] == [bid] and liste["karar_verebilir"] is False
    inceleme = c.get(f"/api/hoca/basvurular/{bid}").json()
    assert inceleme["karar_verebilir"] is False and inceleme["belge_acabilir"] is False
    assert c.post(f"/api/hoca/basvurular/{bid}/karar", json={"karar": "onayla"}).status_code == 403


@pytest.mark.parametrize("istemci", [danisman, buro])
def test_danisman_ve_buro_belge_acamaz_deneme_kaydedilir(istemci, okuyucu, db):
    _, bid = gonderilmis("01", okuyucu)
    c = istemci()
    belge_id = c.get(f"/api/hoca/basvurular/{bid}").json()["belgeler"]["EK-1"]["id"]
    cevap = c.get(f"/api/belgeler/{belge_id}/dosya")
    assert cevap.status_code == 403 and "komisyon üyesi" in cevap.json()["detail"]
    assert db.scalar(select(IslemKaydi).where(IslemKaydi.islem == "belge_acma_reddedildi")) is not None
    assert db.scalar(select(IslemKaydi).where(IslemKaydi.islem == "belge_acildi")) is None


def test_baskan_belgeyi_acar_her_acma_kaydedilir(okuyucu, db):
    _, bid = gonderilmis("01", okuyucu)
    c = baskan()
    belge_id = c.get(f"/api/hoca/basvurular/{bid}").json()["belgeler"]["EK-1"]["id"]
    assert c.get(f"/api/belgeler/{belge_id}/dosya").status_code == 200
    assert c.get(f"/api/belgeler/{belge_id}/dosya").status_code == 200
    kayitlar = db.scalars(select(IslemKaydi).where(IslemKaydi.islem == "belge_acildi")).all()
    assert len(kayitlar) == 2 and all(k.belge_id == belge_id for k in kayitlar)


def test_ogrenci_baskasinin_belgesini_acamaz(okuyucu):
    c1, bid = gonderilmis("01", okuyucu)
    belge_id = detay(c1, bid)["belgeler"]["EK-1"]["id"]
    assert istemci_ac(2).get(f"/api/belgeler/{belge_id}/dosya").status_code == 404


# --- başvuru listesi -------------------------------------------------------------------


def test_isaretli_basvuru_ustte_dikkat_ve_rutin_ayri(okuyucu):
    _, bid1 = gonderilmis("01", okuyucu)
    c2, bid2 = ornek_basvuru("02", okuyucu, ek2=True)
    dogum = detay(c2, bid2)["belgeler"]["EK-1"]["alanlar"]["dogum_tarihi"]["deger"]
    assert c2.put(f"/api/basvurular/{bid2}/duzeltme",
                  json={"belge": "EK-1", "alan": "dogum_tarihi", "deger": dogum}).status_code == 200
    assert onayla_gonder(c2, bid2).status_code == 200

    liste = baskan().get("/api/hoca/basvurular").json()
    satirlar = liste["basvurular"]
    assert [s["id"] for s in satirlar] == [bid2, bid1]
    assert satirlar[0]["isaretli"] and "EK-1: Doğum tarihi bilgisini öğrenci düzeltti" in satirlar[0]["dikkat"]
    assert not satirlar[1]["isaretli"] and satirlar[1]["dikkat"] == []
    # 10. madde (işyerinin alanı) her başvuruda rutin bakılır, dikkat sayılmaz
    assert any("alan" in r.lower() for r in satirlar[1]["rutin"])
    assert {s["ad"]: s["sayi"] for s in liste["sekmeler"]}["bekleyen"] == 2


def test_liste_ogrenci_ve_sekme_suzme(okuyucu):
    _, bid1 = gonderilmis("01", okuyucu)
    ornek_basvuru("03", okuyucu)                     # gönderilmedi: öğrencide
    c = baskan()
    assert [b["id"] for b in c.get("/api/hoca/basvurular?ogrenci=uydurma").json()["basvurular"]] == [bid1]
    assert [b["id"] for b in c.get("/api/hoca/basvurular?ogrenci=202313709001").json()["basvurular"]] == [bid1]
    assert c.get("/api/hoca/basvurular?ogrenci=yok-boyle-biri").json()["basvurular"] == []
    ogrencide = c.get("/api/hoca/basvurular?sekme=ogrencide").json()
    assert len(ogrencide["basvurular"]) == 1 and ogrencide["basvurular"][0]["ogrenci"]["ad_soyad"] == "Ceren Denemeci"
    assert c.get("/api/hoca/basvurular?sekme=yanlis").status_code == 422


def test_liste_doneme_gore_suzulur(okuyucu, db):
    from app.modeller import Donem, StajTuru

    _, bid = gonderilmis("01", okuyucu)
    eski = Donem(yil=2026, staj_turu=StajTuru.yaz)
    db.add(eski)
    db.commit()
    c = baskan()
    liste = c.get("/api/hoca/basvurular").json()
    donem_2027 = next(d["id"] for d in liste["donemler"] if d["yil"] == 2027)
    assert [b["id"] for b in c.get(f"/api/hoca/basvurular?donem_id={donem_2027}").json()["basvurular"]] == [bid]
    assert c.get(f"/api/hoca/basvurular?donem_id={eski.id}").json()["basvurular"] == []


# --- inceleme ve karar ------------------------------------------------------------------


def test_inceleme_bilgileri_tc_gizli(okuyucu):
    _, bid = gonderilmis("01", okuyucu)
    d = baskan().get(f"/api/hoca/basvurular/{bid}")
    assert d.status_code == 200 and TC_01 not in d.text
    d = d.json()
    assert d["ogrenci"]["ad_soyad"] == "Deniz Uydurma" and d["karar_verebilir"] and d["belge_acabilir"]
    assert d["belgeler"]["EK-1"]["mime_turu"] == "application/pdf"
    assert any(h["sutun"] == "C" and h["deger"] == "100••••••68" for h in d["ek3"]["ogrenci_bilgileri"])
    assert d["gecmis"][-1]["yeni"] == "Komisyonda" and d["gecmis"][-1]["kim"] == "Deniz Uydurma"


def test_onayla_kaydedilir(okuyucu, db):
    _, bid = gonderilmis("01", okuyucu)
    cevap = baskan().post(f"/api/hoca/basvurular/{bid}/karar", json={"karar": "onayla"})
    assert cevap.status_code == 200, cevap.text
    d = cevap.json()
    assert d["durum"] == "onaylandi" and d["karar_verebilir"] is False
    son = d["gecmis"][-1]
    assert son["eski"] == "Komisyonda" and son["yeni"] == "Onaylandı"
    assert son["kim"] == "Komisyon Başkanı (deneme)" and son["rol"] == "Komisyon başkanı" and son["zaman"]
    assert son["neden"] == "Başvuru onaylandı."


@pytest.mark.parametrize("karar", ["duzeltme", "reddet"])
@pytest.mark.parametrize("gerekce", [None, "", "   "])
def test_duzeltme_ve_ret_gerekcesiz_olmaz(karar, gerekce, okuyucu):
    _, bid = gonderilmis("01", okuyucu)
    cevap = baskan().post(f"/api/hoca/basvurular/{bid}/karar", json={"karar": karar, "gerekce": gerekce})
    assert cevap.status_code == 422 and "gerekçe" in cevap.json()["detail"]


def test_duzeltme_iste_ogrenci_gorur_ve_yeniden_gonderir(okuyucu):
    c, bid = gonderilmis("01", okuyucu)
    gerekce = "EK-1'deki işyeri adresini tam yaz."
    d = baskan().post(f"/api/hoca/basvurular/{bid}/karar", json={"karar": "duzeltme", "gerekce": gerekce}).json()
    assert d["durum"] == "duzeltme_istendi" and d["gecmis"][-1]["neden"] == gerekce
    ogrenci = detay(c, bid)
    assert ogrenci["durum"] == "duzeltme_istendi" and ogrenci["hoca_notu"] == gerekce
    assert c.post(f"/api/basvurular/{bid}/gonder").status_code == 200
    assert detay(c, bid)["durum"] == "komisyonda" and detay(c, bid)["hoca_notu"] is None


def test_reddet(okuyucu):
    c, bid = gonderilmis("01", okuyucu)
    d = baskan().post(f"/api/hoca/basvurular/{bid}/karar", json={"karar": "reddet", "gerekce": "Staj alanı uygun değil."})
    assert d.json()["durum"] == "reddedildi"
    assert detay(c, bid)["hoca_notu"] == "Staj alanı uygun değil."


def test_yalnizca_komisyondaki_basvuruya_karar(okuyucu):
    _, bid = ornek_basvuru("01", okuyucu)            # gönderilmedi
    cevap = baskan().post(f"/api/hoca/basvurular/{bid}/karar", json={"karar": "onayla"})
    assert cevap.status_code == 409


def test_bilinmeyen_karar(okuyucu):
    _, bid = gonderilmis("01", okuyucu)
    assert baskan().post(f"/api/hoca/basvurular/{bid}/karar", json={"karar": "sil"}).status_code == 422


# --- komisyonun süre yetkisi ---------------------------------------------------------------


def _gec_gonderilmis(okuyucu):
    c, bid = ornek_basvuru("01", okuyucu)
    saat.bugunu_ayarla(date(2027, 6, 30))           # 5 Temmuz'a 5 gün var
    assert onayla_gonder(c, bid).status_code == 200
    return c, bid


def test_gec_basvuru_gerekceyle_onaylanir_ve_kayda_gecer(okuyucu, db):
    c, bid = _gec_gonderilmis(okuyucu)
    b = baskan()
    d = b.get(f"/api/hoca/basvurular/{bid}").json()
    assert d["sure_uyarisi"] and any(k["no"] == 54 and k["dikkat"] for k in d["kontroller"])
    cevap = b.post(f"/api/hoca/basvurular/{bid}/karar", json={"karar": "onayla"})
    assert cevap.status_code == 422 and "süreyi neden esnettiğini" in cevap.json()["detail"]
    d = b.post(f"/api/hoca/basvurular/{bid}/karar", json={"karar": "onayla", "gerekce": "İşyeri geç cevap verdi."}).json()
    assert d["durum"] == "onaylandi"
    esnetme = next(g for g in d["gecmis"] if g["islem"] == "sure_esnetme")
    assert esnetme["neden"] == "İşyeri geç cevap verdi." and esnetme["kim"] == "Komisyon Başkanı (deneme)"
    kayit = db.scalar(select(IslemKaydi).where(IslemKaydi.islem == "sure_esnetme"))
    assert kayit.basvuru_id == bid and kayit.kullanici_id is not None and kayit.zaman


def test_ogrenci_sure_esnetmeyi_gormez(okuyucu):
    c, bid = _gec_gonderilmis(okuyucu)
    baskan().post(f"/api/hoca/basvurular/{bid}/karar", json={"karar": "onayla", "gerekce": "Gizli gerekçe."})
    cevap = c.get(f"/api/basvurular/{bid}")
    assert cevap.json()["durum"] == "onaylandi"
    assert cevap.json()["sure_uyarisi"] is None
    for metin in (cevap.text, c.get("/api/basvurular").text):
        assert "Gizli gerekçe" not in metin and "esnet" not in metin.lower()


def test_zamaninda_basvuru_gerekcesiz_onaylanir(okuyucu):
    _, bid = gonderilmis("01", okuyucu)
    d = baskan().post(f"/api/hoca/basvurular/{bid}/karar", json={"karar": "onayla"}).json()
    assert d["durum"] == "onaylandi" and not any(g["islem"] == "sure_esnetme" for g in d["gecmis"])


def test_duzeltip_yeniden_gonderince_sure_ilk_gonderime_gore(okuyucu):
    c, bid = gonderilmis("01", okuyucu)             # 1 Haziran'da gönderdi
    baskan().post(f"/api/hoca/basvurular/{bid}/karar", json={"karar": "duzeltme", "gerekce": "Adresi yaz."})
    saat.bugunu_ayarla(date(2027, 7, 1))
    assert detay(c, bid)["sure_uyarisi"] is None
    assert c.post(f"/api/basvurular/{bid}/gonder").status_code == 200


def test_gec_basvuru_denetim_raporunda_yanlis(okuyucu):
    _, bid = _gec_gonderilmis(okuyucu)
    rapor = baskan().get(f"/api/hoca/basvurular/{bid}").json()["denetim_raporu"]
    madde = next(m for m in rapor if m["no"] == 21)
    assert madde["karar"] == "yanlış" and "en az 10 gün" in madde["gerekce"]


def _durur(d):
    return {k["no"] for k in d["kontroller"] if k["sonuc"] == "durur"}


def _kapanmis(okuyucu):
    """2 Ağustos'ta başlayan staj, dönem kapandıktan sonra (19 Temmuz)."""
    c, bid = ornek_basvuru("06", okuyucu)
    saat.bugunu_ayarla(date(2027, 7, 19))
    c.put(f"/api/basvurular/{bid}/duzeltme", json={"belge": "EK-1", "alan": "isyeri_kasesi", "deger": "var"})
    return c, bid


def test_komisyon_kapanmis_donemi_bir_ogrenciye_acar(okuyucu):
    c, bid = _kapanmis(okuyucu)
    d = detay(c, bid)
    assert 18 in _durur(d) and "izin" not in next(k for k in d["kontroller"] if k["no"] == 18)["mesaj"].lower()
    b = baskan()
    assert b.get(f"/api/hoca/basvurular/{bid}").json()["donem_acilabilir"]
    assert b.post(f"/api/hoca/basvurular/{bid}/donem-ac", json={"gerekce": "  "}).status_code == 422
    cevap = b.post(f"/api/hoca/basvurular/{bid}/donem-ac", json={"gerekce": "Hastaneden yeni çıktı."})
    assert cevap.status_code == 200, cevap.text
    assert not cevap.json()["donem_acilabilir"]
    assert any(g["islem"] == "gec_basvuru" and g["neden"] == "Hastaneden yeni çıktı." for g in cevap.json()["gecmis"])
    assert b.post(f"/api/hoca/basvurular/{bid}/donem-ac", json={"gerekce": "tekrar"}).status_code == 409
    d = detay(c, bid)
    assert not d["donem_engeli"] and "Hastaneden" not in c.get(f"/api/basvurular/{bid}").text
    assert onayla_gonder(c, bid).status_code == 200
    # Yalnızca bu öğrenciye açıldı
    assert c.get("/api/basvuru-donemi").json()["acik"] is False


def test_donem_aciksa_ogrenciye_ayrica_acilmaz(okuyucu):
    _, bid = ornek_basvuru("01", okuyucu)
    assert baskan().post(f"/api/hoca/basvurular/{bid}/donem-ac", json={"gerekce": "x"}).status_code == 409


def test_sure_yetkisi_yalnizca_komisyonda(okuyucu):
    c, bid = _kapanmis(okuyucu)
    dan = danisman()
    for istemci in (c, dan, buro()):
        assert istemci.post(f"/api/hoca/basvurular/{bid}/donem-ac", json={"gerekce": "x"}).status_code == 403
    assert not dan.get(f"/api/hoca/basvurular/{bid}").json()["donem_acilabilir"]


# --- iki komisyon üyesi --------------------------------------------------------------------


def test_ikinci_uye_tek_basina_onaylar_ilk_karar_gecerli(okuyucu):
    _, bid = gonderilmis("01", okuyucu)
    d = uye().post(f"/api/hoca/basvurular/{bid}/karar", json={"karar": "onayla"}).json()
    assert d["durum"] == "onaylandi" and d["gecmis"][-1]["kim"] == "Komisyon Üyesi (deneme)"
    ikinci = baskan().post(f"/api/hoca/basvurular/{bid}/karar", json={"karar": "reddet", "gerekce": "x"})
    assert ikinci.status_code == 409


def test_iki_uye_ayni_anda_karar_verirse_yalnizca_biri_gecer(okuyucu):
    _, bid = gonderilmis("01", okuyucu)
    kararlar = [(baskan(), {"karar": "onayla"}), (uye(), {"karar": "reddet", "gerekce": "Uygun değil."})]
    basla = Barrier(2)

    def karar(c, govde):
        basla.wait()
        return c.post(f"/api/hoca/basvurular/{bid}/karar", json=govde).status_code

    with ThreadPoolExecutor(2) as havuz:
        kodlar = list(havuz.map(lambda k: karar(*k), kararlar))
    assert sorted(kodlar) == [200, 409]


def test_ikinci_uye_paneli_acar():
    assert uye().get("/api/yonetim/panel").status_code == 200
