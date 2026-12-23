"""Claude okuyucusu: GeminiOkuyucu ile aynı arayüz, aynı TALIMAT ve JSON şeması.

İstek app.okuma.yapay_zeka.ClaudeYapayZeka ile gider; anahtar STAJ_CLAUDE_KEY'den okunur.
Sağlayıcıya yalnızca belge ve alan listesi gider; dosya adı gönderilmez.
"""

import time

from app.okuma.alanlar import BelgeTanimi
from app.okuma.sema import TALIMAT, alan_listesi_metni, cevabi_dogrula, json_semasi
from app.okuma.temel import Belge, OkumaHatasi, OkumaSonucu
from app.okuma.yapay_zeka import ClaudeYapayZeka, Parca


class ClaudeOkuyucu:
    saglayici = "claude"

    def __init__(self, anahtar: str, model: str, istemci=None):
        # Okuma modeli Gemini adıyla kalmışsa Claude'un varsayılanı kullanılır
        self._yz = ClaudeYapayZeka(anahtar, model if model.startswith("claude") else "", istemci=istemci)
        self.model = self._yz.model

    def __repr__(self) -> str:
        return f"ClaudeOkuyucu(model={self.model!r})"

    def oku(self, belge: Belge, tanim: BelgeTanimi) -> OkumaSonucu:
        baslangic = time.monotonic()
        veri = self._yz.json_iste(TALIMAT, [Parca.dosya(belge.icerik, belge.mime_turu),
                                            Parca.yazi(alan_listesi_metni(tanim))], json_semasi(tanim))
        sorunlar = cevabi_dogrula(veri, tanim)
        if sorunlar:
            raise OkumaHatasi("Cevap şemaya uymuyor: " + "; ".join(sorunlar[:5]))
        return OkumaSonucu(veri=veri, saglayici=self.saglayici, model=self.model,
                           sure_sn=time.monotonic() - baslangic)
