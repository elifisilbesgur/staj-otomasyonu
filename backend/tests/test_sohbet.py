"""Staj sohbeti: kaynak seçimi, kaynaksız cevabın gösterilmemesi, staj dışı soru, gizlilik ve sınır.

Yapay zekâ sahtedir; internete çıkmaz.
"""

import pytest

from app import sohbet
from app.main import app
from app.okuma.temel import ServisHatasi
from app.soru_cevap_api import cevaplayici
from tests.test_basvuru import _hazirlik, istemci_ac  # noqa: F401
from tests.test_soru_cevap import SahteYZ, yayinla


@pytest.fixture
def yz():
    sahte = SahteYZ()
    app.dependency_overrides[cevaplayici] = lambda: sahte
    sohbet._sorular.clear()
    yield sahte
    app.dependency_overrides.pop(cevaplayici, None)


def sor(c, soru, **ek):
    return c.post("/api/sohbet", json={"soru": soru, **ek})


def kaynak_kimligi(yz, baslik_parcasi):
    """Yapay zekâya verilen kaynak metninde başlığı geçen kaynağın kimliği ([K3] gibi)."""
    for satir in yz.istekler[-1][0].splitlines():
        if satir.startswith("[") and baslik_parcasi in satir:
            return satir[1:satir.index("]")]
    raise AssertionError(f"{baslik_parcasi} kaynaklarda yok")


# 15 soruluk deneme seti: her soruda doğru kural bölümü yapay zekâya verilen kaynaklar arasında olmalı
DENEME_SETI = [
    ("Staj defteri kaç punto yazılmalı?", "11. Staj sonu kuralları"),
    ("Başvuruyu staj başlamadan kaç gün önce yapmalıyım?", "3. Başvuru dönemi"),
    ("Yaz stajı başvurusunun son günü ne zaman?", "3. Başvuru dönemi"),
    ("Cumartesi çalışırsam o gün sayılır mı?", "2. Süre ve gün sayımı"),
    ("Resmî tatil ve bayram günleri staj gününden sayılır mı?", "2. Süre ve gün sayımı"),
    ("EK-2 formu ne zaman gerekiyor?", "5. EK-2"),
    ("EK-3 öğrenci bilgilerini kim dolduruyor?", "6. EK-3 ve onay kutusu"),
    ("İşyerinde sorumlu mühendis olması şart mı?", "8. İşyeri şartları"),
    ("Onaylanan stajımı iptal etmek istiyorum, ne yapmalıyım?", "Onaydan sonra iptal ve tarih değişikliği"),
    ("Staj bitince defteri ne zamana kadar teslim etmeliyim?", "Teslim ve sonuç"),
    ("Sicil fişini nasıl teslim edeceğim?", "11. Staj sonu kuralları"),
    ("Vlog videosu kaç dakika olmalı?", "11. Staj sonu kuralları"),
    ("Bildirimler hangi kanallardan geliyor, Telegram var mı?", "10. Bildirim"),
    ("İmzalı formda kaşe yoksa ne olur?", "İmza ve kaşe kontrolü"),
    ("Dönem içi stajda haftada kaç gün çalışmalıyım?", "1. Sabit kurallar"),
]


@pytest.mark.parametrize("soru, bolum", DENEME_SETI)
def test_deneme_setinde_dogru_bolum_kaynaklarda(soru, bolum):
    basliklar = [b.baslik for b in sohbet.ilgili_bolumler(soru)]
    assert any(bolum in b for b in basliklar), basliklar


def test_kaynakli_cevap_gosterilir(yz):
    c = istemci_ac(1)
    sor(c, "Staj defteri kaç punto yazılmalı?")             # kaynak kimliğini öğrenmek için
    kimlik = kaynak_kimligi(yz, "11. Staj sonu kuralları")
    yz.cevap = {"durum": "cevap", "cevap": "Defteri 12 punto yazmalısın.", "kaynaklar": [kimlik, kimlik]}
    cevap = sor(c, "Staj defteri kaç punto yazılmalı?").json()
    assert cevap == {"durum": "cevap", "cevap": "Defteri 12 punto yazmalısın.",
                     "kaynaklar": [{"baslik": "11. Staj sonu kuralları"}]}


