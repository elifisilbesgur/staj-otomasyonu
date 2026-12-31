# Güncel ayarlar

Staj otomasyonu, Balıkesir Üniversitesi Bilgisayar Mühendisliği. Son güncelleme: 24 Aralık 2026, 17. sürüm.

**31 Aralık 2026 (18. sürüm):** Hocanın bilgi sayfası (staj.civa.gen.tr/bilgi) geldi, dört kural ona göre değişti: yarım günler tam iş günü sayılır; dönem içi başvuru ayın 10'undan sonra gelirse "geç teslim" olur, karar komisyonda; kısmen kabul edilen stajın eksik günleri kısa bir başvuruyla tamamlanır; kabul formunun ıslak imzalı aslı onaydan sonra bölüm sekreterliğine verilir.

**24 Aralık 2026 (17. sürüm):** Kişisel veri içeren işler (form okuma, imza/kaşe kontrolü) yerel modelde; soru-cevap ve sohbet bulutta kalabilir (9. bölüm).

**24 Aralık 2026 (16. sürüm):** Staj sohbeti (chatbot) eklendi (9. bölüm).

**23 Aralık 2026 (15. sürüm):** Telegram, telefon bildirimi (PWA) ve komisyon için Teams eklendi (10. bölüm).

**23 Aralık 2026 (14. sürüm):** Hocanın soru-cevap ve imza/kaşe kontrolü istekleri eklendi (9. bölüm).

**23 Aralık 2026 kararı (13. sürüm):** Hocanın staj sonu kuralları geldi (11. bölüm). Teslim süresi yaz stajında güz yarıyılı başladıktan, dönem içi stajda staj bittikten sonra **30 gün**. Defter tek PDF yüklenir; başvuru belgesi ve sicil fişi elden teslim edilir.

**23 Aralık 2026 kararı:** Hocanın başvuru süresi kuralları geldi (3. bölüm): en az 10 gün önce başvuru, geç başvuruda uyarı, son gün 15 Temmuz, iki kişilik komisyon. Formlarda ve EK-1 denetim kurallarının 21. maddesinde yazan 20 gün yerine **10 gün** esas alınır.

**18 Aralık 2026 kararı:** Hocanın EK-1 denetim kuralları (`denetim_kurallari.html`, 25 kural) geldi. Burak: her şey hocanın talimatına göre olacak, puanı o verecek. EK-1'de hocanın kuralı ile bu dosya ya da tablo çelişirse **hocanın kuralı geçerlidir**. Karşılaştırma: `hoca_kurallari_karsilastirma.md`. Tablo henüz bu sürüme göre güncellenmedi.

Bu bir ders projesi. Uydurma belgelerle çalışır, gerçek öğrencilere açılmayacak.

