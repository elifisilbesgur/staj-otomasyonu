"""Staj tarihleri (hocanın 6. isteği): gün sayısı, sayılmama nedenleri, pazartesi dışı gerekçe,
komisyonun yıl yıl düzenlediği tatiller ve yarım gün ayarı."""

from datetime import date

import pytest
from sqlalchemy import select

from app import okuma_isi
from app.modeller import Basvuru, IslemKaydi, Tatil
from app.okuma.alanlar import EK1
from app.okuma.sahte import SahteOkuyucu, beklenenden_cevap
from tests.test_basvuru import (  # noqa: F401
    FORMLAR, _form, _hazirlik, detay, istemci_ac, okuyucu, onayla_gonder, ornek_basvuru, yukle_dosya,
)
from tests.test_hoca import baskan, danisman, karar_ver
from tests.test_panel import PANEL, donem_id, durum, h, kaydet, onizle  # noqa: F401

pytestmark = pytest.mark.skipif(not (FORMLAR / "beklenen.json").exists(), reason="ornek_formlar bağlı değil")

GEREKCE = "İşyeri 5 Temmuz'da kapalı."


def gunler(c, baslangic, **ek):
    return c.get("/api/takvim/staj-gunleri", params={"baslangic": baslangic, **ek})


def sayilmayan(cevap) -> dict:
    return {s["neden"]: [g["tarih"] for g in s["gunler"]] for s in cevap.json()["sayilmayanlar"]}


def ac(c, baslangic="2027-07-05", **ek):
    return c.post("/api/basvurular", json={"staj_turu": "yaz", "kacinci_staj": 1, "baslangic": baslangic,
                                           "cumartesi": False, **ek})


# --- gün sayısı ve sayılmayan günler ------------------------------------------------------


def test_bitis_yazilan_gun_sayisina_gore_hesaplanir():
    c = istemci_ac(1)
    assert gunler(c, "2027-07-05").json()["bitis"] == "2027-08-02"          # yazılmazsa kuraldaki süre
    d = gunler(c, "2027-07-05", gun_sayisi=5).json()
    assert d["bitis"] == "2027-07-09" and "20 iş günüdür" in d["gun_sayisi_sorunu"]
    assert gunler(c, "2027-07-05", gun_sayisi=20).json()["gun_sayisi_sorunu"] is None
    assert [gunler(c, "2027-07-05", gun_sayisi=n).status_code for n in (0, 61)] == [422, 422]


def test_kurala_uymayan_gun_sayisi_kaydedilmez():
    c = istemci_ac(1)
    cevap = ac(c, gun_sayisi=15)
    assert cevap.status_code == 422 and cevap.json()["detail"]["kod"] == "gun_sayisi"
    assert c.get("/api/basvurular").json() == []
    assert ac(c, gun_sayisi=20).json()["gun_sayisi"] == 20


def test_sayilmayan_gunler_nedeniyle_gelir():
    c = istemci_ac(1)
    s = sayilmayan(gunler(c, "2027-07-05"))
    assert s["tatil"] == ["2027-07-15"] and len(s["pazar"]) == 4 and len(s["cumartesi"]) == 4
    tatil = next(x for x in gunler(c, "2027-07-05").json()["sayilmayanlar"] if x["neden"] == "tatil")
    assert tatil["gunler"][0]["ad"] == "Demokrasi ve Milli Birlik Günü"
    # Cumartesi beyan edilince sayılır, listeden çıkar
    assert "cumartesi" not in sayilmayan(gunler(c, "2027-07-05", cumartesi=True))
    s = sayilmayan(gunler(c, "2027-03-01", staj_turu="donem_ici", gun=[0, 1, 2]))
    assert "yarim_gun" not in s and s["tatil"] == ["2027-03-09", "2027-03-10"]
    assert "2027-03-11" in s["calisilmayan"]       # bayram ama perşembe zaten seçilmemiş


# --- pazartesi dışı başlangıç -------------------------------------------------------------


def test_pazartesi_disi_gun_gerekceyle_acilir():
    c = istemci_ac(1)
    assert gunler(c, "2027-07-06").json()["gerekce_gerekli"] and not gunler(c, "2027-07-05").json()["gerekce_gerekli"]
    for bos in (None, "   ", "olmuyor"):
        cevap = ac(c, "2027-07-06", baslangic_gerekcesi=bos)
        assert cevap.status_code == 422 and cevap.json()["detail"]["kod"] == "gerekce_gerekli"
    d = ac(c, "2027-07-06", baslangic_gerekcesi=f"  {GEREKCE} ").json()
    assert d["bitis"] == "2027-08-03" and d["baslangic_gerekcesi"] == GEREKCE
    madde = next(k for k in d["kontroller"] if k["no"] == 15)
    assert madde["sonuc"] == "hocaya_duser" and madde["dikkat"] and GEREKCE in madde["mesaj"]
    # Pazartesiye dönülünce gerekçe kalkar
    d = c.put(f"/api/basvurular/{d['id']}/gunler", json={"kacinci_staj": 1, "baslangic": "2027-07-05",
                                                         "baslangic_gerekcesi": GEREKCE}).json()
    assert d["baslangic_gerekcesi"] is None
    assert next(k for k in d["kontroller"] if k["no"] == 15)["sonuc"] == "gecti"


