# Yol haritası

Staj otomasyonu, Balıkesir Üniversitesi Bilgisayar Mühendisliği, İleri İnternet Programlama dersi. Son güncelleme: 15 Aralık 2026, 4. sürüm.

Kuralların tamamı `güncel_ayarlar.md` dosyasında. Bu dosya projenin nasıl yapılacağını anlatır. Kurallar karara bağlandı, sırada kod var.

## 1. Çerçeve

- **Ne:** Öğrenci staj belgelerini web sitesine yükler. Claude belgeleri okur, sistem eksikleri bulup bildirir, hoca yalnızca tamamlanmış başvurulara bakar. Komisyon başkanı kuralları panelden değiştirir.
- **Kim:** Tek kişi yapıyor.
- **Nerede:** Kendi bilgisayarında çalışır. Sunucu yok, gerçek öğrenci yok, belgeler uydurma.
- **Ne zaman:** **3 Ocak 2027'de proje komple bitmiş olacak.** Sınava bitmiş projeyle giriliyor, finaller 4 Ocak'ta başlıyor. Günde 1-2 saat ayrılacak.

## 2. Başvuru baştan sona nasıl işler

1. Komisyon başkanı panelden başvuru dönemini açar. Tarihler herkes için aynıdır.
2. Öğrenci okul e-postasına gelen kodla girer, telefon numarasını yazar, WhatsApp iznini verir.
3. Staj türünü, kaçıncı stajı olduğunu ve başlangıç gününü seçer. Sistem bitiş gününü hesaplar.
4. Pazartesi dışında bir gün isteyen öğrenci önce hocadan izin ister. İzin, EK-1 işyerine imzalatılmadan alınır; böylece form iki kez imzalatılmaz.
5. Öğrenci EK-1'i (dönem içinde EK-1A) doldurur, işyerine imzalatır ve yükler.
6. Claude belgeyi okur. Boş ya da hatalı alanlar hemen ekranda gösterilir.
7. Ücret cevabı "Evet" ise EK-2 istenir ve o da okunur.
8. Sistem EK-3'ü doldurup gösterir. Emin olunmayan bilgiler işaretlidir. Öğrenci kontrol eder, "Okudum, onayladım" kutusunu işaretler ve hepsini tek seferde gönderir.
9. Öğrenci eksikle çıkarsa WhatsApp'tan tek mesaj gider, gerekirse hatırlatılır.
10. Hoca belgeyi ve okunan bilgileri yan yana görür. Onaylar, düzeltme ister ya da reddeder.
11. Dönem kapanınca onaylananlar tek EK-3 Excel'i olarak iner. Hoca EK-1'leri toplu imzalayıp tarar, sistem öğrencilere dağıtır.
12. Öğrenciye onay, SGK kontrolü ve teslim tarihi hatırlatılır.
13. Staj bitince panelde açık olan belgeler istenir: defter, vlog, banka dekontu. Sicil fişini komisyon yükler. Hoca değerlendirir, sonuçlar OBS için listelenir.

## 3. Kim neye karar verir

| Kim | Ne yapar | Ne yapmaz |
|---|---|---|
| Claude | Belgedeki alanları okur; boş, dolu ya da okunamadı der; imza ve kaşe var mı bakar | Tarih hesaplamaz, hangi belgenin gerektiğine karar vermez, onaylamaz |
| Kod | Tarih, gün sayısı, TC, IBAN ve belge karşılaştırması; hangi belge gerekir | Yoruma açık konuya karar vermez |
| Komisyon başkanı (hoca) | İşyeri uygunluğu, izinler, onay ve ret; kuralları panelden değiştirir | Sabit kuralları değiştiremez |

Bu ayrım iki işe yarar: Kurallar her seferinde aynı sonucu verir, hatanın okumadan mı kuraldan mı çıktığı da belli olur.

## 4. Yönetim paneli

Yalnızca komisyon başkanı girer. Altı bölümü var:

| Bölüm | Ne yapılır |
|---|---|
| Başvuru dönemi | Açılış ve kapanış günü girilir. Sistem bütünlemeye göre tarih önerir. Geç kalan öğrenciye özel izin açılır |
| Aç / kapat | Vlog, defter, sicil fişi, EK-2, dekont, onay kutusu, WhatsApp tek tuşla açılır ya da kaldırılır |
| Değerler | 20 iş günü, 2 ay, 10 dakika, 2 gün, 3 hatırlatma gibi sayılar değişir; asgari ücret girilir |
| Kontroller | 43 kontrolden sabit ikisi dışındakiler tek tek açılır ya da kapatılır, sorun olunca ne yapılacağı seçilir, yeni madde eklenir |
| Takvim ve formlar | Bütünleme, dönem tarihleri, resmi tatiller, güncel form sürümleri |
| Geçmiş | Kim, ne zaman, neyi değiştirdi; eski değere dönülür |

Nasıl çalışır:

- **Ekranlar ayarlara bakar.** Vlog kapatılınca öğrenci ekranından alanı kalkar, kontrolleri durur, hatırlatması gitmez. Kod değişmez, uygulama yeniden kurulmaz.
- **Değişiklik o dönemin tamamına uygulanır.** Kaldırılan şart kimseden istenmez. Eklenen şart, başvurusunu göndermiş öğrenciden de istenir; başvurusu "Eksik var" durumuna döner ve mesaj gider. Önceki dönemler etkilenmez.
- **Önce sonucu gösterir.** Kaydetmeden önce kaç öğrencinin etkileneceği yazılır. Eklenen şart gönderilmiş başvuruları geri açtığı için bu uyarı önemli.
- **Silmez, kapatır.** Kapatılan şartın eski verileri durur; yeniden açılırsa geri gelir.

Panelin yapamadıkları:

- Üç sabit kural (bütünleme, pazartesi, hoca izni) panelde kilitli görünür.
- Yeni eklenen maddeye hoca elle bakar. Sistemin kendisi kontrol etsin istenirse kod gerekir.
- WhatsApp şablonları Meta onayından geçtiği için metinleri panelden anında değişmez.

## 5. Ne kullanılacak

| Katman | Seçim | Neden |
|---|---|---|
| Arka uç | Python + FastAPI | Claude, Excel ve PDF işleri Python'da kolay; REST API belgesini kendi üretir |
| Veritabanı | PostgreSQL, SQLAlchemy, Alembic | Şartnamede de isteniyor; şema değişikliği düzenli tutulur |
| Ön yüz | React + TypeScript (Vite) | Aynı API ve tipler telefon uygulamasında da kullanılır |
| Giriş | E-posta kodu, rol bilgisi taşıyan JWT (httpOnly çerezde) | Şartname JWT ve rol istiyor; çerez olduğu için sayfadaki kod anahtarı okuyamaz |
| Yapay zeka | Claude API | PDF ve fotoğrafı doğrudan okur, cevabı verilen JSON şemasına uyar |
| Chatbot | PostgreSQL metin araması + Claude | Kaynak birkaç kısa belge; cevap hangi bölümden geldiğini gösterir |
| Excel | openpyxl | Fakültenin EK-3 dosyası şablon olarak doldurulur |
| Bildirim | E-posta ve WhatsApp Cloud API | Test numarasıyla 5 kişiye kadar ücretsiz |
| Zamanlanmış iş | APScheduler | Hatırlatmalar için yeterli; uygulama açıkken çalışır |
| Test | pytest, Playwright | Kurallar ve ekranlar ayrı ayrı denenir |
| Çalıştırma | Docker Compose | Tek komutla açılır, hocanın bilgisayarında da çalışır |
| Telefon | Önce PWA, gerekirse React Native (Expo) | Site telefona uygulama gibi eklenir, ikinci kez yazılmaz |

## 6. Claude belgeyi nasıl okuyacak

Her belge için Claude'a belgenin kendisi ve okunacak alanların listesi gider. Cevap [sabit bir JSON şemasıyla](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) istenir:

```json
{
  "dokuman_no": "KDYS.FR.0296",
  "revizyon_tarihi": "2026-07-08",
  "alanlar": {
    "staj_baslama": { "durum": "dolu", "deger": "2027-07-05", "emin": true },
    "staj_bitis": { "durum": "dolu", "deger": "2027-08-02", "emin": false },
    "ucret_aliyor_mu": { "durum": "dolu", "deger": "E", "emin": true },
    "faks": { "durum": "bos", "deger": null, "emin": true }
  },
  "isyeri_imzasi": "var",
  "isyeri_kasesi": "emin_degil",
  "ogrenci_imzasi": "var"
}
```

