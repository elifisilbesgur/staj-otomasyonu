# Durum (yeni oturumda önce bunu oku)

Son güncelleme: 18 Aralık 2026. 4. aşamanın 1. parçası bitti, kullanıcının denemesi bekleniyor.

## Bitti
- ADIM 1-2 (kullanıcı commitledi): API katmanı, adresler, giriş, ana sayfa, staj günleri, yükleme.
- ADIM 3: EK-3 onayı (`sayfalar/Ek3.tsx`) ve sonuç ekranı (`sayfalar/Sonuc.tsx`).
- Defter ve vlog son günü: API özetinde `son_teslim` (cumartesi sayılmayan bitiş + `teslim_suresi_ay`
  ayarı, var olan `tarih.son_teslim`). Ana sayfa ve sonuç ekranında görünür. Test: test_basvuru.
- ADIM 4: Playwright, 3 senaryo geçiyor (01 telefon genişliğinde, 02, 05). pytest: 185 geçiyor.

## Tema ve menü (bitti, commitlenmedi)
- Arka uca dokunulmadı. pytest 321 geçiyor, Playwright 6 senaryo geçiyor (yeni: tema düğmesi; 390 pikselde ☰).
- Renkler yalnızca `tema.css`'te. Açık tema `:root`, koyu tema `:root[data-tema="koyu"]`. Ana renk
  turkuaz: açıkta #0f766e, koyuda #2dd4bf. Gri yüzeyler (zinc tonları). Bileşenlerde renk kodu yok.
- Tema seçimi: `index.html` içindeki küçük betik sayfa çizilmeden `<html data-tema>` koyar (önce
  localStorage "tema", yoksa sistem teması). `tema.ts` (useTema) düğmeyle değiştirir ve saklar; kullanıcı
  seçim yapmadıysa sistem teması değişince sayfa da değişir.
- `menu.ts`: menünün tek listesi (ad, adres, kimin: herkes/ogrenci, hazir). Ana sayfa, Staj süreci, Soru sor
  `hazir: false` (görünmez). Yeni sayfa: listeye satır + `main.tsx`'te sayfa seçimi.
- `bilgiler.ts`: komisyon e-postası, oda (uydurma, kullanıcı dolduracak) ve giriş ekranının örnek e-postaları.
- `sayfalar/BizeUlasin.tsx` (`/bize-ulasin`): girişsiz de açılır (`yonlendirme.tsx` HERKESE_ACIK).
- `ortak.tsx` Cerceve: üst çubuk (☰ yalnızca ≤900 px, "Staj Portalı · Bilgisayar Mühendisliği", tema
  düğmesi), sol menü (genel öğeler, "Başvuru" başlığıyla öğrenci sayfaları, altta giriş yoksa "Giriş yap"
  bağlantısı; varsa BAÜN yer tutucusu, ad soyad, numara, rol, "Çıkış yap"). Giriş ve ilk giriş de çerçevede.
  Telefonda menü üstten açılır; Esc kapatır ve odağı ☰'ye döndürür, sayfa değişince kapanır, örtüye basınca kapanır.
- Giriş ekranı: Öğrenci / Öğretmen seçimi (radyo düğmeleri, ok tuşlarıyla da değişir). Yalnızca etiketi ve
  örnek yazıyı değiştirir, API'ye gitmez. Hareketi azalt açıksa bütün geçişler kapalı (`stil.css` sonu).
- Playwright yardımcısında etiket "Okul e-postası" → "Öğrenci e-postası" oldu.
- Rol yazısı: `rol === "ogrenci"` ise "Öğrenci", değilse "Öğretmen".

### Kontrast (WCAG 2.1; yazı için en az 4.5, girdi kenarı ve odak çerçevesi için en az 3)
Değerler `tema.css`'ten hesaplandı. Hepsi geçiyor. Hata zemini, bağlantı rengi 4.5'i geçsin diye
#fee2e2 yerine #feecec yapıldı.

