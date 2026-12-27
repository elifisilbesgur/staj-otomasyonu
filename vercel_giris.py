"""Vercel'deki arka uç giriş noktası (vercel.json'daki "api" hizmeti).

Docker kurulumu bunu kullanmaz. Burada yalnızca Vercel'e özgü varsayılanlar verilir; Vercel'in
ortam değişkenlerinde aynı ad varsa o geçerlidir. Gizli anahtarlar burada değil, Vercel'in
Environment Variables bölümündedir.
"""

import os
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parent
sys.path.insert(0, str(KOK / "backend"))

# Vercel'de değişmez: .env'den kopyalanan değerler bunları bozamaz.
ZORUNLU = {
    "SUNUCUSUZ": "1",                       # zamanlayıcı yok; okuma yüklemede, hatırlatma günlük görevde
    "DEPOLAMA": "blob",                     # belgeler Vercel Blob'un özel deposunda
    "OKUMA_ZAMANLAYICI": "0",
}
os.environ.update(ZORUNLU)
# Yerel model (Ollama) Vercel'de çalışmaz; form okuma ve imza kontrolü Gemini ile yapılır.
# Yerel model kodu durur: kendi sunucusunda (Docker) OKUMA_SAGLAYICI=yerel ile yeniden açılır.
for ad in ("OKUMA_SAGLAYICI", "IMZA_KONTROLU_SAGLAYICI", "YAPAY_ZEKA_SAGLAYICI"):
    if os.environ.get(ad, "yerel") in ("yerel", ""):
        os.environ[ad] = "gemini"
if os.environ["OKUMA_SAGLAYICI"] == "gemini" and "gemini" not in os.environ.get("OKUMA_MODELI", "gemini"):
    os.environ.pop("OKUMA_MODELI")          # yerel modelin adı Gemini'ye gönderilmesin

_uretim_adresi = os.environ.get("VERCEL_PROJECT_PRODUCTION_URL")
VARSAYILANLAR = {
    "ORTAM": "uretim",
    "OKUMA_BEKLEME_SN": "4",
    "KAYNAK_BELGELER_KLASORU": str(KOK / "docs"),
    "BOS_FORMLAR_KLASORU": str(KOK / "bos_formlar"),
    "ORNEK_FORMLAR_KLASORU": str(KOK / "ornek_formlar"),
    "VERI_KLASORU": "/tmp/veri",
    **({"SITE_ADRESI": f"https://{_uretim_adresi}"} if _uretim_adresi else {}),
}
for ad, deger in VARSAYILANLAR.items():
    os.environ.setdefault(ad, deger)

from app.main import app  # noqa: E402,F401
