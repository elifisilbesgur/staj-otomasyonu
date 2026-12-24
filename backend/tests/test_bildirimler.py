"""Bildirim sistemi: sitede liste ve zil sayısı, kullanıcının kanal ve konu seçimi, e-postanın yeniden denenmesi."""

from datetime import timedelta

import pytest
from sqlalchemy import select

from app import bildirimler, eposta, saat
from app.modeller import Bildirim, BildirimGonderimi, Kullanici
from app.veritabani import OturumYap
from tests.test_basvuru import _hazirlik, okuyucu  # noqa: F401
from tests.test_hoca import baskan, gonderilmis, incelemeye_al, karar_ver


@pytest.fixture
def eposta_kutusu(monkeypatch):
    """Ayarlı bir e-posta sunucusu gibi davranır; gidenleri listeler."""
    giden = []
    monkeypatch.setattr(eposta, "ayarli_mi", lambda: True)
    monkeypatch.setattr(eposta, "gonder", lambda alici, konu, metin: giden.append((alici, konu, metin)) or True)
    return giden


def gonderimler(db):
    db.expire_all()
    return db.scalars(select(BildirimGonderimi).order_by(BildirimGonderimi.id)).all()


def test_sayfa_sayfa_okunur_zil_sayisi_doner(okuyucu, db):  # noqa: F811
    c, _ = gonderilmis("01", okuyucu)
    ogrenci = db.scalar(select(Kullanici).where(Kullanici.eposta == "ogrenci1@ornek.test"))
    for i in range(25):
        bildirimler.yaz(db, ogrenci.id, f"Deneme {i}", "Uydurma bildirim.")
    db.commit()
    assert c.get("/api/bildirimler/sayi").json() == {"okunmamis": 25}
    ilk = c.get("/api/bildirimler").json()
    assert len(ilk["bildirimler"]) == 20 and ilk["devami_var"] and ilk["bildirimler"][0]["baslik"] == "Deneme 24"
    ikinci = c.get(f"/api/bildirimler?once={ilk['bildirimler'][-1]['id']}").json()
    assert [b["baslik"] for b in ikinci["bildirimler"]] == [f"Deneme {i}" for i in range(4, -1, -1)]
    assert not ikinci["devami_var"]
    c.post("/api/bildirimler/okundu", json={"en_son_id": ilk["bildirimler"][0]["id"]})
    assert c.get("/api/bildirimler/sayi").json() == {"okunmamis": 0}


def test_karar_bildirimi_sayfa_adresi_ve_konusuyla_e_postaya_gider(okuyucu, eposta_kutusu):  # noqa: F811
    c, bid = gonderilmis("01", okuyucu)
    b = baskan()
    incelemeye_al(b, bid)
    karar_ver(b, bid, {"karar": "duzeltme", "gerekce": "Kaşe silik.", "kisimlar": ["form"]})
    son = c.get("/api/bildirimler").json()["bildirimler"][0]
    assert (son["kategori"], son["adres"]) == ("duzeltme", "/basvurum")
    alici, konu, metin = eposta_kutusu[-1]
    assert alici == "ogrenci1@ornek.test" and konu == "Staj: Hocan düzeltme istedi"
    assert "http://localhost:5173/basvurum" in metin


def test_kullanici_e_postayi_ya_da_bir_konuyu_kapatir(okuyucu, eposta_kutusu, db):  # noqa: F811
    c, bid = gonderilmis("01", okuyucu)
    ayar = c.get("/api/bildirimler/ayarlar").json()
    assert ayar["kanallar"] == {"eposta": True, "telegram": True, "telefon": True}
    assert set(ayar["kategoriler"]) == {"durum", "duzeltme", "hatirlatma", "soru"}        # komisyon konusu öğrencide yok
    assert ayar["kanal_bilgileri"][0]["hedef"] == "ogrenci1@ornek.test"
    cevap = c.put("/api/bildirimler/ayarlar", json={"kategoriler": {"durum": False}, "kanallar": {"bilinmeyen": True}})
    assert cevap.json()["kategoriler"]["durum"] is False and "bilinmeyen" not in cevap.json()["kanallar"]
    b = baskan()
    incelemeye_al(b, bid)                                   # durum konusu: e-posta gitmez, sitede durur
    assert not [e for e in eposta_kutusu if e[0] == "ogrenci1@ornek.test" and e[1].startswith("Staj: ")]
    assert c.get("/api/bildirimler").json()["bildirimler"][0]["baslik"] == "Başvurun incelemeye alındı"
    c.put("/api/bildirimler/ayarlar", json={"kanallar": {"eposta": False}, "kategoriler": {"durum": True}})
    karar_ver(b, bid, {"karar": "onayla"})
    assert not [e for e in eposta_kutusu if e[0] == "ogrenci1@ornek.test" and e[1].startswith("Staj: ")]


def test_gidemeyen_e_posta_artan_aralikla_yeniden_denenir(okuyucu, db, monkeypatch):  # noqa: F811
    gonderilmis("01", okuyucu)
    bildirimler.gonder(OturumYap)
    monkeypatch.setattr(eposta, "ayarli_mi", lambda: True)
    denemeler = []

    def bozuk(*a):
        denemeler.append(saat.simdi())
        raise eposta.EpostaHatasi("ConnectionError")

    monkeypatch.setattr(eposta, "gonder", bozuk)
    ogrenci = db.scalar(select(Kullanici).where(Kullanici.eposta == "ogrenci1@ornek.test"))
    bildirimler.yaz(db, ogrenci.id, "Deneme", "Uydurma.")
    db.commit()
    simdi = saat.simdi()
    for dk in (0, 1, 5, 30, 120):                 # her deneme bir öncekinin bekleme süresi dolunca
        simdi += timedelta(minutes=dk)
        monkeypatch.setattr(saat, "simdi", lambda s=simdi: s)
        bildirimler.gonder(OturumYap)
        bildirimler.gonder(OturumYap)             # süre dolmadan ikinci tur denemez
    kayit = gonderimler(db)[-1]
    assert len(denemeler) == 5 and (kayit.durum, kayit.deneme) == ("hata", 5) and kayit.hata == "ConnectionError"

    monkeypatch.setattr(eposta, "gonder", lambda *a: True)
    bildirimler.gonder(OturumYap)
    assert gonderimler(db)[-1].durum == "hata"            # denemeler bitti, bildirim sitede durur


def test_ayarsiz_sunucuda_gonderilmedi_olur(okuyucu, db):  # noqa: F811
    c, bid = gonderilmis("01", okuyucu)
    incelemeye_al(baskan(), bid)
    assert {g.durum for g in gonderimler(db)} == {"gonderilmedi"}
    assert all(b.dagitim is not None for b in db.scalars(select(Bildirim)))


def test_kapali_hesaba_dis_kanaldan_gitmez(okuyucu, db, eposta_kutusu):  # noqa: F811
    _, bid = gonderilmis("01", okuyucu)
    ogrenci = db.scalar(select(Kullanici).where(Kullanici.eposta == "ogrenci1@ornek.test"))
    ogrenci.aktif = False
    db.commit()
    incelemeye_al(baskan(), bid)
    assert not [e for e in eposta_kutusu if e[0] == "ogrenci1@ornek.test" and e[1].startswith("Staj: ")]
