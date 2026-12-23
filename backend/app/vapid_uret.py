"""Telefon bildirimi için VAPID anahtar çifti üretir; çıktıyı .env'e yapıştırın.

    docker compose run --rm backend python -m app.vapid_uret

Gizli anahtar yalnızca .env'de durur; değişirse cihazların bildirimi yeniden açması gerekir.
"""

import base64

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec


def _b64(veri: bytes) -> str:
    return base64.urlsafe_b64encode(veri).rstrip(b"=").decode("ascii")


def uret() -> tuple[str, str]:
    anahtar = ec.generate_private_key(ec.SECP256R1())
    gizli = anahtar.private_numbers().private_value.to_bytes(32, "big")
    acik = anahtar.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    return _b64(gizli), _b64(acik)


if __name__ == "__main__":
    gizli, acik = uret()
    print(f"VAPID_GIZLI_ANAHTAR={gizli}")
    print(f"VAPID_ACIK_ANAHTAR={acik}")
    print("VAPID_ILETISIM=mailto:staj-komisyonu@ornek.test")
