"""Soru-cevap, sohbet ve imza/kaşe kontrolünün kullandığı yapay zekâ bağlantısı.

Hepsi aynı şeyi ister: bir talimat, birkaç parça (yazı, resim ya da PDF) ve cevabın uyacağı JSON
şeması gider, şemaya uyan bir sözlük döner. Hangi sağlayıcının kullanılacağı .env'den gelir:

- Soru-cevap ve sohbet: YAPAY_ZEKA_SAGLAYICI (claude, gemini ya da boş) ve YAPAY_ZEKA_MODELI. Bunlara
  kişisel bilgi gitmez (sorudaki numara ve telefon gizlenir), bulut model kullanılabilir.
- İmza ve kaşe kontrolü: IMZA_KONTROLU_SAGLAYICI (yerel, claude, gemini ya da boş). İmzalı formda kişisel
  bilgi olduğu için önerilen "yerel"dir: belge kurumun kendi sunucusundaki modele (Ollama) gider, dışarı çıkmaz.

Boşsa yapay zekâ kapalıdır; soru komisyona gider, imza kontrolünde "elle kontrol gerekli" yazar.

Anahtarlar yalnızca STAJ_CLAUDE_KEY ve STAJ_GEMINI_KEY'den okunur, hiçbir yere yazılmaz.
"""

import base64
import json
from dataclasses import dataclass
from typing import Protocol

import httpx

from app.okuma.temel import OkumaHatasi, ServisHatasi
from app.yapilandirma import Yapilandirma, yapilandirma

CLAUDE_VARSAYILAN_MODEL = "claude-opus-5-6"
GEMINI_ADRESI = "https://generativelanguage.googleapis.com/v1beta/interactions"
ZAMAN_ASIMI_SN = 90.0


@dataclass(frozen=True)
class Parca:
    """Gönderilecek bir parça: yazı ya da dosya (resim, PDF)."""

    metin: str | None = None
    icerik: bytes | None = None
    mime_turu: str | None = None

    @classmethod
    def yazi(cls, metin: str) -> "Parca":
        return cls(metin=metin)

    @classmethod
    def dosya(cls, icerik: bytes, mime_turu: str) -> "Parca":
        return cls(icerik=icerik, mime_turu=mime_turu)


class YapayZeka(Protocol):
    saglayici: str
    model: str

    def json_iste(self, talimat: str, parcalar: list[Parca], sema: dict) -> dict: ...


class ClaudeYapayZeka:
    """Anthropic Messages API, resmî Python paketiyle. Cevap JSON şemasına bağlanır."""

    saglayici = "claude"

    def __init__(self, anahtar: str, model: str = "", istemci=None):
        if not anahtar:
            raise OkumaHatasi("STAJ_CLAUDE_KEY boş. Anahtarı .env dosyasına yazın.")
        self.model = model or CLAUDE_VARSAYILAN_MODEL
        if istemci is None:
            import anthropic

            istemci = anthropic.Anthropic(api_key=anahtar, timeout=ZAMAN_ASIMI_SN, max_retries=2)
        self._istemci = istemci

    def __repr__(self) -> str:
        return f"ClaudeYapayZeka(model={self.model!r})"

    @staticmethod
    def icerik(parcalar: list[Parca]) -> list[dict]:
        bloklar = []
        for p in parcalar:
            if p.metin is not None:
                bloklar.append({"type": "text", "text": p.metin})
                continue
            veri = base64.standard_b64encode(p.icerik or b"").decode("ascii")
            tur = "document" if p.mime_turu == "application/pdf" else "image"
            bloklar.append({"type": tur, "source": {"type": "base64", "media_type": p.mime_turu, "data": veri}})
        # Dosyalar yazıdan önce gelsin (Anthropic'in önerdiği sıra)
        return sorted(bloklar, key=lambda b: b["type"] == "text")

    def json_iste(self, talimat: str, parcalar: list[Parca], sema: dict) -> dict:
        import anthropic

        try:
            cevap = self._istemci.beta.messages.create(
                model=self.model,
                max_tokens=16000,
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
                system=talimat,
                messages=[{"role": "user", "content": self.icerik(parcalar)}],
                output_config={"effort": "medium", "format": {"type": "json_schema", "schema": sema}},
            )
        except anthropic.AuthenticationError:
            raise OkumaHatasi("STAJ_CLAUDE_KEY geçersiz.")
        except anthropic.PermissionDeniedError:
            raise OkumaHatasi("Claude anahtarının bu modele izni yok.")
        except anthropic.BadRequestError as e:
            raise OkumaHatasi(f"Claude isteği reddetti: {str(e.message)[:200]}")
        except (anthropic.RateLimitError, anthropic.APIStatusError, anthropic.APIConnectionError) as e:
            raise ServisHatasi(f"Claude'a ulaşılamadı: {type(e).__name__}")
        if cevap.stop_reason != "end_turn":
            raise OkumaHatasi(f"Claude cevabı tamamlanmadı ({cevap.stop_reason}).")
        metin = next((b.text for b in reversed(cevap.content) if b.type == "text"), "")
        try:
            return json.loads(metin)
        except ValueError:
            raise OkumaHatasi("Claude'un cevabı JSON değil.")


