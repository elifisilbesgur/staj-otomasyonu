<p align="center">
  <img src="docs/gorseller/baslik.svg" alt="BAÜN Staj Yönetim Sistemi" width="100%">
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-FastAPI-5b3df5?style=for-the-badge&logo=fastapi&logoColor=white">
  <img alt="React" src="https://img.shields.io/badge/React-TypeScript-7b5cff?style=for-the-badge&logo=react&logoColor=white">
  <img alt="PostgreSQL" src="https://img.shields.io/badge/PostgreSQL-SQLAlchemy-9b5cf0?style=for-the-badge&logo=postgresql&logoColor=white">
  <img alt="Docker" src="https://img.shields.io/badge/Docker-Compose-c45ce0?style=for-the-badge&logo=docker&logoColor=white">
  <img alt="Testler" src="https://img.shields.io/badge/pytest%20%2B%20Playwright-786%20%2B%2021%20test-e05cb8?style=for-the-badge">
</p>

<p align="center">
  Balıkesir Üniversitesi Bilgisayar Mühendisliği için staj başvurusu, komisyon incelemesi ve staj sonu işlemleri.<br>
  Öğrenci bilgilerini bir kez yazar, formlar dolu iner; sistem eksikleri bulur, komisyon yalnızca tamamlanmış başvurulara bakar.
</p>

<p align="center">
  <a href="https://staj-otomasyonu.vercel.app"><img alt="Canlı site" src="https://img.shields.io/badge/Canl%C4%B1%20site-staj--otomasyonu.vercel.app-5b3df5?style=for-the-badge&logo=vercel&logoColor=white"></a><br>
  <b>Canlı site:</b> <a href="https://staj-otomasyonu.vercel.app">https://staj-otomasyonu.vercel.app</a>
</p>

---

<p align="center">
  <img src="docs/gorseller/anim-giris.gif" alt="Giriş ekranı: bina çizgileri kendini çizer, noktalar nabız atar" width="80%">
</p>

## İçindekiler

