"""Yüklenen dosyaların türünü anlamak ve saklamak.

Saklama yeri DEPOLAMA ayarıyla seçilir: "yerel" veri/ klasörüne yazar, "blob" Vercel Blob'un özel
(private) deposuna yazar. Özel depodaki dosyanın herkese açık bağlantısı yoktur; dosya yalnızca
arka uç üzerinden, yetki denetlenerek açılır. Kayıtta iki durumda da aynı biçimde ad tutulur
(belgeler/<rastgele>.pdf).

Tür, dosya adına ya da uzantısına göre değil, içeriğin ilk baytlarına (imzasına) bakılarak
anlaşılır. Adı .pdf olan bir program dosyası böylece reddedilir. Dosya rastgele bir adla
saklanır; öğrencinin verdiği ad yalnızca ekranda gösterilir.
"""

import hashlib
import re
import secrets
from pathlib import Path

from app.yapilandirma import yapilandirma

# (içeriğin başı, MIME türü, saklanacak uzantı)
IMZALAR = [
    (b"%PDF-", "application/pdf", ".pdf"),
    (b"\xff\xd8\xff", "image/jpeg", ".jpg"),
    (b"\x89PNG\r\n\x1a\n", "image/png", ".png"),
]

BELGE_KLASORU = "belgeler"


class DosyaHatasi(Exception):
    def __init__(self, durum_kodu: int, mesaj: str):
        self.durum_kodu = durum_kodu
        super().__init__(mesaj)


def tur_bul(icerik: bytes) -> tuple[str, str]:
    """İçeriğe bakarak (MIME türü, uzantı) döndürür; PDF, JPG ya da PNG değilse hata verir."""
    for imza, mime, uzanti in IMZALAR:
        if icerik.startswith(imza):
            return mime, uzanti
    raise DosyaHatasi(415, "Yalnızca PDF, JPG ya da PNG yükleyebilirsiniz. Dosyanın içeriği bunlardan biri değil.")


# Vercel'de bir isteğin gövdesi en çok 4,5 MB olabilir; biçim alanları için pay bırakılır.
SUNUCUSUZ_EN_COK_MB = 4.0


def en_cok_mb(panel_degeri: float) -> float:
    """Paneldeki sınır; sunucusuz çalışmada en çok 4 MB."""
    return min(panel_degeri, SUNUCUSUZ_EN_COK_MB) if yapilandirma().sunucusuz else panel_degeri


def boyutu_denetle(icerik: bytes, en_cok_mb_: float) -> None:
    if not icerik:
        raise DosyaHatasi(422, "Dosya boş.")
    sinir = en_cok_mb(en_cok_mb_)
    if len(icerik) > sinir * 1024 * 1024:
        ek = " Daha düşük çözünürlükte tarayıp ya da PDF'i küçültüp yeniden yükle." if sinir < en_cok_mb_ else ""
        raise DosyaHatasi(413, f"Dosya en çok {sinir:g} MB olabilir.{ek}")


def ozet(icerik: bytes) -> str:
    return hashlib.sha256(icerik).hexdigest()


def kok() -> Path:
    return Path(yapilandirma().veri_klasoru)


def _blob_mu() -> bool:
    return yapilandirma().depolama == "blob"


def _blob():
    from vercel.blob import sync as blob    # yalnızca Vercel'de kurulu

    return blob


def _guvenli_ad(dosya_adi: str) -> str:
    """Kayıttaki ad yalnızca belgeler/<harf ve rakam>.<uzantı> olabilir."""
    if not re.fullmatch(rf"{BELGE_KLASORU}/[0-9a-f]{{32}}\.(pdf|jpg|png)", dosya_adi or ""):
        raise DosyaHatasi(404, "Belge bulunamadı.")
    return dosya_adi


def kaydet(icerik: bytes, uzanti: str) -> str:
    """Dosyayı rastgele adla saklar, kayıtta tutulacak adı (belgeler/<ad>) döndürür."""
    ad = f"{BELGE_KLASORU}/{secrets.token_hex(16)}{uzanti}"
    if _blob_mu():
        mime = next((m for _, m, u in IMZALAR if u == uzanti), "application/octet-stream")
        _blob().put_blob(ad, icerik, access="private", content_type=mime)
        return ad
    klasor = kok() / BELGE_KLASORU
    klasor.mkdir(parents=True, exist_ok=True)
    (kok() / ad).write_bytes(icerik)
    return ad


def oku(dosya_adi: str) -> bytes:
    """Saklanan dosyanın içeriği; yoksa DosyaHatasi(404)."""
    if _blob_mu():
        blob = _blob()
        try:
            return blob.get_blob(_guvenli_ad(dosya_adi), access="private").body
        except blob.BlobNotFoundError:
            raise DosyaHatasi(404, "Belge bulunamadı.") from None
    try:
        return yol(dosya_adi).read_bytes()
    except FileNotFoundError:
        raise DosyaHatasi(404, "Belge bulunamadı.") from None


def yol(dosya_adi: str) -> Path:
    """Yalnızca yerel depolamada: dosyanın diskteki yolu."""
    yol = (kok() / dosya_adi).resolve()
    if kok().resolve() not in yol.parents:
        raise DosyaHatasi(404, "Belge bulunamadı.")
    return yol


def ozgun_ad_temizle(ad: str | None) -> str | None:
    """Ekranda göstermek için: yol parçalarını at, uzunluğu sınırla."""
    if not ad:
        return None
    ad = ad.replace("\\", "/").rsplit("/", 1)[-1].strip()
    return ad[:200] or None
