"""Microsoft (Teams) hesabıyla giriş: OpenID Connect, yetki kodu akışı ve PKCE.

Üç ayar da (.env: MICROSOFT_KIRACI_ID, MICROSOFT_ISTEMCI_ID, MICROSOFT_ISTEMCI_SIRRI) doluysa açılır; boşsa
düğme görünmez, uçlar 404 verir ve e-posta koduyla giriş değişmeden çalışır. Bu değerler okulun Microsoft
Entra yönetiminde yapılan uygulama kaydından gelir.

Akış:
1. /api/giris/microsoft: rastgele state, nonce ve PKCE doğrulayıcısı 10 dakikalık imzalı çereze yazılır,
   kullanıcı Microsoft'a gider.
2. Microsoft /donus adresine bir kodla döner. state çerezdekiyle aynı değilse istek reddedilir.
3. Sunucu kodu kimlik jetonuyla değiştirir; jetonun imzası, alıcısı, veren kiracısı ve nonce'u doğrulanır.
4. Kişi önce Microsoft'taki değişmeyen kimliğiyle (oid) aranır. İlk girişte hesap e-postayla bulunur ve oid
   ona yazılır. Yalnızca okulun kendi kiracısı kabul edildiği ve misafir hesaplar elendiği için adres okulundur.
Microsoft parolası bu siteye hiç gelmez.
"""

import base64
import hashlib
import hmac
import logging
import secrets
from datetime import timedelta
from functools import lru_cache
from urllib.parse import urlencode

import httpx
import jwt
from fastapi import APIRouter, Cookie, Depends, HTTPException
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import saat
from app.giris import JWT_ALGORITMA, alan_adi_izinli, ogrenci_alan_adi_mi, oturum_ac
from app.modeller import Kullanici, Rol
from app.veritabani import db_oturumu
from app.yapilandirma import yapilandirma

log = logging.getLogger("uvicorn.error")

router = APIRouter(prefix="/api/giris/microsoft", tags=["giriş"])

CEREZ = "staj_microsoft"
CEREZ_YOLU = "/api/giris/microsoft"
CEREZ_SURESI = timedelta(minutes=10)
KAPSAM = "openid profile email"


class MicrosoftHatasi(Exception):
    """kod: giriş sayfasının göstereceği açıklamanın adı."""

    def __init__(self, kod: str, ayrinti: str = ""):
        super().__init__(ayrinti or kod)
        self.kod = kod


def _adres(yol: str) -> str:
    return f"https://login.microsoftonline.com/{yapilandirma().microsoft_kiraci_id}/{yol}"


def _donus_adresi() -> str:
    return yapilandirma().site_adresi.rstrip("/") + "/api/giris/microsoft/donus"


def _acik_olmali() -> None:
    if not yapilandirma().microsoft_acik:
        raise HTTPException(404, "Microsoft ile giriş açık değil.")


@router.get("", dependencies=[Depends(_acik_olmali)])
def basla() -> RedirectResponse:
    durum = {"state": secrets.token_urlsafe(32), "nonce": secrets.token_urlsafe(32),
             "dogrulayici": secrets.token_urlsafe(64)}
    ozet = base64.urlsafe_b64encode(hashlib.sha256(durum["dogrulayici"].encode()).digest()).rstrip(b"=").decode()
    cevap = RedirectResponse(_adres("oauth2/v2.0/authorize") + "?" + urlencode({
        "client_id": yapilandirma().microsoft_istemci_id, "response_type": "code", "response_mode": "query",
        "redirect_uri": _donus_adresi(), "scope": KAPSAM, "state": durum["state"], "nonce": durum["nonce"],
        "code_challenge": ozet, "code_challenge_method": "S256", "prompt": "select_account",
    }), status_code=302)
    cevap.set_cookie(
        CEREZ,
        jwt.encode({**durum, "exp": saat.simdi() + CEREZ_SURESI}, yapilandirma().jwt_gizli_anahtar,
                   algorithm=JWT_ALGORITMA),
        max_age=int(CEREZ_SURESI.total_seconds()), httponly=True, samesite="lax",
        secure=not yapilandirma().gelistirme, path=CEREZ_YOLU,
    )
    return cevap