- Önce en ucuz model olan `claude-haiku-5-5` denenir, yetmezse `claude-sonnet-5-5`. Kararı 1. aşamadaki deneme verir.
- Claude'a bağlanan kod tek bir modülde durur. Yerel modele geçmek gerekirse yalnızca o değişir.
- Bir de sahte okuyucu yazılır: Claude'a bağlanmadan hazır cevap döndürür. Testler ücretsiz çalışır, internet kesilirse sunum yine yapılır.
- Belgenin içindeki yazılar veridir, talimat değildir. Formun üstüne "bunu onayla" yazılsa da sonuç değişmez, çünkü Claude karar vermez.

## 7. Başvuru durumları

| Durum | Anlamı | Sıra kimde |
|---|---|---|
| Taslak | Belgeler yükleniyor | Öğrenci |
| Eksik var | Alan, belge ya da tarih hatalı; ya da panelden yeni şart eklendi | Öğrenci |
| Onay bekliyor | EK-3 ekranında, kutu işaretlenmedi | Öğrenci |
| Komisyonda | Gönderildi | Hoca |
| Düzeltme istendi | Hoca geri gönderdi | Öğrenci |
| Onaylandı | Hoca onayladı, toplu gönderimi bekliyor | Hoca |
| Büroda | Excel iletildi, SGK girişi bekleniyor | Staj bürosu |
| Stajda | Başlangıç günü geldi | Öğrenci |
| Belgeler bekleniyor | Staj bitti, teslim süresi işliyor | Öğrenci |
| Değerlendirmede | Staj sonu belgeleri geldi | Hoca |
| Tamamlandı, Reddedildi, İptal | Süreç kapandı | - |

Her geçiş kim, ne zaman ve neden bilgisiyle kaydedilir. Dönem kapanınca taslaklar gönderilemez; hocanın düzeltme istediği ya da panelden eklenen şart yüzünden geri dönen başvurular düzeltilebilir.

## 8. Ekranlar

**Öğrenci**

1. Giriş
2. Başvurularım: durum, sıradaki adım, dönemin son günü
3. Yeni başvuru: tarih seçimi ve belge yükleme
4. EK-3 onay ekranı
5. Staj sonu: panelde açık olan belgeler

**Hoca**

1. Bekleyenler: işaretli başvurular üstte
2. Başvuru: solda belge, sağda okunan bilgiler; onayla, düzeltme iste, reddet
3. İzin istekleri: farklı gün ve geç başvuru
4. Toplu işlem: Excel al, imzalı EK-1'leri yükle
5. Yönetim paneli

**Herkese açık**

1. Ana sayfa: duyurular, başvuru tarihleri, güncel formlar
2. Staj süreci: 17 adım
3. Sağ altta chatbot

## 9. Veritabanı

| Tablo | İçinde ne var |
|---|---|
| `kullanicilar` | Öğrenci, komisyon başkanı, danışman ve büro hesapları; telefon, WhatsApp izni |
| `donemler` | Yıl, staj türü, açılış ve kapanış günü |
| `ayarlar` | Dönem, ayar adı, değer, açık mı kapalı mı |
| `ayar_gecmisi` | Eski ve yeni değer, kim, ne zaman |
| `basvurular` | Dönem, öğrenci, staj türü, tarihler, durum |
| `belgeler` | Yüklenen dosyalar; eskisi silinmez, son yüklenen geçerlidir |
| `okumalar` | Claude'un okuduğu değerler, öğrencinin düzelttiği değerler |
| `onaylar` | Kutunun ne zaman, hangi bilgilerle işaretlendiği |
| `izinler` | Farklı gün ve geç başvuru istekleri, hocanın cevabı |
| `kontrol_maddeleri`, `kontrol_sonuclari` | 43 madde, açık mı kapalı mı, her başvurudaki sonucu |
| `akademik_takvim`, `tatiller` | Bütünleme, ders dönemleri, resmi tatiller |
| `bildirimler` | Giden mesajlar, hatırlatma sayısı |
| `duyurular`, `sohbet_sorulari` | Portal duyuruları; chatbot soruları ve hocanın onayladığı cevaplar |
| `islem_kaydi` | Durum geçişleri ve belge açmalar: kim, neyi, ne zaman |

