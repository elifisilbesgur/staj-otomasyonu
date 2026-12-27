"""Sunucusuz çalışma (Vercel): Blob'da saklama, yüklemede okuma, günlük görev, Telegram web kancası.

Vercel Blob ve Telegram sahtedir; testler internete çıkmaz."""

import json
from types import SimpleNamespace

import httpx
import pytest
from pydantic import SecretStr
from sqlalchemy import select

from app import belge_dosyasi, okuma_isi
from app.kanallar import telegram
from app.modeller import Belge, Kullanici
from app.veritabani import surucu_adresi
from app.yapilandirma import yapilandirma
from tests.test_basvuru import FORMLAR, ORNEKLER, _hazirlik, basvur, istemci_ac, okuyucu, yukle_dosya  # noqa: F401


class SahteBlob:
    class BlobNotFoundError(Exception):
        pass

    def __init__(self):
        self.depo: dict[str, tuple[bytes, str]] = {}

    def put_blob(self, ad, icerik, *, access, content_type=None):
        assert access == "private"
        self.depo[ad] = (bytes(icerik), content_type)

    def get_blob(self, ad, *, access):
        assert access == "private"
        if ad not in self.depo:
            raise self.BlobNotFoundError(ad)
        return SimpleNamespace(body=self.depo[ad][0])


@pytest.fixture
def sunucusuz(monkeypatch, tmp_path):
    a = yapilandirma()
    monkeypatch.setattr(a, "sunucusuz", True)
    monkeypatch.setattr(a, "depolama", "blob")
    blob = SahteBlob()
    monkeypatch.setattr(belge_dosyasi, "_blob", lambda: blob)
    return blob


def test_neon_adresi_psycopg_suruculu_olur():
    assert surucu_adresi("postgresql://k:p@ep-x.eu-central-1.aws.neon.tech/neondb?sslmode=require") == \
        "postgresql+psycopg://k:p@ep-x.eu-central-1.aws.neon.tech/neondb?sslmode=require"
    assert surucu_adresi("postgres://k:p@h/db").startswith("postgresql+psycopg://")
    assert surucu_adresi("postgresql+psycopg://k:p@h/db") == "postgresql+psycopg://k:p@h/db"


def test_blob_deposunda_saklanir_okunur(sunucusuz):
    ad = belge_dosyasi.kaydet(b"%PDF-1.4 uydurma", ".pdf")
    assert ad.startswith("belgeler/") and sunucusuz.depo[ad] == (b"%PDF-1.4 uydurma", "application/pdf")
    assert belge_dosyasi.oku(ad) == b"%PDF-1.4 uydurma"
    for kotu in ("belgeler/../x.pdf", "baska/abc.pdf", "belgeler/" + "a" * 32 + ".exe"):
        with pytest.raises(belge_dosyasi.DosyaHatasi):
            belge_dosyasi.oku(kotu)
    with pytest.raises(belge_dosyasi.DosyaHatasi):
        belge_dosyasi.oku("belgeler/" + "b" * 32 + ".pdf")


def test_sunucusuzda_dosya_siniri_4_mb(sunucusuz):
    belge_dosyasi.boyutu_denetle(b"x" * (3 * 1024 * 1024), 10)
    with pytest.raises(belge_dosyasi.DosyaHatasi, match="en çok 4 MB.*küçült"):
        belge_dosyasi.boyutu_denetle(b"x" * (5 * 1024 * 1024), 10)
    with pytest.raises(belge_dosyasi.DosyaHatasi, match="en çok 2 MB olabilir.$"):
        belge_dosyasi.boyutu_denetle(b"x" * (3 * 1024 * 1024), 2)