class GeminiYapayZeka:
    """Google Gemini Interactions API (okuma/gemini.py ile aynı uç)."""

    saglayici = "gemini"

    def __init__(self, anahtar: str, model: str, istemci: httpx.Client | None = None):
        if not anahtar:
            raise OkumaHatasi("STAJ_GEMINI_KEY boş. Anahtarı .env dosyasına yazın.")
        self.model = model
        self._anahtar = anahtar
        self._istemci = istemci or httpx.Client(timeout=ZAMAN_ASIMI_SN)

    def __repr__(self) -> str:
        return f"GeminiYapayZeka(model={self.model!r})"

    def json_iste(self, talimat: str, parcalar: list[Parca], sema: dict) -> dict:
        from app.okuma.gemini import cevap_metni

        girdi = []
        for p in parcalar:
            if p.metin is not None:
                girdi.append({"type": "text", "text": p.metin})
            else:
                tur = "document" if p.mime_turu == "application/pdf" else "image"
                girdi.append({"type": tur, "mime_type": p.mime_turu,
                              "data": base64.b64encode(p.icerik or b"").decode("ascii")})
        govde = {
            "model": self.model, "system_instruction": talimat, "input": girdi, "store": False,
            "response_format": {"type": "text", "mime_type": "application/json", "schema": sema},
        }
        try:
            yanit = self._istemci.post(GEMINI_ADRESI, json=govde, headers={
                "x-goog-api-key": self._anahtar, "Content-Type": "application/json"})
        except httpx.HTTPError as e:
            raise ServisHatasi(f"Gemini'ye ulaşılamadı: {type(e).__name__}")
        if yanit.status_code in (429, 500, 502, 503, 504):
            raise ServisHatasi(f"Gemini şu an cevap vermiyor ({yanit.status_code}).")
        if yanit.status_code != 200:
            raise OkumaHatasi(f"Gemini isteği reddetti ({yanit.status_code}).")
        try:
            return json.loads(cevap_metni(yanit.json()))
        except ValueError:
            raise OkumaHatasi("Gemini'nin cevabı JSON değil.")


# PDF yerel modele sayfa sayfa resim olarak gider; çözünürlük ve en çok sayfa
PDF_DPI = 150
EN_COK_SAYFA = 4


def pdf_sayfalari(icerik: bytes, en_cok: int = EN_COK_SAYFA, dpi: int = PDF_DPI) -> list[bytes]:
    """PDF'in ilk sayfalarını PNG'ye çevirir (yerel görsel modeller PDF okumaz)."""
    import io

    import pypdfium2 as pdfium

    try:
        pdf = pdfium.PdfDocument(icerik)
    except pdfium.PdfiumError:
        raise OkumaHatasi("PDF açılamadı.")
    try:
        sayfalar = []
        for i in range(min(len(pdf), en_cok)):
            resim = pdf[i].render(scale=dpi / 72).to_pil()
            tampon = io.BytesIO()
            resim.save(tampon, format="PNG")
            sayfalar.append(tampon.getvalue())
        return sayfalar
    finally:
        pdf.close()