def test_gerekceli_basvuru_izin_beklemeden_gonderilir_komisyon_gorur():
    c = istemci_ac(1)
    bid = ac(c, "2027-07-06", baslangic_gerekcesi=GEREKCE).json()["id"]
    cevap = beklenenden_cevap(_form("01"), EK1)
    cevap["alanlar"]["staj_baslama"]["deger"], cevap["alanlar"]["staj_bitis"]["deger"] = "06.07.2027", "03.08.2027"
    yukle_dosya(c, bid, "EK-1", (FORMLAR / "EK-1_01_hatasiz_ucretsiz.pdf").read_bytes())
    okuma_isi.bekleyenleri_isle(okuyucu=SahteOkuyucu(lambda belge, tanim: cevap))
    gonderim = onayla_gonder(c, bid)
    assert gonderim.status_code == 200, gonderim.text
    b = baskan()
    satir = b.get("/api/hoca/basvurular").json()["basvurular"][0]
    assert satir["isaretli"] and any(GEREKCE in x for x in satir["dikkat"])
    assert karar_ver(b, bid, {"karar": "onayla"}).status_code == 200


# --- tatilleri düzenleme --------------------------------------------------------------------


def tatiller(h, yil) -> dict:
    return {t["tarih"]: (t["ad"], t["tur"]) for t in h.get(f"{PANEL}/panel").json()["tatiller"]
            if t["tarih"].startswith(str(yil))}


def test_yil_bayramlariyla_eklenir_ve_geri_alinir(h, donem_id):
    c = istemci_ac(1)
    aralik = {"staj_turu": "donem_ici", "gun": [0, 1, 2]}
    eksik = kaydet(h, donem_id, "tatil", "2028-01-03", {"ad": "Deneme", "tur": "tam"})
    assert eksik.status_code == 409 and "2028" in eksik.json()["detail"]["mesaj"]       # tek gün yılı açmaz
    cevap = kaydet(h, donem_id, "tatil_yili", "2028", {"ramazan": "2028-02-26", "kurban": "2028-05-05"})
    assert cevap.status_code == 200, cevap.text
    t = tatiller(h, 2028)
    assert len(t) == 7 + 3 + 4 + 3
    assert t["2028-02-25"] == ("Ramazan Bayramı arifesi", "yarim") and t["2028-05-08"] == ("Kurban Bayramı", "tam")
    assert kaydet(h, donem_id, "tatil_yili", "2028", {"ramazan": "2028-02-26", "kurban": "2028-05-05"}).status_code == 409
    gecmis = cevap.json()["gecmis_id"]
    # Yıl değiştirildikten sonra topluca geri alınmaz; değişiklik geri alınınca alınır
    ek = kaydet(h, donem_id, "tatil", "2028-06-01", {"ad": "İdari izin", "tur": "tam"}).json()["gecmis_id"]
    assert h.post(f"{PANEL}/gecmis/{gecmis}/geri-al").status_code == 409
    assert h.post(f"{PANEL}/gecmis/{ek}/geri-al").status_code == 200
    assert h.post(f"{PANEL}/gecmis/{gecmis}/geri-al").status_code == 200
    assert tatiller(h, 2028) == {}
    assert gunler(c, "2028-02-07", **aralik).status_code in (404, 409, 422)


@pytest.mark.parametrize("anahtar, deger, mesaj", [
    ("2028", {"ramazan": "2028-05-05", "kurban": "2028-02-26"}, "70 gün"),
    ("2028", {"ramazan": "2027-02-26", "kurban": "2028-05-05"}, "2028 yılında"),
    ("2028", {"ramazan": "", "kurban": "2028-05-05"}, "Ramazan"),
    ("28", {"ramazan": "2028-02-26", "kurban": "2028-05-05"}, "dört hane"),
])
def test_yanlis_yil_eklenmez(h, donem_id, anahtar, deger, mesaj):
    cevap = kaydet(h, donem_id, "tatil_yili", anahtar, deger)
    assert cevap.status_code == 422 and mesaj in cevap.json()["detail"]["mesaj"]


