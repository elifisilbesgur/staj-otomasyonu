"""Üyelik: öğrenci numarası kullanıcı adıdır, e-posta kodla doğrulanır. Numarayla giriş ve kod e-postası."""

import smtplib

import pytest
from sqlalchemy import func, select

from app import eposta, giris
from app.baslangic_verisi import yukle
from app.modeller import GirisKodu, Kullanici, Rol
from app.yapilandirma import yapilandirma

KOD = "123456"
YENI = {"ogrenci_no": "202313709999", "ad_soyad": "Yeni  Uydurma ", "telefon": "0555 000 00 99",
        "eposta": "202313709999@ogr.balikesir.edu.tr"}


@pytest.fixture(autouse=True)
def _veri(db, monkeypatch):
    yukle(db)
    db.commit()
    monkeypatch.setattr(giris.secrets, "randbelow", lambda _: int(KOD))


def _tamamla(istemci, bilgi=YENI, kod=KOD):
    return istemci.post("/api/giris/uyelik-tamamla", json={**bilgi, "kod": kod})


def _hesap(db, eposta_adresi=YENI["eposta"]):
    db.expire_all()
    return db.scalar(select(Kullanici).where(Kullanici.eposta == eposta_adresi))


def test_uyelik_eposta_dogrulaninca_acilir(istemci, db):
    cevap = istemci.post("/api/giris/uye-ol", json=YENI)
    assert cevap.status_code == 200 and YENI["eposta"] in cevap.json()["mesaj"]
    assert _hesap(db) is None                        # kod girilmeden hesap yok

    cevap = _tamamla(istemci)
    assert cevap.status_code == 201 and cevap.json() == {
        "ad_soyad": "Yeni Uydurma", "rol": "ogrenci", "profil_eksik": False}
    ben = istemci.get("/api/ben").json()
    assert (ben["ogrenci_no"], ben["telefon"]) == (YENI["ogrenci_no"], YENI["telefon"])


def test_yanlis_kodla_uyelik_acilmaz(istemci, db):
    istemci.post("/api/giris/uye-ol", json=YENI)
    assert _tamamla(istemci, kod="000000").status_code == 400
    assert _hesap(db) is None and istemci.get("/api/ben").status_code == 401


def test_baska_epostanin_koduyla_uyelik_acilmaz(istemci, db):
    istemci.post("/api/giris/uye-ol", json=YENI)
    baska = {**YENI, "ogrenci_no": "202313709997", "eposta": "202313709997@ogr.balikesir.edu.tr"}
    assert _tamamla(istemci, baska).status_code == 400
    assert _hesap(db, baska["eposta"]) is None


@pytest.mark.parametrize("degisen, mesaj", [
    ({"ogrenci_no": "2023137090"}, "12 haneli"),
    ({"ogrenci_no": "202399999099"}, "13709"),
    ({"ad_soyad": "   "}, "Bütün alanları"),
    ({"eposta": "yeni@gmail.com"}, "öğrenci e-postasını"),
    ({"eposta": "biri@balikesir.edu.tr"}, "öğrenci e-postasını"),
    # Okul adresindeki numara yazılan numarayla aynı olmalı: başkasının numarası alınamaz
    ({"eposta": "202313709998@ogr.balikesir.edu.tr"}, "aynı olmalı"),
])
def test_kurala_uymayan_uyelik_reddedilir_kod_gitmez(istemci, db, degisen, mesaj):
    cevap = istemci.post("/api/giris/uye-ol", json={**YENI, **degisen})
    assert cevap.status_code == 422 and mesaj in cevap.json()["detail"]
    assert db.scalar(select(func.count(GirisKodu.id))) == 0
    assert _tamamla(istemci, {**YENI, **degisen}).status_code == 422


def test_ayni_numara_ve_eposta_ikinci_kez_kullanilamaz(istemci):
    numara = {**YENI, "ogrenci_no": "202313709901", "eposta": "baska@ornek.test"}      # ogrenci1'in numarası
    cevap = istemci.post("/api/giris/uye-ol", json=numara)
    assert cevap.status_code == 409 and "numarasıyla" in cevap.json()["detail"]
    cevap = istemci.post("/api/giris/uye-ol", json={**YENI, "eposta": "ogrenci1@ornek.test"})
    assert cevap.status_code == 409 and "e-postayla" in cevap.json()["detail"]


def test_uyelikte_rol_secilemez(istemci, db):
    istemci.post("/api/giris/uye-ol", json={**YENI, "rol": "baskan"})
    assert istemci.post("/api/giris/uyelik-tamamla", json={**YENI, "kod": KOD, "rol": "baskan"}).status_code == 201
    assert _hesap(db).rol == Rol.ogrenci


