# Vercel'de yayına alma

Site ve arka uç tek Vercel projesinde, **Vercel Services** ile çalışır: site `/` adresinde, arka uç `/api` altında.
Aynı adres olduğu için CORS ve çerez ayarı gerekmez. Ayarlar kökteki `vercel.json`'da, arka ucun Vercel'e özgü
varsayılanları `vercel_giris.py`'de. Docker kurulumu (`docker-compose.yml`, `yayin/YAYINA_ALMA.md`) bundan etkilenmez.

| Parça | Nerede |
|---|---|
| Site (React/Vite) ve arka uç (FastAPI) | Vercel, Hobby (ücretsiz), Frankfurt bölgesi (`fra1`) |
| Veritabanı | Neon, ücretsiz PostgreSQL, Frankfurt |
| Yüklenen belgeler | Vercel Blob, **Private** depo. Herkese açık bağlantısı yok; dosyayı yalnızca yetkili kişi arka uç üzerinden açar |
| E-posta | Gmail SMTP (uygulama şifresi) |
| Form okuma, imza/kaşe kontrolü, soru-cevap | Gemini API |

## Vercel'de farklı çalışan kısımlar

- **Yerel model yok.** Ollama Vercel'de çalışmaz. Form okuma ve imza/kaşe kontrolü Gemini ile yapılır.
  Yerel model kodu silinmedi; Docker kurulumunda `OKUMA_SAGLAYICI=yerel` ve `IMZA_KONTROLU_SAGLAYICI=yerel` ile çalışır.
  `vercel_giris.py`, yanlışlıkla `yerel` yazılsa bile Vercel'de Gemini'yi kullanır.
- **Dosya sınırı 4 MB.** Vercel'de bir isteğin gövdesi en çok 4,5 MB olabilir. Daha büyük dosyada öğrenciye
  "PDF'i küçültüp yeniden yükle" denir. Paneldeki sınır daha küçükse o geçerlidir.
- **Sürekli açık zamanlayıcı yok.** Okuma ve imza kontrolü yüklemenin içinde yapılır (yükleme birkaç saniye uzun sürer).
  Bildirimler veri değiştiren her istekten sonra gönderilir. Hatırlatmalar ve yeniden denemeler her sabah
  08.00'de (Türkiye) Vercel Cron ile çalışır (`/api/is/gunluk`).
- **Telegram web kancası.** Yoklama yerine Telegram mesajları siteye kendisi gönderir. Kanca, ilk "Telegram'ı bağla"da
  kendiliğinden kurulur. Kanca kurulunca aynı bot Mac'teki Docker kurulumunda yoklamayla çalışmaz; ikisini aynı anda
  kullanacaksan Mac için ayrı bir bot aç.
- **Form PDF'leri** Word formundan üretilir; LibreOffice gerekmez.

## Kurulum

1. **Neon:** neon.com'a GitHub ile kaydol. Proje aç, bölge **AWS Europe Central 1 (Frankfurt)**.
   "Connect" düğmesinden iki adresi kopyala: **Pooled** (havuzlu) ve **havuzsuz** (Connection pooling kapalı).
2. **Tabloları kur (bir kez).** Mac'te terminalde, `NEON_HAVUZSUZ_ADRES` yerine 1. adımdaki havuzsuz adresi,
   `BASKAN_ADRESI` yerine komisyon başkanının e-postasını yaz:
   ```sh
   cd ~/staj-son-hali && docker compose run --rm --no-deps -e DATABASE_URL='NEON_HAVUZSUZ_ADRES' -e BASKAN_EPOSTA='BASKAN_ADRESI' backend sh -c "alembic upgrade head && python -m app.baslangic_verisi"
   ```
   "Başlangıç verisi hazır." yazmalı. Başkan adresi gerçekse tanıtım için `baskan@ornek.test` uydurma başkan hesabı da açılır.
3. **Vercel:** vercel.com'a GitHub ile kaydol (Hobby). **Add New → Project**, `staj-otomasyonu` deposunu içe aktar.
   Framework Preset'e dokunma; `vercel.json` hizmetleri kendisi tanımlar.
4. **Ortam değişkenleri** (Settings → Environment Variables). `.env`'den kopyalayabilirsin; Vercel'e özgü
   ayarları `vercel_giris.py` kendisi verir.

   | Ad | Değer |
   |---|---|
   | `DATABASE_URL` | Neon'un **Pooled** adresi |
   | `JWT_GIZLI_ANAHTAR` | uzun rastgele metin (`openssl rand -hex 32`) |
   | `STAJ_SIFRELEME_ANAHTARI` | `.env`'deki değer ya da yenisi |
   | `STAJ_GEMINI_KEY` | Gemini API anahtarı |
   | `SMTP_SUNUCU`, `SMTP_KAPI`, `SMTP_KULLANICI`, `SMTP_PAROLA`, `SMTP_GONDEREN` | `.env`'deki Gmail ayarları |
   | `IZINLI_ALAN_ADLARI`, `OGRENCI_ALAN_ADLARI`, `BASKAN_EPOSTA`, `KOMISYON_UYESI_EPOSTA` | `.env`'deki değerler |
   | `TELEGRAM_BOT_ANAHTARI`, `TELEGRAM_BOT_ADI` | isteğe bağlı |
   | `CRON_SECRET` | uzun rastgele metin (`openssl rand -hex 32`); günlük görevi korur |
   | `DEMO_GIRIS_KODU` | isteğe bağlı, 6 haneli kod. Doluysa uydurma `@ornek.test` hesapları (başkan, üye, öğrenciler) bu sabit kodla girer; gerçek adresler etkilenmez. Kodu depoya yazma |

   `SITE_ADRESI` gerekmez: Vercel'in verdiği adres kullanılır. Kendi alan adını bağlarsan onu yaz.
5. **Blob:** Storage → Create → **Blob**, erişim **Private**, bölge Frankfurt. Projeye bağla
   (`BLOB_STORE_ID` kendiliğinden eklenir).
6. **Settings → Git → Production Branch:** `vercel`. Sonra **Deployments → Redeploy**.
7. Siteyi aç, başkan adresiyle giriş yap. `https://<site>/api/saglik` "çalışıyor" ve `"ortam": "uretim"` demeli.

## Güncelleme

`vercel` dalına gönderilen her değişiklik kendiliğinden yayına çıkar. Göç (yeni tablo) eklenirse 2. adımdaki
komutun yalnızca `alembic upgrade head` kısmı yeniden çalıştırılır.
