"""Portal: girişsiz açılan bilgiler, boş formlar ve komisyonun duyuruları."""

from datetime import date
from pathlib import Path

import pytest
from sqlalchemy import select

from app import saat
from app.modeller import Donem, IslemKaydi, StajTuru
from app.yapilandirma import yapilandirma
from tests.test_basvuru import _hazirlik, istemci_ac  # noqa: F401
from tests.test_hoca import baskan, buro, danisman, uye
from tests.test_panel import donem_id, h, kaydet  # noqa: F401

DUYURU = {"baslik": "Başvurular açıldı", "metin": "Son gün 15 Temmuz."}


def portal(istemci):
    cevap = istemci.get("/api/portal")
    assert cevap.status_code == 200
    return cevap.json()


@pytest.mark.parametrize("bugun, acik, acilacak, kalan", [
    (date(2027, 5, 31), False, True, None),
    (date(2027, 6, 1), True, False, 44),
    (date(2027, 7, 15), True, False, 0),
    (date(2027, 7, 16), True, False, None),        # yazılan son günden sonraki ek gün söylenmez
    (date(2027, 7, 17), False, False, None),
])
def test_basvuru_donemi_giris_istemeden_gorunur(istemci, bugun, acik, acilacak, kalan):
    saat.bugunu_ayarla(bugun)
    yaz = portal(istemci)["yaz"]
    assert (yaz["acilis"], yaz["kapanis"]) == ("2027-06-01", "2027-07-15")
    assert (yaz["acik"], yaz["acilacak"], yaz["kalan_gun"]) == (acik, acilacak, kalan)


def test_kurallar_ayarlardan_gelir(istemci):
    k = portal(istemci)["kurallar"]
    assert (k["staj_sayisi"], k["is_gunu"], k["en_az_gun_once"], k["haftalik_en_az_gun"], k["vlog_dakika"], k["teslim_gun"]) == (2, 20, 10, 3, 10, 30)
    assert k["form_surumleri"]["EK-1A"]["dokuman_no"] == "KDYS.FR.0297"
    assert k["sartlar"]["vlog"] is True


def test_panelde_kapatilan_sart_rehbere_yansir(istemci, h, donem_id):  # noqa: F811
    assert kaydet(h, donem_id, "ayar", "vlog", {"acik": False}).status_code == 200
    assert portal(istemci)["kurallar"]["sartlar"]["vlog"] is False


def test_donemi_girilmemis_yilda_sayfa_yine_acilir(istemci):
    saat.bugunu_ayarla(date(2028, 3, 1))
    assert baskan().post("/api/duyurular", json=DUYURU).status_code == 201
    p = portal(istemci)
    assert p["yaz"] is None and p["kurallar"] is None and len(p["duyurular"]) == 1


def test_donem_ici_tanimli_degilse_de_calisir(istemci, db):
    d = db.scalar(select(Donem).where(Donem.staj_turu == StajTuru.donem_ici))
    d.yil = 2030
    db.commit()
    assert portal(istemci)["kurallar"]["haftalik_en_az_gun"] == 3


@pytest.mark.parametrize("tur, ad", [("EK-1", "EK-1.docx"), ("EK-1A", "EK-1A.docx"), ("EK-2", "EK-2.docx"),
                                     ("SICIL-FISI", "Sicil_fisi.docx")])
def test_bos_formlar_giris_istemeden_iner(istemci, monkeypatch, tur, ad):
    klasor = Path(__file__).resolve().parents[2] / "bos_formlar"
    if not klasor.is_dir():
        klasor = Path(yapilandirma().bos_formlar_klasoru)       # kapsayıcıda ayrı bağlanır
    monkeypatch.setattr(yapilandirma(), "bos_formlar_klasoru", str(klasor))
    cevap = istemci.get(f"/api/bos-formlar/{tur}")
    assert cevap.status_code == 200 and cevap.content == (klasor / ad).read_bytes()


@pytest.mark.parametrize("kim", [danisman, buro, lambda: istemci_ac(1), None])
def test_duyurulari_yalnizca_komisyon_yonetir(istemci, kim):
    c, beklenen = (istemci, 401) if kim is None else (kim(), 403)
    assert c.get("/api/duyurular").status_code == beklenen
    assert c.post("/api/duyurular", json=DUYURU).status_code == beklenen
    assert c.put("/api/duyurular/1", json=DUYURU).status_code == beklenen


def test_duyuru_eklenir_duzeltilir_yayindan_kalkar(istemci, db):
    u, b = uye(), baskan()
    no = u.post("/api/duyurular", json=DUYURU).json()["id"]
    gorunen = portal(istemci)["duyurular"]
    assert gorunen[0]["baslik"] == DUYURU["baslik"] and "ekleyen" not in gorunen[0]
    yeni = {"baslik": "Son hafta", "metin": "Başvurunu gönder."}
    assert b.put(f"/api/duyurular/{no}", json=yeni).json()["degisiklik_zamani"]
    assert portal(istemci)["duyurular"][0]["metin"] == "Başvurunu gönder."
    assert b.put(f"/api/duyurular/{no}", json={**yeni, "yayinda": False}).status_code == 200
    assert portal(istemci)["duyurular"] == []
    assert b.get("/api/duyurular").json()[0]["yayinda"] is False          # silinmez
    islemler = db.scalars(select(IslemKaydi.islem).where(IslemKaydi.islem.startswith("duyuru")).order_by(IslemKaydi.id))
    assert list(islemler) == ["duyuru_eklendi", "duyuru_degisti", "duyuru_kaldirildi"]


def test_yeni_duyuru_ustte(istemci):
    b = baskan()
    for ad in ("Birinci", "İkinci"):
        b.post("/api/duyurular", json={**DUYURU, "baslik": ad})
    assert [d["baslik"] for d in portal(istemci)["duyurular"]] == ["İkinci", "Birinci"]


@pytest.mark.parametrize("degisen", [{"baslik": " "}, {"metin": ""}, {"baslik": "x" * 151}])
def test_gecersiz_duyuru(degisen):
    assert baskan().post("/api/duyurular", json={**DUYURU, **degisen}).status_code == 422


def test_olmayan_duyuru():
    assert baskan().put("/api/duyurular/99", json=DUYURU).status_code == 404

def test_portal_vercel_onbellegine_uygun(istemci):
    """Herkese aynı cevap: önbellek bir dakika tutar, süresi geçince eskisini verip arkada yeniler."""
    basliklar = istemci.get("/api/portal").headers
    assert basliklar["cache-control"] == "no-cache"      # tarayıcı eski duyuruyu göstermesin
    onbellek = basliklar["vercel-cdn-cache-control"]
    assert "s-maxage=60" in onbellek and "stale-while-revalidate" in onbellek