def test_ilk_giriste_de_numara_kurallari_gecerli(istemci):
    istemci.post("/api/giris/kod-iste", json={"eposta": YENI["eposta"]})
    istemci.post("/api/giris/kod-gir", json={"eposta": YENI["eposta"], "kod": KOD})
    profil = {"ad_soyad": "Yeni Uydurma", "telefon": "0555 000 00 99"}
    assert istemci.put("/api/ben/profil", json={**profil, "ogrenci_no": "202313709901"}).status_code == 422
    assert istemci.put("/api/ben/profil", json={**profil, "ogrenci_no": YENI["ogrenci_no"]}).status_code == 200


# --- numarayla giriş ------------------------------------------------------------------------


def test_ogrenci_numarasiyla_giris(istemci):
    cevap = istemci.post("/api/giris/kod-iste", json={"kullanici_adi": "202313709901"})
    assert cevap.status_code == 200 and "ornek.test" not in cevap.text      # e-posta dışarı verilmez
    cevap = istemci.post("/api/giris/kod-gir", json={"kullanici_adi": " 202313709901 ", "kod": KOD})
    assert cevap.status_code == 200
    assert istemci.get("/api/ben").json()["eposta"] == "ogrenci1@ornek.test"


def test_kayitsiz_numaraya_ayni_mesaj_doner_kod_uretilmez(istemci, db):
    kayitli = istemci.post("/api/giris/kod-iste", json={"kullanici_adi": "202313709901"})
    kayitsiz = istemci.post("/api/giris/kod-iste", json={"kullanici_adi": "202313709999"})
    assert (kayitsiz.status_code, kayitsiz.json()) == (kayitli.status_code, kayitli.json())
    assert db.scalar(select(func.count(GirisKodu.id))) == 1
    assert istemci.post("/api/giris/kod-gir", json={"kullanici_adi": "202313709999", "kod": KOD}).status_code == 400


# --- e-posta gönderimi ----------------------------------------------------------------------


@pytest.fixture
def smtp(monkeypatch):
    giden, olay = [], []

    class Sahte:
        def __init__(self, sunucu, kapi, timeout):
            olay.append((sunucu, kapi))

        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def starttls(self, context):
            olay.append("tls")

        def login(self, kullanici, parola):
            olay.append("giris")

        def send_message(self, mesaj):
            if monkeypatch_durum["bozuk"]:
                raise smtplib.SMTPServerDisconnected("kapandı")
            giden.append(mesaj)

    monkeypatch_durum = {"bozuk": False}
    monkeypatch.setattr(eposta.smtplib, "SMTP", Sahte)
    monkeypatch.setattr(yapilandirma(), "smtp_sunucu", "smtp.sahte")
    monkeypatch.setattr(yapilandirma(), "smtp_kullanici", "staj@okul")
    return giden, olay, monkeypatch_durum


def test_kod_epostayla_gider_baglanti_sifreli(istemci, smtp):
    giden, olay, _ = smtp
    assert istemci.post("/api/giris/uye-ol", json=YENI).status_code == 200
    assert giden[0]["To"] == YENI["eposta"] and KOD in giden[0].get_content()
    # Görünen ad, tarih ve ileti kimliği olmayan ileti okulun sunucusunda gereksize düşebiliyor.
    assert giden[0]["From"] == "BAÜN Staj Yönetim Sistemi <staj@okul>" and giden[0]["Date"] and giden[0]["Message-ID"]
    assert olay == [("smtp.sahte", 587), "tls", "giris"]            # parola şifresiz gitmez


def test_uydurma_adrese_eposta_gitmez(istemci, smtp):
    assert istemci.post("/api/giris/kod-iste", json={"eposta": "ogrenci1@ornek.test"}).status_code == 200
    assert smtp[0] == []


def test_eposta_gitmezse_hata_doner_ve_hemen_yeniden_denenir(istemci, smtp):
    smtp[2]["bozuk"] = True
    assert istemci.post("/api/giris/uye-ol", json=YENI).status_code == 502
    smtp[2]["bozuk"] = False
    assert istemci.post("/api/giris/uye-ol", json=YENI).status_code == 200


def test_uretimde_eposta_ayari_yoksa_hata_doner(istemci, monkeypatch):
    monkeypatch.setattr(yapilandirma(), "ortam", "uretim")
    assert istemci.post("/api/giris/uye-ol", json=YENI).status_code == 502