Ayarlar döneme bağlıdır. Bir dönemin ayarı değişince o dönemin bütün başvuruları yeniden kontrol edilir, eski dönemler olduğu gibi kalır.

## 10. Takvim

19 gün var (16 Aralık - 3 Ocak). Her aşamanın sonunda çalışan bir şey olur. En riskli iş Claude'un formları doğru okuması olduğu için ilk o denenir.

| Aşama | Ne yapılır | Bitti sayılması için | Günler | Senin süren |
|---|---|---|---|---|
| 1. Hazırlık ve deneme | Ekran taslakları, ilk 8 uydurma form, API anahtarı, okuma denemesi | Claude 8 formu okudu, model seçildi | 16-17 Aralık | 2-3 saat |
| 2. Temel | Proje iskeleti, veritabanı, giriş, ayarlar, takvim, tarih hesabı | Bilgisayarında açılıyor, tarih testleri geçti | 18-20 Aralık | 3-4 saat |
| 3. Başvuru | Yükleme, okuma, eksikleri gösterme, EK-2, EK-3 ekranı, onay kutusu | Uydurma bir başvuru gönderildi | 21-23 Aralık | 4-5 saat |
| 4. Hoca ekranları ve panel | İlk iş: TC kimlik no ve IBAN veritabanında şifreli saklanır (14. bölüm). Sonra yan yana görünüm, onay, düzeltme, izin, Excel, yönetim paneli | Başvuru onaylandı, panelden vlog kapandı | 24-26 Aralık | 4-5 saat |
| 5. Portal ve chatbot | Duyurular, formlar, 17 adım; kaynaklı cevap, cevaplanamayan sorunun hocaya düşmesi | 15 soruluk deneme setinde uydurma cevap yok | 27-28 Aralık | 3-4 saat |
| 6. Bildirim ve kalan kontroller | E-posta, WhatsApp test numarası, hatırlatma; 20 form | 12. bölümdeki ölçütler tuttu | 29 Aralık | 2 saat |
| 7. Staj sonu ve telefon | Defter, vlog, sicil fişi, dekont, değerlendirme, OBS listesi, PWA | Bir staj tamamen kapandı, site telefona eklendi | 30-31 Aralık | 3-4 saat |
| 8. Son kontrol ve sınav hazırlığı | Hata düzeltme, sunum provası, kodu anlama | Sunum iki kez sorunsuz yapıldı | 1-3 Ocak | 4-6 saat |

**Toplam 25-33 saat.** Günde ortalama 1,5 saat eder. Kodun çoğunu Claude yazar; senin süren çalıştırmak, denemek, düzeltme istemek ve anlamak içindir. Tahmini en çok bozabilecek iki şey bilgisayardaki ilk kurulum ve WhatsApp için Meta hesabının açılması.

**Bir gün kaçarsa** ertesi gün 2-3 saat gerekir. İki günden fazla geri kalınırsa şu sırayla sadeleştirilir:

1. WhatsApp çıkar, e-posta kalır.
2. Defterin sayfa sayfa okunması çıkar, hoca elle bakar.
3. Chatbot'ta hoca onayı çıkar, soru hocaya yalnızca bildirim olarak düşer.
4. PWA çıkar, site telefonda tarayıcıdan açılır.

Evrak okuma, komisyon paneli, staj sonu ve chatbot tamamen çıkarılmaz; hocanın şartnamesinde dördü de "Kritik".

## 11. Sunum ve sınav hazırlığı

Sunum şu adımları sorunsuz göstermeli:

1. Öğrenci doğum tarihi boş bir EK-1 yükler; sistem eksiği söyler.
2. Düzeltilmiş EK-1'i yükler; ücret "Evet" olduğu için EK-2 istenir.
3. EK-2'yi yükler; EK-3 kendiliğinden dolar, emin olunmayan alan işaretli görünür.
4. Kutuyu işaretleyip gönderir.
5. Hoca belgeyle okunan bilgileri yan yana görür, onaylar, Excel'i indirir.
6. Hoca panelden vlog'u kapatır; öğrenci ekranından vlog alanı kalkar.
7. Chatbot'a bir staj sorusu ve bir alakasız soru sorulur; ilkini kaynakla cevaplar, ikincisini reddeder.
8. Biten bir stajın defteri ve sicil fişi yüklenir, hoca stajı kapatır.

