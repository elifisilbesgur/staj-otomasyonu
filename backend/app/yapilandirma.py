"""Ortam değişkenleri (.env) buradan okunur. Gizli bilgi koda yazılmaz."""

from datetime import date
from functools import lru_cache

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Yapilandirma(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    ortam: str = "gelistirme"
    database_url: str = "postgresql+psycopg://staj:staj@localhost:5433/staj"
    # Anahtarlar SecretStr: yazdırılınca ya da günlüğe düşünce '**********' görünür.
    staj_claude_key: SecretStr = SecretStr("")
    staj_gemini_key: SecretStr = SecretStr("")
    # TC kimlik no ve IBAN'ı veritabanında şifreleyen anahtar (app.sifreleme)
    staj_sifreleme_anahtari: SecretStr = SecretStr("")
    # Okuma sağlayıcısı: yerel (kurumun sunucusundaki model), gemini, claude ya da sahte
    okuma_saglayici: str = "gemini"
    okuma_modeli: str = "gemini-3.5-flash-lite"
    # Boşsa modelin varsayılanı kullanılır (minimal, low, medium, high)
    okuma_dusunme_seviyesi: str = ""
    # Görüntü çözünürlüğü: low, medium, high, ultra_high (PDF'te en çok high); boşsa model varsayılanı
    okuma_cozunurlugu: str = "high"
    # Bedava katmanın dakikalık sınırı için iki okuma arasında beklenecek süre (saniye)
    okuma_bekleme_sn: float = 15.0
    # Arka plan okuma: zamanlayıcı açık mı (testlerde kapalı), kuyruğa kaç saniyede bir bakılır,
    # "okuma bekliyor" belgesi kaç dakika sonra yeniden denenir
    okuma_zamanlayici: bool = True
    okuma_kuyruk_aralik_sn: int = 60
    okuma_yeniden_deneme_dk: int = 10
    # Soru-cevap ve imza/kaşe kontrolünün yapay zekâsı: claude, gemini ya da boş (kapalı, iş elle yapılır).
    # Model boşsa claude için claude-opus-5-6, gemini için OKUMA_MODELI.
    yapay_zeka_saglayici: str = ""
    yapay_zeka_modeli: str = ""
    # İmza ve kaşe kontrolü: yerel (önerilen; belge dışarı çıkmaz), claude, gemini ya da boş (kapalı)
    imza_kontrolu_saglayici: str = ""
    # Yerel görsel dil modeli (Ollama): form okumada OKUMA_SAGLAYICI=yerel, imza kontrolünde IMZA_KONTROLU_SAGLAYICI=yerel
    yerel_model_adresi: str = "http://ollama:11434"
    # Düşünmeyen (instruct) sürüm: düşünen sürüm cevaptan önce dakikalarca düşünüp süreyi aşıyor.
    yerel_model: str = "qwen3-vl:8b-instruct"
    # Bağlam boyutu (num_ctx): 4096'da form resmi ve alan listesi sığmıyor.
    yerel_baglam: int = 8192
    # Tek isteğin en uzun süresi; ekran kartı olmayan makinede bir form dakikalar sürebilir.
    yerel_zaman_asimi_sn: float = 900.0
    # Form okumada bir istekte sorulan en çok alan; çok alan bir seferde sorulunca küçük model "okunamadı" diyor.
    yerel_alan_grubu: int = 8
    # Soru-cevapta yapay zekâya kaynak olarak verilen belgelerin klasörü (güncel_ayarlar.md)
    kaynak_belgeler_klasoru: str = "../docs"
    ornek_formlar_klasoru: str = "../ornek_formlar"
    bos_formlar_klasoru: str = "../bos_formlar"
    jwt_gizli_anahtar: str
    izinli_alan_adlari: str = "ornek.test"
    # Bu alan adlarından gelen kayıtsız kişinin hesabı, kod doğrulanınca öğrenci olarak açılır.
    ogrenci_alan_adlari: str = "ogr.balikesir.edu.tr,ornek.test"
    # Bu alan adlarında adresin @ öncesi öğrenci numarasıdır; üyelikte yazılan numarayla karşılaştırılır.
    numarali_alan_adlari: str = "ogr.balikesir.edu.tr"
    # Sitenin tarayıcıdaki adresi (Microsoft girişten sonra buraya döner)
    site_adresi: str = "http://localhost:5173"
    # E-posta sunucusu; boşsa e-posta gitmez, geliştirmede kod terminale yazılır (app.eposta)
    smtp_sunucu: str = ""
    smtp_kapi: int = 587
    smtp_kullanici: str = ""
    smtp_parola: SecretStr = SecretStr("")
    smtp_gonderen: str = ""
    # Telegram bildirimi: BotFather'ın verdiği anahtar ve botun kullanıcı adı (@ olmadan). Boşsa kanal kapalı.
    telegram_bot_anahtari: SecretStr = SecretStr("")
    telegram_bot_adi: str = ""
    # Telefon (PWA) bildirimi: VAPID anahtar çifti (python -m app.vapid_uret) ve iletişim adresi (mailto:...)
    vapid_gizli_anahtar: SecretStr = SecretStr("")
    vapid_acik_anahtar: str = ""
    vapid_iletisim: str = ""
    # Komisyonun Teams kanalı: Workflows'taki "webhook isteği alındığında kanala gönder" akışının adresi
    teams_webhook_adresi: SecretStr = SecretStr("")
    # Microsoft (Teams) ile giriş; üçü de doluysa açılır (app.microsoft_giris)
    microsoft_kiraci_id: str = ""
    microsoft_istemci_id: str = ""
    microsoft_istemci_sirri: SecretStr = SecretStr("")
    # Komisyon başkanı ve komisyon üyesi
    baskan_eposta: str = "baskan@ornek.test"
    komisyon_uyesi_eposta: str = "uye@ornek.test"
    sahte_bugun: date | None = None
    veri_klasoru: str = "../veri"
    # Yüklenen belgelerin yeri: yerel (veri_klasoru altında disk) ya da blob (Vercel Blob, özel depo)
    depolama: str = "yerel"
    # Sunucusuz çalışma (Vercel): sürekli açık zamanlayıcı yok; okuma yüklemenin içinde yapılır,
    # bildirimler istekten sonra gönderilir, hatırlatmalar günlük görevle (cron) gider, Telegram web kancası kullanır.
    sunucusuz: bool = False
    # Vercel Cron'un günlük göreve gönderdiği gizli anahtar (Vercel'deki CRON_SECRET)
    cron_secret: SecretStr = SecretStr("")
    # Yalnızca uçtan uca testlerde (e2e/): giriş kodu hep bu olur. Üretimde yok sayılır.
    e2e_giris_kodu: str = ""
    # Tanıtım (demo): doluysa yalnızca uydurma @ornek.test hesapları bu sabit kodla girer, onlara e-posta gitmez.
    # Gerçek adresler bundan etkilenmez. Boşsa kapalı.
    demo_giris_kodu: SecretStr = SecretStr("")

    @field_validator("sahte_bugun", mode="before")
    @classmethod
    def _bos_ise_yok(cls, v):
        return None if v in ("", None) else v

    @property
    def gelistirme(self) -> bool:
        return self.ortam == "gelistirme"

    @property
    def alan_adlari(self) -> set[str]:
        return _kume(self.izinli_alan_adlari) | ({DEMO_ALAN_ADI} if self.demo_acik else set())

    @property
    def demo_acik(self) -> bool:
        return bool(self.demo_giris_kodu.get_secret_value())

    def demo_hesabi_mi(self, eposta: str) -> bool:
        return self.demo_acik and eposta.lower().endswith("@" + DEMO_ALAN_ADI)

    @property
    def ogrenci_alan_adlari_kumesi(self) -> set[str]:
        return _kume(self.ogrenci_alan_adlari) & self.alan_adlari

    @property
    def numarali_alan_adlari_kumesi(self) -> set[str]:
        return _kume(self.numarali_alan_adlari)

    @property
    def microsoft_acik(self) -> bool:
        return bool(self.microsoft_kiraci_id and self.microsoft_istemci_id
                    and self.microsoft_istemci_sirri.get_secret_value())


DEMO_ALAN_ADI = "ornek.test"       # uydurma hesapların alan adı (baslangic_verisi)


def _kume(metin: str) -> set[str]:
    return {a.strip().lower() for a in metin.split(",") if a.strip()}


@lru_cache
def yapilandirma() -> Yapilandirma:
    return Yapilandirma()
