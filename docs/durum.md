# Durum (yeni oturumda önce bunu oku)

Son güncelleme: 23 Aralık 2026. Staj sonu (teslim süresi, defter, vlog, elden teslim, sicil fişi, sonuç) bitti, kullanıcının denemesi bekleniyor. Sırada hocanın kalan istekleri: bildirimler, soru-cevap, imza ve kaşe kontrolü, PWA ve Telegram, baştan sona test, yayın ve yedek; en sonda chatbot.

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
- `menu.ts`: menünün tek listesi (ad, adres, kimin: herkes/ogrenci/hoca, hazir). Soru sor
  `hazir: false` (görünmez). Yeni sayfa: listeye satır + `main.tsx`'te sayfa seçimi.
- `bilgiler.ts`: komisyon e-postası, oda (uydurma, kullanıcı dolduracak) ve giriş ekranının örnek e-postaları.
- `sayfalar/BizeUlasin.tsx` (`/bize-ulasin`): girişsiz de açılır (`yonlendirme.tsx` HERKESE_ACIK).
- `ortak.tsx` Cerceve: üst çubuk (☰ yalnızca ≤1100 px, "Staj Portalı · Bilgisayar Mühendisliği", tema
  düğmesi), sol menü (genel öğeler, "Başvuru" başlığıyla öğrenci sayfaları, altta giriş yoksa "Giriş yap"
  bağlantısı; varsa BAÜN yer tutucusu, ad soyad, numara, rol, "Çıkış yap"). Giriş ve ilk giriş de çerçevede.
  Telefonda menü üstten açılır; Esc kapatır ve odağı ☰'ye döndürür, sayfa değişince kapanır, örtüye basınca kapanır.
- Giriş ekranı: Öğrenci / Öğretmen seçimi (radyo düğmeleri, ok tuşlarıyla da değişir). Yalnızca etiketi ve
  örnek yazıyı değiştirir, API'ye gitmez. Hareketi azalt açıksa bütün geçişler kapalı (`stil.css` sonu).
- Playwright yardımcısında etiket "Okul e-postası" → "Öğrenci e-postası" oldu.
- Rol yazısı: `rol === "ogrenci"` ise "Öğrenci", değilse "Öğretmen".

### Kontrast (WCAG 2.1; yazı için en az 4.5, girdi kenarı ve odak çerçevesi için en az 3)
20 Aralık arayüz yenilemesinden sonra yeniden hesaplandı (aşağıdaki "Arayüz yenileme" bölümünde).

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
   Arama kutusuna "ege" ya da "202313709901" yaz; sekmelere bas.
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

## Arayüz yenileme (ek aşama, 20 Ara; bitti, commitlenmedi)
Kullanıcının verdiği örnek görsellere göre: siyah ve füme tonlar, yavaşça akan dikey ışıklar, üstte yatay menü,
ikiye bölünmüş giriş ekranı. Arka uca dokunulmadı. pytest 418 geçiyor, Playwright 8 senaryo geçiyor (etiketler korundu).
`tsc -b` ve `vite build` temiz. 390, 768 ve 1440 pikselde bakıldı, yatay kaydırma yok.

- `tema.css`: Açık tema kâğıt beyazı zemin ve siyah ana renk; koyu tema #08080a zemin, füme yüzeyler, beyaz ana renk.
  Yeni değişkenler: `--kart-zemin` ve `--ust-zemin` (yarı saydam, arkadaki akış hafifçe görünür), `--akis-*`
  (akışın renkleri ve süresi, 20 sn), `--vitrin-*` (giriş ekranının sağ paneli, iki temada da koyu), `--yazi-serif`.
  Yeni yazı tipi: Cormorant Garamond 500 (yalnızca "BAÜN" yazısı; `yazitipi/OFL-cormorant.txt`).
- Arka plan akışı (`stil.css` başı): `body::before` 200vh yüksekliğinde, deseni 100vh'de bir tekrarlayan katman;
  `transform: translateY` ile 100vh kayıp başa döner, dikiş görünmez. Yalnızca transform değiştiği için sayfa yeniden
  çizilmez. `body::after` sabit ince dikey çizgiler. Hareket kapalıysa akış durur (aşağıda, 22 Ara).
- `ortak.tsx` Cerceve: üst çubukta BAÜN yer tutucusu, "Balıkesir Üniversitesi · Mühendislik Fakültesi" ve sistemin adı,
  tema düğmesi, ad soyad + numara · rol, "Çıkış yap". Altında ortalı sekme şeridi (`nav#yan-menu`). 900 px ve altında
  şerit gizlenir, ☰ ile üstten açılır; kimlik ve çıkış o zaman menünün altında. Klavye ve Esc davranışı aynı.
  Düzeltme: /basvurum/belgeler açıkken "Başvurum" artık seçili görünmüyor (tam eşleşen öğe varsa üst öğe seçilmez).
- Öğrenci ana sayfası (`AnaSayfa.tsx`): "Merhaba {ad}", sıradaki iş başlığı (h1 aynı), durum hapı; dört özet kutusu
  (başvuru durumu, yüklenen belgeler, süreç adımı, defter/vlog son günü); başvurunun 5 adımı yatay çizgi olarak
  (telefonda dikey). Gerekmeyen EK-2 bitmiş adım sayılır. Bütün değerler API'den; uydurma sayı yok.
- Giriş (`Giris.tsx`, yeni `Vitrin.tsx`): solda form ("Hoş geldin"), sağda çizgilerle çizilmiş bina, "BAÜN" ve
  sistemin dört bölümü (yalnızca bitmiş olanlar). Telefonda sağ panel gizli. Kod ile giriş aynen duruyor.
- Bilerek alınmayanlar (örnek görselde vardı): şifreyle giriş ve "Şifremi unuttum" (sistem e-posta koduyla çalışıyor),
  dört rollü giriş seçimi (rolü sunucu belirliyor), arama kutusu ve zil (arkasında özellik yok), "24/24 kriter" gibi
  sabit sayılar, gerçek üniversite mührü, 17 adımlık çizgi (17 adımlık rehber 5. aşamada), sohbet penceresi (5. aşama).

### Kontrast (20 Ara)
Değerler `tema.css`'ten hesaplandı. "zemin" ve "kart" için en kötü durum alındı: akıştaki en parlak sis katmanı
zeminin üstüne binmiş hali. Kart, yarı saydam `--kart-zemin`'in bu zemine binmiş hali. Hepsi geçiyor. Açık temada
`--tamam` 4.5'i geçsin diye #15803d yerine #166534 yapıldı.

| Yazı / zemin | Açık | Koyu |
|---|---|---|
| metin / zemin | 13.63 | 11.99 |
| metin / kart | 18.80 | 16.13 |
| soluk / zemin | 5.32 | 5.14 |
| soluk / kart | 7.34 | 6.92 |
| soluk / yuzey | 7.73 | 7.18 |
| ana / zemin | 12.20 | 11.99 |
| ana / kart | 16.83 | 16.13 |
| ana-ustu / ana | 17.72 | 18.00 |
| ana-ustu / ana-koyu | 21.00 | 19.79 |
| metin / ana-acik | 16.91 | 13.71 |
| pasif-metin / pasif | 6.09 | 5.88 |
| tamam / tamam-acik | 6.32 | 10.57 |
| uyari / uyari-acik | 6.32 | 9.69 |
| hata / hata-acik | 5.68 | 9.03 |
| bilgi / bilgi-acik | 7.39 | 8.31 |
| hata / kart | 6.15 | 9.34 |
| metin / uyari-acik | 17.65 | 14.72 |
| metin / hata-acik | 17.36 | 15.59 |
| soluk / uyari-acik | 6.89 | 6.31 |
| (çizgi) kenar-girdi / yuzey | 3.66 | 3.65 |
| (çizgi) kenar-girdi / kart | 3.47 | 3.52 |
| (çizgi) odak / zemin | 12.20 | 11.99 |
| (çizgi) odak / kart | 16.83 | 16.13 |
| (çizgi) ana / kart | 16.83 | 16.13 |

### Nasıl denenir (arayüz)
1. `docker compose -f docker-compose.yml -f docker-compose.sahte.yml up -d` ve http://localhost:5173
2. Giriş ekranı: solda form, sağda çizim. Tema düğmesiyle açık temaya geç: sol taraf açılır, sağ panel koyu kalır.
3. Arka plana birkaç saniye bak: ışık şeritleri ve ince parçacık çizgileri yavaşça aşağı süzülür (20 saniyede bir tur). İşletim sisteminde
   "hareketi azalt" açıksa durur.
4. `ogrenci1@ornek.test` ile gir: üstte sekmeler, ana sayfada dört kutu ve beş adımlık çizgi.
5. Tarayıcıyı 390 piksele daralt: sekmeler kalkar, ☰ ile açılır; adımlar alt alta, kutular ikişerli.
6. `baskan@ornek.test` ile gir: hoca ekranları aynı görünümde.

### Sınav için kısa özet (arayüz)
Renkler yine tek dosyada (`tema.css`). Yalnızca değişkenlerin değerleri ve birkaç yeni değişken eklendi; bileşenler
renk bilmez. Hareketli arka plan JavaScript kullanmaz: sayfanın arkasındaki bir CSS katmanı ekran yüksekliğinin iki
katıdır ve deseni her ekran yüksekliğinde bir tekrar eder; katman bir ekran boyu aşağı kayınca başa döner, bu yüzden
akış kesintisiz görünür. Yalnızca `transform` değiştiği için tarayıcı her karede sayfayı yeniden çizmez. Ana sayfadaki
kutular ve adımlar başvurunun gerçek verisinden hesaplanır.

### Commit önerisi (arayüz, sırayla)
1. `frontend/src/tema.css`, `frontend/src/yazitipi/cormorant-garamond-latin-500-normal.woff2`,
   `frontend/src/yazitipi/cormorant-garamond-latin-ext-500-normal.woff2`, `frontend/src/yazitipi/OFL-cormorant.txt`
   — "Tema siyah ve füme tonlarla yenilendi, akış renkleri ve giriş paneli renkleri eklendi"
2. `frontend/src/stil.css` — "Yavaş akan arka plan, yarı saydam kartlar, yeni düğme ve rozet görünümü"
3. `frontend/src/ortak.tsx` — "Üst çubuk ve yatay menü şeridi; telefonda menü üstten açılıyor"
4. `frontend/src/sayfalar/AnaSayfa.tsx` — "Öğrenci ana sayfasında özet kutuları ve adım çizgisi"
5. `frontend/src/sayfalar/Giris.tsx`, `frontend/src/sayfalar/Vitrin.tsx` — "Giriş ekranı ikiye bölündü, sağda tanıtım paneli"
6. `docs/durum.md` — git'e ekleniyorsa ayrı: "Durum belgesi güncellendi"

