"""Telegram, telefon (Web Push) ve Teams kanalları. Hiçbiri internete çıkmaz; dış servisler sahtedir."""

import json

import httpx
import pytest
from pydantic import SecretStr
from sqlalchemy import select

from app import bildirimler
from app.kanallar import teams, telefon, telegram
from app.modeller import BildirimGonderimi, Kullanici, PushAboneligi
from app.vapid_uret import uret
from app.veritabani import OturumYap
from app.yapilandirma import yapilandirma
from tests.test_basvuru import _hazirlik, istemci_ac  # noqa: F401


@pytest.fixture
def ayar(monkeypatch):
    a = yapilandirma()
    monkeypatch.setattr(a, "telegram_bot_anahtari", SecretStr("123:sahte"))
    monkeypatch.setattr(a, "telegram_bot_adi", "staj_deneme_bot")
    gizli, acik = uret()
    monkeypatch.setattr(a, "vapid_gizli_anahtar", SecretStr(gizli))
    monkeypatch.setattr(a, "vapid_acik_anahtar", acik)
    monkeypatch.setattr(a, "vapid_iletisim", "mailto:komisyon@ornek.test")
    monkeypatch.setattr(a, "teams_webhook_adresi", SecretStr("https://teams.ornek.test/akis"))
    monkeypatch.setattr(telegram, "_son_guncelleme", None)
    return a


def gonderimler(db, kanal):
    db.expire_all()
    return db.scalars(select(BildirimGonderimi).where(BildirimGonderimi.kanal == kanal).order_by(BildirimGonderimi.id)).all()


def ogrenci(db, eposta="ogrenci1@ornek.test"):
    db.expire_all()
    return db.scalar(select(Kullanici).where(Kullanici.eposta == eposta))


def test_telegram_tek_kullanimlik_kodla_baglanir_bildirim_gider(ayar, db, monkeypatch):
    c = istemci_ac(1)
    adres = c.post("/api/bildirimler/telegram/bagla").json()["adres"]
    assert adres.startswith("https://t.me/staj_deneme_bot?start=")
    kod = adres.split("start=")[1]

    cevaplar = []

    def sunucu(istek: httpx.Request):
        govde = json.loads(istek.content)
        if istek.url.path.endswith("/getUpdates"):
            return httpx.Response(200, json={"ok": True, "result": [
                {"update_id": 5, "message": {"chat": {"id": 777, "type": "private"}, "text": f"/start {kod}"}}]})
        cevaplar.append(govde)
        return httpx.Response(200, json={"ok": True})

    istemci = httpx.Client(transport=httpx.MockTransport(sunucu))
    assert telegram.guncellemeleri_isle(OturumYap, istemci) == 1
    assert ogrenci(db).telegram_sohbet_id == "777" and cevaplar[0]["text"].startswith("Bağlandı")
    # Kod ikinci kez kullanılamaz
    with OturumYap() as d:
        telegram.mesaji_isle(d, {"chat": {"id": 888, "type": "private"}, "text": f"/start {kod}"}, istemci)
    assert ogrenci(db).telegram_sohbet_id == "777" and "geçersiz" in cevaplar[-1]["text"]
    ayarlar = c.get("/api/bildirimler/ayarlar").json()
    assert next(k for k in ayarlar["kanal_bilgileri"] if k["ad"] == "telegram")["hedef"] == "Bağlı"

    giden = []
    monkeypatch.setattr(telegram, "mesaj_gonder", lambda sohbet, metin, istemci=None: giden.append((sohbet, metin))
                        or httpx.Response(200))
    bildirimler.yaz(db, ogrenci(db).id, "Başvurun onaylandı", "Uydurma metin.", adres="/basvurum")
    db.commit()
    bildirimler.gonder()
    assert [g.durum for g in gonderimler(db, "telegram")] == ["gonderildi"]
    assert giden[0][0] == "777" and "http://localhost:5173/basvurum" in giden[0][1]


def test_telegram_bot_engellenince_baglanti_cozulur(ayar, db, monkeypatch):
    k = ogrenci(db)
    k.telegram_sohbet_id = "777"
    bildirimler.yaz(db, k.id, "Deneme", "Uydurma metin.")
    db.commit()
    monkeypatch.setattr(telegram, "mesaj_gonder", lambda *a, **kw: httpx.Response(403))
    bildirimler.gonder()
    assert [g.durum for g in gonderimler(db, "telegram")] == ["gonderilmedi"]
    assert ogrenci(db).telegram_sohbet_id is None


