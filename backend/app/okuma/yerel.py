"""Yerel okuyucu: kurumun kendi sunucusundaki görsel dil modeli (Ollama). Belge internete çıkmaz.

GeminiOkuyucu ve ClaudeOkuyucu ile aynı arayüz, aynı TALIMAT ve JSON şeması. PDF sayfa sayfa resme çevrilip
gönderilir. Dosya adı gönderilmez.
"""

import time

from app.okuma.alanlar import BelgeTanimi
from app.okuma.sema import TALIMAT, alan_listesi_metni, cevabi_dogrula, json_semasi
from app.okuma.temel import Belge, OkumaHatasi, OkumaSonucu
from app.okuma.yapay_zeka import OllamaYapayZeka, Parca


class YerelOkuyucu:
    saglayici = "yerel"

    def __init__(self, adres: str, model: str, istemci=None):
        self._yz = OllamaYapayZeka(adres, model, istemci=istemci)
        self.model = model

    def __repr__(self) -> str:
        return f"YerelOkuyucu(model={self.model!r})"

    def oku(self, belge: Belge, tanim: BelgeTanimi) -> OkumaSonucu:
        baslangic = time.monotonic()
        veri = self._yz.json_iste(TALIMAT, [Parca.dosya(belge.icerik, belge.mime_turu),
                                            Parca.yazi(alan_listesi_metni(tanim))], json_semasi(tanim))
        sorunlar = cevabi_dogrula(veri, tanim)
        if sorunlar:
            raise OkumaHatasi("Cevap şemaya uymuyor: " + "; ".join(sorunlar[:5]))
        return OkumaSonucu(veri=veri, saglayici=self.saglayici, model=self.model,
                           sure_sn=time.monotonic() - baslangic)