def test_tatil_ekleyince_bitis_yeniden_hesaplanir_silince_doner(h, donem_id, db):
    c = istemci_ac(1)
    bid = ac(c).json()["id"]
    yeni = {"ad": "İdari izin", "tur": "tam"}
    assert "1 başvurunun bitiş tarihi değişir" in onizle(h, donem_id, "tatil", "2027-07-20", yeni).json()["metin"]
    assert detay(c, bid)["bitis"] == "2027-08-02"                # önizleme kaydetmez
    assert kaydet(h, donem_id, "tatil", "2027-07-20", yeni).status_code == 200
    assert detay(c, bid)["bitis"] == "2027-08-03"
    kayit = db.scalar(select(IslemKaydi).where(IslemKaydi.islem == "bitis_degisti"))
    assert (kayit.basvuru_id, kayit.eski, kayit.yeni) == (bid, "2027-08-02", "2027-08-03") and kayit.kullanici_id
    assert kaydet(h, donem_id, "tatil", "2027-07-20", None).status_code == 200
    assert detay(c, bid)["bitis"] == "2027-08-02"
    assert db.scalar(select(Tatil).where(Tatil.tarih == date(2027, 7, 20))) is None


def test_gonderilen_basvuru_tatil_degisince_ogrenciye_doner_onaylanan_donmez(h, donem_id, okuyucu, db):
    c1, b1 = ornek_basvuru("01", okuyucu)
    c3, b3 = ornek_basvuru("03", okuyucu)
    assert onayla_gonder(c1, b1).status_code == 200 and onayla_gonder(c3, b3).status_code == 200
    assert karar_ver(h, b1, {"karar": "onayla"}).status_code == 200
    assert kaydet(h, donem_id, "tatil", "2027-07-21", {"ad": "İdari izin", "tur": "tam"}).status_code == 200
    assert durum(db, b1) == "onaylandi" and db.get(Basvuru, b1).bitis == date(2027, 8, 2)
    assert durum(db, b3) == "eksik_var" and db.get(Basvuru, b3).bitis == date(2027, 8, 16)
    assert 17 in {k["no"] for k in detay(c3, b3)["kontroller"] if k["sonuc"] == "ogrenci_duzeltmeli"}


def test_yarim_gun_ayari(h, donem_id):
    donem_ici = next(x["id"] for x in h.get(f"{PANEL}/panel").json()["donemler"] if x["staj_turu"] == "donem_ici")
    c = istemci_ac(1)
    ek = {"staj_turu": "donem_ici", "gun": [0, 1, 2]}
    # Hocanın sayfası: yarım günler tam iş günü sayılır; panelden kapatılınca sayılmaz
    d = gunler(c, "2027-03-01", **ek)
    assert d.json()["bitis"] == "2027-04-19" and "yarim_gun" not in sayilmayan(d)
    assert kaydet(h, donem_ici, "ayar", "yarim_gun_sayilir", {"acik": False}).status_code == 200
    d = gunler(c, "2027-03-01", **ek)
    assert d.json()["bitis"] == "2027-04-20" and sayilmayan(d)["yarim_gun"] == ["2027-03-08"]


def test_tatili_yalnizca_komisyon_duzenler(donem_id):
    for kim in (istemci_ac(1), danisman()):
        assert kaydet(kim, donem_id, "tatil", "2027-07-20", {"ad": "x", "tur": "tam"}).status_code == 403


# --- hocanın bilgi sayfası (31 Aralık 2026) ------------------------------------------------


def test_donem_ici_ayin_onundan_sonra_gec_sayilir():
    """Dönem içi başvuru her ayın 10'una kadar; sonra gelen durmaz, "geç" uyarısı alır."""
    from app import saat
    c = istemci_ac(1)
    ek = {"staj_turu": "donem_ici", "gun": [0, 1, 2]}
    saat.bugunu_ayarla(date(2027, 2, 10))
    assert gunler(c, "2027-03-01", **ek).json()["sure_uyarisi"] is None
    saat.bugunu_ayarla(date(2027, 2, 11))
    assert "her ayın 10. gününe kadar" in gunler(c, "2027-03-01", **ek).json()["sure_uyarisi"]
    # Yaz stajında bu kural yok
    saat.bugunu_ayarla(date(2027, 6, 11))
    assert gunler(c, "2027-07-05").json()["sure_uyarisi"] is None


def test_eksik_gunler_kisa_basvuruyla_tamamlanir(db):
    """Bir bölümü kabul edilmeyen stajın eksik günleri için tam staj şartı aranmaz."""
    from app.modeller import StajSonu
    c = istemci_ac(1)
    assert ac(c, gun_sayisi=7).status_code == 422
    bid = ac(c).json()["id"]
    b = db.get(Basvuru, bid)
    b.durum = "basarisiz"
    db.add(StajSonu(basvuru_id=bid, kabul_gun=13, teslimler={}, sicil_notlari={}))
    db.commit()
    d = gunler(c, "2027-08-09", gun_sayisi=7).json()
    assert d["gun_sayisi_sorunu"] is None and d["tamamlanacak_gunler"] == [7]
    assert "7 gün yazabilirsin" in gunler(c, "2027-08-09", gun_sayisi=5).json()["gun_sayisi_sorunu"]
    yeni = ac(c, "2027-08-09", gun_sayisi=7)
    assert yeni.status_code == 201 and yeni.json()["gun_sayisi"] == 7
    assert ac(c, "2027-08-09", kacinci_staj=2, gun_sayisi=7).status_code == 422   # yalnızca aynı staj için