### 22 Ara: arayüzün ikinci sürümü (commitlenmedi)
Yukarıdaki 20 Aralık bölümünde üst çubuk, menü şeridi, giriş ekranı ve ana sayfa için yazılanların yerine geçer.
- Üst çubuk (`ortak.tsx`): marka, menü, tema ve kimlik tek, yüzen, hap biçimli bir çubukta. Kimlikte adın baş harfleri.
  1180 pikselin altında ad gizlenir, 900 ve altında menü ☰ ile çubuğun altında kart olarak açılır. Klavye ve Esc aynı.
- Öğrenci ana sayfası (`AnaSayfa.tsx`): solda sıradaki iş ve ilerleme halkası (biten adım / 5), sağda özet kutuları
  (döneme kalan gün, belgeler, defter ve vlog teslimi). Altında numaralı adımlar. Değerler yine API'den.
- Giriş (`Giris.tsx`, `Vitrin.tsx`): form kartsız ve büyük başlıklı, kod kutusu geniş aralıklı. Sağdaki panel yuvarlak
  köşeli; bölümler alt kenarda tek şeritte.
- Ortak görünüm (`stil.css`, `tema.css`): büyük başlıklar, 22 px kart köşesi, hap düğmeler (`--kose-hap`), durum sekmeleri
  tek parça, tablo satırı üzerine gelince belirginleşir. Renkler değişmedi, kontrast tablosu geçerli.
- Sayfa geçişi (`yonlendirme.tsx`): tarayıcı destekliyorsa View Transitions ile içerik yumuşakça değişir, çubuk sabit kalır.
- Hoca ekranları (`/hoca/...`): `<html data-ekran="yogun">`; kartlar opak, akış %35 opaklıkta ve 60 saniyelik turda.
- Hareketi kapatma düğmesi yok (kullanıcı istemedi). Sistemin "hareketi azalt" ayarına uyulur (`stil.css` sonu).
- Karar: chatbot yüzen balon olmayacak, sayfanın içinde duracak (5. aşama, `yol_haritası.md` 8. bölüm).
- Playwright 8 senaryo geçiyor. Arka uca dokunulmadı.
- Commit önerisi: yukarıdaki arayüz commitleri aynı dosyalarla geçerli; ek olarak `frontend/src/yonlendirme.tsx`
  — "Sayfalar arasında yumuşak geçiş".
- Sınav için kısa özet: İlerleme halkası, her adım için bir parça çizen bir SVG'dir; biten adım sayısı başvurunun
  durumundan hesaplanır. Sayfa geçişinde tarayıcı eski ve yeni görüntünün resmini alıp aralarını kendisi canlandırır.

## Yeni başvuru kuralları (23 Ara; bitti, commitlenmedi)

Kural metni: `güncel_ayarlar.md` 3. bölüm. Bu bölüm yukarıdaki eski kayıtlarda geçen "20 gün", "özel izin"
ve "komisyon başkanı" anlatımlarının yerine geçer.

### Ne yapıldı
- **10 gün:** `tarih.basvuru_son_gunu` ve `tarih.gec_basvuru_mu`; gün sayısı `teslim_en_az_gun_once` ayarından
  (artık 10). Süre `basvurular.ilk_gonderim_gunu`'ne göre hesaplanır. Geç başvuru 54. maddede "hocaya düşer"
  olur, durdurmaz; denetim raporunun 21. maddesi "yanlış" yazar. Öğrenciye `sure_uyarisi` metni gider.
- **Staj başladıysa** 18. madde durdurur; bugün ve geçmiş günler başlangıç seçeneklerinden çıktı.
- **15 / 16 Temmuz:** `donemler.kapanis` öğrenciye yazılan gündür (15 Temmuz). Sistem `kapanis_ek_gun` (1)
  kadar sonra kapanır. "Bugün" Türkiye saatine göredir (`saat.TURKIYE`); sunucu UTC'de çalışsa da gece doğru kapanır.
- **Süre esnetme:** geç başvuruyu onaylarken gerekçe zorunlu (yoksa 422), `sure_esnetme` izni ve işlem kaydı oluşur.
- **Tek öğrenciye açma:** `POST /api/hoca/basvurular/{id}/donem-ac`; gerekçe zorunlu, yalnızca komisyon.
  Öğrencinin "Özel izin iste" düğmesi ve ucu kaldırıldı.
- **Gizlilik:** `KOMISYON_IZINLERI` öğrenciye giden yanıttan sunucuda çıkarılır; yalnızca ekranda gizlenmiyor.
- **İki komisyon üyesi:** `baskan@ornek.test` ve `uye@ornek.test`. Kodda rolün adı `Rol.baskan` olarak kaldı,
  ekranda "Komisyon üyesi" yazar. Karar verilirken başvuru satırı kilitlenir; iki üye aynı anda basarsa ikincisi 409 alır.
- Göç `a6c9e3f1d574`: yalnızca eski varsayılan değerleri değiştirir, panelden değiştirilmiş değere dokunmaz.
  Eski verili bir veritabanında ileri, geri, ileri denendi.
- Arayüzde iki küçük düzeltme: telefonda adım rozetleri çizginin üstüne binmiyor; panelde form sürümü kutuları
  diğer kutularla aynı görünüyor.

### Testler
pytest 444 geçiyor (26 yeni). Playwright 9 senaryo geçiyor (yeni: 06, dönem kapandıktan sonra açma, süre esnetme ve öğrencinin
bunu görmemesi). TypeScript denetimi ve derleme temiz.

### Nasıl denenir (başvuru kuralları)
Deneme sitesinde bugün 1 Haziran 2027'dir, giriş kodu 246810'dur. Günü değiştirmek için (yalnızca geliştirmede çalışır):
`curl -X PUT localhost:5174/api/gelistirme/bugun -H "Content-Type: application/json" -d '{"bugun":"2027-06-28"}'`
Geri almak için aynı komutta `{"bugun":null}` yaz.
1. Günü 28 Haziran yap, `ogrenci1@ornek.test` ile gir, 5 Temmuz'u seç: "Stajınız geçersiz sayılabilir" çıkar.
   `ornek_formlar/EK-1_01_hatasiz_ucretsiz.pdf` yükle, EK-3'ü onayla ve gönder: başvuru gider.
2. Gizli pencerede `uye@ornek.test` ile gir (Öğretmen sekmesi), başvuruyu aç, Onayla: gerekçe istenir. Yaz ve onayla;
   "Durum geçmişi"nde "Süre esnetildi" ve adın görünür. Öğrenci ekranında yalnızca onay yazar.
3. Günü 16 Temmuz yap: başvuru hâlâ açık. 17 Temmuz yap: kapalı.
4. 17 Temmuz'da `ogrenci3@ornek.test` ile 19 Temmuz'u seç, `EK-1_03_faks_bos.pdf` yükle. Komisyon ekranında başvuru
   "Öğrencide" sekmesindedir; aç, "Bu öğrenci için dönemi aç" de. Öğrencinin ekranından "dönem kapalı" yazısı kalkar.

### Sınav için kısa özet (başvuru kuralları)
Kuralın sayıları koda gömülü değil, ayarlardan okunuyor; hoca 10 günü panelden değiştirebilir. Öğrencinin görmemesi
gereken bilgi ekranda gizlenmiyor, sunucudan hiç gönderilmiyor; tarayıcının ağ sekmesine bakan da göremez. Gün sınırı
Türkiye saatiyle hesaplanıyor, çünkü sunucunun saati üç saat geridedir ve başvuru 17 Temmuz'da üç saat fazla açık kalırdı.
İki üye aynı anda karar verirse veritabanı satırı kilitlenir: ikinci istek bekler, kararın verilmiş olduğunu görür ve reddedilir.

### Commit önerisi (başvuru kuralları, sırayla)
Önce yukarıdaki arayüz commitleri. `ortak.tsx`, `stil.css`, `AnaSayfa.tsx` ve bazı hoca sayfaları iki işte de değişti;
en kolayı arayüzle birlikte 3. commitle göndermek.
1. `backend/app/`, `backend/alembic/versions/a6c9e3f1d574_basvuru_kurallari.py`, `.env.example`, `docker-compose.e2e.yml`
   — "Başvuru süresi 10 gün oldu, geç başvuru uyarısı, komisyonun süre esnetmesi ve ikinci komisyon üyesi eklendi"
2. `backend/tests/` — "Başvuru süresi, dönem kapanışı ve komisyon yetkisi testleri eklendi"
3. `frontend/src/` — "Arayüz yenilendi; geç başvuru uyarısı ve komisyonun süre ekranları eklendi"
4. `e2e/testler/` — "Dönem kapandıktan sonra açma ve süre esnetme uçtan uca senaryosu eklendi"
5. `docs/güncel_ayarlar.md`, `docs/durum.md` — "Başvuru kuralları ve durum belgesi güncellendi"

## Üyelik ve roller (23 Ara; bitti, commitlenmedi)
Hocanın 4. promptu. İskelet, veritabanı ve e-posta koduyla giriş zaten vardı, dokunulmadı.

### Ne yapıldı
- **Roller:** `Rol.baskan` (komisyon başkanı) ve yeni `Rol.uye` (komisyon üyesi). `KOMISYON = (baskan, uye)`: karar, belge,
  toplu işlem ve panel yetkileri aynı. Hesapları yalnızca başkan yönetir (`hesap_api.py`, `/hoca/hesaplar`).
  Önceki bölümdeki "iki üye de `Rol.baskan`" notu artık geçerli değil. Danışman ve büro rolleri duruyor.
- **Üyelik:** `/uye-ol`. Numara, okul e-postası, ad soyad, telefon; gelen kod doğru girilince hesap açılır (`giris.py`,
  `hesaplar.py`). Numara veritabanında tekildir. Okul adresinin başındaki numara yazılanla aynı olmalıdır.
- **Giriş:** numara ya da e-posta yazılır, kod hesabın adresine gider. Şifre yok.
- **E-posta gönderimi:** `eposta.py`, SMTP ayarları `.env`'de. Boşsa geliştirmede kod terminale yazılır. `.test` adreslerine
  e-posta gönderilmez.
- **Microsoft ile giriş:** `microsoft_giris.py`. `.env`'deki üç MICROSOFT_ değeri dolmadan kapalıdır ve düğme görünmez.
  Gerçek bir okul hesabıyla denenmedi; testlerde Microsoft'un yanıtı taklit ediliyor.
