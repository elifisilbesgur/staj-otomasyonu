"""E-posta gönderimi. Sunucu bilgileri .env'den okunur (SMTP_...); koda ve git'e girmez.

SMTP_SUNUCU boşsa e-posta gitmez: geliştirmede giriş kodu terminale yazılır, üretimde hata verilir.
.test ile biten adresler uydurmadır (gerçek hayatta var olamaz); onlara hiç gönderilmez.
"""

import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr, formatdate, make_msgid, parseaddr

from app.yapilandirma import yapilandirma

ZAMAN_ASIMI_SN = 15


class EpostaHatasi(RuntimeError):
    """E-posta gönderilemedi."""


def ayarli_mi() -> bool:
    return bool(yapilandirma().smtp_sunucu)


def gonder(alici: str, konu: str, metin: str) -> bool:
    """Gönderildiyse True, bilerek gönderilmediyse (uydurma adres ya da geliştirmede ayar yok) False."""
    y = yapilandirma()
    if alici.endswith(".test"):
        return False
    if not ayarli_mi():
        if y.gelistirme:
            return False
        raise EpostaHatasi("E-posta sunucusu ayarlanmamış.")

    mesaj = EmailMessage()
    # Görünen ad, tarih ve ileti kimliği: bunlar eksik olunca okulun posta sunucusu iletiyi gereksize atabiliyor.
    ad, adres = parseaddr(y.smtp_gonderen or y.smtp_kullanici)
    mesaj["From"] = formataddr((ad or "BAÜN Staj Yönetim Sistemi", adres))
    mesaj["To"] = alici
    mesaj["Subject"] = konu
    mesaj["Date"] = formatdate(localtime=True)
    mesaj["Message-ID"] = make_msgid(domain=adres.rpartition("@")[2] or None)
    mesaj.set_content(metin)
    try:
        # 465 baştan şifrelidir; diğer kapılarda (587) bağlantı STARTTLS ile şifrelenir.
        baglam = ssl.create_default_context()
        if y.smtp_kapi == 465:
            sunucu = smtplib.SMTP_SSL(y.smtp_sunucu, y.smtp_kapi, timeout=ZAMAN_ASIMI_SN, context=baglam)
        else:
            sunucu = smtplib.SMTP(y.smtp_sunucu, y.smtp_kapi, timeout=ZAMAN_ASIMI_SN)
        with sunucu:
            if y.smtp_kapi != 465:
                sunucu.starttls(context=baglam)
            if y.smtp_kullanici:
                sunucu.login(y.smtp_kullanici, y.smtp_parola.get_secret_value())
            sunucu.send_message(mesaj)
    except (OSError, smtplib.SMTPException) as e:
        raise EpostaHatasi(type(e).__name__) from None
    return True