@pytest.mark.parametrize("yanit", [
    {"durum": "cevap", "cevap": "Uydurma cevap.", "kaynaklar": []},          # kaynak yok
    {"durum": "cevap", "cevap": "Uydurma cevap.", "kaynaklar": ["K999"]},     # verilmemiş kaynak
    {"durum": "cevap", "cevap": "", "kaynaklar": ["AYAR"]},                    # boş cevap
    {"durum": "bilinmiyor", "cevap": "Belki öyledir.", "kaynaklar": ["AYAR"]},
    {"durum": "baska", "cevap": "x", "kaynaklar": ["AYAR"]},
])
def test_kaynaksiz_ya_da_uydurma_cevap_gosterilmez(yz, yanit):
    yz.cevap = yanit
    cevap = sor(istemci_ac(1), "Staj defterini elle mi yazmalıyım?").json()
    assert cevap["durum"] == "bilinmiyor" and cevap["cevap"] == sohbet.METINLER["bilinmiyor"] and cevap["kaynaklar"] == []


def test_staj_disi_soru_reddedilir(yz):
    yz.cevap = {"durum": "kapsam_disi", "cevap": "Bugün hava güneşli.", "kaynaklar": []}
    cevap = sor(istemci_ac(1), "Yarın hava nasıl olacak?").json()
    assert cevap == {"durum": "kapsam_disi", "cevap": sohbet.METINLER["kapsam_disi"], "kaynaklar": []}


def test_yapay_zeka_calismazsa_hata_metni(yz):
    yz.hata = ServisHatasi("zaman aşımı")
    assert sor(istemci_ac(1), "Staj defteri kaç sayfa?").json()["durum"] == "hata"


def test_kapaliysa_kapali_doner_on_yuz_rehberde_arar():
    app.dependency_overrides[cevaplayici] = lambda: None
    try:
        assert sor(istemci_ac(1), "Staj defteri kaç sayfa?").json() == {"durum": "kapali", "cevap": "", "kaynaklar": []}
    finally:
        app.dependency_overrides.pop(cevaplayici, None)


def test_giris_ister():
    from fastapi.testclient import TestClient

    assert TestClient(app).post("/api/sohbet", json={"soru": "Staj ne zaman?"}).status_code == 401


def test_kisisel_bilgi_yapay_zekaya_gitmez_ekran_bilgisi_ve_gecmis_gider(yz, db):
    yayinla(db, "Defter kaç punto olmalı?", "12 punto.")
    yz.cevap = {"durum": "bilinmiyor", "cevap": "", "kaynaklar": []}
    sor(istemci_ac(1), "Numaram 202313709901, telefonum 0555 123 45 67. Defter kaç punto?",
        baglam="Başlangıç 5 Temmuz 2027, bitiş 2 Ağustos 2027",
        gecmis=[{"soru": "Defteri kim imzalar?", "cevap": "İşyeri imzalar."}])
    giden = "\n".join(yz.istekler[-1])
    assert "202313709901" not in giden and "0555" not in giden and "[gizlendi]" in giden
    assert "[EKRAN] Ekrandaki bilgi\nBaşlangıç 5 Temmuz 2027" in giden
    assert "Soru: Defteri kim imzalar?" in giden
    assert "Cevap: 12 punto." in giden                       # komisyonun yayındaki cevabı da kaynak
    assert "Açık kalanlar" not in giden and "Burak" not in giden


def test_saatlik_sinir(yz):
    yz.cevap = {"durum": "bilinmiyor", "cevap": "", "kaynaklar": []}
    c = istemci_ac(1)
    for _ in range(sohbet.SAATLIK_SINIR):
        assert sor(c, "Staj defteri kaç sayfa?").status_code == 200
    assert sor(c, "Staj defteri kaç sayfa?").status_code == 429
    assert sor(istemci_ac(2), "Staj defteri kaç sayfa?").status_code == 200      # başkası etkilenmez