- **Kişisel bilgiler:** `kisisel.py`. T.C., IBAN, doğum tarihi ve öğrenci telefonu danışmana ve büroya sunucudan "Gizli" gider.
  EK-3 Excel'ini büro indiremez, komisyon indirip iletir. "Göster" ile açma komisyonda kayda geçer (`gizli_bilgi_acildi`).
- Göç `c8d2f4a6b913`: eski verili veritabanında ileri, geri, ileri denendi. Aynı numara iki hesaptaysa ilk hesapta kalır,
  diğerinde silinir; o öğrenci girişte numarasını yeniden yazar.

### Testler
pytest 500 geçiyor (56 yeni). Playwright 11 senaryo geçiyor (yeni: üye olma, başkanın hesap ekranı; 02'de T.C. gösterme,
05'te numarayla giriş). TypeScript denetimi ve derleme temiz.

### Nasıl denenir (üyelik ve roller)
Deneme sitesi `http://localhost:5174`, kod 246810.
1. "Üye ol": numara `202313709950`. E-posta kutusu kendiliğinden dolar; deneme sitesi yalnızca uydurma adres kabul ettiği
   için onu `yeni@ornek.test` yap. Kodu gir: hesap açılır.
2. Çıkış yap, `202313709901` numarasıyla gir (hazır deneme öğrencisi).
3. Öğretmen sekmesinden `baskan@ornek.test` ile gir: menüde "Hesaplar" var. `uye@ornek.test` ile girince yok.
4. Gönderilmiş bir başvuruyu `danisman@ornek.test` ile aç: T.C. kimlik no yerine "Gizli" yazar.

### Sınav için kısa özet (üyelik ve roller)
Numara gizli bir bilgi değildir, bu yüzden tek başına giriş için yetmez; kod her zaman hesabın kayıtlı e-postasına gider.
Okul adresinin içinde numara olduğu için kimse başkasının numarasıyla üye olamaz. Gizli bilgiler ekranda saklanmıyor,
yetkisi olmayana sunucudan hiç gönderilmiyor. Microsoft girişinde şifreyi biz görmeyiz: kişi Microsoft'un sayfasında girer,
bize imzalı bir kimlik belgesi gelir ve imzası kontrol edilir. Hesap e-postayla değil Microsoft'un değişmeyen kişi
numarasıyla eşlenir, çünkü e-posta adresi sonradan başkasına verilebilir.

### Commit önerisi (üyelik ve roller, sırayla)
Önce yukarıdaki commitler. Aynı dosyalar birkaç işte değiştiği için hepsini birlikte göndermek de olur.
1. `backend/app/`, `backend/alembic/versions/c8d2f4a6b913_uyelik_ve_roller.py`, `.env.example`
   — "Numarayla üyelik, komisyon üyesi rolü, Microsoft girişi ve kişisel bilgi gizliliği eklendi"
2. `backend/tests/` — "Üyelik, hesap, Microsoft girişi ve gizlilik testleri eklendi"
3. `frontend/src/` — "Üye ol ve Hesaplar ekranları eklendi"
4. `e2e/testler/` — "Üyelik ve hesap senaryoları eklendi"
5. `docs/güncel_ayarlar.md`, `docs/durum.md` — "Üyelik kuralları ve durum belgesi güncellendi"

## Adım adım başvuru ve dönem içi staj (23 Ara; bitti, commitlenmedi)
Hocanın 5. promptu. Belge okuma, kontroller, EK-3 ekranı ve Excel'i zaten vardı; EK-3'e yeni bir şey eklenmedi.

### Ne yapıldı
- **Taslak:** `basvuru_formlari` tablosu (`basvuru_formu.py`, `form_api.py`). T.C. ve IBAN şifreli. 1-3. adımlar yazdıkça
  kaydedilir (`useAdimKaydi`); 4. adımda tarih kaydedilince başvuru açılır, o zamana kadar hoca görmez.
- **Adımlar:** alanlar ve kuralları `form_alanlari.py`'de. Ekranlar `BasvuruAdimlari.tsx`, `StajGunleri.tsx`, `Belgeler.tsx`,
  `Ek3.tsx`; üstteki adım çubuğu `adimlar.tsx`. `/basvurum/form` kalınan adımı açar.
- **Dolu form:** `form_doldur.py` resmî Word dosyasını doldurur (python-docx). Yazın EK-1, dönem içinde EK-1A, seçilirse EK-2.
- **Tek PDF:** `POST imzali-form`. EK-2 varsa ilk sayfa EK-1, kalanı EK-2 olur (`pdf_inceleme.ilk_sayfayi_ayir`).
- **Dönem içi staj:** en az 3 gün, ders beyanı, seçilen ilk günde başlama; 21 ve 22. kontroller artık çalışıyor.
- **EK-2** yalnızca devlet katkısı seçilince istenir. **56. kontrol:** yazılan bilgi formdakinden farklıysa komisyona işaretlenir.
- "Ayın 10'u" ayarını hiçbir kod kullanmıyordu, panelden kaldırıldı.
- Göç `d1e7b3f5a928`: ileri, geri, ileri denendi. Panelden eklenmiş 56 ve üstü maddelerin numarası 100 artar.

### Testler
pytest'in bütün testleri geçiyor (yeni: `test_basvuru_formu.py`, 34 test). Playwright 12 senaryo geçiyor (yeni: 10, dönem içi
ve taslak). TypeScript denetimi ve derleme temiz.

### Nasıl denenir (adım adım başvuru)
Deneme sitesi `http://localhost:5174`, kod 246810.
1. `ogrenci2@ornek.test`: adımları doldur, EK-2'yi seç, 4. adımda 12 Temmuz'u ve cumartesiyi seç, formları indir. İmzalı form yerine
   `ornek_formlar/EK-1_ve_EK-2_02_tek_pdf.pdf` dosyasını yükle: ikiye ayrılır.
2. `ogrenci4@ornek.test`: dönem içi stajı seç, 14 Haziran 2027, pazartesi, salı, çarşamba. `EK-1A_10_donem_ici.pdf` yükle.
3. Bir adımı yarıda bırakıp çık, yeniden gir: yazdıkların durur.

### Sınav için kısa özet (adım adım başvuru)
Her adım ayrı kaydedilir; eksik bilgi kaydı durdurmaz, yalnızca göndermeyi durdurur. Kurallar sunucudadır, ekran yalnızca
sonucu gösterir. Sistem resmî formu kendisi doldurduğu için yazım hatası azalır. Yüklenen form yine okunur ve yazılanlarla
karşılaştırılır, çünkü öğrenci imzadan önce kâğıtta değişiklik yapmış olabilir. IBAN'ın başındaki iki kontrol rakamı hesapla
doğrulanır (mod 97); bu, hesabın gerçekten var olduğunu göstermez.

### Commit önerisi (adım adım başvuru, sırayla)
Önce yukarıdaki commitler. Aynı dosyalar birkaç işte değiştiği için hepsini birlikte göndermek de olur.
1. `backend/app/`, `backend/requirements.txt`, `backend/alembic/versions/d1e7b3f5a928_adim_adim_basvuru.py`
   — "Adım adım başvuru taslağı, dolu form indirme ve dönem içi staj eklendi"
2. `backend/tests/`, `ornek_formlar/` — "Başvuru formu testleri ve uydurma EK-1A örneği eklendi"
3. `frontend/src/` — "Altı adımlı başvuru ekranları eklendi"
4. `e2e/testler/` — "Dönem içi staj ve taslak senaryosu eklendi"
5. `docs/güncel_ayarlar.md`, `docs/durum.md` — "Başvuru formu kuralları ve durum belgesi güncellendi"

## Staj tarihleri ve tatiller (23 Ara; bitti, commitlenmedi)
Hocanın 6. promptu. Bitiş hesabı ve cumartesi beyanı zaten vardı. Yukarıdaki eski kayıtlarda geçen "izin isteği" (pazartesi dışı
başlangıç için) artık yok.

### Ne yapıldı
- **Gün sayısı:** öğrenci yazar (`basvurular.gun_sayisi`); önizleme 1-60 arası her sayıyı hesaplar, kaydetmek için paneldeki staj
  süresi (20) gerekir.
- **Pazartesi önerilir:** başka günde gerekçe aynı ekranda yazılır (`baslangic_gerekcesi`). 15. kontrol gerekçeyi komisyona işaretler.
  İzin isteme ve cevaplama ekranları, uçları kaldırıldı.
- **Sayılmayan günler:** `tarih.sayilmama_nedeni`; API `sayilmayanlar` döndürür, `StajGunleri.tsx` takvimin altında gösterir.
- **Tatiller:** `tatiller` tablosu yönetim panelinden düzenlenir (`panel.py`, `takvim.py`, `Tatiller.tsx`). Önizleme, geçmiş ve
  geri alma panelin geri kalanıyla aynı. Yıl eklerken yalnızca iki bayramın ilk günü yazılır.
- **Yarım gün:** sayılmaz (kullanıcı onayladı, 23 Ara); paneldeki anahtarla değişir (`yarim_gun_sayilir`).
- Tatil değişince onaylanmamış başvuruların bitişi yenilenir (`basvuru_islemleri.bitisi_yenile`).
- Göç `e5b8c2d7f491`: ileri, geri, ileri denendi. Eski izin isteğindeki açıklama gerekçe olarak taşınır.

### Testler
pytest'in bütün testleri geçiyor (yeni: `test_staj_gunleri.py`). Playwright 14 senaryo geçiyor (yeni: 11, pazartesi dışı başlangıç;
komisyonun tatil eklemesi). TypeScript denetimi ve derleme temiz.

### Nasıl denenir (staj tarihleri)
Deneme sitesi `http://localhost:5174`, kod 246810.
1. `ogrenci1@ornek.test`: ilk üç adımı geç, 4. adımda "Başka bir gün seç" ile 13 Temmuz 2027'yi yaz. Gerekçe kutusu çıkar; bitiş
   10 Ağustos olur, 15 Temmuz tatil olarak listelenir.
2. Gün sayısını 10 yap: bitiş değişir ama kaydedilemez. Cumartesiyi işaretle: bitiş 5 Ağustos'a gelir (20 günde).
3. `baskan@ornek.test`, Yönetim paneli, "Resmî tatiller": 22 Temmuz 2027'yi ekle, kaydet; öğrencinin bitişi bir gün ileri gider.
4. "Yeni yıl ekle": 2028 için iki bayramın ilk gününü yaz; öbür tatiller kendiliğinden gelir.