def test_yuklenen_belge_ayni_istekte_okunur_bloba_yazilir(sunucusuz, okuyucu, db, monkeypatch):
    monkeypatch.setattr(okuma_isi, "okuyucu_olustur", lambda: okuyucu)
    dosya, ogrenci, baslangic, cumartesi = ORNEKLER["01"]
    c = istemci_ac(ogrenci)
    bid = basvur(c, baslangic, cumartesi).json()["id"]
    cevap = yukle_dosya(c, bid, "EK-1", (FORMLAR / dosya).read_bytes(), dosya)
    assert cevap.status_code == 202
    belge = db.scalar(select(Belge))
    assert belge.okuma_durumu == "okundu" and belge.dosya_adi in sunucusuz.depo
    acilan = c.get(f"/api/belgeler/{belge.id}/dosya")
    assert acilan.status_code == 200 and acilan.content == (FORMLAR / dosya).read_bytes()
    assert acilan.headers["cache-control"] == "private, no-store" and "EK-1.pdf" in acilan.headers["content-disposition"]


def test_gunluk_gorev_gizli_anahtarla_calisir(sunucusuz, monkeypatch):
    from fastapi.testclient import TestClient

    from app.main import app

    c = TestClient(app)
    assert c.get("/api/is/gunluk").status_code == 404          # anahtar ayarlı değil
    monkeypatch.setattr(yapilandirma(), "cron_secret", SecretStr("gizli-cron"))
    assert c.get("/api/is/gunluk", headers={"Authorization": "Bearer yanlis"}).status_code == 404
    cevap = c.get("/api/is/gunluk", headers={"Authorization": "Bearer gizli-cron"})
    assert cevap.status_code == 200 and cevap.json() == {"kurtarilan": 0, "okunan": 0}
    monkeypatch.setattr(yapilandirma(), "sunucusuz", False)
    assert c.get("/api/is/gunluk", headers={"Authorization": "Bearer gizli-cron"}).status_code == 404


def test_telegram_web_kancasi_kurulur_ve_mesaji_isler(sunucusuz, db, monkeypatch):
    a = yapilandirma()
    monkeypatch.setattr(a, "telegram_bot_anahtari", SecretStr("123:sahte"))
    monkeypatch.setattr(a, "telegram_bot_adi", "staj_deneme_bot")
    monkeypatch.setattr(a, "site_adresi", "https://staj.ornek.test")
    istekler = []

    def sunucu(istek: httpx.Request):
        yontem = istek.url.path.rsplit("/", 1)[1]
        istekler.append((yontem, json.loads(istek.content or b"{}")))
        if yontem == "getWebhookInfo":
            return httpx.Response(200, json={"ok": True, "result": {"url": ""}})
        return httpx.Response(200, json={"ok": True})

    gercek = httpx.Client
    monkeypatch.setattr(telegram.httpx, "Client", lambda **kw: gercek(transport=httpx.MockTransport(sunucu)))

    c = istemci_ac(1)
    adres = c.post("/api/bildirimler/telegram/bagla").json()["adres"]
    kur = next(g for y, g in istekler if y == "setWebhook")
    assert kur["url"] == "https://staj.ornek.test/api/bildirimler/telegram/web-kancasi"
    assert kur["secret_token"] == telegram.kanca_gizlisi()

    guncelleme = {"update_id": 1, "message": {"chat": {"id": 555, "type": "private"},
                                              "text": f"/start {adres.split('start=')[1]}"}}
    yol = "/api/bildirimler/telegram/web-kancasi"
    assert c.post(yol, json=guncelleme).status_code == 404
    assert c.post(yol, json=guncelleme, headers={"X-Telegram-Bot-Api-Secret-Token": "yanlis"}).status_code == 404
    assert c.post(yol, json=guncelleme, headers={"X-Telegram-Bot-Api-Secret-Token": telegram.kanca_gizlisi()}).status_code == 200
    db.expire_all()
    assert db.scalar(select(Kullanici).where(Kullanici.eposta == "ogrenci1@ornek.test")).telegram_sohbet_id == "555"
    # Sunucusuzda yoklama yapılmaz
    assert telegram.guncellemeleri_isle() == 0
