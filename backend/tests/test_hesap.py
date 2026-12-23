"""Hesap yönetimi: yalnızca komisyon başkanı. Üye karar verir ama hesap açamaz."""

import pytest
from sqlalchemy import select

from app.modeller import IslemKaydi
from tests.test_basvuru import _hazirlik, istemci_ac  # noqa: F401
from tests.test_hoca import baskan, buro, danisman, uye

HESAPLAR = "/api/hesaplar"
YENI = {"eposta": "Yeni.Uye@balikesir.edu.tr", "ad_soyad": "Yeni Üye", "rol": "uye"}


@pytest.mark.parametrize("istemci", [uye, danisman, buro, lambda: istemci_ac(1)])
def test_hesaplari_yalnizca_baskan_yonetir(istemci):
    c = istemci()
    assert c.get(HESAPLAR).status_code == 403
    assert c.post(HESAPLAR, json=YENI).status_code == 403
    assert c.put(f"{HESAPLAR}/1/durum", json={"aktif": False}).status_code == 403
    assert c.put(f"{HESAPLAR}/1/ogrenci", json={"ad_soyad": "x", "ogrenci_no": "x"}).status_code == 403


def test_baskan_uye_hesabi_acar(db):
    b = baskan()
    cevap = b.post(HESAPLAR, json=YENI)
    assert cevap.status_code == 201 and cevap.json()["rol_metni"] == "Komisyon üyesi"
    yeni = istemci_ac(eposta="yeni.uye@balikesir.edu.tr")
    assert yeni.get("/api/yonetim/panel").status_code == 200 and yeni.get(HESAPLAR).status_code == 403
    assert db.scalar(select(IslemKaydi).where(IslemKaydi.islem == "hesap_acildi")).yeni == "uye"
    assert b.post(HESAPLAR, json=YENI).status_code == 409


@pytest.mark.parametrize("degisen", [{"rol": "baskan"}, {"rol": "ogrenci"}, {"eposta": "x@gmail.com"}, {"ad_soyad": " "}])
def test_gecersiz_hesap_acilmaz(degisen):
    assert baskan().post(HESAPLAR, json={**YENI, **degisen}).status_code == 422


def test_kapatilan_hesabin_oturumu_biter_ve_giremez():
    b, u = baskan(), uye()
    no = next(g["id"] for g in b.get(HESAPLAR).json()["gorevliler"] if g["rol"] == "uye")
    assert b.put(f"{HESAPLAR}/{no}/durum", json={"aktif": False}).json()["aktif"] is False
    assert u.get("/api/ben").status_code == 401
    # Hesabın kapalı olduğu dışarıdan anlaşılmaz
    assert u.post("/api/giris/kod-iste", json={"eposta": "uye@ornek.test"}).status_code == 200
    assert b.put(f"{HESAPLAR}/{no}/durum", json={"aktif": True}).json()["aktif"] is True
    assert u.get("/api/ben").status_code == 200


def test_baskan_kendini_kapatamaz():
    b = baskan()
    ben = next(g for g in b.get(HESAPLAR).json()["gorevliler"] if g["rol"] == "baskan")
    assert ben["kapatilabilir"] is False
    assert b.put(f"{HESAPLAR}/{ben['id']}/durum", json={"aktif": False}).status_code == 409


def test_baskan_ogrencinin_ad_ve_numarasini_duzeltir(db):
    b = baskan()
    assert b.get(HESAPLAR).json()["ogrenciler"] == []
    o = b.get(HESAPLAR, params={"ogrenci": "709001"}).json()["ogrenciler"][0]
    yol = f"{HESAPLAR}/{o['id']}/ogrenci"
    assert b.put(yol, json={"ad_soyad": "Deniz Uydurma", "ogrenci_no": "202313709002"}).status_code == 409
    assert b.put(yol, json={"ad_soyad": "Deniz Uydurma", "ogrenci_no": "12"}).status_code == 422
    d = b.put(yol, json={"ad_soyad": "Deniz Yeni", "ogrenci_no": "202313709101"}).json()
    assert (d["ad_soyad"], d["ogrenci_no"]) == ("Deniz Yeni", "202313709101")
    kayit = db.scalar(select(IslemKaydi).where(IslemKaydi.islem == "hesap_duzeltildi"))
    assert kayit.eski == "Deniz Uydurma, 202313709001" and kayit.kullanici_id is not None


def test_gorevli_hesabi_ogrenci_gibi_duzeltilemez():
    b = baskan()
    no = next(g["id"] for g in b.get(HESAPLAR).json()["gorevliler"] if g["rol"] == "uye")
    assert b.put(f"{HESAPLAR}/{no}/ogrenci", json={"ad_soyad": "X", "ogrenci_no": "202313709101"}).status_code == 422