def test_bagli_olmayan_kanala_gonderim_acilmaz(ayar, db):
    bildirimler.yaz(db, ogrenci(db).id, "Deneme", "Uydurma metin.")
    db.commit()
    bildirimler.gonder()
    assert gonderimler(db, "telegram") == [] and gonderimler(db, "telefon") == []


def test_telefon_aboneligi_kaydedilir_bildirim_gider_biten_abonelik_silinir(ayar, db, monkeypatch):
    c = istemci_ac(1)
    assert c.get("/api/bildirimler/telefon/anahtar").json()["acik_anahtar"] == ayar.vapid_acik_anahtar
    for i in (1, 2):
        cevap = c.post("/api/bildirimler/telefon", json={"endpoint": f"https://push.ornek.test/{i}",
                                                          "keys": {"p256dh": "anahtar", "auth": "dogrulama"}})
        assert cevap.status_code == 200
    assert next(k for k in cevap.json()["kanal_bilgileri"] if k["ad"] == "telefon")["hedef"] == "2 cihazda açık"

    from pywebpush import WebPushException

    giden = []

    def sahte(abonelik, veri):
        if abonelik.endpoint.endswith("/2"):
            raise WebPushException("bitti", response=httpx.Response(410))
        giden.append(veri)

    monkeypatch.setattr(telefon, "_gonder", sahte)
    bildirimler.yaz(db, ogrenci(db).id, "Sorun cevaplandı", "Uydurma metin.", kategori="soru", adres="/soru-cevap")
    db.commit()
    bildirimler.gonder()
    assert [g.durum for g in gonderimler(db, "telefon")] == ["gonderildi"]
    assert giden == [{"baslik": "Sorun cevaplandı", "metin": "Uydurma metin.", "adres": "/soru-cevap"}]
    db.expire_all()
    assert [a.endpoint for a in db.scalars(select(PushAboneligi))] == ["https://push.ornek.test/1"]
    c.post("/api/bildirimler/telefon/sil", json={"endpoint": "https://push.ornek.test/1"})
    assert db.scalars(select(PushAboneligi)).all() == []


def test_kanal_kurulmadiysa_baglanamaz(db):
    c = istemci_ac(1)
    assert c.post("/api/bildirimler/telegram/bagla").status_code == 409
    assert c.get("/api/bildirimler/telefon/anahtar").json()["acik_anahtar"] is None
    assert c.post("/api/bildirimler/telefon", json={"endpoint": "https://push.ornek.test/1",
                                                     "keys": {"p256dh": "a", "auth": "b"}}).status_code == 409


def test_teams_komisyon_olayini_kanala_bir_kez_gonderir(ayar, db, monkeypatch):
    istekler = []
    gercek = httpx.Client

    def sahte_istemci(**kw):
        return gercek(transport=httpx.MockTransport(lambda r: istekler.append(json.loads(r.content)) or httpx.Response(202)))

    monkeypatch.setattr(teams.httpx, "Client", sahte_istemci)
    bildirimler.komisyona(db, "Yeni soru", "Soru-cevap bölümüne cevap bekleyen bir soru geldi.", adres="/hoca/soru-cevap")
    bildirimler.yaz(db, ogrenci(db).id, "Öğrenciye", "Teams'e gitmez.")
    db.commit()
    bildirimler.gonder()
    assert [g.durum for g in gonderimler(db, "teams")] == ["gonderildi"]
    kart = istekler[0]["attachments"][0]["content"]
    assert kart["body"][0]["text"] == "Yeni soru"
    assert kart["actions"][0]["url"] == "http://localhost:5173/hoca/soru-cevap"
    # Komisyon ayar sayfasında Teams'i bilgi olarak görür; öğrenci görmez
    assert istemci_ac(eposta="baskan@ornek.test").get("/api/bildirimler/ayarlar").json()["ortak_kanallar"][0]["hazir"]
    assert istemci_ac(1).get("/api/bildirimler/ayarlar").json()["ortak_kanallar"] == []


def test_vapid_anahtari_pywebpush_ile_okunur():
    from py_vapid import Vapid01

    gizli, acik = uret()
    assert Vapid01.from_string(gizli).private_key is not None and len(acik) == 87