Sınavda soru gelebilir. Şunları kendi cümlelerinle anlatabilmelisin:

- Bir başvuru yüklendiği andan Excel'e kadar hangi adımlardan geçiyor?
- Claude neden karar vermiyor, yalnızca okuyor?
- Bitiş tarihi nasıl hesaplanıyor?
- Panelde bir ayar değişince ekran nasıl değişiyor?
- Veritabanında hangi tablolar var, birbirine nasıl bağlı?
- Bir öğrencinin başkasının başvurusunu görmesi nasıl engelleniyor?

## 12. Test planı

**Uydurma formlar (20 adet).** Her hatalı formda tek hata olur, böylece neyin kaçtığı görülür. Yıldızlı 8 form 1. aşamada, kalanı 6. aşamada hazırlanır.

| Tür | Adet | Formlar |
|---|---|---|
| Hatasız | 3 | Ücretsiz yaz stajı*; ücretli yaz stajı (EK-2 ile)*; dönem içi |
| Boş kalması normal | 3 | Faks boş*; ilk stajda önceki staj kutusu boş; EK-2'de katkı kutusu boş |
| Alan hatası | 5 | Doğum tarihi boş*; TC hatalı; ücret cevabı boş; mühendis sayısı 0; IBAN hatalı |
| Tarih hatası | 4 | Bitiş yanlış*; bütünlemeden önce başlangıç; izinsiz salı başlangıcı; EK-1A'da iki gün işaretli |
| İmza | 2 | Kaşe yok*; öğrenci imzası yok |
| Belge | 3 | Ücret "Evet" ama EK-2 yok*; eski sürüm form; bulanık fotoğraf* |

**Okuma ölçütleri:**

- Ücret, tarih, gün sayısı ve cumartesi alanlarında "eminim" deyip yanlış okuduğu hiç alan olmamalı.
- Boş kalması normal üç formda öğrenciye mesaj gitmemeli.
- Hatalı 14 formun hepsinde hata yakalanmalı ya da form hocaya düşmeli.

**Tarih testleri (beklenen değerler 2027 takvimiyle hesaplandı):**

| Girdi | Beklenen |
|---|---|
| 5 Temmuz 2027 başlangıç | Bitiş 2 Ağustos |
| 5 Temmuz 2027, cumartesi çalışılıyor | Bitiş 28 Temmuz |
| 9 Ağustos 2027 başlangıç | Bitiş 6 Eylül, başvuru dönemi yine aynı |
| 28 Haziran 2027 başlangıç | Başvuru durur, bütünleme haftası |
| 6 Temmuz 2027 Salı, izin yok | Başvuru durur, izin istenir |
| 6 Temmuz 2027 Salı, izin var | Bitiş 3 Ağustos |
| 30 Ağustos 2027 başlangıç | Başvuru durur, resmi tatil |
| Bütünlemenin son günü 2 Temmuz girildi | Önerilen dönem 24 Mayıs - 14 Haziran |
| 14 Haziran'da gönderim | Kabul edilir |
| 15 Haziran'da gönderim, özel izin yok | Başvuru durur, dönem kapalı |

Bugün aralık olduğu için sunumda sistemin "bugün"ü elle ayarlanabilmeli (örnek: 1 Haziran 2027). Bu yalnızca geliştirme ayarında açık olur.

**Panel testleri:**

| Değişiklik | Beklenen |
|---|---|
| Vlog kapatıldı | Alan o dönemin bütün öğrencilerinden kalkar, 40 ve 41 numaralı kontroller durur, hatırlatma gitmez |
| Vlog yeniden açıldı | Alan geri gelir, eski bağlantılar durur |
| Yeni şart eklendi | O dönemde gönderilmiş başvurular "Eksik var" durumuna döner, öğrenciye mesaj gider |
| Teslim süresi 2 aydan 3 aya çıktı | O dönemin bütün öğrencilerinde son teslim günü uzar |
| 2027 ayarı değişti | 2026 dönemindeki başvurular değişmez |
| Öğrenci panel adresini açtı | Giremez |