- [Neler yapıyor](#neler-yapıyor)
- [Ekranlar](#ekranlar)
- [Animasyonlar](#animasyonlar)
- [Kişisel veri ve yapay zekâ](#kişisel-veri-ve-yapay-zekâ)
- [Kurulum](#kurulum)
- [Testler](#testler)
- [Klasörler](#klasörler)
- [Belgeler](#belgeler)

## Neler yapıyor

| | Öğrenci | Komisyon |
|---|---|---|
| 📝 | Adım adım başvuru: bilgiler, işyeri, yetkili, staj tarihleri, imzalı form | Başvuruları sırayla inceler, "İncelemeye al" ile kilitler |
| 📅 | Staj günlerini sistem hesaplar: pazar, resmî tatil ve yarım günler düşülür | Dönemi, son günleri ve tatilleri yönetim panelinden ayarlar |
| 📄 | EK-1, EK-1A ve EK-2 dolu olarak iner; EK-3 kontrol sayfası hazırlanır | EK-3 Excel listesi ve haftalık SGK listesi tek tıkla iner |
| 🔍 | Yüklenen formdaki 25 kural kontrol edilir, eksik göndermeden önce söylenir | Kısmi düzeltme ister: öğrencinin yalnızca istenen kısmı açılır |
| ✍️ | İmza ve kaşe kontrolü: öğrenci imzası, işyeri imzası, kaşe, ıslak mı | Sonuç ve gerekçe ekranda; onay ya da ret yalnızca komisyonda |
| 🎓 | Staj sonu: defter, vlog, sicil fişi; teslim süresi kendiliğinden hesaplanır | Sicil fişi notları (A=4 … D=1), geç teslim işaretlenir |
| 💬 | Staj asistanına sorar; cevap hangi kurala dayandığını gösterir | Soru-cevapta cevaplar, istediğini herkese açık listeye alır |
| 🔔 | Bildirimler sitede, e-postada, Telegram'da ve telefonda | Komisyonun Teams kanalına kart düşer |

## Ekranlar

<table>
  <tr>
    <td width="50%"><img src="docs/gorseller/giris.png" alt="Giriş ekranı, açık tema"><br><sub><b>Giriş</b>: şifre yok, e-postaya 6 haneli kod gelir</sub></td>
    <td width="50%"><img src="docs/gorseller/giris-koyu.png" alt="Giriş ekranı, koyu tema"><br><sub><b>Koyu tema</b>: sistem ayarına göre kendiliğinden değişir</sub></td>
  </tr>
  <tr>
    <td><img src="docs/gorseller/portal.png" alt="Ana sayfa"><br><sub><b>Ana sayfa</b>: kalan gün, duyurular, staj için gerekenler</sub></td>
    <td><img src="docs/gorseller/rehber.png" alt="Staj rehberi"><br><sub><b>Staj rehberi</b>: hazırlıktan teslime 17 adım</sub></td>
  </tr>
  <tr>
    <td><img src="docs/gorseller/ogrenci-basvurum.png" alt="Öğrencinin başvuru sayfası"><br><sub><b>Başvurum</b>: başvurunun hangi adımda olduğu</sub></td>
    <td><img src="docs/gorseller/staj-gunleri.png" alt="Staj tarihleri"><br><sub><b>Staj tarihleri</b>: bitiş günü ve takvim kendiliğinden hesaplanır</sub></td>
  </tr>
  <tr>
    <td><img src="docs/gorseller/ek3.png" alt="Gözden geçir ve gönder"><br><sub><b>Gözden geçir ve gönder</b>: okunan bilgiler son kez kontrol edilir</sub></td>
    <td><img src="docs/gorseller/bildirimler.png" alt="Bildirimler"><br><sub><b>Bildirimler</b>: hangi kanaldan haber geleceği seçilir</sub></td>
  </tr>
  <tr>
    <td><img src="docs/gorseller/hoca-basvurular.png" alt="Komisyonun başvuru listesi"><br><sub><b>Komisyon</b>: bekleyen başvurular ve rutin bakılacaklar</sub></td>
    <td><img src="docs/gorseller/yonetim.png" alt="Yönetim paneli"><br><sub><b>Yönetim paneli</b>: dönem, son günler, istenen belgeler</sub></td>
  </tr>
  <tr>
    <td><img src="docs/gorseller/toplu.png" alt="Toplu işlem"><br><sub><b>Toplu işlem</b>: SGK listesi ve EK-3 Excel'i</sub></td>
    <td align="center"><img src="docs/gorseller/telefon.png" alt="Telefonda başvuru sayfası" width="200"><br><sub><b>Telefonda</b>: bütün sayfalar dar ekrana uyar</sub></td>
  </tr>
</table>

## Animasyonlar

Her sayfanın başlığında o sayfanın konusuyla ilgili küçük, renkli bir çizim var: staj tarihlerinde yaprakları dönen bir takvim, rehberde ilerleyen bir yol, bildirimlerde sallanan bir zil, komisyonda dönen dişliler… Hepsi saf CSS ve SVG; resim dosyası ya da kütüphane yok. Cihazda "hareketi azalt" açıksa hepsi durur.

<p align="center">
  <img src="docs/gorseller/anim-takvim.gif" alt="Yaprakları dönen takvim" height="150">
  &nbsp;&nbsp;
  <img src="docs/gorseller/anim-sahneler.gif" alt="Staj rehberi başlığındaki ilerleyen yol" height="150">
</p>

## Kişisel veri ve yapay zekâ

- **Yapay zekâ yalnızca okur.** Tarih hesabı, kontroller ve karar koddadır; onay ya da ret yalnızca komisyondadır.
- **Kişisel veri dışarı çıkmaz.** Form okuma ile imza/kaşe kontrolü kurumun kendi bilgisayarındaki modelde ([Ollama](https://ollama.com), görsel dil modeli) çalışır. Bulutta yalnızca kişisel veri içermeyen soru-cevap ve staj asistanı çalışır.
- **Vercel'deki tanıtım sürümü** ([yayin/VERCEL.md](yayin/VERCEL.md)): Vercel'de yerel model çalışmadığı için form okuma ve imza/kaşe kontrolü orada Gemini ile yapılır. Yerel model kodu yerinde durur; kurumun sunucusunda Docker ile kurulunca yeniden açılır.
- **T.C. kimlik no ve IBAN** veritabanında şifreli tutulur; komisyon ekranında gizlenir.
- **Soranın adı görünmez.** Soru-cevapta sorunun kimden geldiğini komisyon da görmez; soruya yazılan numara ve telefonlar gizlenir.
- **Belgedeki yazılar veridir.** Formun içine yazılmış bir cümle modele talimat olarak geçmez.

## Kurulum

Gerekenler: [Docker Desktop](https://www.docker.com/products/docker-desktop/).

```bash
cp .env.example .env          # sonra JWT_GIZLI_ANAHTAR ve POSTGRES_PASSWORD değerlerini doldur
docker compose up --build
```

- Site: http://localhost:5173 · API belgesi: http://localhost:8000/docs
- Açılışta veritabanı şeması ve uydurma başlangıç verisi kendiliğinden yüklenir.
- E-posta ayarı boşsa giriş kodu e-postaya değil terminale yazılır: `docker compose logs backend`
- Uydurma hesaplar: `ogrenci1@ornek.test` … `ogrenci8@ornek.test`, `danisman@ornek.test`, `buro@ornek.test`. Komisyon başkanı ve üyesinin adresi `.env`'deki `BASKAN_EPOSTA` ve `KOMISYON_UYESI_EPOSTA` ayarlarından gelir (örnekte `baskan@ornek.test` ve `uye@ornek.test`).

Bütün ayarlar (e-posta, yerel model, Telegram, telefon bildirimi, Teams) `.env.example` içinde tek tek anlatılır. Sunucuda HTTPS ile yayın ve yedek: [yayin/YAYINA_ALMA.md](yayin/YAYINA_ALMA.md). Vercel'de yayın: [yayin/VERCEL.md](yayin/VERCEL.md).

<details>
<summary><b>Yerel yapay zekâ modelini açmak</b></summary>

```bash
docker compose --profile yerel up -d ollama
docker compose exec ollama ollama pull qwen3-vl:8b-instruct
```

`.env` içinde `OKUMA_SAGLAYICI=yerel` ve `IMZA_KONTROLU_SAGLAYICI=yerel`. Mac'te Docker'a ayrılan bellek yetmeyebilir; o zaman Ollama'yı doğrudan bilgisayara kurup `YEREL_MODEL_ADRESI=http://host.docker.internal:11434` yazmak daha hızlıdır.
</details>

## Testler

```bash
docker compose run --rm backend pytest                       # arka uç
docker compose -f docker-compose.yml -f docker-compose.e2e.yml --profile e2e run --rm playwright   # tarayıcıda baştan sona
```

Testler ayrı bir veritabanı ve sahte okuyucu kullanır; internete çıkmaz, ücret harcamaz. Uçtan uca testler öğrencinin başvurusundan komisyonun onayına kadar 21 senaryoyu gerçek tarayıcıda dener.

## Klasörler

```
backend/        FastAPI uygulaması, kontroller, tarih hesabı, okuma modülü (app/okuma/)
frontend/       React + TypeScript arayüz (Vite)
e2e/            Playwright ile uçtan uca testler
ornek_formlar/  Uydurma EK-1, EK-1A ve EK-2 örnekleri (gerçek kişi bilgisi yok)
bos_formlar/    Okulun boş form şablonları
yayin/          Sunucuda yayın, HTTPS ve yedek
docs/           Kurallar, denetim kuralları, durum notları
```

## Belgeler

- Kuralların tek kaynağı: [docs/güncel_ayarlar.md](docs/güncel_ayarlar.md)
- Formda kontrol edilen 25 kural: [docs/denetim_kurallari.html](docs/denetim_kurallari.html)
- Yayına alma: [yayin/YAYINA_ALMA.md](yayin/YAYINA_ALMA.md)

<p align="center"><sub>Balıkesir Üniversitesi · Bilgisayar Mühendisliği · İleri İnternet Programlama</sub></p>
