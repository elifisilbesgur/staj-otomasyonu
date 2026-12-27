"""Bütün uç noktaların yetki taraması.

Uç nokta listesi uygulamadan okunur; yeni bir uç nokta eklenince bu testler onu da dener.
- Girişsiz istek yalnızca açık uçlarda geçer, diğerleri 401 alır.
- Bir rol, kendisine açık olmayan uçta 403 alır (roller uç noktanın kendi bağımlılığından okunur).
- Öğrenci başka bir öğrencinin başvurusuna, formuna ve belgesine ulaşamaz.
Kişi bilgileri uydurmadır.
"""

import re

import pytest
from fastapi.routing import APIRoute
from sqlalchemy import select

from app.main import app
from app.modeller import Belge, Rol
from tests.test_basvuru import _hazirlik, istemci_ac, okuyucu  # noqa: F401
from tests.test_basvuru_formu import baslat
from tests.test_hoca import baskan, buro, danisman, gonderilmis, uye

# Girişsiz açık uçlar: portal, rehber, soru-cevap listesi, boş formlar, giriş adımları
ACIK_UCLAR = {
    ("GET", "/api/saglik"), ("GET", "/api/portal"), ("GET", "/api/soru-cevap"), ("GET", "/api/bos-formlar/{tur}"),
    ("GET", "/api/giris/secenekler"), ("POST", "/api/giris/kod-iste"), ("POST", "/api/giris/kod-gir"),
    ("POST", "/api/giris/uye-ol"), ("POST", "/api/giris/uyelik-tamamla"), ("POST", "/api/giris/cikis"),
    ("PUT", "/api/gelistirme/bugun"),            # yalnızca geliştirmede; üretimde 404 (aşağıda ayrıca denenir)
    # Yalnızca sunucusuz çalışmada; kendi gizli anahtarlarıyla doğrulanır, yoksa 404 (test_sunucusuz.py)
    ("GET", "/api/is/gunluk"), ("POST", "/api/bildirimler/telegram/web-kancasi"),
}
# Microsoft girişinin yönlendirme uçları da açıktır
ACIK_ON_EKLER = ("/api/giris/microsoft",)


def uclar():
    for r in app.routes:
        if isinstance(r, APIRoute) and r.path.startswith("/api/"):
            for yontem in sorted(r.methods - {"HEAD", "OPTIONS"}):
                yield yontem, r


def izinli_roller(rota: APIRoute) -> set[Rol] | None:
    """rol_gerekli(...) ile verilen roller; rol sınırı yoksa None."""
    roller: set[Rol] | None = None
    yigin = list(rota.dependant.dependencies)
    while yigin:
        d = yigin.pop()
        yigin.extend(d.dependencies)
        cagri = d.call
        if getattr(cagri, "__qualname__", "").startswith("rol_gerekli.") and cagri.__closure__:
            for hucre in cagri.__closure__:
                if isinstance(hucre.cell_contents, tuple) and all(isinstance(x, Rol) for x in hucre.cell_contents):
                    kume = set(hucre.cell_contents)
                    roller = kume if roller is None else roller & kume
    return roller


def adres(rota: APIRoute, degerler: dict[str, object]) -> str:
    return re.sub(r"\{(\w+)(?::\w+)?\}", lambda m: str(degerler.get(m.group(1), 1)), rota.path)


def istek(c, yontem, yol):
    return c.request(yontem, yol, json={}) if yontem in ("POST", "PUT", "PATCH") else c.request(yontem, yol)


def test_girissiz_istek_yalnizca_acik_uclarda_gecer():
    from fastapi.testclient import TestClient

    c = TestClient(app)
    acik_kalan = []
    for yontem, r in uclar():
        if (yontem, r.path) in ACIK_UCLAR or r.path.startswith(ACIK_ON_EKLER):
            continue
        cevap = istek(c, yontem, adres(r, {}))
        if cevap.status_code != 401:
            acik_kalan.append(f"{yontem} {r.path} -> {cevap.status_code}")
    assert not acik_kalan, "girişsiz açılan uçlar:\n" + "\n".join(acik_kalan)


@pytest.mark.parametrize("rol,giris", [
    (Rol.ogrenci, lambda: istemci_ac(eposta="ogrenci1@ornek.test")),
    (Rol.danisman, danisman), (Rol.buro, buro), (Rol.uye, uye), (Rol.baskan, baskan),
])
def test_rol_kendine_kapali_uca_ulasamaz(rol, giris, okuyucu):  # noqa: F811
    _, bid = gonderilmis("01", okuyucu)
    c = giris() if rol != Rol.ogrenci else istemci_ac(eposta="ogrenci2@ornek.test")
    hatali, denenen = [], 0
    for yontem, r in uclar():
        roller = izinli_roller(r)
        if roller is None or rol in roller:
            continue
        denenen += 1
        cevap = istek(c, yontem, adres(r, {"basvuru_id": bid}))
        if cevap.status_code != 403:
            hatali.append(f"{yontem} {r.path} -> {cevap.status_code}")
    assert denenen >= (5 if rol == Rol.baskan else 10), denenen      # tarama boş geçmesin
    assert not hatali, f"{rol.value} için kapalı olması gereken uçlar:\n" + "\n".join(hatali)


def test_ogrenci_baskasinin_basvurusuna_formuna_belgesine_ulasamaz(okuyucu, db):  # noqa: F811
    sahip, bid = gonderilmis("01", okuyucu)
    db.expire_all()
    belge_id = db.scalars(select(Belge.id).where(Belge.basvuru_id == bid)).first()
    form_id = baslat(sahip)                                 # öğrencinin taslak formu
    assert belge_id and form_id
    assert sahip.get(f"/api/belgeler/{belge_id}").status_code == 200    # sahibi görür

    yabanci = istemci_ac(eposta="ogrenci2@ornek.test")
    degerler = {"basvuru_id": bid, "belge_id": belge_id, "form_id": form_id, "tur": "EK-1", "adim": "isyeri"}
    sizan, denenen = [], 0
    for yontem, r in uclar():
        parametreler = set(re.findall(r"\{(\w+)", r.path))
        if not parametreler & {"basvuru_id", "belge_id", "form_id"}:
            continue
        roller = izinli_roller(r)
        if roller is not None and Rol.ogrenci not in roller:
            continue                                     # öğrenciye kapalı uçları önceki test dener
        denenen += 1
        cevap = istek(yabanci, yontem, adres(r, degerler))
        if cevap.status_code < 400:
            sizan.append(f"{yontem} {r.path} -> {cevap.status_code}")
    assert denenen >= 20, denenen
    assert not sizan, "başka öğrencinin kaydına ulaşılan uçlar:\n" + "\n".join(sizan)


def test_gelistirme_saati_uretimde_kapali(monkeypatch):
    from fastapi.testclient import TestClient

    from app.yapilandirma import yapilandirma

    monkeypatch.setenv("ORTAM", "uretim")
    yapilandirma.cache_clear()
    try:
        cevap = TestClient(app).put("/api/gelistirme/bugun", json={"bugun": "2030-01-01"})
        assert cevap.status_code == 404
    finally:
        monkeypatch.undo()
        yapilandirma.cache_clear()