### Sınav için kısa özet (staj tarihleri)
Bitiş tarihi, başlangıçtan ileri gün gün giderek bulunur: her gün için "neden sayılmaz?" sorusu sorulur, neden yoksa iş günü bir
artar. Aynı fonksiyon hem hesapta hem ekrandaki listede kullanıldığı için ikisi çelişmez. Bayramlar ay takvimine bağlı olduğundan
her yıl yaklaşık 11 gün öne gelir; bu yüzden koda değil veritabanına yazılır.

### Commit önerisi (staj tarihleri, sırayla)
Önce yukarıdaki commitler. Hepsini birlikte göndermek de olur.
1. `backend/app/`, `backend/alembic/versions/e5b8c2d7f491_staj_tarihleri.py`
   — "Staj gün sayısı, başlangıç gerekçesi ve düzenlenebilir tatiller eklendi"
2. `backend/tests/` — "Staj günleri ve tatil testleri eklendi"
3. `frontend/src/` — "Staj tarihleri ekranı ve komisyonun tatil bölümü yenilendi"
4. `e2e/testler/` — "Pazartesi dışı başlangıç ve tatil senaryoları eklendi"
5. `docs/güncel_ayarlar.md`, `docs/durum.md` — "Staj tarihi kuralları ve durum belgesi güncellendi"

## Dönem içi stajda okul belgeleri (23 Ara; bitti, commitlenmedi)
Hocanın 7. promptu.

### Ne yapıldı
- **Durum sorusu:** 4. adımda, yalnızca dönem içi stajda: dersleri devam ediyor ya da mezun durumda. Dersi devam eden ders
  günlerini işaretler. Bilgiler `basvuru_formlari.bilgiler` içinde (`ders_durumu`, `ders_gunleri`, `ders_beyani`).
- **Okul belgeleri adımı** (`OkulBelgeleri.tsx`): ders programı ve transkript, mezunda yalnızca transkript. Yaz stajında adım yok.
  Belge türleri `PROGRAM` ve `TRANSKRIPT`; okuma kuyruğuna girmez, yapay zekâya gitmez.
- **57. kontrol** eksik belgeyi durdurur, **58. kontrol** ders ve staj günü çakışmasını komisyona işaretler.
- Komisyon belgeleri inceleme ekranında görür. Danışman, büro ve başka öğrenci açamaz.
- Göç `f2a9d4c6e813`: ileri, geri, ileri denendi. Panelden eklenmiş 57 ve üstü maddelerin numarası 100 artar.

### Testler
pytest'in bütün testleri geçiyor (yeni: `test_okul_belgeleri.py`). Playwright 15 senaryo geçiyor (10. senaryo genişledi; yeni:
komisyonun belgeleri görmesi). TypeScript denetimi temiz.

### Nasıl denenir (okul belgeleri)
Deneme sitesi `http://localhost:5174`, kod 246810.
1. `ogrenci4@ornek.test`: ilk üç adımı geç, 4. adımda dönem içi stajı ve "Derslerim devam ediyor"u seç. Ders günü salı; staj günleri
   pazartesi, salı, çarşamba: çakışma uyarısı çıkar.
2. Kaydet: "Okul belgeleri" adımı açılır. Birini yüklemeden gönderme denenirse sistem eksik belgeyi yazar.
3. "Derslerimi bitirdim"i seç: yalnızca transkript istenir. Yaz stajını seç: adım kaybolur.
4. Gönderdikten sonra `baskan@ornek.test`: incelemede iki belge ve çakışma görünür.

### Sınav için kısa özet (okul belgeleri)
Hangi belgenin isteneceğine tek fonksiyon karar verir (`form_alanlari.okul_belgeleri`); ekran, yükleme ve kontrol aynı listeyi
kullanır. Çakışma, iki gün kümesinin kesişimidir. Durdurmaz, çünkü devam zorunluluğu olmayan dersin gününde staj yapılabilir;
bunu programdan sistem değil komisyon anlar.

### Commit önerisi (okul belgeleri, sırayla)
Önce yukarıdaki commitler. Hepsini birlikte göndermek de olur.
1. `backend/app/`, `backend/alembic/versions/f2a9d4c6e813_okul_belgeleri.py`
   — "Dönem içi stajda öğrenci durumu ve okul belgeleri eklendi"
2. `backend/tests/` — "Okul belgeleri testleri eklendi"
3. `frontend/src/` — "Okul belgeleri adımı ve ders günü uyarısı eklendi"
4. `e2e/testler/` — "Okul belgeleri senaryoları eklendi"
5. `docs/güncel_ayarlar.md`, `docs/durum.md` — "Dönem içi staj kuralları ve durum belgesi güncellendi"

## Komisyon incelemesi (23 Ara; bitti, commitlenmedi)
Hocanın 8. promptu. Liste, durum sekmeleri, arama, yan yana belge ve bilgi, üç karar düğmesi önceden vardı.

### Ne yapıldı
- Yeni durum `incelemede`. `POST /api/hoca/basvurular/{id}/incelemeye-al`; kim ve ne zaman `basvurular.inceleyen_id`,
  `inceleme_zamani` ve işlem kaydında. Listede "İncelenen" sekmesi. Karar yalnızca bu durumda verilir.
- `POST /api/basvurular/{id}/geri-cek`: yalnızca `komisyonda` iken.
- Kilit: değişiklik yapan her uç `basvuru_islemleri.degistirilebilir_mi` çağırır ve başvuru satırını kilitler; geri çekme ile
  incelemeye alma aynı anda gelirse yalnızca biri geçer.
- Kısmi düzeltme: `basvurular.duzeltme_kisimlari`; açık kısımları `acik_kisimlar` hesaplar, ekran da onu kullanır. Komisyon,
  öğrencideki düzeltme isteğini sonradan değiştirebilir.
- Bildirimler: `bildirimler` tablosu, `app/bildirimler.py`, ana sayfada "Bildirimler". E-posta karardan sonra arka planda gider;
  gidemezse karar etkilenmez. Telegram kendi sırasında eklenecek.
- Belge silme ucu hiç yok; öğrenci belgeyi yenisiyle değiştirir, eskisi kayıtta kalır.
- Göç `a7b3e5d9c124`: ileri, geri, ileri denendi. Geri alınınca "İncelemede" olanlar "Komisyonda" olur.

### Testler
pytest'in bütün testleri geçiyor (yeni: `test_inceleme.py`, 19 test). Playwright 16 senaryo geçiyor (yeni: geri çekme, kilit ve kısmi
düzeltme). TypeScript denetimi temiz.

### Nasıl denenir (inceleme)
Deneme sitesi `http://localhost:5174`, kod 246810. İki ayrı tarayıcı penceresi (biri gizli) kullan.
1. Öğrenciyle başvuru gönder. "Başvurunun durumu" sayfasında "Başvurumu geri çek"i dene, yeniden gönder.
2. `baskan@ornek.test`: başvuruyu aç, "İncelemeye Al"a bas. Öğrencide geri çekme düğmesi kalkar, bildirim gelir.
3. "Düzeltme İste": bir kısım seç, not yaz, gönder. Öğrencide yalnızca o kısım açılır.
4. Öğrenci düzeltip gönderir; komisyon yeniden incelemeye alıp onaylar.

### Sınav için kısa özet (inceleme)
Başvuru bir durum makinesidir: komisyonda, incelemede, sonra onay, düzeltme ya da ret. Ekranda düğmeyi gizlemek yetmez, istek elle de
gönderilebilir; bu yüzden kilit sunucudadır. İki istek aynı anda gelirse veritabanı satır kilidi (`SELECT ... FOR UPDATE`) birini
bekletir, ikincisi yeni durumu görüp reddedilir.

### Commit önerisi (inceleme, sırayla)
Önce yukarıdaki commitler. Hepsini birlikte göndermek de olur.
1. `backend/app/`, `backend/alembic/versions/a7b3e5d9c124_komisyon_inceleme.py`
   — "İncelemeye alma, geri çekme, kısmi düzeltme ve bildirimler eklendi"
2. `backend/tests/` — "Komisyon incelemesi testleri eklendi"
3. `frontend/src/` — "Komisyon ve öğrenci ekranlarına inceleme kilidi ve bildirimler eklendi"
4. `e2e/testler/` — "İnceleme senaryoları eklendi"
5. `docs/güncel_ayarlar.md`, `docs/durum.md` — "İnceleme kuralları ve durum belgesi güncellendi"

## Portal (23 Ara; bitti, commitlenmedi)
Planın 3. adımı: ana sayfa, belgeler, 17 adımlık rehber. Üçü de giriş istemez.

### Ne yapıldı
- `app/portal_api.py`: `GET /api/portal` başvuru dönemini, rehberde geçen sayıları, form sürümlerini ve yayındaki duyuruları verir. Kişisel
  bilgi ve duyuruyu ekleyenin adı yoktur. `/api/duyurular` yalnızca komisyona açıktır.
- `duyurular` tablosu, göç `b9c4d1e7f238` (ileri, geri, ileri denendi). Duyuru silinmez, yayından kalkar; işlemler kayda geçer.
- `/api/bos-formlar/{tur}` artık giriş istemez ve sicil fişini de verir. El kitabı, yönerge, zorunluluk belgesi, defter kapağı ve defter
  sayfası okulun sitesine bağlantıdır (`bilgiler.ts`).
- `rehber.tsx`: sıra bölümün staj süreci sayfasından, kurallar `güncel_ayarlar.md`'den. Süre, tarih ve şartlar panelden okunur; kapatılan
  şartın adımında "Bu dönem istenmiyor" yazar.
- `/` adresi giriş yapanlara da açılır; girişten sonra herkes yine kendi sayfasına gider. Üstteki ad ana sayfaya bağlantıdır.
- Menüye üç öğe geldiği için ☰ 1100 pikselde başlar. Hoca menüsünde genel sayfalardan yalnızca "Ana sayfa" görünür.

### Testler
pytest'in bütün testleri geçiyor (yeni: `test_portal.py`, 23 test). Playwright 18 senaryo geçiyor (yeni: portal, duyuru).

### Nasıl denenir (portal)
1. Giriş yapmadan `http://localhost:5174` adresini aç; "Staj rehberi" ve "Belgeler" sayfalarına gir, bir form indir.
2. `baskan@ornek.test` ile gir (kod 246810), "Duyurular"dan duyuru ekle; girişsiz pencerede ana sayfayı yenile.
3. "Yönetim paneli"nden vlogu kapat; rehberin 16. adımında "Bu dönem istenmiyor" yazar.