| Yazı / zemin (değişken) | Açık | Koyu |
|---|---|---|
| metin / zemin | 16.12 | 19.06 |
| metin / yuzey | 17.72 | 16.97 |
| soluk / zemin | 7.03 | 7.76 |
| soluk / yuzey | 7.73 | 6.91 |
| ana / yuzey | 5.47 | 9.52 |
| ana / zemin | 4.98 | 10.69 |
| ana-koyu / yuzey | 7.58 | 11.98 |
| ana-koyu / ana-acik | 6.82 | 9.72 |
| ana-ustu / ana | 5.47 | 7.77 |
| ana-ustu / ana-koyu | 7.58 | 9.78 |
| pasif-metin / pasif | 6.09 | 5.81 |
| tamam / tamam-acik | 6.49 | 8.83 |
| uyari / uyari-acik | 6.15 | 10.18 |
| hata / hata-acik | 5.68 | 6.21 |
| bilgi / bilgi-acik | 6.82 | 9.72 |
| hata / yuzey | 6.47 | 6.40 |
| metin / tamam-acik | 16.13 | 14.74 |
| metin / uyari-acik | 15.91 | 14.93 |
| metin / hata-acik | 15.54 | 16.47 |
| metin / ana-acik | 15.93 | 13.78 |
| soluk / uyari-acik | 6.94 | 6.08 |
| ana / uyari-acik | 4.92 | 8.37 |
| ana / hata-acik | 4.80 | 9.23 |
| ana / ana-acik | 4.92 | 7.73 |
| uyari / yuzey | 6.85 | 11.57 |
| tamam / yuzey | 7.13 | 10.17 |
| (çizgi) kenar-girdi / yuzey | 4.83 | 3.67 |
| (çizgi) odak / yuzey | 5.47 | 9.52 |
| (çizgi) odak / zemin | 4.98 | 10.69 |
| (çizgi) ana / yuzey | 5.47 | 9.52 |

### Nasıl denenir
1. `docker compose -f docker-compose.yml -f docker-compose.sahte.yml up -d` ve http://localhost:5173
2. Giriş ekranında Öğrenci / Öğretmen'e bas: gösterge kayar, kutunun etiketi ve örnek yazısı değişir.
3. Sağ üstteki tema düğmesine bas; sayfayı yenile, seçim kalır. Seçimi silmek için tarayıcı konsolunda
   `localStorage.removeItem("tema")`; o zaman sistem temasına uyar.
4. Sol menüde "Bize ulaşın"ı aç (girişsiz de açılır). `ogrenci1@ornek.test` ile gir: menüde Başvurum,
   Staj günleri, Belgeler, EK-3; altta ad soyad, numara, "Öğrenci", "Çıkış yap".
5. Tarayıcıyı 390 piksele daralt (F12 → cihaz görünümü): menü kapalı, ☰ ile açılır, Esc ile kapanır, yatay kaydırma yok.
6. Testler: pytest ve uçtan uca komutları aşağıda.

### Sınav için kısa özet
Bütün renkler tek dosyada (`tema.css`) iki takım değişken olarak durur; `<html>` üzerindeki `data-tema`
hangisinin geçerli olduğunu seçer. Sayfa açılırken küçük bir betik bu değeri kullanıcının daha önceki
seçiminden ya da işletim sisteminin temasından koyar, böylece sayfa yanlış renkte yanıp sönmez. Menü
öğeleri tek listede (`menu.ts`) tanımlı; çerçeve bu listeyi kullanıcının durumuna göre süzer. Telefonda
menü ☰ düğmesiyle açılır; düğme `aria-expanded` ile ekran okuyucuya durumunu söyler. Giriş ekranındaki
Öğrenci / Öğretmen seçimi yalnızca görünüştür, rolü sunucu belirler.

### Commit önerisi (sırayla)
1. `frontend/src/tema.css` — "Tema renkleri turkuaz ana renk ve gri tonlarla açık/koyu olarak yenilendi"
2. `frontend/index.html`, `frontend/src/tema.ts` — "Açık ve koyu tema seçimi eklendi"
3. `frontend/src/menu.ts`, `frontend/src/bilgiler.ts`, `frontend/src/sayfalar/BizeUlasin.tsx`,
   `frontend/src/yonlendirme.tsx`, `frontend/src/ortak.tsx`, `frontend/src/main.tsx`, `frontend/src/stil.css`
   — "Üst çubuk, sol menü ve Bize ulaşın sayfası eklendi"