Bu dosya, [Staj evrak kontrol listesi](https://claude.ai/artifact/H53QSZWLkdr2XtvtxeCYLL) tablosunun okunur halidir. İkisi farklıysa tablo geçerlidir. Kurallar çelişince Staj El Kitabı esas alınır.

Her ayarın bir durumu var:

- **Sabit:** Koda yazılır, panelden değişmez.
- **Karar:** Verildi. Komisyon üyeleri yönetim panelinden değiştirebilir.
- **Geçici:** Kesin bilgi gelene kadar böyle. Gelince panelden değişir.

## 1. Sabit kurallar

1. Yaz stajı, bahar bütünlemesi bitmeden başlayamaz.
2. Stajın pazartesi başlaması önerilir, şart değildir (hocanın isteği, 23 Aralık 2026). Önerilen en erken gün, bütünleme bittikten sonraki ilk pazartesidir.
3. Başka bir gün seçen öğrenci aynı ekranda geçerli bir gerekçe yazar. İzin beklemez; gerekçe başvuruyla birlikte komisyona işaretli gider. Bütünleme bitmeden, tatilde, pazar günü ya da çalışmayacağı bir günde gerekçeyle de başlanamaz.

Değişen tek şey bütünlemenin son günüdür; her yıl akademik takvimden girilir. 2027'de son gün 2 Temmuz Cuma, en erken başlangıç **5 Temmuz 2027 Pazartesi**.

Bu kurallardan çıkan sonuçlar:

- Pazartesi resmi tatilse o gün başlanamaz (2027'de 30 Ağustos). Öğrenci başka bir pazartesi ya da gerekçesini yazarak başka bir gün seçer.
- Dönem içi staj ders döneminde yapıldığı için 1. kuralın dışındadır. Önerilen başlangıç, öğrencinin işaretlediği ilk gündür (pazartesi işaretliyse pazartesi); işaretli başka bir günde başlamak için gerekçe yazar.

## 2. Süre ve gün sayımı

| Ayar | Değer | Durum |
|---|---|---|
| Zorunlu staj sayısı | 2 | Karar |
| Bir stajın süresi | 20 iş günü | Karar |
| Gün sayısı | Öğrenci yazar, bitişi sistem hesaplar; stajın süresinden farklı bir sayı kaydedilmez | Karar (23 Aralık 2026) |
| Cumartesi | İşyeri çalışıyorsa sayılır, sicil fişine de yazılır | Karar |
| Pazar ve resmi tatil | Sayılmaz | Karar |
| Tatil öncesi yarım gün (arife, 28 Ekim) | Tam iş günü sayılır; panelden değişir | Hocanın sayfası (31 Aralık 2026) |
| Dönem içi stajda haftalık en az gün | 3 | Karar |

Öğrenci, sayılmayan günleri nedenleriyle görür: resmî tatil (adıyla), yarım gün, cumartesi (beyan edilmediyse), çalışmadığı gün, pazar.

## 3. Başvuru dönemi

Öğrenci bütün belgelerini tek seferde verir. Stajına farklı tarihte başlayacak öğrenciler de aynı dönemde başvurur.

| Ayar | Değer | Durum |
|---|---|---|
| Yaz stajı başvurusu açılır | 1 Haziran | Karar |
| Öğrenciye yazılan son gün | **15 Temmuz** | Karar |
| Sistem kapanır | 16 Temmuz'u 17 Temmuz'a bağlayan gece (Türkiye saati) | Karar |
| Başvuru ile staj arasındaki süre | En az **10 takvim günü** (tam 10 gün yeterli) | Karar |
| Hangi gün sayılır | Öğrencinin başvuruyu ilk gönderdiği gün; düzeltip yeniden göndermek süreyi baştan başlatmaz | Karar |
| Geç kalan öğrenci | Başvurabilir, "Stajınız geçersiz sayılabilir" uyarısını görür | Karar |
| Staj başladıktan sonra | Başvuru alınmaz | Karar |
| Dönem içi staj başvurusu | Her ayın 10'una kadar (10'u dahil). Sonra gönderilen başvuru durmaz: öğrenci "Geç teslim et" düğmesini görür, başvuru komisyona geç olarak işaretli gider, karar komisyonda. Yaz stajındaki 10 gün kuralı da geçerli | Hocanın sayfası (31 Aralık 2026) |

**Komisyonun yetkileri (öğrenci ekranında görünmez):**

- Geç başvuruyu onaylarken gerekçe yazar; süre o başvuru için esnetilmiş olur.
- Dönem kapandıktan sonra tek bir öğrenci için başvuruyu açabilir; bunda da gerekçe yazar.
- İkisi de işlem kaydına kimin, ne zaman, neden yaptığıyla geçer. Öğrenci yalnızca "Başvurun onaylandı" yazısını görür; öğrencide izin isteme düğmesi yoktur.

**Örnek:** 5 Temmuz'da başlayan staj için uyarısız son gün 25 Haziran'dır. 26 Haziran - 4 Temmuz arasında uyarıyla başvurulur, 5 Temmuz'da artık başvurulamaz.

**Dönem içi staj:** Haftada en az 3 gün seçilir, yalnız seçilen günler sayılır, resmî tatiller sayılmaz; toplam yine 20 iş günüdür. Öğrenci bu günlerde devam zorunluluğu olan dersi olmadığını beyan eder. Ders, sınav ve yaz okulu döneminde yapılabilir. Örnek: 1 Mart 2027'de başlayıp pazartesi, salı, çarşamba çalışan öğrencinin stajı 19 Nisan 2027'de biter (8 Mart yarım günü sayılır). **Karar** (23 Aralık 2026)

**Dönem içi stajda öğrencinin durumu (hocanın isteği):** Yaz stajında sorulmaz. **Karar** (23 Aralık 2026)

| Durum | Yüklenecek belge | Ek bilgi |
|---|---|---|
| Dersleri devam ediyor | Ders programı ve transkript | Ders günlerini işaretler, staj günlerinde devam zorunluluğu olan dersi olmadığını beyan eder |
| Derslerini bitirmiş, mezun durumda | Transkript | Staj günlerini seçer; beyan istenmez |

- Staj günü ders günüyle çakışırsa öğrenci uyarılır, başvuru durmaz ve çakışma komisyona işaretlenir. Staj El Kitabı yalnızca devam zorunluluğu olan dersin gününde stajı yasaklar.
- Eksik belgeyle başvuru gönderilemez. Belgeler PDF, JPG ya da PNG olabilir; yapay zekâya gönderilmez, yalnızca öğrenci ve komisyon açar.
- Mezun durumda olup FF'li dersi kalan öğrenci sınav günlerinde staj yapamaz (El Kitabı). Sistem bunu hatırlatır, transkripte komisyon bakar.

**Cumartesi:** Öğrenci beyan eder, onay gerekmez. **E-imza, karekodlu belge doğrulama ve OBS entegrasyonu yoktur.** **Karar** (23 Aralık 2026)

Aynı dönemde başvuran öğrencilerin staj tarihleri farklı olabilir:

| Başlangıç | Bitiş | Cumartesi sayılırsa bitiş |
|---|---|---|
| 5 Temmuz | 2 Ağustos | 28 Temmuz |
| 12 Temmuz | 9 Ağustos | 4 Ağustos |
| 19 Temmuz | 13 Ağustos | 10 Ağustos |
| 26 Temmuz | 20 Ağustos | 17 Ağustos |
| 2 Ağustos | 27 Ağustos | 24 Ağustos |
| 9 Ağustos | 6 Eylül | 1 Eylül |

Yaz stajında son teslim günü bütün öğrencilerde aynıdır: güz yarıyılının ilk günü + 30 gün (11. bölüm). Aynı yaz iki staj yapacak öğrenci iki başvurusunu da bu dönemde verir; örneğin 5 Temmuz - 2 Ağustos ve 9 Ağustos - 6 Eylül.

## 4. Belgeler

| Belge | Kim hazırlar | Kimden, ne zaman | Güncel sürüm |
|---|---|---|---|
| EK-1 | Öğrenci doldurur, işyeri imzalar | Yaz stajı, başvuruda | KDYS.FR.0296, Rev. 01, 08.07.2026 |
| EK-1A | Öğrenci doldurur, işyeri imzalar | Dönem içi staj, başvuruda | KDYS.FR.0297, Rev. 01, 08.07.2026 |
| EK-2 | Öğrenci ve firma | Firma ücretin bir kısmını devletten isteyecekse, başvuruda | KDYS.FR.0298, Rev. 02, 08.07.2026 |
| EK-3 (Excel) | Sistem doldurur, öğrenci onaylar | Herkes, başvuruda | - |
| Banka dekontu | Öğrenci yükler | EK-2 verenler, staj bitiminde | - |
| Staj defteri (tek PDF) ve vlog bağlantısı | Öğrenci yükler | Herkes, 11. bölümdeki teslim süresinde | Bölümün kapak ve sayfa şablonu |
| Islak imzalı başvuru belgesi (kabul formunun aslı) | Öğrenci bölüm sekreterliğine verir | Herkes, onaydan sonra | - |
| Sicil fişi | İşyeri doldurur, öğrenci kapalı zarfla elden verir, komisyon notları yazar | Herkes, teslim süresinde | 15.02.2023 |

Eski form kontrolü, formun sağ üstündeki doküman no ve revizyon bilgisinden yapılır. **EK-1'de iki sürüm geçerlidir** (hocanın 25. kuralı): ilk sürüm (Rev 00, revizyon tarihi boş) ve güncel sürüm (Rev 01, 08.07.2026). Doküman no KDYS.FR.0296, ilk yayın 19.03.2025, sayfa 1/1. İki sürümün değerleri karışmışsa (Rev 00 ve elle yazılmış revizyon tarihi gibi) ya da bir alan farklıysa yanlıştır. **Karar** (18 Aralık 2026)

**Adım adım başvuru:** Altı adımdır: bilgiler, işyeri, yetkili, staj tarihleri, imzalı form, gözden geçir ve gönder. Dönem içi stajda imzalı formdan önce "Okul belgeleri" adımı da vardır. Yazılanlar taslak olarak kaydedilir, öğrenci istediği adımdan devam eder. Tarihler kaydedilene kadar taslağı yalnızca öğrenci görür. **Karar** (23 Aralık 2026, hoca)

**Resmî formu sistem doldurur:** Yaz stajında EK-1, dönem içi stajda EK-1A, seçildiyse EK-2 öğrencinin bilgileriyle dolu iner. Öğrenci ıslak imza ve kaşeyi tamamlatıp tek PDF olarak yükler. EK-2 varsa PDF'in ilk sayfası EK-1 (ya da EK-1A), kalanı EK-2'dir. **Karar** (23 Aralık 2026)

**EK-1'deki komisyon imzası:** Hoca onayladığı EK-1'leri toplu yazdırıp imzalar, tek dosya olarak tarar; sistem öğrencilere göre ayırıp dağıtır. **Karar**

**Komisyon:** İki kişidir: komisyon başkanı ve komisyon üyesi. Karar yetkileri aynıdır, birinin kararı yeterlidir; ilk karar geçerli olur ve kimin verdiği kaydedilir. Hesapları (görevli hesabı açma, hesap kapatma, öğrencinin adını ve numarasını düzeltme) yalnızca başkan yönetir. **Karar** (23 Aralık 2026)

**Komisyonun incelemesi (hocanın isteği):** **Karar** (23 Aralık 2026)

- Öğrenci, komisyon "İncelemeye Al"a basana kadar gönderdiği başvuruyu geri çekip değiştirebilir. Geri çekince gönderim tarihi silinir, süre kuralı yeniden gönderdiği güne bakar.
- "İncelemeye Al"dan sonra öğrenci geri çekemez, belge silemez, değiştiremez. Kilidi sunucu uygular. Kimin ne zaman bastığı kaydedilir, öğrenciye bildirim gider.
- Onay, düzeltme ve ret yalnızca incelemeye alınmış başvuruda verilir. İncelemeye bir üye alsa da kararı diğeri verebilir.
- Düzeltme isterken komisyon kısım seçer: öğrenci bilgileri, işyeri, yetkili, staj tarihleri, okul belgeleri, imzalı form. Öğrenci yalnızca seçilenleri değiştirir. Formda yazan bir bilgi seçilirse imzalı form, staj tarihleri seçilirse okul belgeleri de açılır.
- Öğrenci düzeltip gönderdiğini geri çekerse yine yalnızca istenen kısımlar açık olur, ilk gönderim günü korunur.
- Kural ya da tatil değişikliği başvuruda yeni bir eksik çıkarırsa başvuru, incelemede olsa da öğrenciye döner ve bütün kısımlar açılır.

**Üyelik ve giriş:** Öğrencinin kullanıcı adı öğrenci numarasıdır. Üye olurken okul e-postasına gelen kodla adresini doğrular; sonraki girişlerde numarasını yazar, kod aynı adrese gelir. Şifre yoktur. `ogr.balikesir.edu.tr` adresinin başındaki numara, yazılan numarayla aynı olmalıdır. Bir numarayla tek hesap açılır. **Karar** (23 Aralık 2026)

**Microsoft (Teams) ile giriş:** Hazır, kapalı. Okulun Bilgi İşlem birimi uygulama kaydını yapıp üç değeri verince açılır; normal girişi etkilemez. **Geçici**

**Kişisel bilgiler:** T.C. kimlik no, IBAN, doğum tarihi ve öğrencinin cep telefonunu yalnızca öğrencinin kendisi ve komisyon görür. Danışman ve staj bürosu "Gizli" yazısını görür. EK-3 Excel'inde T.C. kimlik no olduğu için listeyi yalnızca komisyon indirir ve büroya iletir. T.C. kimlik no ve IBAN ekranda kapalı durur, "Göster" ile açılır; komisyonun açması kayda geçer. **Karar** (23 Aralık 2026)

**Portal (planın 3. adımı):** Ana sayfa, 17 adımlık staj rehberi ve belgeler sayfası giriş istemez. Boş EK-1, EK-1A, EK-2 ve sicil fişi buradan iner; el kitabı ve yönerge okulun sitesinden açılır. Duyuruları komisyon ekler, düzeltir ve yayından kaldırır; duyuru silinmez. **Karar** (23 Aralık 2026)

## 5. EK-2

- EK-2 yalnızca öğrenci "İşyeri ücretin bir kısmını devletten isteyecek" seçeneğini işaretlerse istenir. "Ücret alan herkesten EK-2" kararı kalktı. **Karar** (23 Aralık 2026, hoca)
- Kamu kurumları bu katkıdan yararlanamaz; ödeme dekontları staj sonunda istendiği için saklanır. Ekranda ikisi de yazar. **Karar** (23 Aralık 2026, hoca)
- EK-2 seçilince ödenecek ücret, vergi numarası, vergi dairesi, işyeri SGK sicil numarası, banka, şube ve IBAN da yazılır. IBAN'ın geçerliliği yazarken kontrol edilir. **Karar** (23 Aralık 2026, hoca)
- EK-2 başvuruda istenir, banka dekontu staj bitiminde. **Karar**
- Firma devlet katkısı istemiyorsa üstteki katkı kutusunu, bankayı ve IBAN'ı boş bırakabilir. Bu durumda öğrenciye mesaj gitmez, başvuru hocaya işaretli düşer. **Karar**
- Stajyere ödenecek ücret, net asgari ücretin %30'undan az olamaz (EK-2'de yazıyor). Net asgari ücret panele girilir ve değiştikçe güncellenir. **Karar**