### Sınav için kısa özet (portal)
Ana sayfa herkese açıktır, bu yüzden tek bir uç yalnızca gösterilecek bilgiyi döndürür. Rehberdeki sayılar metne yazılmaz, ayarlardan gelir:
komisyon süreyi değiştirince rehber de değişir.

### Commit önerisi (portal, sırayla)
1. `backend/app/`, `backend/alembic/versions/b9c4d1e7f238_duyurular.py` — "Portal bilgileri ve duyurular eklendi"
2. `backend/tests/` — "Portal testleri eklendi"
3. `frontend/src/` — "Ana sayfa, staj rehberi, belgeler ve duyuru ekranı eklendi"
4. `e2e/testler/` — "Portal senaryoları eklendi"
5. `docs/güncel_ayarlar.md`, `docs/durum.md` — "Portal belgeleri güncellendi"

## SGK listesi, iptal ve tarih değişikliği talebi (23 Ara; bitti, commitlenmedi)
Hocanın 10. isteği.

### Ne yapıldı
- `app/sgk_listesi.py`: onaylı stajları başladıkları haftaya göre toplar ve EK-3 şablonuyla Excel yapar. Belgelerde ayrı SGK formu olmadığı
  için şablon aynıdır. Hatırlatma aynı dosyadadır; zamanlayıcı 5 dakikada bir bakar, günde en çok bir bildirim yazar.
- `app/talepler.py`, `app/talep_api.py`: `GET /api/talepler`, `POST /api/basvurular/{id}/talep` ve `/talep/geri-al`,
  `POST /api/hoca/basvurular/{id}/talep-karari`.
- `talepler` tablosu ve `talep_en_az_gun_once` ayarı (5), göç `c1d6e8f3a254` (ileri, geri, ileri denendi). Bir başvurunun tek bekleyen talebi
  olur; bunu veritabanındaki koşullu tekil dizin de sağlar.
- Bildirimler artık komisyona ve büroya da gider; "Başvurular" sayfasında görünür.
- Ekran: "Toplu işlem"in 1. adımı haftalık listeler oldu, bütün dönemi indirme düğmesi duruyor. "Başvurular"a "Talepler" sekmesi, incelemeye
  talep kartı, öğrencinin ana sayfasına ve sonuç sayfasına "İptal ve tarih değişikliği" kartı eklendi.

### Testler
pytest'in bütün testleri geçiyor (yeni: `test_sgk_listesi.py`, `test_talepler.py`). Playwright 19 senaryo geçiyor (yeni: tarih değişikliği
talebi).

### Nasıl denenir (SGK ve talep)
1. `ogrenci1@ornek.test` ile başvuru gönder, `uye@ornek.test` ile incelemeye alıp onayla (kod 246810).
2. "Toplu işlem"de haftanın satırından "Listeyi indir".
3. Öğrencide "Tarih değişikliği iste", nedenini yaz, gönder. Komisyonda "Başvurular" > "Talepler" > İncele > "Yeni tarihi kabul et".
4. "Toplu işlem"de öğrenci yeni haftasında ve iletilmemiş görünür.

### Sınav için kısa özet (SGK ve talep)
Liste ayrı bir yerde tutulmaz, her açılışta başvurulardan hesaplanır; bu yüzden geç onaylanan ya da tarihi değişen öğrenci kendiliğinden doğru
haftada görünür. Hatırlatmanın aynı gün ikinci kez gitmemesi işlem kaydına bakılarak sağlanır.

### Commit önerisi (SGK ve talep, sırayla)
1. `backend/app/`, `backend/alembic/versions/c1d6e8f3a254_sgk_ve_talepler.py` — "Haftalık SGK listesi, iptal ve tarih değişikliği talebi eklendi"
2. `backend/tests/` — "SGK listesi ve talep testleri eklendi"
3. `frontend/src/` — "SGK listeleri ve talep ekranları eklendi"
4. `e2e/testler/` — "Tarih değişikliği talebi senaryosu eklendi"
5. `docs/güncel_ayarlar.md`, `docs/durum.md` — "SGK ve talep kuralları güncellendi"

## Staj sonu (23 Ara; bitti, commitlenmedi)
Hocanın staj sonu istekleri (kalan promptların ilki).

### Ne yapıldı
- `app/staj_sonu.py`: teslim süresi (yazda güz yarıyılı + 30 gün, dönem içinde bitiş + 30 gün), istenen belgeler, öğrencinin yüklemesi ve
  gönderimi, komisyonun elden teslim işareti, defteri isteme, düzeltme, sicil fişi notları, sonuç ve sonucu geri alma.
- `app/staj_sonu_api.py`: öğrenci için `GET /api/staj-sonu`, belge yükleme, vlog ve danışman, gönderme; komisyon için
  `/api/hoca/basvurular/{id}/staj-sonu/...` uçları.