4. `frontend/src/sayfalar/Giris.tsx` — "Giriş ekranına öğrenci/öğretmen seçimi eklendi"
   (stil.css'teki `.rol-secim` bölümü 3. commitle birlikte gider; ayrı istersen `git add -p` ile böl.)
5. `e2e/testler/yardimci.ts`, `e2e/testler/senaryolar.spec.ts` — "Tema düğmesi ve telefon menüsü için uçtan uca denetim eklendi"
6. `docs/durum.md` — git'e ekleniyorsa ayrı: "Durum belgesi güncellendi"

## 3.C: EK-1 denetim kuralları (commitlendi)
- Yapıldı: okuma şeması (başlık kutusunun 5 alanı, uyruk, değerlendirmeler, imza/kaşe incelemesi,
  bölüm kaşeleri), istem, sahte okuyucu; `app/ek1_bicim.py` (ortak tanımlar), `app/pdf_inceleme.py`
  (pypdf), `belge_resimleri` tablosu ve `belgeler.yukleme_gunu`; kontroller 1, 20, 24, 25 değişti,
  44-55 eklendi; iki göç (b7e1c4a90d21, c3d5f8e2a614); ayar `teslim_en_az_gun_once` = 20.
  Uydurma öğrenci numaraları 12 haneye çevrildi (baslangic_verisi, beklenen.json).
- Testler: `tests/test_ek1_denetim.py` (136 yeni). pytest 321 geçiyor. Playwright 4 senaryo geçiyor
  (yeni: 09, sarı alan). Sarı alan örneği `ornek_formlar/EK-1_09_sari_alan.pdf` (03'ün kopyası + PDF yorumu;
  beklenen.json'da `emin_degil_alanlar: ["dogum_tarihi"]`).
- Göçler staj veritabanının kopyasında ileri, geri, ileri denendi (43 -> 55 madde).
- Geliştirme veritabanındaki uydurma hesaplar hâlâ 10 haneli numaralı (başlangıç verisi var olan hesabı
  değiştirmez); eski okumalarda yeni bölümler yok, 1/24/25 hocaya düşer, belge yeniden yüklenince düzelir.
- Açık nokta: başlık kutusunun geçerli sürüm değerleri istemde sabit yazılı (alanlar.py), ayardan gelmiyor.

## 4. aşama, 1. parça (commitlendi)
pytest 380 geçiyor (59 yeni: `test_sifreleme.py` 23, `test_hoca.py` 36). Playwright 6 senaryo geçiyor.
Göç e4f7a9c1b250 geliştirme veritabanının kopyasında ileri, geri, ileri denendi (5 okuma şifrelendi/çözüldü).

**Önce yapılacak:** `.env`'e `STAJ_SIFRELEME_ANAHTARI` eklenmeli. Eklenmezse geliştirme backend'i açılmaz
(göç durur, veri değişmez). Anahtar üretmek:
`docker compose run --rm --no-deps backend python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`
Sonra `docker compose build backend` (yeni paket: cryptography).

- Karar (18 Ara, kullanıcı): danışman ve staj bürosu hoca ekranlarını salt okunur görür, belge açamaz;
  onay, düzeltme isteme, ret ve izin kararı yalnızca komisyon başkanında.
- TC/IBAN şifreleme: `app/sifreleme.py` (Fernet). Şifreli duranlar: okumalar.veri ve okumalar.duzeltmeler
  içindeki tc_kimlik_no/iban, onaylar.bilgiler C/U sütunu. İşlem kaydına gizlenmiş yazılır, tam değer
  ayrinti.sifreli içinde şifreli. Sütun türleri (SifreliOkumaVerisi vb.) yazarken şifreler, okurken çözer.
  Ekrana (API) yalnızca gizli gider: TC `100••••••68`, IBAN `•••• 2345`. Gizlenmiş değer düzeltme olarak
  kaydedilemez. Anahtar yoksa: belge okuma servisine gitmez, "okuma bekliyor"da kalır; anahtar gelince okunur.
  E2E ortamı her açılışta rastgele anahtar üretir; testler de (conftest).
- Roller: `/api/ben` `rol_metni` döndürür (Öğrenci, Komisyon başkanı, Danışman, Staj bürosu); menüde bu yazar.
  Başlangıç verisine `danisman@ornek.test` ve `buro@ornek.test` eklendi. Hoca uçları `app/hoca_api.py`
  (`/api/hoca/...`); öğrenci 403 alır, ön yüz öğrenciyi kendi sayfasına yönlendirir. Belgeyi danışman/büro
  açarsa 403 ve `belge_acma_reddedildi` kaydı; başkanın her açması `belge_acildi`.
- Başvurular (`/hoca/basvurular`, `sayfalar/hoca/Basvurular.tsx`): "Dikkat isteyenler" üstte, "Rutin
  bakılacaklar" altta ayrı tablo. Dikkat: öğrencinin düzelttiği bilgi, dikkat işaretli hocaya düşen madde,
  bekleyen izin. Sekmeler (Bekleyen/Öğrencide/Onaylanan/Reddedilen/Hepsi), öğrenci arama (ad ya da no), dönem.
  Telefonda tablo satırları kart olur.
- İnceleme (`/hoca/basvurular/{id}`, `sayfalar/hoca/Inceleme.tsx`): solda belge (PDF iframe / resim; yalnızca
  başkan), sağda düzeltilen bilgiler (okunan ve öğrencinin yazdığı), dikkat/rutin maddeler, öğrencide kalan
  sorunlar, karar, EK-3 bilgileri, bütün kontroller, durum geçmişi (kim, rol, ne zaman, neden).
  Karar: `POST /api/hoca/basvurular/{id}/karar` (onayla / duzeltme / reddet; son ikisinde gerekçe zorunlu,
  yalnızca "Komisyonda" iken). Öğrenci gerekçeyi ana sayfada ve sonuç ekranında görür (`hoca_notu`),
  düzeltip yeniden gönderir.
- İzin istekleri (`sayfalar/hoca/IzinIstekleri.tsx`, `GET /api/hoca/izinler`, `POST /api/hoca/izinler/{id}/cevap`):
  pazartesi dışı başlangıç ve geç başvuru. Ret notu isteğe bağlı, öğrenciye gider. Cevaptan sonra kontroller
  yeniden çalışır. Öğrenci dönem kapandıktan sonra ana sayfada "Özel izin iste" ile geç başvuru izni ister
  (`POST /api/basvurular/{id}/gec-basvuru-izni`).
- Taslakta olup yapılmayanlar: karar sonrası "Geri al" (kural docs'ta yok), "Senin karar vereceklerin"
  onay kutuları (kaydedilmeyecek kutu çalışmayan düğme olurdu; rutin maddeler liste olarak var),
  "Sorular" menüsü. Toplu işlem ve yönetim paneli menüde `hazir: false` (2. parça).

### Nasıl denenir (1. parça)
1. `.env`'e anahtarı ekle (yukarıda), `docker compose build backend`, sonra
   `docker compose -f docker-compose.yml -f docker-compose.sahte.yml up -d`. `docker compose logs backend`'de
   "Running upgrade c3d5f8e2a614 -> e4f7a9c1b250" görünmeli.
2. Hazır veriyle hızlı yol: uçtan uca ortamı aç (komutlar aşağıda), Playwright'ı bir kez çalıştır; 4 başvuru
   gönderilmiş olur. http://localhost:5174 adresinde `baskan@ornek.test`, kod 246810.
3. Başvurular: İrem Testsoy ve Ceren Denemeci "Dikkat isteyenler"de, diğerleri "Rutin bakılacaklar"da.
   Arama kutusuna "ege" ya da "202313709001" yaz; sekmelere bas.
4. İrem Testsoy'u incele: solda EK-1, sağda "Formdan okunan 30 Temmuz / Öğrencinin yazdığı 2 Ağustos".
   EK-3'te TC `100••••••54`. "Düzeltme iste"ye bas, boş gönder (hata çıkar), gerekçe yazıp gönder.
5. `ogrenci5@ornek.test` ile gir: ana sayfada "Hocan düzeltme istedi" ve gerekçe.
6. `danisman@ornek.test` ile gir: menüde "Danışman", liste görünür; incelemede belge yerine "Belgeyi yalnızca
   komisyon başkanı açabilir", karar düğmeleri yok.
7. İzin: geliştirme ortamında bir öğrenciyle 6 Temmuz Salı seç, açıklama yaz; başkan "İzin istekleri"nde
   "İzin ver"e basınca öğrencinin ana sayfasındaki "İzin bekleniyor" "Tamam" olur.
   Geç başvuru: `PUT /api/gelistirme/bugun` ile bugünü 2027-06-20 yap; öğrenci ana sayfada "Özel izin iste".
8. Öğrenciyken adres çubuğuna `/hoca/basvurular` yaz: kendi ana sayfana dönersin.
9. Telefon genişliği (390 px): iki sayfada da yatay kaydırma yok (denendi).

### Commit önerisi (1. parça)
1. `backend/requirements.txt`, `backend/app/sifreleme.py`, `backend/app/yapilandirma.py`, `backend/app/modeller.py`,
   `backend/alembic/versions/e4f7a9c1b250_tc_iban_sifreleme.py`, `backend/app/okuma_isi.py`, `.env.example`,
   `docker-compose.e2e.yml`, `backend/tests/conftest.py`, `backend/tests/test_sifreleme.py`
   — "TC kimlik no ve IBAN veritabanında şifreli saklanıyor"
2. `backend/app/basvuru_api.py` (gizleme kısmı), `backend/app/basvuru_islemleri.py` (duzelt),
   `frontend/src/api.ts` (gizli), `frontend/src/sayfalar/Ek3.tsx`, `backend/tests/test_basvuru.py`
   — "Ekranlarda TC ve IBAN kısmen gizli" (dosyalar 3. ve 4. commitle ortak; tek commit de olur)
3. `backend/app/hoca_api.py`, `backend/app/main.py`, `backend/app/baslangic_verisi.py`, `backend/tests/test_hoca.py`,
   `backend/tests/test_ayarlar.py` — "Hoca uçları: başvuru listesi, inceleme, karar ve izinler"
4. `backend/app/basvuru_islemleri.py`, `backend/app/basvuru_api.py` (geç başvuru, hoca notu), `frontend/src/durum.ts`,
   `frontend/src/sayfalar/AnaSayfa.tsx`, `frontend/src/sayfalar/Sonuc.tsx` — "Öğrenci hoca notunu görür, geç başvuru izni ister"
5. `frontend/src/menu.ts`, `frontend/src/ortak.tsx`, `frontend/src/main.tsx`, `frontend/src/yonlendirme.tsx`,
   `frontend/src/api.ts`, `frontend/src/sayfalar/hoca/*`, `frontend/src/stil.css`
   — "Hoca ekranları: başvurular, inceleme, izin istekleri"

## 4. aşama, 2. parça (bitti, kullanıcının denemesi bekleniyor)
Kararlar (18 Ara, kullanıcı):
- Başkan toplu işlemde EK-3 Excel'ini indirince listedeki "Onaylandı" başvurular "Büroda" olur.
- Staj bürosu toplu işlemde yalnızca onaylanmış başvuruları görür, EK-3 Excel'ini indirir (durum değişmez),
  her başvuru için "SGK girişi yapıldı" işaretler: "Büroda" -> "Stajda" (kim, ne zaman kaydedilir).
  Büro başka karar veremez, belge açamaz. Danışman toplu işlemi ve paneli açamaz.
- Denetim raporunda sistemin karar veremediği madde "hocaya kaldı" yazılır (gerekçesiyle). EK-1 yoksa
  ya da okunmadıysa "değerlendirilemedi".
- Panelden açılan şart/kontrol yalnızca "Komisyonda" olan başvuruyu, şart o başvuruda tutmuyorsa,
  "Eksik var"a döndürür. Öğrencideki başvurular her değişiklikte yeniden kontrol edilir (kaldırılan şart
  yüzünden bekleyen ilerler). Onaylananlar ve önceki dönemler değişmez.

Benim verdiğim küçük kararlar (değişebilir):
- Kapalı şart kendi kontrollerini durdurur: vlog 40-41, defter 38-39, sicil 34-37, EK-2 27-32, dekont 42,
  EK-3 onay kutusu 33 (`kontrol_listesi.SART_MADDELERI`). Belgede yalnızca vlog örneği yazıyor.
- EK-2 kapalıyken EK-3'te EK-2'den gelen hücreler beklenmez (yoksa ücretli öğrenci onaylayamıyordu).
- Taramanın boyut sınırı: form başına en büyük dosya boyutu × form sayısı.
- Toplu yazdırma sırası öğrenci numarasına göre (Excel ile aynı).
- Taslaktaki "komisyon imzası yok" uyarısı yapılmadı: imzayı bulmak okuma servisi ister. Dağılım yalnızca
  sayfa sayısına göre; başkan "bütün sayfaları göster" ile bakıp dağıtır.
- Başkanın eklediği kontrol 56'dan başlar, "Hoca (elle)" ve "hocaya düşer" olur; sistem çalıştırmaz.

### Ne yapıldı (2. parça)
- `backend/app/toplu_islem.py`: EK-3 şablonunu (bos_formlar/EK-3.xlsx) öğrencinin onayladığı EK-3 ile
  doldurur (3. satırdan, A sütunu sıra no); onaylı EK-1'leri sıralı tek PDF yapar (fotoğraflar PDF'e
  çevrilir), sırayı ve sayfa sayılarını işlem kaydına yazar; imzalı taramayı bu sıraya göre böler.
  Sayfa sayısı tutmazsa hiçbirini dağıtmaz. Dağıtılan form başvuruya "EK-1-imza" belgesi olarak eklenir.
  SGK işareti "Büroda" -> "Stajda".
- `backend/app/toplu_api.py`: `/api/hoca/toplu` (liste), `/ek3.xlsx`, `/ek1.pdf`, `/tarama`,
  `/tarama/{id}/dosya`, `/tarama/{id}/dagit`, `/basvurular/{id}/sgk`.
- `backend/app/panel.py`, `panel_api.py`: `/api/yonetim/panel`, `/onizle` (değişikliği geri alınan ara
  kayıtta dener, kaç başvurunun etkileneceğini söyler), `/kaydet`, `/maddeler`, `/gecmis/{id}/geri-al`
  (+ `/onizle`). Göç `f5a8b2d3c461`: `panel_gecmisi` tablosu; EK-1'in iki geçerli sürümü ayara eklendi.
- Form sürümleri: `okuma/alanlar.py belge_tanimi()` EK-1 başlık kutusu sorusunu dönemin
  `form_surumleri` ayarından kurar (varsayılanda metin eskisiyle aynı, önbellek bozulmaz);
  `okuma_isi.py` bunu kullanır; sahte okuyucu da ayardaki sürümlere bakar.
- `backend/app/denetim_raporu.py`: `ESLEME` 55 kontrolü hocanın 0-22, 25, 26 maddelerine bağlayan tek
  tablo. İnceleme ekranında "Denetim raporu"; `/api/hoca/denetim-raporu.xlsx` (başkan): Kararlar,
  Gerekçeler, Eşleme sayfaları. TC gerekçede gizli.
- Ön yüz: `sayfalar/hoca/TopluIslem.tsx` (taslak 7; büro görünümü ayrı), `YonetimPaneli.tsx`
  (taslak 8 + kontrol listesi, takvim ve formlar, geçmiş ve geri al; Esc vazgeçer), inceleme ekranında
  denetim raporu, başvurular listesinde "Denetim raporu (Excel)", öğrencinin sonuç ekranında
  "İmzalı EK-1'i aç". Menüde "Toplu işlem" başkan ve büroya, "Yönetim paneli" yalnızca başkana.
- Testler: pytest 418 (yeni: test_toplu 12, test_panel 21, test_denetim_raporu 5); Playwright 8
  (yeni: başkan onaylar ve Excel iner; başkan panelden teslim süresini değiştirir, geçmişte görünür).
  `tsc -b` temiz. 390 px'te toplu işlem ve panelde yatay kaydırma yok.

### Nasıl denenir (2. parça)
1. `docker compose build backend` (openpyxl ve pillow eklendi), sonra `docker compose up -d`.
   Açılışta göç kendiliğinden çalışır.
2. Kolayı uçtan uca ortamı: `docker compose -f docker-compose.yml -f docker-compose.e2e.yml --profile e2e up -d --force-recreate --wait backend-e2e frontend-e2e`
   ve `... --profile e2e run --rm playwright`. Bittikten sonra http://localhost:5174'te veriler durur
   (giriş kodu 246810): Deniz Uydurma'nın başvurusu "Büroda".
3. Başkan (baskan@ornek.test, Öğretmen sekmesi): Başvurular > İncele > Onayla. Toplu işlem > "EK-3 Excel
   indir" (dosyayı açıp 3. satıra bak; başvuru "Büroda" olur) > "EK-1 formunu indir" > aynı PDF'i
   "İmzalı taramayı yükle" ile yükle > dağılım tablosu > "Öğrencilere dağıt". Öğrenci sonuç ekranında
   "İmzalı EK-1'i aç" görünür. Sayfa sayısı farklı bir PDF yüklersen hiçbir şey dağıtılmaz.
4. Büro (buro@ornek.test): menüde yalnızca Başvurular ve Toplu işlem; "SGK girişi yapıldı" > durum
   "Stajda", yanında kim ve ne zaman. `/hoca/yonetim` adresine gidersen başvurulara döner.
5. Panel (başkan): Vlog anahtarını kapat > üstte "Vlog: Açık → Kapalı" ve etkilenen sayı > Kaydet.
   "Kontrolleri aç" > 40 ve 41'de "Vlog kapalı olduğu için duruyor". 15 ve 19 kilitli. "Son değişiklikler"
   > Geri al. EK-2'yi kapat, ücretli öğrenci EK-2'siz gönderir, EK-2'yi aç: önizleme "1 başvuru Eksik
   var durumuna döner" der.
6. İnceleme ekranında "Denetim raporu" bölümünü aç; Başvurular sayfasında "Denetim raporu (Excel)".
7. Öğrenci ya da danışman `/api/yonetim/panel` açamaz (403).

### Sınav için kısa özet (2. parça)
- Toplu işlem: onaylı başvurular okulun EK-3 şablonuna yazılır; başkan indirince başvurular büroya geçer.
  EK-1'ler tek PDF iner, sıra kayda yazılır; imzalı tarama aynı sırayla bölünür. Sayfa sayısı tutmazsa
  hiçbiri dağıtılmaz; tutarsa önce dağılım gösterilir, sonra her öğrenciye kendi sayfaları gider.
- Büro yalnızca onaylananları görür; SGK işaretiyle başvuru "Stajda" olur, kim ve ne zaman kayıtta.
- Panel: her değişiklik önce bir ara kayıtta denenip geri alınır, böylece kaç başvurunun etkileneceği
  kaydetmeden söylenir. Kaydedince öğrencideki başvurular yeniden kontrol edilir; komisyondaki başvuru
  yalnızca yeni şart tutmuyorsa "Eksik var"a döner. Değişiklik geçmişe yazılır, geri alma da yeni bir
  değişikliktir. Silme yok, kapatma var. Değişiklik yalnızca o dönemin ayarına yazılır.
- Kapalı şart kendi kontrollerini durdurur (vlog kapanınca 40 ve 41).
- Form sürümleri koddan çıktı, dönem ayarında; okuma sorusu bu ayardan kurulur.
- Denetim raporu: 55 kontrol tek tabloda hocanın maddelerine eşlenir; her madde için doğru / yanlış /
  hocaya kaldı ve gerekçe. Rapor kontrol çalıştırmaz, son sonuçları okur.

### Commit önerisi (2. parça, sırayla)
1. `EK-1'in geçerli form sürümleri dönem ayarından okunuyor`
   backend/app/ayarlar.py, backend/app/okuma/alanlar.py, backend/app/okuma/sahte.py, backend/app/okuma_isi.py
2. `Kapatılan şart kendi kontrollerini durduruyor; EK-2 kapalıyken EK-3'te istenmiyor`
   backend/app/kontrol_listesi.py, backend/app/kontroller.py, backend/app/basvuru_islemleri.py
3. `Toplu işlem: EK-3 Excel, EK-1 yazdırma, imzalı taramanın dağıtımı ve büronun SGK işareti`
   backend/requirements.txt, backend/app/toplu_islem.py, backend/app/toplu_api.py, backend/app/basvuru_api.py,
   backend/tests/test_toplu.py
4. `Yönetim paneli: ayar, kontrol, dönem ve takvim değişikliği, etki önizlemesi, geçmiş ve geri alma`
   backend/app/modeller.py, backend/alembic/versions/f5a8b2d3c461_yonetim_paneli.py, backend/app/panel.py,
   backend/app/panel_api.py, backend/app/main.py, backend/tests/test_panel.py
   (main.py toplu işlem ve panel uçlarını bağlar; 3. commit'in uçları bu commitle açılır.)
5. `Denetim raporu: kontrollerin hocanın EK-1 maddelerine eşlenmesi, inceleme ve Excel`
   backend/app/denetim_raporu.py, backend/app/hoca_api.py, backend/tests/test_denetim_raporu.py
6. `Toplu işlem ve yönetim paneli ekranları, inceleme raporu, öğrenciye imzalı EK-1`
   frontend/src/api.ts, yonlendirme.tsx, menu.ts, ortak.tsx, main.tsx, stil.css, sayfalar/Sonuc.tsx,
   sayfalar/hoca/TopluIslem.tsx, YonetimPaneli.tsx, Inceleme.tsx, Basvurular.tsx
7. `Uçtan uca: başkan onaylıyor ve Excel iniyor; panelde değişiklik geçmişte görünüyor`
   e2e/testler/senaryolar.spec.ts, e2e/testler/yardimci.ts

## Kalan
- 4. aşama bitti; 5. aşama kullanıcı onaylayınca.

## Dosyalar
- frontend/src: `api.ts` (istekler, tipler), `yonlendirme.tsx` (adresler), `main.tsx` (giriş/rol
  denetimi, sayfa seçimi), `durum.ts` (belge hali, sorunlar), `kancalar.ts` (veri, kendiliğinden
  yenileme), `ortak.tsx`, `bicim.ts` (tarih, Evet/Hayır), `tema.css` (renkler yalnızca burada),
  `stil.css`, `tema.ts` (tema seçimi), `menu.ts` (menü listesi), `bilgiler.ts` (iletişim),
  `sayfalar/` (Giris, AnaSayfa, StajGunleri, Belgeler, Ek3, Sonuc, BizeUlasin).
- `docker-compose.sahte.yml`: geliştirme ortamını sahte okuyucuyla açar.
- `docker-compose.e2e.yml`: ayrı test ortamı (backend-e2e, frontend-e2e :5174, playwright).
  Veritabanı staj_e2e her açılışta sıfırlanır (`backend/app/e2e_hazirla.py`), belgeler veri/e2e.
  .env okunmaz; sahte okuyucu, SAHTE_BUGUN=2027-06-01, E2E_GIRIS_KODU=246810.
- `e2e/`: package.json (@playwright/test 1.66.0), playwright.config.ts, testler/.

## Adresler
`/giris`, `/ilk-giris`, `/basvurum`, `/basvurum/staj-gunleri`, `/basvurum/belgeler`,
`/basvurum/ek3`, `/basvurum/sonuc`, `/bize-ulasin` (girişsiz), `/hoca/basvurular`, `/hoca/basvurular/{id}`,
`/hoca/toplu-islem` (başkan, büro), `/hoca/yonetim` (başkan).

## Komutlar
- Sahte okuyucuyla geliştirme: `docker compose -f docker-compose.yml -f docker-compose.sahte.yml up -d`
- Testler: `docker compose run --rm backend pytest -q` (requirements değişince önce `docker compose build backend`)
- Tip denetimi: `docker compose exec -T frontend npx tsc -b`
- Uçtan uca (iki komut; ilki veritabanını sıfırlar):
  `docker compose -f docker-compose.yml -f docker-compose.e2e.yml --profile e2e up -d --force-recreate --wait backend-e2e frontend-e2e`
  `docker compose -f docker-compose.yml -f docker-compose.e2e.yml --profile e2e run --rm playwright`

## Verilen kararlar
- (18 Ara, kullanıcı) Öğrenci numaraları 12 haneye çevrildi; PDF'lerin içindeki eski numara değişmedi.
- (18 Ara, kullanıcı) EK-1 başlık kutusu: karar modelin ("baslik_kutusu_gecerli"); 5 alan okunur ve
  mesaja yazılır; emin değilse hocaya. EK-1A ve EK-2'de kod karar verir (eski kural).
- Yapıştırılmış imza/kaşe: model yapıştırılmış derse öğrenci yeni belge yükler; model emin değilse ya da
  PDF'de ayrı resim (sayfanın yarısından küçük) ya da başka öğrencide tekrar varsa hocaya düşer.
- Bir alanın boşluğuna yalnızca bir madde baksın diye: kaşe istisnalı alanlar 4'ten çıkar (48, 49);
  52 açıkken 13 ve 26 biçime bakmaz; 55 açıkken EK-1'de 16 çalışmaz; 47-49 açıkken 8 yalnızca öğrenci
  e-postası ve faksa bakar.
- "durur" sonuçları (dönem kapalı, izin bekleniyor) belge hatası değil, sayfa üstünde gösterilir.
- Okunamayan belgede yalnızca "Yeni belge yükle" var.
- E2E_GIRIS_KODU yalnızca ORTAM=gelistirme iken kullanılır (testi var); üretimde yok sayılır.
- EK-3 onay kutusu işaretlenince sunucuya onay gider; onaydan geri dönüş yok (API'de yok).
  Belge ya da bilgi değişince sunucu onayı kendisi sıfırlar.
- Son teslim gününe hafta sonu kaydırması yapılmaz (tablodaki 2 Ekim 2027 de cumartesi).
- İletişim kartında yalnızca "Numarayı değiştir" var; denendi, çalışıyor.