## 6. EK-3 ve onay kutusu

- EK-3'ü sistem, EK-1 (dönem içinde EK-1A) ve EK-2'den okuduğu bilgilerle doldurur. **Karar**
- Öğrenci "Okudum, onayladım" kutusunu işaretlemeden başvuru tamamlanmaz. Kutu baştan işaretli gelmez. **Karar**
- Yapay zekanın emin olmadığı bilgi bu ekranda işaretli görünür. **Karar**
- Öğrenci yanlış okunan bilgiyi düzeltirse hoca iki değeri de görür. Formun kendisi yanlışsa öğrenci yeni belge yükler. **Karar**
- Tarihler ve gün sayısı dahil bütün okunan bilgiler düzeltilebilir. Düzeltilen bilgi aynı kontrollerden yeniden geçer; son kontrol ve onay hocadadır. **Karar** (16 Aralık 2026)
- Ekranlarda EK-1, EK-2 ve EK-3 adları açıkça yazar. **Karar** (16 Aralık 2026)
- Onaydan sonra belge değişirse onay sıfırlanır. **Karar**

| EK-3 sütunu | Nereden dolar |
|---|---|
| A Sıra no | Sistem |
| B Adı soyadı | EK-1 |
| C TC kimlik no | EK-1 |
| D Bölümü | EK-1 |
| E Öğrenci numarası | EK-1 |
| F Cep telefonu | EK-1 |
| G Doğum tarihi | EK-1 |
| H Cumartesi dahil mi | EK-1 |
| I Başlangıç tarihi | EK-1 |
| J Bitiş tarihi | EK-1 |
| K Gün sayısı | EK-1 |
| L E-posta | EK-1 |
| M Stajın adı | EK-1 |
| N İşletme adı | EK-1 |
| O İşletme adresi | EK-2 |
| P Çalışan sayısı | EK-1 |
| Q İlgili kişi telefonu | EK-1 |
| R Vergi numarası | EK-2 |
| S Vergi dairesi | EK-2 |
| T Banka adı | EK-2 |
| U IBAN | EK-2 |