## 13. Şartnameyle karşılaştırma

Hocanın PDF'indeki yedi modülün hangi aşamada yapıldığı:

| Modül | Hocanın önceliği | Aşama |
|---|---|---|
| M1 Portal ve belgeler | Yüksek | 5 |
| M2 Yapay zekayla evrak inceleme | Kritik | 1, 3, 6 |
| M3 Komisyon paneli, toplu Excel | Kritik | 4 |
| M4 Bildirim | Orta | 6 |
| M5 Staj sonu, sicil fişi, OBS | Kritik | 7 |
| M6 Chatbot | Kritik | 5 |
| M7 Güvenlik, KVKK, deneme | Yüksek | 2, 8 |

Şartnameden bilerek ayrılan yerler. Sunumda sorulursa cevabı hazır olsun:

| Şartname | Bizde | Gerekçe |
|---|---|---|
| Yapay zeka yerelde çalışmalı | Claude API | Yalnızca uydurma belge kullanılıyor. Okuma tek modülde olduğu için yerel modele geçilebilir |
| 24 kontrol noktası | 43 kontrol | Formlardan ve el kitabından çıkarıldı; 24 maddenin listesi verilmedi |
| E-posta, Telegram ya da PWA | WhatsApp ve e-posta | Öğrencilerin çoğunun zaten kullandığı uygulama |
| LangChain ya da LlamaIndex | Veritabanı araması ve Claude | Kaynak az; ek kütüphane gerekmiyor |

İlk satır önemli: Şartname bulut yapay zekayı açıkça yasaklıyor. Teslimden önce hocaya "uydurma belgeyle Claude API kullandım" demek iyi olur.

## 14. Güvenlik

- Yalnızca uydurma belgeler kullanılır. Rıza veren birinin gerçek formu denenecekse işyeri yetkilisinin bilgileri ve IBAN kapatılır.
- TC kimlik no ve IBAN veritabanında şifreli durur, ekranda kısmen gizlenir.
- Öğrenci yalnızca kendi başvurusunu görür. Sicil fişini göremez.
- Yönetim paneline yalnızca komisyon başkanı girer, her değişiklik kaydedilir.
- Dosya türü içeriğine bakılarak kontrol edilir.
- API anahtarı koda ve GitHub'a yazılmaz, `.env` dosyasında durur.

## 15. Maliyet

| Kalem | Tahmin |
|---|---|
| Claude API başlangıç | Ücretsiz katman yok, en az 5 dolar kredi yüklenir |
| 20 formu bir kez okutmak | Haiku 5.5 ile yaklaşık 2 sent, Sonnet 5.5 ile yaklaşık 40 sent |
| WhatsApp test numarası | Ücretsiz |
| Sunucu | Yok |

Tahmin, okuma başına 5 bin giriş ve bin çıkış token'ı varsayar. Fiyatlar [Anthropic'in fiyat sayfasından](https://platform.claude.com/docs/en/about-claude/pricing).

## 16. Riskler

| Risk | Önlem |
|---|---|
| Takvim kayar | 10. bölümdeki sadeleştirme sırası uygulanır; her aşamanın sonunda çalışan sürüm GitHub'da durur |
| Claude bir alanı yanlış okur | Öğrenci EK-3 ekranında, hoca yan yana görünümde yakalar |
| Sunumda internet ya da API çalışmaz | Sahte okuyucu hazır cevap döndürür |
| WhatsApp kurulumu uzar | Meta hesabı ilk günlerde açılır; yetişmezse e-posta kalır |
| Kapsam büyür | Bu dosyada olmayan özellik 3 Ocak'a kadar eklenmez |

## 17. Sıradaki işler

1. Ekran taslaklarını çiz, ilk 8 uydurma formu hazırla.
2. Claude API hesabını aç, anahtarı al.
3. Meta geliştirici hesabını aç; onay beklemesi olabilir, o yüzden erken.
4. Bilgisayara Docker Desktop ve Git kur, açıldığını kontrol et.
5. Okuma denemesini yap, modeli seç.
