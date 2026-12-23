"""Microsoft ile giriş. Microsoft'a gidilmez: jetonu testin kendi anahtarı imzalar."""

from datetime import timedelta
from types import SimpleNamespace
from urllib.parse import parse_qs, urlparse

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from pydantic import SecretStr
from sqlalchemy import select

from app import microsoft_giris as mg, saat
from app.baslangic_verisi import yukle
from app.modeller import Kullanici, Rol
from app.yapilandirma import yapilandirma

KIRACI, ISTEMCI = "11111111-2222-3333-4444-555555555555", "uygulama-kimligi"
VEREN = f"https://login.microsoftonline.com/{KIRACI}/v2.0"
YOL = "/api/giris/microsoft"
ANAHTAR = rsa.generate_private_key(public_exponent=65537, key_size=2048)
BASKA_ANAHTAR = rsa.generate_private_key(public_exponent=65537, key_size=2048)


@pytest.fixture(autouse=True)
def _veri(db):
    yukle(db)
    db.commit()


@pytest.fixture
def ms(monkeypatch, istemci):
    """Açık Microsoft ayarı ve sahte Microsoft sunucusu. gir(...) baştan sona bir giriş dener."""
    y = yapilandirma()
    monkeypatch.setattr(y, "microsoft_kiraci_id", KIRACI)
    monkeypatch.setattr(y, "microsoft_istemci_id", ISTEMCI)
    monkeypatch.setattr(y, "microsoft_istemci_sirri", SecretStr("sir"))
    monkeypatch.setattr(mg, "_anahtarlar", lambda _: SimpleNamespace(
        get_signing_key_from_jwt=lambda _: SimpleNamespace(key=ANAHTAR.public_key())))
    istekler = []

    def gir(eposta="ogrenci1@ornek.test", oid="oid-1", anahtar=ANAHTAR, state=None, **degisen):
        yon = istemci.get(YOL, follow_redirects=False)
        soru = {k: v[0] for k, v in parse_qs(urlparse(yon.headers["location"]).query).items()}
        simdi = saat.simdi()
        kimlik = {"iss": VEREN, "aud": ISTEMCI, "iat": simdi, "exp": simdi + timedelta(hours=1), "tid": KIRACI,
                  "oid": oid, "nonce": soru["nonce"], "preferred_username": eposta, **degisen}
        jeton = jwt.encode(kimlik, anahtar, algorithm="RS256")

        def post(adres, data, timeout):
            istekler.append((adres, data, soru))
            return httpx.Response(200, json={"id_token": jeton}, request=httpx.Request("POST", adres))

        monkeypatch.setattr(mg.httpx, "post", post)
        return istemci.get(f"{YOL}/donus", params={"code": "kod", "state": state or soru["state"]},
                           follow_redirects=False).headers["location"]

    gir.istekler = istekler
    return gir


def test_ayar_yoksa_kapali_ve_normal_giris_calisir(istemci):
    assert istemci.get("/api/giris/secenekler").json() == {"microsoft": False}
    assert istemci.get(YOL, follow_redirects=False).status_code == 404
    assert istemci.get(f"{YOL}/donus", follow_redirects=False).status_code == 404
    assert istemci.post("/api/giris/kod-iste", json={"eposta": "ogrenci1@ornek.test"}).status_code == 200


def test_kayitli_hesap_microsoftla_girer(ms, istemci, db):
    assert istemci.get("/api/giris/secenekler").json() == {"microsoft": True}
    assert ms() == "/"
    assert istemci.get("/api/ben").json()["ogrenci_no"] == "202313709001"
    assert db.scalar(select(Kullanici.microsoft_oid).where(Kullanici.eposta == "ogrenci1@ornek.test")) == "oid-1"
    adres, veri, soru = ms.istekler[0]
    assert adres.startswith(f"https://login.microsoftonline.com/{KIRACI}/")
    assert soru["code_challenge_method"] == "S256" and len(veri["code_verifier"]) >= 43


def test_ikinci_giriste_eposta_degisse_de_ayni_hesap(ms, istemci):
    ms()
    assert ms(eposta="yeni.adres@ornek.test") == "/"
    assert istemci.get("/api/ben").json()["eposta"] == "ogrenci1@ornek.test"


def test_yeni_ogrenci_acilir_gorevli_acilmaz(ms, db):
    assert ms(eposta="202313709055@ogr.balikesir.edu.tr") == "/"
    yeni = db.scalar(select(Kullanici).where(Kullanici.microsoft_oid == "oid-1"))
    assert yeni.rol == Rol.ogrenci and yeni.profil_eksik
    assert ms(eposta="hoca@balikesir.edu.tr", oid="oid-2") == "/giris?hata=microsoft_hesap"


@pytest.mark.parametrize("degisen, hata", [
    ({"anahtar": BASKA_ANAHTAR}, "microsoft"),
    ({"aud": "baska-uygulama"}, "microsoft"),
    ({"iss": "https://login.microsoftonline.com/baska/v2.0"}, "microsoft"),
    ({"exp": 1_000_000_000}, "microsoft"),
    ({"nonce": "baska"}, "microsoft"),
    ({"state": "baska"}, "microsoft"),
    ({"tid": "baska"}, "microsoft_hesap"),
    ({"oid": ""}, "microsoft_hesap"),
    ({"idp": "https://sts.windows.net/baska/"}, "microsoft_hesap"),
    ({"eposta": "biri@gmail.com"}, "microsoft_hesap"),
])
def test_guvenilmeyen_jeton_reddedilir(ms, istemci, degisen, hata):
    assert ms(**degisen) == f"/giris?hata={hata}"
    assert istemci.get("/api/ben").status_code == 401


def test_hesap_baska_microsoft_kimligine_gecmez(ms):
    ms()
    assert ms(oid="oid-9") == "/giris?hata=microsoft_hesap"


def test_kapali_hesap_giremez(ms, db):
    db.scalar(select(Kullanici).where(Kullanici.eposta == "ogrenci1@ornek.test")).aktif = False
    db.commit()
    assert ms() == "/giris?hata=microsoft_hesap"


@pytest.mark.parametrize("hata, aciklama, kod", [
    ("access_denied", "AADSTS90094: admin", "microsoft_izin"),
    ("access_denied", "vazgeçti", "microsoft_vazgecildi"),
    ("server_error", "", "microsoft"),
])
def test_microsofttan_hata_donerse_aciklanir(ms, istemci, hata, aciklama, kod):
    yon = istemci.get(YOL, follow_redirects=False)
    state = parse_qs(urlparse(yon.headers["location"]).query)["state"][0]
    cevap = istemci.get(f"{YOL}/donus", params={"error": hata, "error_description": aciklama, "state": state},
                        follow_redirects=False)
    assert cevap.headers["location"] == f"/giris?hata={kod}"