N-U sütunları yalnızca EK-2 verilen stajda doldurulur. Diğerlerinde A-M yeterlidir.

**SGK giriş listesi (hocanın isteği, 23 Aralık 2026):** Belgelerde SGK girişi için EK-3'ten ayrı bir form yoktur; T.C. no, staj tarihleri ve işe giriş bildirgesinin gideceği e-posta EK-3'tedir. Bu yüzden liste EK-3 dosyasıdır, ama hafta hafta çıkar.

- Pazartesi başlayan haftanın listesi en geç bir önceki çarşamba hazır olur. O haftanın başka bir gününde başlayan da aynı listededir. **Karar**
- Liste yalnızca SGK girişi yapılmamış onaylı stajları içerir; yaz ve dönem içi birliktedir. Yurt dışı stajı girmez.
- Komisyon indirince başvuru "Büroda" olur. Sonradan onaylanan öğrenci yüzünden liste yeniden "iletilmedi" görünür.

## 7. Boş kalabilen alanlar

Şu alanlar boşsa öğrenciye mesaj gitmez:

- Faks numarası
- İlk stajda "Daha önce kabul edilen staj gün sayıları ve türleri"
- Komisyonun dolduracağı bölümler (EK-1 ve EK-1A'daki onay, sicil fişindeki kabul ya da ret)
- EK-2'de katkı kutusu, banka ve IBAN, firma devlet katkısı istemiyorsa
- Banka dekontu, staj bitene kadar

Diğer bütün alanlar zorunludur. Tam liste tablonun "Form alanları" sayfasında.

**Boş sayılan değer:** Hiçbir şey yazılmamışsa ya da yalnızca `-`, `—` veya `yok` yazılmışsa alan boş sayılır. **Karar** (18 Aralık 2026, hoca)

**Kaşe istisnası:** EK-1'de ilgili bölüme kaşe basılmışsa ve kaşede o bilgi yazıyorsa firma telefonu, firma e-postası, yetkili e-postası ve yetkili telefonu boş kalabilir. Alan doluysa yazılan değer yine kurala uymalıdır. **Karar** (18 Aralık 2026, hoca)

## 8. İşyeri şartları

- İşyeri yazılım ya da donanım alanında çalışmalı. Kararı hoca verir.
- En az bir bilgisayar ya da yazılım mühendisi bulunmalı. Başka daldan sorumlu mühendis varsa kararı hoca verir.
- Mühendis ya da sorumlu mühendis yoksa o işyerinde staj yapılamaz; form inmez, başvuru gönderilemez.
- Yurt dışı stajında SGK adımı atlanır, başvuru hocaya düşer.

## 9. Yapay zeka

| Ayar | Değer | Durum |
|---|---|---|
| Servis | Hocanın kuralına göre yerel görsel dil modeli; belge kurum dışına çıkmaz. Sistemde hazır: `OKUMA_SAGLAYICI=yerel` (Ollama, varsayılan model qwen3-vl:8b-instruct). Uydurma belgelerle denemede Gemini de kullanılabilir | Karar (18 Aralık 2026) |
| Hangi iş nerede | Form okuma ve imza/kaşe kontrolü (kişisel bilgi var) yerel modelde. Soru-cevap ve sohbet bulutta (Claude ya da Gemini) olabilir; onlara kişisel bilgi gitmez | Karar (24 Aralık 2026, elif) |
| Görevi | Belgeyi okur; alanlara, imzaya ve kaşeye bakar | Karar |
| Onay ve ret | Yalnızca hoca verir | Karar |
| Test belgeleri | Uydurma formlar ve rıza verenlerin gerçek formları | Karar |

Gerçek formla testte rıza yazılı alınmalı, işyeri yetkilisinin bilgileri ve IBAN kapatılmalı; öğrencinin rızası yalnızca kendi bilgilerini kapsar.

Proje gerçek öğrencilere açılmayacağı için KVKK onayı şu an gerekmiyor. İleride açılırsa önce üniversitenin KVKK birimine sorulur: [Yurt dışına aktarım yönetmeliğinin 16. maddesine](https://www.alomaliye.com/2024/07/10/kisisel-verilerin-yurt-disina-aktarilmasi/) göre açık rıza yalnızca tek ya da birkaç seferlik aktarımlarda geçerli; kamu kurumları da kamu hukukuna tabi işlerinde buna dayanamıyor.

### İmza ve kaşe kontrolü

Hocanın 9. isteği (23 Aralık 2026). İmzalı başvuru formu (EK-1 ya da EK-1A) yüklenince görüntü anlayabilen yapay zekâ bakar.

| Ayar | Değer | Durum |
|---|---|---|
| Sorular | Öğrenci imzası, işyeri sorumlusunun imzası, işyeri kaşesi: var / yok / emin değilim. İmza ve kaşe: ıslak görünüyor / resim olarak eklenmiş / emin değilim. Her birinde kısa gerekçe | Hocanın isteği |
| Öğrenci | Eksik, emin değil ya da resim varsa formun kartında ve gönderme ekranında uyarı görür; gönderim engellenmez | Hocanın isteği |
| Komisyon | Sonucu inceleme ekranında görür, "Yeniden kontrol et" ile tekrarlatır. Yapay zekâ reddetmez, kararı komisyon verir | Hocanın isteği |
| Servis yoksa | Yapay zekâ kapalıysa, çalışmazsa ya da cevabı anlaşılamazsa "Elle kontrol gerekli" yazar | Hocanın isteği |
| Sağlayıcı | Kendi ayarı: `IMZA_KONTROLU_SAGLAYICI`. Önerilen `yerel` (Ollama); Claude ya da Gemini de seçilebilir, anahtar `.env`'de. Soru-cevabın ayarı imza kontrolünü açmaz. OpenRouter eklenmedi | Karar (24 Aralık 2026, elif) |
| Kişisel bilgi | Formda T.C. no gibi bilgiler var; yerel modelde belge kurum dışına çıkmaz. Bulut seçilecekse önce hocaya sorulmalı | Karar |

### Soru-cevap

Hocanın isteği (23 Aralık 2026). Bütün öğrencilerin görebildiği soru-cevap bölümü.

| Ayar | Değer | Durum |
|---|---|---|
| Kim okur | Herkes, giriş yapmadan; yalnızca komisyonun cevapladığı ve yayına aldığı sorular | Öneri (elif onaylamadı) |
| Kim sorar | Giriş yapmış öğrenci | Hocanın isteği |
| Benzer soru | Önce yayındaki sorulara bakılır, benzeri varsa "Daha önce soruldu, böyle cevaplandı" gösterilir, soru kaydedilmez | Hocanın isteği |
| Yapay zekâ cevabı | Kaynak: bu dosya, panelin güncel ayarları ve yayındaki cevaplar. Yalnızca eminse gösterilir, "yapay zekâ cevabı, komisyon değiştirebilir" yazar, komisyona bildirilir | Hocanın isteği |
| Komisyona gider | Yapay zekâ emin değilse, çalışmazsa, kapalıysa ya da öğrenci tatmin olmazsa | Hocanın isteği |
| Komisyonun cevabı | Onaylar ya da değiştirir; cevap öğrenciye bildirilir, "yayınla" seçiliyse listeye girer | Hocanın isteği |
| Geçmiş yıllar | Excel ya da CSV; başlıklar Soru, Cevap, (Yıl). Aynı soru ve cevap ikinci kez eklenmez | Hocanın isteği |
| Gizlilik | Soranın kim olduğu hiçbir ekranda (komisyonda da) görünmez. Sorudaki T.C. no, telefon, e-posta ve öğrenci no gösterilirken ve yapay zekâya giderken "[gizlendi]" olur | Hocanın isteği |
| Sağlayıcı | `.env`: `YAPAY_ZEKA_SAGLAYICI` (claude, gemini ya da boş), `YAPAY_ZEKA_MODELI`. Boşsa kapalıdır | Öneri |

### Staj sohbeti (chatbot)

- Sayfanın içinde bir kutudur, yüzen balon değildir: staj rehberinde ve staj tarihleri adımında. **Karar** (22 Aralık 2026)
- Kaynağı bu dosyanın bölümleri, panelin güncel değerleri ve komisyonun yayındaki cevaplarıdır. Her cevap dayandığı bölümü gösterir; kaynak göstermeyen cevap gösterilmez, "bulamadım" yazar. **Karar**
- Staj dışı soruya cevap vermez. Kişisel bilgi (TC, telefon, e-posta, öğrenci no) yapay zekâya gitmeden gizlenir. **Karar**
- Hiçbir şey kaydedilmez, komisyona gitmez. Cevap bulunamazsa öğrenci "Komisyona sor" ile soru-cevap bölümüne gönderir. **Karar**
- Yapay zekâ kapalıysa ya da giriş yapılmamışsa rehberde ve soru-cevapta arar. Kişi başına saatte en çok 30 soru. **Karar**
- Tarih ekranında seçilen başlangıç, bitiş ve sayılmayan günler de kaynak olarak verilir. **Karar**

## 10. Bildirim

| Ayar | Değer | Durum |
|---|---|---|
| Kanal | Site içi bildirim her zaman. E-posta, Telegram ve telefon bildirimi kullanıcı seçerse; Telegram ve telefon ayrıca bağlanır. Komisyona gelenler Teams kanalına da bir kez gider | Karar |
| Telegram bağlama | Kullanıcı "Telegram'ı bağla"ya basar, botta "Başlat" der. Bağlantı tek kullanımlıktır, 15 dakika geçerlidir. Botta /durdur bağlantıyı kaldırır. Botu engelleyenin bağlantısı kendiliğinden kalkar | Karar |
| Telefon bildirimi | Her cihaz ayrı açılır, yalnızca https adresinde çalışır. iPhone'da site önce ana ekrana eklenir. Süresi biten cihaz kendiliğinden silinir | Karar |
| Teams | Komisyonun ortak kanalına tek bir kart gider (kişiye değil). Öğrenciye Teams'ten bildirim gitmez | Karar |
| Gönderilen bilgi | Başlık, kısa metin ve sitedeki sayfanın bağlantısı. TC kimlik no, belge içeriği ve soranın adı dış kanala gitmez | Karar |
| Konular | Başvuru durumu, düzeltme, süre hatırlatması, soru-cevap; komisyonda ayrıca gelen işler. Kullanıcı konuyu dış kanallardan kapatabilir, sitede yine görünür | Karar |
| Yeniden deneme | Gidemeyen e-posta, Telegram, telefon ve Teams mesajı 1, 5, 30 ve 120 dakika sonra yeniden denenir, sonra bırakılır | Karar |
| Yedek kanal | E-posta | Karar |
| Mesaj düzeni | Bütün eksikler tek mesajda; TC kimlik no ve belge içeriği yazılmaz | Karar |
| Ne zaman gider | Öğrenci eksikle çıkarsa; ekrandayken eksik ekranda gösterilir | Karar |
| Hatırlatma aralığı | 2 gün | Karar |
| En çok hatırlatma | 3, sonra hocaya düşer | Karar |
| Karar bildirimi | İncelemeye alma, düzeltme, onay ve ret: öğrencinin ana sayfasında, seçtiği dış kanallardan da | Karar |

Öğrenciye yapılacak hatırlatmalar (hepsi **Karar**):

| Hatırlatma | Ne zaman |
|---|---|
| Onay gelmediyse komisyona yaz | Staja 10 gün kala |
| SGK kaydını e-Devlet'ten kontrol et | Staja 3 gün kala |
| Tarih değişikliğini ya da vazgeçmeyi sistemden iste | En az 5 gün önce |
| Defter ve sicil fişini teslim et | Son teslime 10, 3 ve 1 gün kala; süre geçince bir kez |

Komisyona yapılan hatırlatma (hocanın isteği, 23 Aralık 2026): gelecek pazartesinin SGK listesi iletilmediyse hafta başında ve çarşamba birer kez, çarşamba geçtiyse iletilmeyen öğrenci kaldıkça her gün. Saat 08.00'den önce gitmez. İki komisyon üyesine de gider.

### Onaydan sonra iptal ve tarih değişikliği (hocanın isteği, 23 Aralık 2026)

- Öğrenci, onaylanmış stajı için iptal ya da tarih değişikliği talep eder. İşyerinden kaynaklı, sağlık ya da başka çok geçerli bir neden seçip açıklaması zorunludur. **Karar**
- Kararı komisyon verir, birinin kararı yeterlidir. Kabul edilmezse not yazmak zorunludur. Karar verilene kadar staj aynen geçerlidir. **Karar**
- Talep staja en az 5 gün kala yapılmalıdır; geç talep durdurulmaz, komisyona işaretlenir. Panelden değişir. **Karar**
- Başlamış stajın tarihi değişmez. İptal, stajın son gününe kadar istenebilir.
- Yeni tarih başvurudaki kurallara uyar (tatil, bütünleme, güz dersleri, gerekçe, diğer stajla çakışma). Bitişi sistem hesaplar.
- Tarih değişince başvuru "Onaylandı" olur ve yeni haftasının SGK listesine girer. Bilgisi daha önce büroya iletildiyse büroya bildirim gider.
- Nedeni yalnızca öğrenci ve komisyon görür; bildirimde yazmaz.
- EK-1 formunda ayrıca Fakülteye dilekçe isteniyor. Sistemdeki talep dilekçenin yerine geçer mi, hoca söylemedi; rehber ikisini de yazar.

## 11. Staj sonu kuralları

Kaynak el kitabı ve sicil fişi formu. Hepsi **Karar**, panelden değişir ya da kapatılır:

- **Defter:** Her staj günü için en az bir sayfa, 12 punto. Her sayfa işyerince imzalı ve kaşeli.
- **Vlog:** En az 10 dakika; ilk, orta ve son günden bölümler. Bağlantısı ve karekodu defterin son sayfasında. Komisyon kaldırmayı düşünüyor, şimdilik açık.
- **Sicil fişi:** Gizli. Öğrenci kapalı zarfı elden teslim eder, komisyon notları sisteme yazar, isterse taramasını yükler. Öğrenci, danışman ve büro içeriğini göremez.

### Teslim ve sonuç (hocanın isteği, 23 Aralık 2026)

- **Teslim süresi:** Yaz stajında güz yarıyılı başladıktan sonra 30 gün, dönem içi stajda staj bittikten sonra 30 gün. Güz yarıyılının ilk günü panelde "Yazdan sonraki güz yarıyılı" olarak girilir; girilmediyse son gün yazılmaz, kural yazılır. Süre panelden değişir. **Karar**
- Stajın son günü öğrenci yüklemeye başlar, ertesi gün gönderebilir. Staj bitince başvuru "Belgeler bekleniyor" olur. Karar bekleyen iptal talebi varsa önce o sonuçlanır.
- Defter tek PDF yüklenir (en çok 50 MB, panelden değişir). Sayfa sayısı iş gününden azsa gönderilmez (38. kontrol). Komisyon istemedikçe defterin kendisi teslim edilmez; isterse elden teslim listesine eklenir.
- Vlog için bağlantı alanı var (http ya da https ile başlamalı). Videonun süresine ve içeriğine komisyon bakar (41. kontrol).
- EK-2'li stajda banka dekontu da yüklenir.
- Öğrenci danışmanını listeden seçer. Liste, sistemdeki açık danışman hesaplarıdır.
- Islak imzalı başvuru belgesi ve sicil fişi elden teslim edilir; komisyon "teslim alındı" diye işaretler, işaret geri alınabilir. Defter yüklenmeden sicil fişi teslim alınmaz (bölümün sayfası).
- Geç teslim durdurulmaz; komisyona "geç teslim" diye işaretlenir (43. kontrol).
- Komisyon defterde düzeltme ister: not zorunlu, başvuru "Belgeler bekleniyor"a döner.
- **Sicil fişi notları:** Beş başlık (Devam durumu, Sorumluluk duygusu, İşi vaktinde ve tam yapma, Grup çalışmasına yatkınlık, Kendisini geliştirme isteği), A Pekiyi 4, B İyi 3, C Orta 2, D Başarısız 1. Belgelerde geçme sınırı yok. **Geçici:** ortalama 2'nin altındaysa ya da bir not D ise komisyon uyarılır; karar yine komisyonundur. Sınır panelden değişir ya da boşaltılır. Hocanın onayı bekleniyor.
- **Sonuç:** Komisyon kabul edilen iş günü sayısını yazar (sicil fişinin altındaki "... iş günü kabulü / ... iş günü red"). Bütün günler kabulse staj "Tamamlandı" olur ve seçilen danışmana bildirilir; danışman OBS'ye kendisi işler. Danışman seçilmediyse ya da hesabı kapalıysa komisyona bildirilir. Günlerin bir kısmı ya da hepsi red edilirse not zorunlu, başvuru "Kabul edilmedi" olur. Sonuç gerekçeyle geri alınabilir.
- Red edilen günler için sistem 20 günden kısa yeni staj açamıyor; öğrenci tam bir staj başvurusu yapar. Hocaya sorulabilir.

## 12. Yönetim paneli

Komisyon üyeleri, 1. bölümdeki sabit kurallar dışında her şeyi uygulamanın içinden değiştirir. Yazılımcıya ihtiyaç duymazlar.

**Tek tuşla açılıp kapananlar:**

| Şart | Şu an |
|---|---|
| Staj defteri | Açık |
| Vlog | Açık |
| Sicil fişi | Açık |
| EK-2 | Açık |
| Banka dekontu | Açık |
| EK-3 onay kutusu | Açık |
| Telegram bildirimi | Henüz yok (bildirim işinde eklenecek) |

13. bölümdeki kontroller de, sabit ikisi dışında, tek tek açılıp kapatılabilir.

**Resmî tatiller (hocanın isteği, 23 Aralık 2026):** Yıl yıl veritabanında durur, bütün dönemlerde ortaktır. Komisyon gün ekler, değiştirir, siler. Yeni yıl eklerken yalnızca Ramazan ve Kurban Bayramı'nın ilk gününü yazar; sabit tatilleri, bayramların kalan günlerini ve arifeleri sistem ekler. "Yarım günleri staj gününden say" anahtarı kapalıdır.

Tatil ya da yarım gün ayarı değişince onaylanmamış başvuruların bitiş tarihi yeniden hesaplanır. Komisyondaki bir başvurunun formundaki tarih artık uymuyorsa "Eksik var" durumuna döner. Onaylanmış başvurular değişmez.

**Örnek, vlog kapatılınca:** Öğrenci ekranından vlog alanı kalkar, 40 ve 41 numaralı kontroller durur, vlog için hatırlatma gitmez. Daha önce verilmiş vlog bağlantıları silinmez.

**Değişiklik kimlere uygulanır:** O dönem staj yapacak herkese, hemen. Kaldırma da ekleme de böyledir. **Karar**

- Kaldırılan şart kimseden istenmez, o şart yüzünden bekleyen başvurular ilerler.
- Eklenen şart, başvurusunu göndermiş öğrenciden de istenir. Başvurusu "Eksik var" durumuna döner ve mesaj gider.
- Önceki dönemler etkilenmez. Stajı tamamlanmış öğrencinin dosyası yeniden açılmaz.

Her değişiklikte kim, ne zaman, neyi değiştirdi kaydedilir ve geri alınabilir.

**Panelin sınırı:** Komisyon yeni bir madde de ekleyebilir, ama eklenen maddeye hoca elle bakar. Yeni maddeyi sistemin kendisi kontrol etsin istenirse kod yazmak gerekir.

## 13. Kontrol listesi

Hocanın EK-1 kuralları 18 Aralık'ta geldi; değişenler aşağıda işlendi, yeni kontroller 44-55 numarada. "Mesaj" öğrenciye bildirim, "Soru" öğrenciye ekranda sorulan soru demektir.

| No | Belge | Kontrol | Kararı veren | Sorun olursa | Panelde |
|---|---|---|---|---|---|
| 1 | EK-1, EK-1A, EK-2 | Geçerli form sürümü kullanılmış, başlık kutusu değiştirilmemiş (EK-1'de iki sürüm geçerli) | Yapay zeka okur, kod karar verir | Mesaj | Açık |
| 2 | EK-1, EK-1A | Staj türüne uygun form yüklenmiş | Kod | Mesaj | Açık |
| 3 | Hepsi | Belge okunuyor; kesik ya da bulanık değil | Yapay zeka | Mesaj | Açık |
| 4 | EK-1, EK-1A | Zorunlu alanlarda boşluk yok | Yapay zeka | Mesaj | Açık |
| 5 | EK-1, EK-1A | TC kimlik numarası geçerli | Kod | Mesaj | Açık |
| 6 | EK-1, EK-1A | Ad soyad ve öğrenci no, öğrencinin hesabıyla aynı | Kod | Mesaj | Açık |
| 7 | EK-1, EK-1A | Doğum tarihi geçerli | Kod | Mesaj | Açık |
| 8 | EK-1, EK-1A | Telefon ve e-posta biçimi doğru | Kod | Mesaj | Açık |
| 9 | EK-1, EK-1A | İkinci stajda önceki staj bilgisi yazılmış | Kod | Soru | Açık |
| 10 | EK-1, EK-1A | İşyeri yazılım ya da donanım alanında çalışıyor | Hoca | Hocaya düşer | Açık |
| 11 | EK-1, EK-1A | İşyerinde en az bir mühendis var | Kod | Başvuru durur | Açık |
| 12 | EK-1, EK-1A | Mühendisin alanı bilgisayar ya da yazılım | Hoca | Hocaya düşer | Açık |
| 13 | EK-1, EK-1A | Yurt dışı stajı olup olmadığı | Kod | Hocaya düşer | Açık |
| 14 | EK-1, EK-1A | Başlama ve bitiş tarihi geçerli, sırası doğru | Kod | Mesaj | Açık |
| 15 | EK-1, EK-1A | Staj pazartesi (dönem içinde seçilen ilk gün) başlıyor ya da başka gün için gerekçe yazılmış | Kod | Gerekçe yoksa başvuru durur, varsa hocaya düşer | Sabit |
| 16 | EK-1, EK-1A | Gün sayısı 20 iş günü | Kod | Mesaj | Açık |
| 17 | EK-1, EK-1A | Bitiş tarihi; gün sayısı, cumartesi ve resmi tatillerle tutuyor | Kod | Mesaj | Açık |
| 18 | EK-1, EK-1A | Başvuru, başvuru döneminde ve staj başlamadan yapılmış | Kod | Başvuru durur | Açık |
| 19 | EK-1 | Yaz stajı bahar bütünlemesi bittikten sonra başlıyor | Kod | Başvuru durur | Sabit |
| 20 | EK-1 | Yaz stajı güz dersleri başlamadan bitiyor | Kod | Mesaj | Açık |
| 21 | EK-1A | Haftada en az 3 gün işaretlenmiş | Kod | Mesaj | Açık |
| 22 | EK-1A | İşaretli günler, tarihler ve cumartesi cevabı birbirini tutuyor | Kod | Mesaj | Açık |
| 23 | EK-1, EK-1A | İki staj aynı tarihlere denk gelmiyor | Kod | Başvuru durur | Açık |
| 24 | EK-1, EK-1A | İşyeri imzası ve kaşesi var, ıslak, resim olarak yapıştırılmamış | Yapay zeka ve PDF incelemesi | Mesaj; emin değilse hocaya düşer | Açık |
| 25 | EK-1, EK-1A | Öğrencinin imzası ve tarihi var; imza ıslak, resim olarak yapıştırılmamış | Yapay zeka ve PDF incelemesi | Mesaj; emin değilse hocaya düşer | Açık |
| 26 | EK-1, EK-1A | Ücret sorusu cevaplanmış | Yapay zeka | Soru | Açık |
| 27 | EK-2 | Devlet katkısı istenen stajda EK-2 yüklenmiş | Kod | Mesaj | Açık |
| 28 | EK-2 | Zorunlu alanlarda boşluk yok | Yapay zeka | Mesaj | Açık |
| 29 | EK-2 | İmza ve kaşeler tamam | Yapay zeka | Mesaj; yalnızca katkı kutusu boşsa hocaya düşer | Açık |
| 30 | EK-2 | Kimlik, tarih, gün sayısı ve firma bilgisi EK-1 ile aynı | Kod | Mesaj | Açık |
| 31 | EK-2 | Ücret, net asgari ücretin %30'undan az değil | Kod | Hocaya düşer | Açık |
| 32 | EK-2 | IBAN ve vergi numarası geçerli | Kod | Mesaj | Açık |
| 33 | EK-3 | Öğrenci bilgileri okuyup onay kutusunu işaretlemiş | Kod | Başvuru durur | Açık |
| 34 | Sicil fişi | Kimlik, işyeri ve tarihler EK-1 ile aynı | Kod | Hocaya düşer | Açık |
| 35 | Sicil fişi | Beş değerlendirme notu da verilmiş | Yapay zeka | Hocaya düşer | Açık |
| 36 | Sicil fişi | Amirin adı, unvanı, kaşesi ve imzası var | Yapay zeka | Hocaya düşer | Açık |
| 37 | Sicil fişi | Fotoğraf ve öğrenci işleri mührü var | Yapay zeka | Hocaya düşer | Açık |
| 38 | Staj defteri | Her staj günü için en az bir sayfa var | Kod | Mesaj | Açık |
| 39 | Staj defteri | Her sayfada işyeri imzası ve kaşesi var | Yapay zeka | Mesaj | Açık |
| 40 | Vlog | Defterin son sayfasında bağlantı ve karekod var | Yapay zeka | Mesaj | Açık |
| 41 | Vlog | En az 10 dakika; ilk, orta ve son günden bölümler var | Hoca | Hocaya düşer | Açık |
| 42 | Banka dekontu | EK-2 veren öğrenci banka dekontunu yüklemiş | Kod | Mesaj | Açık |
| 43 | Genel | Defter ve sicil fişi süresinde teslim edilmiş | Kod | Hocaya düşer | Açık |
| 44 | EK-1, EK-1A | Öğrenci no 12 hane, `YYYY13709NNN`, yıl 2015 ile bu yıl arası | Kod | Mesaj | Açık |
| 45 | EK-1, EK-1A | Ad soyad yalnızca harf ve boşluk, en az iki sözcük, her sözcük en az iki harf | Kod | Mesaj | Açık |
| 46 | EK-1, EK-1A | TC 99 ile başlıyorsa uyruk yazılmış | Kod | Mesaj | Açık |
| 47 | EK-1, EK-1A | Öğrenci telefonu cep telefonu (5 ile başlayan 10 hane) | Kod | Mesaj | Açık |
| 48 | EK-1, EK-1A | Firma ve yetkili telefonu biçime uyuyor; kısa ve dahili numara yanlış, yetkilide firma numarası yazılıysa dahili kabul; kaşe istisnası | Kod | Mesaj | Açık |
| 49 | EK-1, EK-1A | Firma ve yetkili e-postası biçime uyuyor; kaşe istisnası | Kod | Mesaj | Açık |
| 50 | EK-1, EK-1A | Çalışan sayısı sıfırdan büyük (yazıyla da olabilir) | Yapay zeka | Mesaj | Açık |
| 51 | EK-1, EK-1A | Mühendis sayısı sıfırdan büyük ve alanı yazılmış | Yapay zeka | Mesaj | Açık |
| 52 | EK-1, EK-1A | Yurt dışı, cumartesi ve ücret alanları E, H, Evet ya da Hayır | Kod | Mesaj | Açık |
| 53 | EK-1, EK-1A | Yetkili adı harflerden oluşuyor (unvan ve noktalı baş harf kabul), görev unvanı dolu | Kod | Mesaj | Açık |
| 54 | EK-1, EK-1A | Onay tarihi yazılmış, yükleme tarihinden sonra değil; başvuru staj başlangıcından en az 10 gün önce | Kod | Mesaj; yalnızca geç başvuruysa hocaya düşer | Açık |
| 55 | EK-1, EK-1A | "Yapacağı Staj Türü ve Gün Sayısı" alanında 20 gün yazıyor | Kod | Mesaj | Açık |
| 56 | EK-1, EK-1A, EK-2 | Formdaki bilgiler, öğrencinin başvuru adımlarında yazdıklarıyla aynı | Kod | Hocaya düşer | Açık |
| 57 | Okul belgeleri | Dönem içi stajda transkript, dersi devam edende ders programı da yüklenmiş | Kod | Mesaj | Açık |
| 58 | Ders programı | Dönem içi stajın günleri ders günleriyle çakışmıyor | Kod | Hocaya düşer | Açık |

**Islak ve yapıştırılmamış kaşe ve imza (hocanın 19, 20, 22. kuralları):** Islak: mürekkep koyuluğu ve çizgi kalınlığı yer yer değişir, kenarlar hafif dağınıktır, altındaki yazı ve çizgilerle üst üste biner. Yapıştırılmamış: çevresinde düz renkli dikdörtgen zemin yok, kenarları keskin değil, çözünürlüğü belgenin geri kalanıyla aynı (yapay zeka); PDF içinde ayrı resim olarak eklenmemiş ve aynı görüntü başka belgelerde birebir tekrar etmiyor (kod). Firma kaşesi de isim kaşesi de geçerli. **Karar** (18 Aralık 2026)

**Tarih biçimi (hoca):** Gün, ay, yıl sırası; ayraç nokta, eğik çizgi ya da tire; ay yazıyla da olabilir ("3 Ağustos 2026"); tarih takvimde var olmalı.

## 14. Takvim verileri

Tatiller her yıl panelden girilir (12. bölüm). Tatili girilmemiş bir yıl için sistem tarih hesaplamaz, uyarı verir.

**Mühendislik Fakültesi, 2026-2027** ([akademik takvim](https://baunwebapi.balikesir.edu.tr/uploads/1785325115791.pdf), belgedeki ikinci tablo):

| Dönem | Tarih |
|---|---|
| Güz finalleri | 4 - 15 Ocak 2027 |
| Güz bütünlemesi | 25 - 29 Ocak 2027 |
| Bahar yarıyılı | 8 Şubat - 9 Haziran 2027 |
| Bahar finalleri | 10 - 18 Haziran 2027 |
| Bahar bütünlemesi | 28 Haziran - 2 Temmuz 2027 |
| Yaz öğretimi | 19 Temmuz - 20 Ağustos 2027 |

**2027 resmi tatilleri:** 1 Ocak, 9-11 Mart (Ramazan Bayramı), 23 Nisan, 1 Mayıs, 16-19 Mayıs (Kurban Bayramı ve 19 Mayıs), 15 Temmuz, 30 Ağustos, 29 Ekim.

**2027 yarım günleri:** 8 Mart, 15 Mayıs, 28 Ekim.

## 15. Açık kalanlar

Kuralların hepsi karara bağlandı. Yalnızca şunlar ileride değişebilir:

| Konu | Şimdilik | Ne olunca değişir |
|---|---|---|
| Vlog | Açık | Komisyon kaldırırsa |
| Sicil fişi geçme sınırı | Ortalama 2, yalnızca uyarı | Hoca başka bir sınır söyleyince |
| Red edilen günlerin tekrarı | Eksik gün sayısıyla kısa başvuru (10 gün şartı aranmaz) | Hocanın sayfası (31 Aralık 2026) |
| Net asgari ücret | Girilmedi | Güncel tutar panele yazılınca; o zamana kadar 31 numaralı kontrol hocaya düşer |
| Yerel yapay zeka modeli | Gemini kullanılıyor | Hocanın kuralına göre yerel modele geçilince |
| Tablo | 3. sürümde | Hocanın kuralları tabloya işlenince |

## Kaynaklar

- [Staj El Kitabı](https://baunwebapi.balikesir.edu.tr/uploads/1777569601865.pdf)
- Hocanın başvuru kuralları (23 Aralık 2026)
- Hocanın üyelik ve rol kuralları (23 Aralık 2026)
- Hocanın adım adım başvuru isteği (23 Aralık 2026)
- Hocanın staj tarihleri ve tatil isteği (23 Aralık 2026)
- Hocanın dönem içi staj belgeleri isteği (23 Aralık 2026)
- Hocanın komisyon incelemesi isteği (23 Aralık 2026)
- Hocanın SGK listesi ve onay sonrası talep isteği (23 Aralık 2026)
- [17 adımlık staj süreci](https://civa.gen.tr/ceng_staj/staj_sureci.html)
- [Öğrenci e-posta adresinin biçimi](https://uzem.balikesir.edu.tr/en/information-for-newly-enrolled-students)
- [Bölüm staj sayfası](https://ceng.balikesir.edu.tr/staj)
- Formlar: KDYS.FR.0296, 0297, 0298, EK-3 Excel listesi ve sicil fişi
- Hocanın şartnamesi: `staj_otomasyonu_master_spec.pdf`
