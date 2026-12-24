"""Yerel okuyucu: kurumun kendi sunucusundaki görsel dil modeli (Ollama). Belge internete çıkmaz.

GeminiOkuyucu ve ClaudeOkuyucu ile aynı arayüz, aynı TALIMAT ve JSON şeması. PDF sayfa sayfa resme çevrilip
gönderilir. Dosya adı gönderilmez.

Küçük model bir seferde bütün alanlar sorulunca çoğuna "okunamadı" diyor. Bu yüzden alanlar küçük gruplar hâlinde
sorulur; imza, kaşe ve değerlendirme soruları ayrı bir istekte gelir. Cevaplar tek sonuçta birleştirilir.
"""

import time
from dataclasses import replace

from app.okuma.alanlar import BelgeTanimi
from app.okuma.sema import TALIMAT, alan_listesi_metni, cevabi_dogrula, json_semasi
from app.okuma.temel import Belge, OkumaHatasi, OkumaSonucu
from app.okuma.yapay_zeka import OllamaYapayZeka, Parca


def parcalara_bol(tanim: BelgeTanimi, alan_grubu: int) -> list[BelgeTanimi]:
    """Alan grupları (imzasız) + imza/kaşe/değerlendirme bölümü (alansız). Grup 0 ya da yeterince büyükse tek parça."""
    if alan_grubu <= 0 or len(tanim.alanlar) <= alan_grubu:
        return [tanim]
    gruplar = [tanim.alanlar[i:i + alan_grubu] for i in range(0, len(tanim.alanlar), alan_grubu)]
    parcalar = [replace(tanim, alanlar=g, isaretler=(), degerlendirmeler=(), kase_bolumleri=()) for g in gruplar]
    if tanim.isaretler or tanim.degerlendirmeler or tanim.kase_bolumleri:
        parcalar.append(replace(tanim, alanlar=()))
    return parcalar


def birlestir(cevaplar: list[dict]) -> dict:
    """Parça cevaplarını tek cevapta toplar. Bir parça bile belgeyi okuyamadıysa belge okunmuyor sayılır."""
    sonuc: dict = {"belge_okunuyor": "evet"}
    for c in cevaplar:
        if c.get("belge_okunuyor") != "evet":
            sonuc["belge_okunuyor"] = c.get("belge_okunuyor")
        for anahtar, deger in c.items():
            if isinstance(deger, dict):
                sonuc.setdefault(anahtar, {}).update(deger)
    for zorunlu in ("alanlar", "isaretler", "kase_metinleri"):
        sonuc.setdefault(zorunlu, {})
    return sonuc


class YerelOkuyucu:
    saglayici = "yerel"

    def __init__(self, adres: str, model: str, istemci=None, zaman_asimi_sn: float = 900.0, baglam: int = 8192,
                 alan_grubu: int = 8):
        self._yz = OllamaYapayZeka(adres, model, istemci=istemci, zaman_asimi_sn=zaman_asimi_sn, baglam=baglam)
        self.model = model
        self.alan_grubu = alan_grubu

    def __repr__(self) -> str:
        return f"YerelOkuyucu(model={self.model!r})"

    def oku(self, belge: Belge, tanim: BelgeTanimi) -> OkumaSonucu:
        baslangic = time.monotonic()
        dosya = Parca.dosya(belge.icerik, belge.mime_turu)
        cevaplar = [self._yz.json_iste(TALIMAT, [dosya, Parca.yazi(alan_listesi_metni(p))], json_semasi(p))
                    for p in parcalara_bol(tanim, self.alan_grubu)]
        veri = cevaplar[0] if len(cevaplar) == 1 else birlestir(cevaplar)
        sorunlar = cevabi_dogrula(veri, tanim)
        if sorunlar:
            raise OkumaHatasi("Cevap şemaya uymuyor: " + "; ".join(sorunlar[:5]))
        return OkumaSonucu(veri=veri, saglayici=self.saglayici, model=self.model,
                           sure_sn=time.monotonic() - baslangic)