class OllamaYapayZeka:
    """Kurumun kendi sunucusunda çalışan görsel dil modeli (Ollama). Belge internete çıkmaz.

    İstek: POST {adres}/api/chat, "format" alanında JSON şeması, resimler base64. Anahtar gerekmez.
    """

    saglayici = "yerel"

    def __init__(self, adres: str, model: str, istemci: httpx.Client | None = None, zaman_asimi_sn: float = 900.0,
                 baglam: int = 8192):
        if not adres or not model:
            raise OkumaHatasi("YEREL_MODEL_ADRESI ya da YEREL_MODEL boş.")
        self.adres = adres.rstrip("/")
        self.model = model
        self.baglam = baglam
        self._istemci = istemci or httpx.Client(timeout=zaman_asimi_sn)

    def __repr__(self) -> str:
        return f"OllamaYapayZeka(model={self.model!r})"

    def json_iste(self, talimat: str, parcalar: list[Parca], sema: dict) -> dict:
        yazilar, resimler = [], []
        for p in parcalar:
            if p.metin is not None:
                yazilar.append(p.metin)
            elif p.mime_turu == "application/pdf":
                resimler.extend(pdf_sayfalari(p.icerik or b""))
            else:
                resimler.append(p.icerik or b"")
        mesaj = {"role": "user", "content": "\n\n".join(yazilar) or "Belgeyi incele."}
        if resimler:
            mesaj["images"] = [base64.b64encode(r).decode("ascii") for r in resimler]
        # think: düşünen modellerde düşünmeyi kapatır (desteklemeyen model yok sayar).
        govde = {"model": self.model, "stream": False, "think": False, "format": sema,
                 "options": {"temperature": 0, "num_ctx": self.baglam},
                 "messages": [{"role": "system", "content": talimat}, mesaj]}
        try:
            yanit = self._istemci.post(f"{self.adres}/api/chat", json=govde)
        except httpx.HTTPError as e:
            raise ServisHatasi(f"Yerel modele ulaşılamadı: {type(e).__name__}")
        if yanit.status_code in (429, 500, 502, 503, 504):
            raise ServisHatasi(f"Yerel model şu an cevap vermiyor ({yanit.status_code}).")
        if yanit.status_code == 404:
            raise OkumaHatasi(f"Yerel modelde {self.model} yok. Sunucuda: ollama pull {self.model}")
        if yanit.status_code != 200:
            raise OkumaHatasi(f"Yerel model isteği reddetti ({yanit.status_code}).")
        try:
            return json.loads(yanit.json()["message"]["content"])
        except (ValueError, KeyError, TypeError):
            raise OkumaHatasi("Yerel modelin cevabı JSON değil.")


def _olustur(saglayici: str, ayar: Yapilandirma, model: str) -> YapayZeka | None:
    try:
        if saglayici == "claude":
            return ClaudeYapayZeka(ayar.staj_claude_key.get_secret_value(), model)
        if saglayici == "gemini":
            return GeminiYapayZeka(ayar.staj_gemini_key.get_secret_value(), model or ayar.okuma_modeli)
        if saglayici == "yerel":
            return OllamaYapayZeka(ayar.yerel_model_adresi, model or ayar.yerel_model,
                                   zaman_asimi_sn=ayar.yerel_zaman_asimi_sn, baglam=ayar.yerel_baglam)
    except OkumaHatasi:
        return None
    return None


def yapay_zeka_olustur(ayar: Yapilandirma | None = None) -> YapayZeka | None:
    """Soru-cevap ve sohbetin sağlayıcısı; kapalıysa ya da anahtar yoksa None (iş elle yapılır)."""
    ayar = ayar or yapilandirma()
    return _olustur(ayar.yapay_zeka_saglayici.strip().lower(), ayar, ayar.yapay_zeka_modeli)


def imza_yapay_zekasi_olustur(ayar: Yapilandirma | None = None) -> YapayZeka | None:
    """İmza ve kaşe kontrolünün sağlayıcısı (IMZA_KONTROLU_SAGLAYICI); kapalıysa None."""
    ayar = ayar or yapilandirma()
    saglayici = ayar.imza_kontrolu_saglayici.strip().lower()
    return _olustur(saglayici, ayar, ayar.yerel_model if saglayici == "yerel" else ayar.yapay_zeka_modeli)