- `app/hatirlatma.py`: bütün hatırlatmalar tek yerde (başvuru son günü, düzeltme, onay gelmedi, SGK, teslim 10/3/1 gün ve süre geçince).
- `staj_sonu` tablosu, `basarisiz` durumu, göç `d3b7f0a5c918` (ileri, geri, ileri denendi). Ayarlar: `teslim_suresi_gun` 30 (eski
  `teslim_suresi_ay`'ın yerine), `teslim_hatirlatma_gun` 10, `en_buyuk_defter_mb` 50, `sicil_gecme_ortalamasi` 2.
- Bölümün sitesindeki defter kapağı ve sayfa şablonu `bos_formlar/` içinde (kişisel üst bilgisi temizlendi), Belgeler sayfasından iner.
- Ekran: öğrenci menüsüne "Staj sonu" sayfası (`sayfalar/StajSonu.tsx`); incelemeye "Staj sonu" bölümü (`sayfalar/hoca/StajSonuBolumu.tsx`);
  "Başvurular"da "Değerlendirme" ve "Biten" sekmeleri. Öğrenci menüsünden "Ana sayfa" kalktı (logo oraya götürür), menü 1280 pikselde sığsın diye.
- Başvuru formu açılınca da stajı biten başvuru "Belgeler bekleniyor" olur.

### Testler
pytest'in bütün testleri geçiyor (yeni: `test_staj_sonu.py`). Playwright 20 senaryo geçiyor (yeni: staj sonu baştan sona).

### Nasıl denenir (staj sonu)
1. Onaylı bir başvuru hazırla (SGK bölümündeki 1. adım).
2. Geliştirmede bugünü stajın bitişinden sonraya al: `PUT /api/gelistirme/bugun` gövdesi `{"bugun": "2027-08-16"}` (API belgesinden).
3. Öğrencide "Staj sonu": defter PDF'i, vlog bağlantısı, danışman, "Belgelerimi gönder".
4. Komisyonda "Başvurular" > "Değerlendirme" > İncele > "Staj sonu": elden teslimi işaretle, notları seç, "Stajı kabul et". Danışmanın
   bildirimlerine düşer.

### Sınav için kısa özet (staj sonu)
Staj bitince başvuru teslim aşamasına geçer. Öğrencinin yükledikleri okuma servisine gitmez; yalnızca PDF'in sayfa sayısı sayılır. Elden
verilenler için komisyon işaret koyar, işaretin kimde ve ne zaman olduğu kayda geçer. Sicil fişinin notları yalnızca komisyona görünür.
Bütün günler kabul edilince staj tamamlanır ve danışmana bildirim gider.

### Commit önerisi (staj sonu, sırayla)
1. `backend/app/`, `backend/alembic/versions/d3b7f0a5c918_staj_sonu.py`, `bos_formlar/Defter_*.docx` — "Staj sonu teslimi ve değerlendirmesi eklendi"
2. `backend/tests/` — "Staj sonu testleri eklendi"
3. `frontend/src/` — "Staj sonu ekranları eklendi"
4. `e2e/testler/` — "Staj sonu senaryosu eklendi"
5. `docs/güncel_ayarlar.md`, `docs/durum.md` — "Staj sonu kuralları yazıldı"

## Bildirimler: site içi ve e-posta (23 Ara; bitti, commitlenmedi)
Hocanın bildirim isteğinin ilk yarısı. PWA, Telegram ve Teams sonraki adımda.

### Ne yapıldı
- `app/bildirimler.py`: her bildirimin bir konusu var (başvuru durumu, düzeltme isteği, süre hatırlatması, soru cevabı, komisyon işi) ve
  tıklanınca gidilecek sayfası. Site içi bildirim her zaman yazılır; diğer kanallar kişinin ayarına göre.
- `app/kanallar/`: her kanal (şimdilik e-posta) aynı arayüze uyar. Yeni kanal buraya eklenir.
- `bildirim_gonderimleri` tablosu: her kanal için ayrı kayıt; gönderilemezse 1, 5, 30, 120 dakika sonra yeniden denenir, 5. denemeden
  sonra "hata" kalır. Zamanlayıcı her dakika bakar. Göç `e7c4a1b9d260` (ileri, geri, ileri denendi).
- `app/bildirim_api.py`: liste (sayfa sayfa), okunmamış sayısı, okundu, kişinin kanal ayarları.
- Ekran: üst çubukta zil ve okunmamış sayısı; `/bildirimler` sayfası (öğrenci ve komisyon için), eskileri göster, "Bildirimler nereye
  gelsin?" ayarı.

### Testler
pytest'in bütün testleri geçiyor (yeni: `test_bildirimler.py`). Playwright 20 senaryo geçiyor.

### Commit önerisi (bildirimler, sırayla)
1. `backend/app/`, `backend/alembic/versions/e7c4a1b9d260_bildirim_kanallari.py` — "Bildirim kanalları ve yeniden deneme eklendi"
2. `backend/tests/` — "Bildirim testleri eklendi"
3. `frontend/src/` — "Bildirim sayfası ve zil eklendi"
4. `docs/` — "Bildirim kuralları yazıldı"

## Soru-cevap (23 Ara; bitti, commitlenmedi)
Hocanın soru-cevap isteği.

### Ne yapıldı
- `app/soru_cevap.py`: benzer soru arama (kelime köklerinin örtüşmesi), yapay zekâya sorma, komisyona gönderme, komisyonun cevabı,
  yayına alma, geçmiş yılların toplu yüklenmesi, kişisel bilgiyi gizleme.
- `app/okuma/yapay_zeka.py`: soru-cevabın ve sıradaki imza/kaşe kontrolünün kullanacağı yapay zekâ bağlantısı (Claude ve Gemini).
  `.env`'de `YAPAY_ZEKA_SAGLAYICI` boşsa kapalıdır; anahtarlar yalnızca `STAJ_CLAUDE_KEY` ve `STAJ_GEMINI_KEY`'den okunur.
- `app/soru_cevap_api.py`: herkese açık liste ve arama, öğrencinin sorusu, "tatmin olmadım", komisyonun listesi, cevabı, yayını,
  toplu yükleme ve örnek CSV.
- `sorular` tablosu, göç `a4c8e2f1b735` (ileri, geri, ileri denendi). Backend `docs/` klasörünü salt okunur görür (kaynak belge).
- Ekran: girişsiz "Soru-cevap" sayfası (`sayfalar/SoruCevap.tsx`); komisyon menüsünde "Sorular" (`sayfalar/hoca/Sorular.tsx`).
  Menü 1280 pikselde sığsın diye öğrenci menüsünden "Bize ulaşın", komisyon menüsünden "Ana sayfa" kalktı (ana sayfadan ve logodan gidilir).

### Testler
pytest'in bütün testleri geçiyor (yeni: `test_soru_cevap.py`; yapay zekâ sahtedir, internete çıkmaz). Playwright 21 senaryo geçiyor
(yeni: soru-cevap baştan sona).

### Commit önerisi (soru-cevap, sırayla)
1. `backend/app/`, `backend/alembic/versions/a4c8e2f1b735_soru_cevap.py`, `backend/requirements.txt`, `.env.example`,
   `docker-compose*.yml` — "Soru-cevap bölümü eklendi"
2. `backend/tests/test_soru_cevap.py` — "Soru-cevap testleri eklendi"
3. `frontend/src/` — "Soru-cevap ekranları eklendi"
4. `e2e/testler/` — "Soru-cevap senaryosu eklendi"
5. `docs/` — "Soru-cevap kuralları yazıldı"

## İmza ve kaşe kontrolü (23 Ara; bitti, commitlenmedi)
Hocanın 9. isteği.

### Ne yapıldı
- `app/imza_kontrolu.py`: imzalı EK-1 ya da EK-1A yüklenince "bekliyor" olur; zamanlayıcı yapay zekâya sorar (öğrenci imzası, işyeri
  imzası, işyeri kaşesi, ıslak mı resim mi; her birine gerekçe). Kapalıysa ya da çalışmazsa "Elle kontrol gerekli". Başvurunun
  durumu hiç değişmez.
- `app/imza_kontrolu_api.py`: komisyonun "Yeniden kontrol et"i. `belgeler.imza_kontrolu` sütunu, göç `b6d1f3a8c492`.
- `app/okuma/claude.py`: Claude okuyucusu artık çalışıyor (`OKUMA_SAGLAYICI=claude`), Gemini ile aynı talimat ve şema.
- Ekran: `sayfalar/ImzaKontrolu.tsx`; öğrencide formun kartında ve gönderme ekranında, komisyonda inceleme ekranında.

### Testler
pytest'in bütün testleri geçiyor (yeni: `test_imza_kontrolu.py`, yapay zekâ sahte). Playwright 21 senaryo geçiyor.

### Commit önerisi (imza ve kaşe, sırayla)
1. `backend/app/`, `backend/alembic/versions/b6d1f3a8c492_imza_kontrolu.py` — "İmza ve kaşe kontrolü eklendi"
2. `backend/tests/test_imza_kontrolu.py` — "İmza ve kaşe kontrolü testleri eklendi"
3. `frontend/src/`, `e2e/testler/` — "İmza ve kaşe kontrolü ekranda gösterildi"
4. `docs/` — "İmza ve kaşe kontrolü kuralları yazıldı"

## Telegram, telefon bildirimi (PWA) ve Teams (23 Ara; bitti, commitlenmedi)
Hocanın bildirim isteğinin ikinci yarısı.

### Ne yapıldı
- `app/kanallar/telegram.py`: tek kullanımlık bağlantı (`t.me/<bot>?start=<kod>`, 15 dk), botu 20 saniyede bir yoklama
  (`getUpdates`; web kancası gerekmez), `/durdur`. Engellenen botta bağlantı kalkar.
- `app/kanallar/telefon.py`: Web Push (pywebpush, VAPID). Her cihaz ayrı abonelik; 404/410 dönen abonelik silinir.
  Anahtar üretimi: `python -m app.vapid_uret`.
- `app/kanallar/teams.py`: komisyon bildirimi Teams kanalına Adaptive Card olarak bir kez gider (Workflows web kancası).
- Tablolar: `kullanicilar.telegram_sohbet_id`, `kanal_baglanti_kodlari`, `push_abonelikleri`; göç `c3e5a7b9d104`.
- Uçlar: `/api/bildirimler/telegram/bagla`, `DELETE /api/bildirimler/telegram`, `/api/bildirimler/telefon/anahtar`,
  `/api/bildirimler/telefon`, `/api/bildirimler/telefon/sil`.
- Ön yüz: `public/manifest.webmanifest`, `public/sw.js` (yalnızca bildirim; önbellek yok), simgeler, `src/telefon.ts`;
  Bildirimler sayfasında "Telegram'ı bağla" ve "Bu cihazda aç".

### Testler
pytest'in bütün testleri geçiyor (728; yeni: `test_kanallar.py`, dış servisler sahte). Playwright 21 senaryo geçiyor.

### Commit önerisi (sırayla)
1. `backend/app/`, `backend/alembic/versions/c3e5a7b9d104_telegram_ve_telefon.py`, `.env.example` — "Telegram, telefon ve Teams bildirimi eklendi"
2. `backend/tests/` — "Bildirim kanalı testleri eklendi"
3. `frontend/` — "PWA ve bildirim bağlama ekranı eklendi"
4. `docs/` — "Bildirim kanalı kuralları yazıldı"

## Baştan sona deneme (23 Ara; bitti, commitlenmedi)
Hocanın "öğrenci ve komisyon rolleriyle baştan sona test et" isteği. `tests/test_bastan_sona.py` her senaryoyu API üzerinden
öğrencinin başvurusundan komisyonun kararına (gerekiyorsa staj sonuna) kadar yürütür; ekran tarafını Playwright senaryoları sınar.

| Senaryo | Sonuç | Nerede sınanıyor |
|---|---|---|
| Yaz stajı: başvuru, onay, defter, vlog, elden teslim, sicil, kabul, danışmana bildirim | Çalışıyor | test_bastan_sona, Playwright "staj sonu" |
| Dönem içi, dersi devam eden: ders programı + transkript | Çalışıyor | test_bastan_sona, Playwright 10 |
| Dönem içi, mezun: yalnızca transkript | Çalışıyor | test_bastan_sona, test_okul_belgeleri |
| EK-2'li ücretli staj: iki form, EK-3 işletme bilgileri, dekont | Çalışıyor | test_bastan_sona, Playwright 02 |
| Bayrama denk gelen tarih: bayram günleri sayılmaz, bayram günü başlanamaz | Çalışıyor | test_bastan_sona, test_tarih |
| 10 günden az kala başvuru: uyarı, komisyon gerekçeyle onaylar | Çalışıyor | test_bastan_sona, Playwright 06 |
| İncelemeye alınmış başvuruyu geri çekme: kilitli | Çalışıyor | test_bastan_sona, Playwright |
| İmzasız form: kontrol maddesi ve imza kontrolü uyarır, reddetmez | Çalışıyor | test_bastan_sona |
| Onaydan sonra iptal talebi: komisyon kabul edince iptal | Çalışıyor | test_bastan_sona, test_talepler |
| Defter teslimi ve düzeltme isteği | Çalışıyor | test_bastan_sona, Playwright "staj sonu" |
| Soru-cevap: komisyona gider, cevap herkese açık, soran görünmez | Çalışıyor | test_bastan_sona, Playwright |

Bulunan ve düzeltilen: `pywebpush` 2.5, projedeki `cryptography` 44 ile kurulmuyordu; 2.3'e indirildi (aynı işlev).
Gerçek servis olmadan sınanamayanlar: Gmail ile e-posta, Telegram botu, telefon bildirimi, Teams kanalı, Claude/Gemini.
Bunların kodu sahte servislerle sınandı; ayarlar girilince elle denenmeli.

## Yayın (HTTPS) ve yedek (23 Ara; bitti, commitlenmedi)
- `yayin/docker-compose.yayin.yml`: db (kapı açmaz), backend (`ORTAM=uretim`, tek işçi), web (Caddy: ön yüzün derlenmiş hali,
  `/api` yönlendirmesi, otomatik HTTPS, 60 MB yükleme sınırı, güvenlik başlıkları), yedek (her gece 03.00).
- `yayin/Dockerfile.web`, `yayin/Caddyfile`, `yayin/yedekle.sh`, `yayin/yedek_dongusu.sh`, `yayin/geri_yukle.sh`.
- `yayin/YAYINA_ALMA.md`: SSH anahtarı, Docker, 80/443 boş değilse var olan nginx'e site ekleme (B yolu), DNS, .env, başlatma,
  yedek, geri yükleme, güncelleme.
- Burada Docker ile denendi: A yolu (HTTPS, http→https, 61 MB'lık yükleme 413), B yolu (127.0.0.1:8080), yedek alma ve geri yükleme.
  Bulunan ve düzeltilen: aynı dakikada alınan iki yedek birbirinin üstüne yazılıyordu (dosya adına saniye eklendi).

### Commit önerisi
1. `yayin/`, `.env.example`, `.gitignore` — "Sunucuda HTTPS ile yayın ve yedekleme eklendi"
2. `backend/tests/test_bastan_sona.py`, `backend/requirements.txt`, `e2e/` — "Baştan sona senaryolar eklendi"

## Staj sohbeti / chatbot (24 Ara; bitti, commitlenmedi)
- `app/sohbet.py`, `app/sohbet_api.py` (`POST /api/sohbet`, giriş ister, saatte 30 soru): güncel_ayarlar.md bölümlere ayrılır,
  soruya en yakın 6 bölüm + panel değerleri + yayındaki soru-cevaplar yapay zekâya verilir. Cevap kaynak kimliği göstermezse
  ya da verilmemiş kaynak gösterirse "bilmiyorum" sayılır. Staj dışı soru reddedilir.
- Ön yüz: `sayfalar/Sohbet.tsx`, `src/sohbet.ts` (yapay zekâ kapalıyken rehberde ve soru-cevapta yerel arama).
  Staj rehberinde ve staj tarihleri adımında (ekrandaki tarihlerle).
- Düzeltme: soru-cevap ve sohbetteki gizleme 12 haneli öğrenci numarasını gizlemiyordu (9-11 hane aranıyordu).
- Testler: `test_sohbet.py` (15 soruluk deneme setinde doğru bölüm kaynaklarda; kaynaksız cevap gösterilmiyor), Playwright 21.

### Commit önerisi
1. `backend/app/sohbet*.py`, `backend/app/main.py`, `backend/app/soru_cevap.py` — "Staj sohbeti eklendi"
2. `backend/tests/test_sohbet.py` — "Staj sohbeti testleri eklendi"
3. `frontend/src/`, `e2e/testler/` — "Sohbet kutusu rehbere ve tarih ekranına eklendi"
4. `docs/` — "Sohbet kuralları yazıldı"

## Yerel yapay zekâ: kişisel veri içeren işler (24 Ara; bitti, commitlenmedi)
elif'in isteği: kişisel veriye dokunan kısımlar yerelde, sohbet ve soru-cevap bulutta normal çalışsın.
- `app/okuma/yapay_zeka.py`: `OllamaYapayZeka` (POST /api/chat, JSON şeması `format`'ta, PDF sayfaları pypdfium2 ile PNG,
  en çok 4 sayfa, 150 dpi). `imza_yapay_zekasi_olustur`: imza kontrolü artık kendi ayarında (`IMZA_KONTROLU_SAGLAYICI`).
- `app/okuma/yerel.py`: `YerelOkuyucu` (`OKUMA_SAGLAYICI=yerel`). Ayarlar: `YEREL_MODEL_ADRESI`, `YEREL_MODEL` (qwen3-vl:8b).
- docker-compose (geliştirme ve yayın): `ollama` servisi, `--profile yerel`; dışarıya kapı yok.
- Gerçek modelle denenemedi (burada model indirilemiyor); istekler sahte Ollama ile sınandı (`test_yerel_model.py`).

### Commit önerisi
1. `backend/app/okuma/`, `backend/app/imza_kontrolu*.py`, `backend/app/yapilandirma.py`, `backend/requirements.txt` — "Yerel model ile okuma ve imza kontrolü"
2. `backend/tests/` — "Yerel model testleri"
3. `docker-compose.yml`, `yayin/`, `.env.example`, `docs/` — "Yerel model kurulumu yazıldı"

## Animasyonlar ve BAÜN logosu (24 Ara; elif istedi, commitlenmedi)
- `frontend/src/sahne.tsx` + `sahne.css`: sayfa başlıklarının yanında konuya uygun 19 hareketli çizim. Staj tarihlerinde
  yaprakları sırayla dönen renkli takvim; rehberde dolan patika, belgelerde yelpaze açan kâğıtlar, bildirimde sallanan zil,
  staj sonunda yazan kalemli defter, imzalı formda imza ve kaşe, komisyonda işaretlenen liste, panelde dönen dişliler vb.
- `SayfaBasi` adrese göre sahneyi kendisi seçer; kendi başlığını çizen sayfalar `SahneliBas` kullanır. Ana sayfada çanta.
- Çizimler yalnızca görünüştür (aria-hidden), "hareketi azalt" seçiliyse durur, 420 pikselin altında gizlenir.
- sahne.css kuralları `.sahne` altına sınırlandı: önce aynı sınıf adları (takvim, zil, nokta) asıl takvimi,
  üst çubuktaki zili ve adım numaralarını da etkiliyordu.
- `frontend/src/resim/baun-logo.png`: üst çubukta ve giriş ekranının sağ panelinde üniversite logosu.
- Uçtan uca 21/21, tsc temiz, üretim derlemesi çalışıyor.

### Commit önerisi
1. `frontend/src/sahne.tsx`, `frontend/src/sahne.css`, `frontend/src/main.tsx`, `frontend/src/ortak.tsx`, sayfalar — "Sayfalara hareketli çizimler"
2. `frontend/src/resim/baun-logo.png`, `frontend/src/sayfalar/Vitrin.tsx`, `frontend/src/stil.css` — "BAÜN logosu"
3. `docs/durum.md` — "Durum güncellendi"

## Canlı mor degrade tasarım (24 Ara; elif seçti, commitlenmedi)
- `frontend/src/tema.css`: açık tema lavanta zemin, indigo #5b3df5 ana renk; koyu tema gece moru. Yeni değişkenler:
  `--ana-degrade` (düğmeler), `--baslik-degrade` (sayfa başlıkları), `--zemin-arka` (sayfa zemini).
- `frontend/src/stil.css`: düğme ve h1 degradeyi kullanır; yazdırmada ve yüksek kontrast modunda başlık düz renge döner.
- Kontrast (WCAG): düğme yazısı beyaz/#5b3df5 6.1, beyaz/#9b34d8 5.4; soluk yazı #5e5a78/beyaz 6.5;
  koyu temada #aaa5c8/#17142b 7.6. Hepsi AA (4.5) üstünde. Uçtan uca 21/21.
- Düzeltmeler: degrade başlıkta harf altları kesilmesin diye h1'e alt boşluk; üst çubuk 1366 ve 1440 pikselde
  taşıyordu, menü bağlantılarının yan boşluğu 14'ten 12 piksele indi, ad 1320 pikselin altında gizlenir.

### Commit önerisi
1. `frontend/src/tema.css`, `frontend/src/stil.css`, `docs/durum.md` — "Canlı mor degrade tasarım"

## Gece işleri (24 Ara; bitti, commitlenmedi)
- Telefon bildirimi: sw.js sitede doğru sunuluyor (200, text/javascript); elif'in bilgisayarında normal Chrome'da kaydoldu.
  Yüklenmeyen, uygulamanın içindeki deneme tarayıcısıydı. Bildirimler sayfası artık http (güvenli olmayan) adreste
  "yalnızca https adresinde açılır" diyor; önce "desteklemiyor" diyordu (`frontend/src/telefon.ts`, `Bildirimler.tsx`).
- Yetki taraması: `tests/test_yetki_taramasi.py` uç noktaları uygulamadan okur. Girişsiz istek yalnızca açık uçlarda
  geçer; her rol kendine kapalı uçta 403 alır; öğrenci başkasının başvurusuna, formuna, belgesine ulaşamaz;
  geliştirme saati üretimde kapalı. Açık bulunmadı.
- Gözlem (değiştirilmedi): danışman ve büro başvuru listesinin tamamını görür, kişisel bilgiler "Gizli" yazar.
- Temizlik: testlerdeki kullanılmayan importlar kaldırıldı. Sunucu testleri 784/784, uçtan uca 21/21.

### Commit önerisi
1. `frontend/src/telefon.ts`, `frontend/src/sayfalar/Bildirimler.tsx` — "Bildirim https uyarısı"
2. `backend/tests/` — "Uç noktaların yetki taraması, test temizliği"
3. `docs/durum.md` — "Durum güncellendi"

## Kalan
- EK-3 bugünkü haliyle kalıyor (kullanıcı onayladı, 23 Ara); öğrenciye ayrı EK-3 indirme eklenmez.
- 4. aşama ve arayüz yenileme bitti; portal da bitti, chatbot kullanıcı onaylayınca.
- Onaylı planın sırası: chatbot, bildirim, staj sonu, yerel yapay zekâ ve PWA, prova.

## Dosyalar
- frontend/src: `api.ts` (istekler, tipler), `yonlendirme.tsx` (adresler), `main.tsx` (giriş/rol
  denetimi, sayfa seçimi), `durum.ts` (belge hali, sorunlar), `kancalar.ts` (veri, kendiliğinden
  yenileme), `ortak.tsx`, `bicim.ts` (tarih, Evet/Hayır), `tema.css` (renkler yalnızca burada),
  `stil.css`, `tema.ts` (tema seçimi), `menu.ts` (menü listesi), `bilgiler.ts` (iletişim),
  `adimlar.tsx` (adım çubuğu),
  `sayfalar/` (Giris, AnaSayfa, BasvuruAdimlari, StajGunleri, OkulBelgeleri, Belgeler, Ek3, Sonuc, Bildirimler,
  BizeUlasin, Portal, Rehber, Formlar), `rehber.tsx` (17 adımın metni).
- `docker-compose.sahte.yml`: geliştirme ortamını sahte okuyucuyla açar.
- `docker-compose.e2e.yml`: ayrı test ortamı (backend-e2e, frontend-e2e :5174, playwright).
  Veritabanı staj_e2e her açılışta sıfırlanır (`backend/app/e2e_hazirla.py`), belgeler veri/e2e.
  .env okunmaz; sahte okuyucu, SAHTE_BUGUN=2027-06-01, E2E_GIRIS_KODU=246810.
- `e2e/`: package.json (@playwright/test 1.66.0), playwright.config.ts, testler/.

## Adresler
Girişsiz: `/` (ana sayfa), `/staj-rehberi`, `/belgeler`.
`/giris`, `/uye-ol`, `/ilk-giris`, `/basvurum`, `/basvurum/form`, `/basvurum/bilgiler`,
`/basvurum/isyeri`, `/basvurum/yetkili`, `/basvurum/staj-gunleri`, `/basvurum/okul-belgeleri`, `/basvurum/belgeler`,
`/basvurum/ek3`, `/basvurum/sonuc`, `/bize-ulasin` (girişsiz), `/hoca/basvurular`, `/hoca/basvurular/{id}`,
`/hoca/toplu-islem` (komisyon, büro), `/hoca/yonetim` (komisyon), `/hoca/duyurular` (komisyon), `/hoca/hesaplar` (başkan).

## Komutlar
- Sahte okuyucuyla geliştirme: `docker compose -f docker-compose.yml -f docker-compose.sahte.yml up -d`
- Testler: `docker compose run --rm backend pytest -q` (requirements değişince önce `docker compose build backend`)
- Tip denetimi: `docker compose exec -T frontend npx tsc -b`
- Uçtan uca (iki komut; ilki veritabanını sıfırlar):
  `docker compose -f docker-compose.yml -f docker-compose.e2e.yml --profile e2e up -d --force-recreate --wait backend-e2e frontend-e2e`
  `docker compose -f docker-compose.yml -f docker-compose.e2e.yml --profile e2e run --rm playwright`

## Verilen kararlar
- (20 Ara, kullanıcı) Bildirimler Telegram ve e-postayla gider; WhatsApp çıktı.
- (20 Ara, kullanıcı) Gerçek belgeyle küçük deneme (PoC) en sonda, 8. aşamanın başında yapılır.
- (20 Ara, kullanıcı) Arayüz örnek görsellere göre yenilendi (ek aşama).
- (18 Ara, kullanıcı) Öğrenci numaraları 12 haneye çevrildi; PDF'lerin içindeki eski numara değişmedi.
- (18 Ara, kullanıcı) EK-1 başlık kutusu: karar modelin ("baslik_kutusu_gecerli"); 5 alan okunur ve
  mesaja yazılır; emin değilse hocaya. EK-1A ve EK-2'de kod karar verir (eski kural).
- Yapıştırılmış imza/kaşe: model yapıştırılmış derse öğrenci yeni belge yükler; model emin değilse ya da
  PDF'de ayrı resim (sayfanın yarısından küçük) ya da başka öğrencide tekrar varsa hocaya düşer.
- Bir alanın boşluğuna yalnızca bir madde baksın diye: kaşe istisnalı alanlar 4'ten çıkar (48, 49);
  52 açıkken 13 ve 26 biçime bakmaz; 55 açıkken EK-1'de 16 çalışmaz; 47-49 açıkken 8 yalnızca öğrenci
  e-postası ve faksa bakar.
- "durur" sonuçları (dönem kapalı, bütünleme bitmedi) belge hatası değil, sayfa üstünde gösterilir.
- Okunamayan belgede yalnızca "Yeni belge yükle" var.
- E2E_GIRIS_KODU yalnızca ORTAM=gelistirme iken kullanılır (testi var); üretimde yok sayılır.
- EK-3 onay kutusu işaretlenince sunucuya onay gider; onaydan geri dönüş yok (API'de yok).
  Belge ya da bilgi değişince sunucu onayı kendisi sıfırlar.
- Son teslim gününe hafta sonu kaydırması yapılmaz (tablodaki 2 Ekim 2027 de cumartesi).
- İletişim kartında yalnızca "Numarayı değiştir" var; denendi, çalışıyor.

### Giriş paneli: koyu mor ve animasyon (24 Aralık 2026)
- Açık temada giriş ekranının sağ paneli parlak mordan (#3a1fb8) koyu gece moruna (degrade #1d1352 → #34195f) alındı; sayfa zemini de bir ton daha sakin.
- Paneldeki bina çizgileri açılışta kendini çizer, düğümler nabız atar, pencereler sırayla yanar, renkli küçük parçacıklar yükselir, alt kartlar sırayla gelir, "BAÜN" yazısı hafifçe parlar. Hareket azaltma açıksa hepsi durur.
- Uçtan uca testler 21/21.
- Önerilen commit: "Giriş paneli koyulaştırıldı ve hareketlendirildi"

### Soru-cevap yazısı ve "Asistana sor" düğmesi (24 Aralık 2026)
- Mesaj kutusunda yazı ile bağlantı karışıkken her parça ayrı satıra düşüyordu ("Soru sormak için / giriş yap / ."). `Kutu` artık böyle içeriği tek parça tutuyor.
- Hoca olmayanlara her sayfada sağ altta "Asistana sor" düğmesi; staj rehberindeki sohbet kutusuna iner ve yazma alanını seçer. Telefonda yalnızca simge.
- Girişsiz soru-cevap sayfasında da asistan kutusu var (öğrencinin kendi soru formu zaten benzer soruyu arıyor, ona ayrıca gösterilmez).
- Sohbet giriş alanının etiketi "Asistana sorun" oldu; uçtan uca testler buna göre. 21/21.
- Önerilen commit: "Soru-cevap yazısı düzeltildi, Asistana sor düğmesi eklendi"

### Deneme hesaplarının numaraları (24 Aralık 2026)
- Uydurma öğrenci hesaplarının numaraları gerçek numaralarla çakışıyordu (`2023137090NN` gerçek bir öğrencinin numarası olabilir; kullanıcı kendi numarasıyla üye olamadı). Hepsi `2023137099NN` yapıldı: başlangıç verisi, `beklenen.json`, testler, e2e, belgeler.
- Taranmış örnek formların görüntüsünde eski numara duruyor; not `ornek_formlar/BENI_OKU.md`'de.
- Arka uç 784 test geçti, uçtan uca 21/21.
- Önerilen commit: "Deneme hesaplarının numaraları gerçek numaralarla çakışmayacak şekilde değiştirildi"

### Yerel model: Mac'te ilk deneme ve düzeltmeler (24 Aralık 2026)
- Docker içinde 7,75 GB bellek yetmedi; Ollama kullanıcının Mac'ine doğrudan kuruldu (adres `http://host.docker.internal:11434`).
- İlk denemede düşünen model süreyi aştı; 6 alanla 5/6 doğru, bütün form bir seferde sorulunca neredeyse hepsi "okunamadı". İmza/kaşe 12 cevabın 11'i doğru.
- Düzeltmeler: varsayılan model `qwen3-vl:8b-instruct`; istekte `think: false` ve `num_ctx` (`YEREL_BAGLAM`, 8192); süre `YEREL_ZAMAN_ASIMI_SN` (900); form okumada alanlar `YEREL_ALAN_GRUBU` (8) kadarlık gruplar hâlinde, imza/kaşe/değerlendirme ayrı istekte sorulup birleştirilir; imza talimatındaki örnek cümle kaldırıldı (model aynen kopyalıyordu).
- Arka uç 786 test geçti.
- Önerilen commit: "Yerel model: düşünmeyen sürüm, büyük bağlam ve alan grupları"

### Giriş kodu e-postası gereksize düşmesin (24 Aralık 2026)
- Okul maili (Microsoft) Gmail'den gelen iletiyi Gereksiz klasörüne atıyor. E-postaya görünen ad ("BAÜN Staj Yönetim Sistemi"), Date ve Message-ID eklendi.
- Giriş ekranındaki mesaja "Birkaç dakikada gelmezse Gereksiz (Önemsiz) klasörüne de bak." eklendi.
- Kalıcı çözüm okulun kendi posta sunucusu ya da Microsoft ile giriş (hocaya sorulacak).
- Önerilen commit: "Giriş kodu e-postasına görünen ad, tarih ve ileti kimliği eklendi"
- Sonra geri alındı: görünen ad ve Message-ID eklendikten sonraki ilk kod okul mailine hiç ulaşmadı (önceki ikisi Gereksiz'e düşmüştü). Gmail adresinin "BAÜN" adıyla gelmesi taklit sayılmış olabilir. Gönderen artık ayardaki gibi; yalnızca Date eklenir. Önerilen commit: "Giriş kodu e-postasında gönderen ayardaki gibi"
- Mac'te ikinci deneme: alan grupları ortak şemayla (durum/deger/emin) sorulunca 29 alanın hepsi yine "okunamadı"; aynı 8 alan yalnızca değer olarak sorulunca 7'si doğru, 17-33 sn. Bu yüzden yerel okuyucu alan gruplarında yalnızca değer istiyor (boşsa/okunamıyorsa null), durumu kod dolduruyor; emin bilgisi yok, değerler öğrencinin EK-3 kontrolüne kalıyor. İmza/kaşe 12/11, gerekçeler tutarlı, form başına 2-3 dk.
- Önerilen commit: "Yerel okuyucu alanları yalnızca değer olarak soruyor"

### README (24 Aralık 2026)
- Görselli README: hareketli SVG başlık (`docs/gorseller/baslik.svg`, dönen takvim yaprağı), 12 ekran görüntüsü ve 3 GIF (`docs/gorseller/`, uydurma verilerle 5174'ten çekildi), özellik tablosu, kişisel veri bölümü, kurulum ve testler.
- Önerilen commit: "Görselli README eklendi"

## Bize ulaşın sayfası yenilendi (27 Aralık 2026)

- Teams notu, "E-posta adresleri" kartı (staj soruları, bölüm, SGK) ve "Telefon ve adres" kartı (bölüm telefonu, santral, komisyon odası, adres), altta "Soru sor" düğmesi (soru-cevap sayfasına gider).
- Bölüm e-postası, telefonu ve adresi ceng.balikesir.edu.tr/iletisim'den; değerler `frontend/src/bilgiler.ts` içinde `ILETISIM`.
- 31 Aralık 2026: hocanın bilgi sayfasındaki gibi örnek komisyon e-postası ve oda satırı kaldırıldı; staj soruları Soru-cevap bölümüne yönlenir, Teams notu da kalktı.
- e2e: yeni senaryo "bize ulaşın sayfası …" eklendi.

Commit önerisi: `Bize ulaşın sayfası: e-posta, telefon, adres kartları ve soru sor düğmesi`

## Vercel'de yayın hazırlığı (27 Aralık 2026)

Hoca "çalışan hali yayında olmalı, Vercel'de yerel modelin çalışmaması sorun değil" dedi. Yayında form okuma ve imza/kaşe kontrolü Gemini ile yapılır; yerel model kodu yedekte durur (Docker'da `OKUMA_SAGLAYICI=yerel`).

- `vercel.json` (Vercel Services: `site` ve `api`, `/api` arka uca), `vercel_giris.py` (Vercel varsayılanları), kökte `requirements.txt` ve `.python-version`.
- Dosya saklama ayrıldı: `DEPOLAMA=yerel` diske, `blob` Vercel Blob'un özel deposuna yazar (`belge_dosyasi.kaydet/oku`). Belgeler artık yoldan değil içerikten açılır.
- `SUNUCUSUZ=1`: zamanlayıcı yok; okuma ve imza kontrolü yüklemede, bildirimler veri değiştiren istekten sonra, hatırlatma ve yeniden denemeler günlük Cron'da (`/api/is/gunluk`, `CRON_SECRET`), Telegram web kancası (ilk "Telegram'ı bağla"da kurulur).
- Vercel'de dosya sınırı 4 MB (istek gövdesi sınırı 4,5 MB).
- Neon'un `postgresql://` adresi psycopg sürücüsüyle kullanılır.
- Testler: `tests/test_sunucusuz.py` (6). Backend tamamı ve e2e 22/22 geçti. `vercel build` yerelde başarılı.
- Kurulum adımları: `yayin/VERCEL.md`.

Commit önerisi: `Vercel'de yayın: Services, Blob depolama, sunucusuz çalışma, Telegram web kancası`

### Tanıtım (demo) girişi (27 Aralık 2026)

- `DEMO_GIRIS_KODU` doluysa yalnızca **var olan** uydurma `@ornek.test` hesapları bu sabit kodla girer, onlara e-posta gitmez. Gerçek adresler etkilenmez, sabit kodla yeni hesap açılamaz. Demo açıkken `ornek.test` kendiliğinden izinli alan adıdır.
- Başkan adresi gerçek bir adresse başlangıç verisi tanıtım için `baskan@ornek.test` uydurma başkan hesabını da açar.
- Testler: `test_giris.py`'ye 2 test.