@router.get("/donus", dependencies=[Depends(_acik_olmali)])
def donus(code: str = "", state: str = "", error: str = "", error_description: str = "",
          staj_microsoft: str | None = Cookie(default=None), db: Session = Depends(db_oturumu)) -> RedirectResponse:
    try:
        beklenen = _cerezi_coz(staj_microsoft, state)
        if error:
            raise MicrosoftHatasi(_hata_kodu(error, error_description), error)
        kimlik = _kimlik_al(code, beklenen)
        kullanici = _hesap_bul(db, kimlik)
        db.commit()
    except MicrosoftHatasi as e:
        db.rollback()
        log.warning("Microsoft girişi tamamlanmadı: %s", e)
        cevap = RedirectResponse(f"/giris?hata={e.kod}", status_code=302)
    else:
        cevap = RedirectResponse("/", status_code=302)
        oturum_ac(cevap, kullanici)
    cevap.delete_cookie(CEREZ, path=CEREZ_YOLU)
    return cevap


def _cerezi_coz(cerez: str | None, state: str) -> dict:
    try:
        beklenen = jwt.decode(cerez or "", yapilandirma().jwt_gizli_anahtar, algorithms=[JWT_ALGORITMA])
        uyumlu = hmac.compare_digest(beklenen["state"].encode(), state.encode())
    except (jwt.PyJWTError, KeyError):
        uyumlu = False
    if not uyumlu:
        raise MicrosoftHatasi("microsoft", "state uyuşmadı ya da süresi doldu")
    return beklenen


def _hata_kodu(hata: str, aciklama: str) -> str:
    # AADSTS65001: kullanıcı ya da yönetici onayı yok; AADSTS90094: yönetici onayı gerekiyor
    if hata == "consent_required" or "AADSTS65001" in aciklama or "AADSTS90094" in aciklama:
        return "microsoft_izin"
    return "microsoft_vazgecildi" if hata == "access_denied" else "microsoft"


@lru_cache
def _anahtarlar(adres: str) -> jwt.PyJWKClient:
    return jwt.PyJWKClient(adres, timeout=10)


def _kimlik_al(kod: str, beklenen: dict) -> dict:
    y = yapilandirma()
    try:
        cevap = httpx.post(_adres("oauth2/v2.0/token"), timeout=10, data={
            "client_id": y.microsoft_istemci_id, "client_secret": y.microsoft_istemci_sirri.get_secret_value(),
            "grant_type": "authorization_code", "code": kod, "redirect_uri": _donus_adresi(),
            "code_verifier": beklenen["dogrulayici"], "scope": KAPSAM,
        })
        cevap.raise_for_status()
        jeton = cevap.json()["id_token"]
        anahtar = _anahtarlar(_adres("discovery/v2.0/keys")).get_signing_key_from_jwt(jeton).key
        kimlik = jwt.decode(jeton, anahtar, algorithms=["RS256"], audience=y.microsoft_istemci_id,
                            issuer=_adres("v2.0"), options={"require": ["exp", "iat", "iss", "aud"]})
    except (httpx.HTTPError, KeyError, ValueError, jwt.PyJWTError) as e:
        # Ayrıntı günlüğe yazılmaz: içinde kod ya da jeton olabilir
        raise MicrosoftHatasi("microsoft", type(e).__name__) from None
    if not hmac.compare_digest(str(kimlik.get("nonce", "")).encode(), beklenen["nonce"].encode()):
        raise MicrosoftHatasi("microsoft", "nonce uyuşmadı")
    if kimlik.get("tid") != y.microsoft_kiraci_id or not kimlik.get("oid"):
        raise MicrosoftHatasi("microsoft_hesap", "başka kiracı")
    if kimlik.get("idp") not in (None, kimlik["iss"]):
        raise MicrosoftHatasi("microsoft_hesap", "misafir hesap")
    return kimlik


def _hesap_bul(db: Session, kimlik: dict) -> Kullanici:
    kullanici = db.scalar(select(Kullanici).where(Kullanici.microsoft_oid == kimlik["oid"]))
    if kullanici is None:
        eposta = str(kimlik.get("preferred_username") or "").strip().lower()
        if not alan_adi_izinli(eposta):
            raise MicrosoftHatasi("microsoft_hesap", "izinli alan adı değil")
        kullanici = db.scalar(select(Kullanici).where(Kullanici.eposta == eposta))
        if kullanici is None:
            if not ogrenci_alan_adi_mi(eposta):
                raise MicrosoftHatasi("microsoft_hesap", "kayıtlı olmayan görevli")
            kullanici = Kullanici(eposta=eposta, rol=Rol.ogrenci)
            db.add(kullanici)
        elif kullanici.microsoft_oid is not None:
            raise MicrosoftHatasi("microsoft_hesap", "hesap başka bir Microsoft kimliğine bağlı")
        kullanici.microsoft_oid = kimlik["oid"]
        db.flush()
    if not kullanici.aktif:
        raise MicrosoftHatasi("microsoft_hesap", "hesap kapalı")
    return kullanici
