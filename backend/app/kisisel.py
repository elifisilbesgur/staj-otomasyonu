"""Öğrencinin kişisel bilgileri yalnızca kendisine ve komisyona gider (hocanın kuralı, 23 Aralık 2026).

Danışman ve staj bürosu başvuruyu görür ama bu alanların değerini görmez. Değer ekranda gizlenmez, sunucudan hiç
gönderilmez. Komisyona ve öğrenciye TC ile IBAN önce gizlenmiş gider (app.sifreleme); tamamını görmek için ayrı
istek gerekir ve komisyonun isteği işlem kaydına yazılır.
"""

from collections.abc import Iterable

from app.modeller import KOMISYON, Kullanici

KISISEL_ALANLAR = frozenset({"tc_kimlik_no", "iban", "dogum_tarihi", "telefon"})
GIZLI = "Gizli"


def gorebilir(kullanici: Kullanici) -> bool:
    return kullanici.rol in KOMISYON


def kisisel_mi(alanlar: Iterable[dict] | None) -> bool:
    """Kontrol sonucunun baktığı alanlardan biri kişisel mi? Öyleyse mesajında değer geçebilir."""
    return any(a.get("alan") in KISISEL_ALANLAR for a in alanlar or [])


def _ort(kayit: dict, *anahtarlar: str) -> dict:
    return {**kayit, **{a: None if kayit.get(a) is None else GIZLI for a in anahtarlar}}


def inceleme_gizle(veri: dict) -> dict:
    """İnceleme ekranının verisinden kişisel bilgileri çıkarır."""
    belgeler = {tur: b if not b or not b.get("alanlar") else {
        **b, "alanlar": {k: _ort(a, "deger", "okunan") if k in KISISEL_ALANLAR else a for k, a in b["alanlar"].items()},
    } for tur, b in veri["belgeler"].items()}
    ek3 = {**veri["ek3"], **{bolum: [
        _ort(h, "deger", "okunan") if h["alan"] in KISISEL_ALANLAR else h for h in veri["ek3"][bolum]
    ] for bolum in ("ogrenci_bilgileri", "isletme_bilgileri")}}
    return {
        **veri,
        "ogrenci": {**veri["ogrenci"], "telefon": None},
        "belgeler": belgeler,
        "ek3": ek3,
        "form_bilgileri": [_ort(a, "deger") if a["alan"] in KISISEL_ALANLAR else a for a in veri["form_bilgileri"]],
        "duzeltilen_bilgiler": [_ort(d, "okunan", "duzeltilen") if d["alan"] in KISISEL_ALANLAR else d
                                for d in veri["duzeltilen_bilgiler"]],
        "kontroller": [{**k, "mesaj": None} if kisisel_mi(k["alanlar"]) else k for k in veri["kontroller"]],
        # Talebin nedeni sağlıkla ilgili olabilir
        "talepler": [{**t, "aciklama": None, "neden": GIZLI, "neden_turu": None, "baslangic_gerekcesi": None,
                      "cevap_notu": None, "uyarilar": []} for t in veri["talepler"]],
        # Raporun gerekçelerinde okunan değerler yazar
        "denetim_raporu": [],
    }
