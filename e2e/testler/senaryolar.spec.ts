// Öğrencinin adım adım başvurusu baştan sona, örnek formlarla (ornek_formlar/beklenen.json).
import { expect, test, type BrowserContext, type Page } from "@playwright/test";
import {
  bosPdf,
  doluFormIndir, girisYap, gunleriKaydet, gunleriSec, hocaGirisi, ilkUcAdim, incelemeyeAl, imzaliFormYukle, kart, onaylaVeGonder, ornek,
  ucAdimiYaz, yatayKaydirmaYok,
} from "./yardimci";

test.describe.configure({ mode: "serial" });

// 10. senaryonun oturumu; aynı öğrenci bir dakika içinde yeni giriş kodu isteyemez.
let oturum10: Awaited<ReturnType<BrowserContext["storageState"]>>;
let oturum1: typeof oturum10;

test.describe("01: hatasız, ücretsiz staj (telefon genişliğinde)", () => {
  test.use({ viewport: { width: 390, height: 844 } });

  test("baştan sona gönderiliyor", async ({ page }) => {
    await girisYap(page, "ogrenci1@ornek.test");
    await expect(page.getByRole("heading", { name: "Staj başvurunu başlat" })).toBeVisible();
    await yatayKaydirmaYok(page);

    await ilkUcAdim(page, "EK-1_01_hatasiz_ucretsiz.pdf");
    await gunleriSec(page, "5 Temmuz", false);

    await yatayKaydirmaYok(page);
    expect(await doluFormIndir(page, "EK-1")).toBe("EK-1_202313709901.docx");
    await imzaliFormYukle(page, "EK-1_01_hatasiz_ucretsiz.pdf");
    // Okuma bitince sayfa kendiliğinden yenilenir.
    await expect(kart(page, "EK-1 kabul formu").getByText("Tamam", { exact: true })).toBeVisible();
    await expect(kart(page, "EK-2 ücret formu")).toHaveCount(0);
    await yatayKaydirmaYok(page);

    await page.goto("/basvurum");
    await expect(page.getByRole("heading", { name: "Belgelerin tamam" })).toBeVisible();
    // Yaz stajında son gün güz yarıyılının başlangıcına bağlı; 2027-2028 takvimi girilmedi.
    await expect(page.getByText("Teslim süresi güz yarıyılı başladıktan sonra 30 gündür.").first()).toBeVisible();
    await page.getByRole("link", { name: "Gözden geçir", exact: true }).click();

    await expect(page.getByRole("heading", { name: "EK-3 öğrenci bilgileri" })).toBeVisible();
    await expect(page.getByRole("heading", { name: "EK-3 işletme bilgileri" })).toHaveCount(0);
    await yatayKaydirmaYok(page);
    await onaylaVeGonder(page);
    await expect(page.getByText("hocana işaretli")).toHaveCount(0);

    // Gönderilen başvuru kilitlenir; yenileyince aynı sayfada kalınır.
    await page.reload();
    await expect(page.getByRole("heading", { name: "Başvurun gönderildi" })).toBeVisible();
    await page.goto("/basvurum/belgeler");
    await expect(page.getByText("Başvurun kilitli")).toBeVisible();
    oturum1 = await page.context().storageState();
  });
});

test("02: EK-2 seçiliyor, iki form dolu iniyor, tek PDF ikiye ayrılıyor", async ({ page }) => {
  await girisYap(page, "ogrenci2@ornek.test");
  await ilkUcAdim(page, "EK-1_02_hatasiz_ucretli.pdf", "EK-2_02_hatasiz_ucretli.pdf");
  await gunleriSec(page, "12 Temmuz", true);

  expect(await doluFormIndir(page, "EK-1")).toBe("EK-1_202313709902.docx");
  expect(await doluFormIndir(page, "EK-2")).toBe("EK-2_202313709902.docx");
  // Yalnızca ilk form yüklenirse sistem EK-2'nin eksik olduğunu söyler.
  await imzaliFormYukle(page, "EK-1_02_hatasiz_ucretli.pdf");
  await expect(page.getByText("Bu dosyada tek sayfa var.")).toBeVisible();
  await imzaliFormYukle(page, "EK-1_ve_EK-2_02_tek_pdf.pdf");
  await expect(kart(page, "EK-1 kabul formu").getByText("Tamam", { exact: true })).toBeVisible();
  await expect(kart(page, "EK-2 ücret formu").getByText("Tamam", { exact: true })).toBeVisible();

  await page.goto("/basvurum/ek3");
  await expect(page.getByRole("heading", { name: "EK-3 işletme bilgileri" })).toBeVisible();
  const isletme = page.getByRole("region", { name: "EK-3 işletme bilgileri" });
  await expect(isletme.getByRole("rowheader", { name: "Vergi numarası" })).toBeVisible();
  await expect(isletme.getByRole("rowheader", { name: "IBAN" })).toBeVisible();
  await expect(page.getByText("10000072662")).toHaveCount(0);
  await page.getByRole("button", { name: "T.C. kimlik no: tamamını göster" }).click();
  await expect(page.getByText("10000072662")).toBeVisible();
  await onaylaVeGonder(page);
});

test("05: numarasıyla giriyor; bitiş tarihi yanlış okunmuş, öğrenci doğrusunu yazıp gönderiyor", async ({ page }) => {
  await girisYap(page, "202313709905");
  await ilkUcAdim(page, "EK-1_05_bitis_tarihi_yanlis.pdf");
  await gunleriSec(page, "5 Temmuz", false);

  await imzaliFormYukle(page, "EK-1_05_bitis_tarihi_yanlis.pdf");
  const ek1 = kart(page, "EK-1 kabul formu");
  await expect(ek1.getByText("Düzeltme gerekiyor", { exact: true })).toBeVisible();

  // Hatada iki yol görünür.
  const hata = ek1.getByRole("alert").filter({ hasText: "Staj bitiş tarihi" }).first();
  await expect(hata.getByText("Yeni belge yükle")).toBeVisible();
  await hata.getByRole("button", { name: "Formumda doğru yazıyor, yanlış okunmuş" }).click();
  await expect(hata.getByText("hocana işaretli gider")).toBeVisible();
  await hata.getByLabel("Staj bitiş tarihi: formunda yazan").fill("2027-08-02");
  await hata.getByRole("button", { name: "Kaydet" }).click();

  await expect(ek1.getByText("Tamam", { exact: true })).toBeVisible();
  await expect(ek1.getByText("Düzelttiğin bilgiler hocana işaretli gidecek")).toBeVisible();

  await page.goto("/basvurum/ek3");
  await expect(page.getByText("Başvurun hocana işaretli gidecek")).toBeVisible();
  await onaylaVeGonder(page);
  await expect(page.getByText("Başvurun hocana işaretli gitti")).toBeVisible();
  await expect(page.getByText(/Staj bitiş tarihi: okunan "30 Temmuz 2027", senin yazdığın "2 Ağustos 2027"/)).toBeVisible();
});

test("09: doğum tarihi net okunamamış, EK-3'te sarı ve doldurulmadan onaylanamıyor", async ({ page }) => {
  await girisYap(page, "ogrenci3@ornek.test");
  await ilkUcAdim(page, "EK-1_09_sari_alan.pdf");
  await gunleriSec(page, "19 Temmuz", false);

  // Sahte okuyucu bu formda doğum tarihini okur ama emin olmaz (beklenen.json: emin_degil_alanlar).
  await imzaliFormYukle(page, "EK-1_09_sari_alan.pdf");
  await expect(kart(page, "EK-1 kabul formu").getByText("Tamam", { exact: true })).toBeVisible();

  await page.goto("/basvurum/ek3");
  const ogrenci = page.getByRole("region", { name: "EK-3 öğrenci bilgileri" });
  const satir = ogrenci.getByRole("row").filter({ has: page.getByRole("rowheader", { name: "Doğum tarihi" }) });
  await expect(satir).toHaveClass(/sari/);
  await expect(satir.getByText("Bu alan net okunamadı, formuna bakıp yaz")).toBeVisible();
  // Yalnızca bu satır sarı
  await expect(ogrenci.locator("tr.sari")).toHaveCount(1);

  // Doldurulmadan onaylanamaz
  await expect(page.getByText("1 sarı alan doldurulmadı")).toBeVisible();
  await expect(page.getByLabel("EK-3'ü okudum, onayladım")).toBeDisabled();
  await expect(page.getByRole("button", { name: "Başvuruyu gönder" })).toBeDisabled();

  await satir.getByLabel("Doğum tarihi").fill("2004-11-02");
  await satir.getByRole("button", { name: "Kaydet" }).click();
  await expect(satir).not.toHaveClass(/sari/);
  await expect(page.getByText("1 sarı alan doldurulmadı")).toHaveCount(0);
  await onaylaVeGonder(page);
});

test("10: dönem içi staj; taslak yarıda bırakılıyor, kaldığı yerden devam edip EK-1A ile gönderiyor", async ({ page }) => {
  await girisYap(page, "ogrenci4@ornek.test");
  await page.getByRole("link", { name: "Başvuruya başla" }).click();
  // Yanlış numara kaydedilir ama uyarı yazar; eksikle de sonraki adıma geçilebilir.
  await page.getByLabel("T.C. kimlik no").fill("10000075251");
  await page.getByLabel("Doğum tarihi").fill("2005-02-09");
  await expect(page.getByText("Taslak kaydedildi.")).toBeVisible();
  await expect(page.getByText("T.C. kimlik numarası geçerli değil.")).toBeVisible();
  await page.getByRole("link", { name: /^3\. adım, Yetkili/ }).click();
  await page.getByLabel("Unvanı").fill("Yazılım Müdürü");
  await page.goto("/basvurum");
  await expect(page.getByRole("heading", { name: "Taslağın duruyor" })).toBeVisible();
  await page.getByRole("link", { name: "Devam et" }).click();
  await expect(page.getByLabel("Doğum tarihi")).toHaveValue("2005-02-09");
  await expect(page.getByLabel("T.C. kimlik no")).toHaveValue(/•/);

  // Sorumlu mühendis yoksa o işyerinde staj yapılamaz.
  await page.getByRole("link", { name: /^2\. adım, İşyeri/ }).click();
  await page.getByRole("group", { name: "İşyerinde sorumlu mühendis var mı?" }).getByLabel("Hayır").check();
  await expect(page.getByText("Bu işyerinde staj yapamazsın")).toBeVisible();
  await expect(page.getByLabel("Sorumlu mühendisin adı soyadı")).toHaveCount(0);

  await page.goto("/basvurum");
  await page.getByRole("link", { name: "Devam et" }).click();
  await ucAdimiYaz(page, "EK-1A_10_donem_ici.pdf");

  await page.getByLabel("Dönem içi staj").check();
  const kaydet = page.getByRole("button", { name: "Kaydet ve devam et" });
  const dersGunleri = page.getByRole("group", { name: "Hangi günler dersin var?" });
  const stajGunleri = page.getByRole("group", { name: "Haftanın hangi günleri staj yapacaksın?" });
  await expect(dersGunleri).toHaveCount(0);
  await page.getByLabel("Derslerim devam ediyor").check();
  for (const gun of ["Salı", "Perşembe"]) await dersGunleri.getByRole("button", { name: gun, exact: true }).click();
  for (const gun of ["Pazartesi", "Salı"]) await stajGunleri.getByRole("button", { name: gun, exact: true }).click();
  await expect(page.getByText("Ders gününle çakışıyor: Salı")).toBeVisible();
  await page.getByLabel("Başlangıç günü").fill("2027-06-14");
  await expect(page.getByText("Stajın son günü")).toHaveCount(0);          // iki gün yetmez
  await stajGunleri.getByRole("button", { name: "Çarşamba", exact: true }).click();
  await expect(page.getByText("27 Temmuz Salı")).toBeVisible();
  await expect(kaydet).toBeDisabled();
  await page.getByLabel("Staj günlerimde devam zorunluluğu olan dersim yok").check();
  await yatayKaydirmaYok(page);
  await kaydet.click();

  // Okul belgeleri adımı: biri eksikken başvuru gönderilemez
  await expect(page.getByRole("heading", { name: "Okul belgeleri", level: 1 })).toBeVisible();
  await yatayKaydirmaYok(page);
  await page.getByLabel("Ders programı dosyası seç").setInputFiles(ornek("EK-1A_10_donem_ici.pdf"));
  await expect(kart(page, "Ders programı").getByText("Yüklendi", { exact: true })).toBeVisible();
  await expect(page.getByText("Eksik belgeyle başvuru gönderilemez.")).toBeVisible();
  await page.getByRole("link", { name: "Sonra yüklerim, forma geç" }).click();

  expect(await doluFormIndir(page, "EK-1A")).toBe("EK-1A_202313709904.docx");
  await imzaliFormYukle(page, "EK-1A_10_donem_ici.pdf");
  await expect(kart(page, "EK-1A kabul formu").getByText("Tamam", { exact: true })).toBeVisible();
  await page.goto("/basvurum/ek3");
  await expect(page.getByText(/Yüklenmeyen okul belgesi: transkript/)).toBeVisible();
  await page.goto("/basvurum");
  await expect(page.getByRole("heading", { name: "Okul belgelerini yükle" })).toBeVisible();
  await page.getByRole("link", { name: "Belgeleri yükle" }).click();
  await page.getByLabel("Transkript dosyası seç").setInputFiles(ornek("EK-1A_10_donem_ici.pdf"));
  await page.getByRole("link", { name: "Devam et" }).click();
  await page.getByRole("link", { name: "Gözden geçirmeye geç" }).click();
  await expect(page.getByText("Dönem içi staj, 14 Haziran 2027 – 27 Temmuz 2027")).toBeVisible();
  await onaylaVeGonder(page);
  oturum10 = await page.context().storageState();
});

test("11: pazartesi dışında başlıyor; gerekçe istenir, sayılmayan günler ve nedenleri yazar", async ({ page }) => {
  await girisYap(page, "ogrenci7@ornek.test");
  await ilkUcAdim(page, "EK-1_01_hatasiz_ucretsiz.pdf");
  await page.getByRole("button", { name: "Başka bir gün seç" }).click();
  await page.getByLabel("İstediğin başlangıç günü").fill("2027-07-13");
  await expect(page.getByText("10 Ağustos Salı")).toBeVisible();
  await expect(page.getByText("15 Temmuz Perşembe (Demokrasi ve Milli Birlik Günü)")).toBeVisible();
  const kaydet = page.getByRole("button", { name: "Kaydet ve devam et" });
  await expect(kaydet).toBeDisabled();

  // Cumartesi beyan edilince sayılır, bitiş öne gelir
  await page.getByLabel("İşyerim cumartesi de çalışıyor").check();
  await expect(page.getByText("5 Ağustos Perşembe")).toBeVisible();
  await page.getByLabel("İşyerim cumartesi de çalışıyor").uncheck();

  // Bitiş yazılan gün sayısına göre değişir; kuraldaki süre dışında kaydedilemez
  const gerekce = page.getByLabel("Neden pazartesi başlamıyorsun?");
  await gerekce.fill("İşyeri o hafta salı günü açılıyor.");
  await page.getByLabel("Staj gün sayısı (iş günü)").fill("10");
  await expect(page.getByText("27 Temmuz Salı")).toBeVisible();
  await expect(page.getByText(/Bir staj 20 iş günüdür/)).toBeVisible();
  await expect(kaydet).toBeDisabled();
  await page.getByLabel("Staj gün sayısı (iş günü)").fill("20");
  await expect(page.getByText("10 Ağustos Salı")).toBeVisible();
  await gunleriKaydet(page);

  await page.goto("/basvurum/staj-gunleri");
  await expect(gerekce).toHaveValue("İşyeri o hafta salı günü açılıyor.");

  // Tarih ekranındaki sohbet: yapay zekâ kapalıyken rehberden bulur; öğrenci isterse komisyona sorabilir
  const sohbet = page.getByRole("region", { name: "Tarihlerle ilgili sorun mu var?" });
  await sohbet.getByLabel("Asistana sorun").fill("Pazar günleri ve resmî tatiller sayılır mı?");
  await sohbet.getByRole("button", { name: "Sor", exact: true }).click();
  await expect(sohbet.getByText(/adım: Staj günlerini belirle/)).toBeVisible();
  await expect(sohbet.getByRole("button", { name: "Komisyona sor" })).toBeVisible();
  await yatayKaydirmaYok(page);
});

test("bize ulaşın sayfası iletişim bilgilerini ve soru sor düğmesini gösteriyor", async ({ page }) => {
  await page.goto("/bize-ulasin");
  await expect(page.getByText("Yanıt bulunamazsa sorun staj komisyonuna gider.")).toBeVisible();
  await expect(page.getByText("ornek.test")).toHaveCount(0);
  await expect(page.getByText("Komisyon odası")).toHaveCount(0);
  await expect(page.getByRole("heading", { name: "E-posta adresleri" })).toBeVisible();
  await expect(page.getByRole("link", { name: "ceng@balikesir.edu.tr" })).toHaveAttribute("href", "mailto:ceng@balikesir.edu.tr");
  await expect(page.getByRole("link", { name: "mfstaj@balikesir.edu.tr" })).toBeVisible();
  await expect(page.getByRole("link", { name: "+90 266 612 11 94" })).toHaveAttribute("href", "tel:+902666121194");
  await page.getByRole("link", { name: "Soru sor" }).click();
  await expect(page).toHaveURL(/\/soru-cevap$/);
  await yatayKaydirmaYok(page);
});

test("tema düğmesi açık ve koyu tema arasında geçiyor, seçim hatırlanıyor", async ({ page }) => {
  await page.emulateMedia({ colorScheme: "light" });
  await page.goto("/bize-ulasin");
  const kok = page.locator("html");
  const dugme = page.getByRole("button", { name: "Koyu tema" });
  await expect(kok).toHaveAttribute("data-tema", "acik");
  await expect(dugme).toHaveAttribute("aria-pressed", "false");
  const acikZemin = await page.evaluate(() => getComputedStyle(document.body).backgroundColor);

  await dugme.click();
  await expect(kok).toHaveAttribute("data-tema", "koyu");
  await expect(dugme).toHaveAttribute("aria-pressed", "true");
  expect(await page.evaluate(() => getComputedStyle(document.body).backgroundColor)).not.toBe(acikZemin);

  await page.reload();
  await expect(kok).toHaveAttribute("data-tema", "koyu");
});

test.describe("telefonda menü", () => {
  test.use({ viewport: { width: 390, height: 844 } });

  test("☰ ile açılıp kapanıyor, yatay kaydırma yok", async ({ page }) => {
    await page.goto("/giris");
    const menu = page.getByRole("button", { name: "Menü" });
    const bizeUlasin = page.getByRole("link", { name: "Bize ulaşın" });
    await expect(bizeUlasin).toBeHidden();
    await yatayKaydirmaYok(page);

    // Klavyeyle aç: odak menüdeki ilk bağlantıya geçer.
    await menu.focus();
    await page.keyboard.press("Enter");
    await expect(menu).toHaveAttribute("aria-expanded", "true");
    await expect(bizeUlasin).toBeVisible();
    await expect(page.getByRole("navigation", { name: "Ana menü" }).getByRole("link", { name: "Ana sayfa" })).toBeFocused();
    await expect(page.getByRole("link", { name: "Giriş yap" })).toBeVisible();
    await yatayKaydirmaYok(page);

    // Esc ile kapanır, odak ☰ düğmesine döner.
    await page.keyboard.press("Escape");
    await expect(bizeUlasin).toBeHidden();
    await expect(menu).toBeFocused();

    // Fareyle açıp bağlantıya basınca sayfa açılır, menü kapanır.
    await menu.click();
    await bizeUlasin.click();
    await expect(page).toHaveURL(/\/bize-ulasin$/);
    await expect(page.getByRole("heading", { name: "Bize ulaşın" })).toBeVisible();
    await expect(menu).toHaveAttribute("aria-expanded", "false");
    await yatayKaydirmaYok(page);
  });
});

test("portal: giriş yapmadan ana sayfa, 17 adımlık rehber ve belgeler açılıyor, form iniyor", async ({ page }) => {
  await page.goto("/");
  await expect(page).toHaveURL(/\/$/);
  await expect(page.getByRole("heading", { name: "Staj başvurunu buradan yap" })).toBeVisible();
  await expect(page.getByText("44 gün kaldı")).toBeVisible();
  await expect(page.getByText("Son gün 15 Temmuz Perşembe")).toBeVisible();

  await page.getByRole("navigation", { name: "Ana menü" }).getByRole("link", { name: "Staj rehberi" }).click();
  await expect(page.locator(".rehber-adim")).toHaveCount(17);
  await expect(page.getByText("SGK girişin yapılmadan staja başlama.")).toBeHidden();
  await page.getByText("SGK girişini kontrol et").click();
  await expect(page.getByText("SGK girişin yapılmadan staja başlama.")).toBeVisible();
  await page.getByRole("button", { name: "Hepsini aç" }).click();
  await expect(page.locator(".rehber-adim[open]")).toHaveCount(17);

  // Sohbet kutusu: girişsiz ve yapay zekâ kapalıyken rehberde arar, kaynağını gösterir; staj dışı soruda bir şey uydurmaz
  const sohbet = page.getByRole("region", { name: "Staj asistanına sor" });
  await sohbet.getByLabel("Asistana sorun").fill("Cumartesi çalışırsam sayılır mı?");
  await sohbet.getByRole("button", { name: "Sor", exact: true }).click();
  await expect(sohbet.getByText("Bununla ilgili bulduklarım:")).toBeVisible();
  await expect(sohbet.getByText(/Staj rehberi, \d+\. adım: Staj günlerini belirle/)).toBeVisible();
  await sohbet.getByLabel("Asistana sorun").fill("Yarın hava nasıl olacak?");
  await sohbet.getByRole("button", { name: "Sor", exact: true }).click();
  await expect(sohbet.getByText("Rehberde ve soru-cevapta buna uyan bir şey bulamadım.")).toBeVisible();
  await expect(sohbet.getByRole("button", { name: "Komisyona sor" })).toHaveCount(0);     // girişsiz

  await page.getByRole("navigation", { name: "Ana menü" }).getByRole("link", { name: "Belgeler" }).click();
  await expect(page.getByRole("link", { name: "Staj El Kitabı" })).toHaveAttribute("href", /\.pdf$/);
  for (const [ad, dosya] of [["EK-1,", "EK-1.docx"], ["EK-1A,", "EK-1A.docx"], ["EK-2,", "EK-2.docx"], ["Staj sicil fişi", "Sicil_fisi.docx"]]) {
    const inen = page.waitForEvent("download");
    await page.getByRole("link", { name: ad }).click();
    expect((await inen).suggestedFilename()).toBe(dosya);
  }

  await page.setViewportSize({ width: 390, height: 844 });
  for (const adres of ["/", "/staj-rehberi", "/belgeler"]) {
    await page.goto(adres);
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    await yatayKaydirmaYok(page);
  }
});

test("üyelik: numara kullanıcı adı oluyor, e-posta kodla doğrulanıyor", async ({ page }) => {
  await page.goto("/giris");
  await page.getByRole("link", { name: "Üye ol" }).click();
  await expect(page).toHaveURL(/\/uye-ol$/);
  await page.getByLabel("Öğrenci numarası", { exact: true }).fill("202313709950");
  // Okul adresi numaradan yazılır; testte uydurma alan adına çevrilir.
  await expect(page.getByLabel("Okul e-postası")).toHaveValue("202313709950@ogr.balikesir.edu.tr");
  await page.getByLabel("Okul e-postası").fill("yeni.uye@ornek.test");
  await page.getByLabel("Ad soyad").fill("Yeni Uydurma");
  await page.getByLabel("Cep telefonu").fill("0555 000 00 50");
  await page.getByRole("button", { name: "Doğrulama kodu gönder" }).click();
  await expect(page.getByText("yeni.uye@ornek.test adresine doğrulama kodu gönderdik.")).toBeVisible();
  await page.getByLabel("6 haneli kod").fill("246810");
  await page.getByRole("button", { name: "Doğrula ve üye ol" }).click();
  await expect(page).toHaveURL(/\/basvurum$/);
  await expect(page.getByText("Merhaba Yeni")).toBeVisible();
});

test("hesaplar: başkan üye hesabı açıyor; üye karar ekranına giriyor, hesapları göremiyor", async ({ browser }) => {
  const baskan = await browser.newPage();
  const uye = await browser.newPage();
  await baskan.request.post("/api/giris/kod-iste", { data: { eposta: "baskan@ornek.test" } });
  await baskan.request.post("/api/giris/kod-gir", { data: { eposta: "baskan@ornek.test", kod: "246810" } });
  await baskan.goto("/hoca/hesaplar");
  await baskan.getByLabel("Ad soyad").fill("Üçüncü Uydurma");
  await baskan.getByLabel("Okul e-postası").fill("uye3@ornek.test");
  await baskan.getByRole("button", { name: "Hesap aç", exact: true }).click();
  await expect(baskan.getByText("uye3@ornek.test adresiyle girebilir")).toBeVisible();
  await yatayKaydirmaYok(baskan);

  await hocaGirisi(uye, "uye3@ornek.test");
  await expect(uye.getByRole("link", { name: "Yönetim paneli" })).toBeVisible();
  await expect(uye.getByRole("link", { name: "Hesaplar" })).toHaveCount(0);

  await baskan.getByRole("button", { name: "Üçüncü Uydurma: hesabı kapat" }).click();
  await baskan.getByRole("button", { name: "Evet, kapat" }).click();
  await expect(baskan.getByText("Üçüncü Uydurma hesabı kapatıldı.")).toBeVisible();
  await uye.reload();
  await expect(uye).toHaveURL(/\/giris/);
  await baskan.close();
  await uye.close();
});

// --- Hoca ekranları (01 senaryosunun gönderdiği başvuruyla) ---
// Komisyon üyesi bir kez girer (giriş kodu isteği sınırlıdır); iki senaryo aynı oturumu kullanır.

test.describe("komisyon üyesi", () => {
  let page: Page;

  test.beforeAll(async ({ browser }) => {
    page = await browser.newPage();
    await hocaGirisi(page, "uye@ornek.test");
  });

  test.afterAll(async () => {
    await page.close();
  });

  test("başvuruyu onaylıyor ve EK-3 Excel'i iniyor", async () => {
    await page.goto("/hoca/basvurular");
    await page.getByRole("link", { name: "Deniz Uydurma başvurusunu incele" }).first().click();
    await expect(page).toHaveURL(/\/hoca\/basvurular\/\d+$/);
    // Deneme ortamında yapay zekâ kapalı: imza ve kaşe için "elle kontrol gerekli" yazar, başvuru reddedilmez.
    await expect(page.getByText("İmza ve kaşe: Elle kontrol gerekli")).toBeVisible();
    await expect(page.getByRole("button", { name: "Yeniden kontrol et" })).toBeVisible();
    // Karar düğmeleri incelemeye alınca açılır.
    await expect(page.getByRole("button", { name: "Onayla" })).toHaveCount(0);
    await incelemeyeAl(page);
    await page.getByRole("button", { name: "Onayla" }).click();
    await expect(page.getByRole("status").getByText("Başvuru onaylandı.")).toBeVisible();
    await expect(page.getByRole("button", { name: "Onayla" })).toHaveCount(0);

    await page.getByRole("link", { name: "Toplu işlem" }).click();
    await expect(page).toHaveURL(/\/hoca\/toplu-islem$/);
    await expect(page.getByText("2027 yaz dönemi.")).toBeVisible();
    await expect(page.getByRole("heading", { name: "1 onaylı başvuruyu tamamla" })).toBeVisible();
    const indirme = page.waitForEvent("download");
    await page.getByRole("button", { name: "Bütün dönemi indir" }).click();
    const dosya = await indirme;
    expect(dosya.suggestedFilename()).toBe("EK-3_2027_yaz.xlsx");
    await expect(page.getByText("\"Büroda\" durumuna geçti")).toBeVisible();
    await expect(page.getByRole("region", { name: /Onaylanan başvurular/ }).getByText("Büroda")).toBeVisible();
    await yatayKaydirmaYok(page);
  });

  test("onaydan sonra tarih değişikliği talebi: karar komisyonda, öğrenci yeni haftanın SGK listesine giriyor", async ({ browser }) => {
    const ogrenci = await browser.newPage({ viewport: { width: 390, height: 844 }, storageState: oturum1 });
    const talepler = kart(ogrenci, "İptal ve tarih değişikliği");
    try {
      await ogrenci.goto("/basvurum");
      await talepler.getByRole("button", { name: "Tarih değişikliği iste" }).click();
      await talepler.getByLabel("Yeni başlangıç günü").fill("2027-07-19");
      await expect(talepler.getByText("13 Ağustos 2027 Cuma")).toBeVisible();
      await talepler.getByRole("button", { name: "Talebi gönder" }).click();
      await expect(talepler.getByText("Talebinin nedenini seç.")).toBeVisible();
      await talepler.getByLabel("İşyerinden kaynaklı").check();
      await talepler.getByLabel("Açıklama").fill("İşyeri taşınıyor, iki hafta sonra başlatabiliyor.");
      await yatayKaydirmaYok(ogrenci);
      await talepler.getByRole("button", { name: "Talebi gönder" }).click();
      await expect(talepler.getByText("Karar bekliyor")).toBeVisible();

      await page.goto("/hoca/basvurular");
      await expect(kart(page, "Bildirimler").getByText("Yeni talep: tarih değişikliği")).toBeVisible();
      await page.getByRole("button", { name: /^Talepler 1$/ }).click();
      await expect(page.getByText("Tarih değişikliği talebi var")).toBeVisible();
      await page.getByRole("link", { name: "Deniz Uydurma başvurusunu incele" }).click();
      const bolum = kart(page, "Öğrenci tarihini değiştirmek istiyor");
      await expect(bolum.getByText("İşyeri taşınıyor")).toBeVisible();
      await bolum.getByRole("button", { name: "Yeni tarihi kabul et" }).click();
      await expect(page.getByText("Staj tarihi değişti; öğrenciye bildirildi.")).toBeVisible();
      await yatayKaydirmaYok(page);

      await page.goto("/hoca/toplu-islem");
      const hafta = page.getByRole("listitem").filter({ hasText: "19 Temmuz Pazartesi haftası" });
      await expect(hafta.getByText("En geç 14 Temmuz Çarşamba hazır olmalı.")).toBeVisible();
      const indirme = page.waitForEvent("download");
      await hafta.getByRole("button", { name: "19 Temmuz haftasının SGK listesini indir" }).click();
      expect((await indirme).suggestedFilename()).toBe("SGK_giris_listesi_2027-07-19.xlsx");
      await expect(hafta.getByText("İletildi", { exact: true })).toBeVisible();
      await yatayKaydirmaYok(page);

      // İptal talebi kabul edilmezse staj sürer, öğrenci notu görür.
      await ogrenci.reload();
      await expect(kart(ogrenci, "Bildirimler").getByText("Staj tarihin değişti")).toBeVisible();
      await talepler.getByRole("button", { name: "Stajı iptal etmek iste" }).click();
      await talepler.getByLabel("Başka geçerli bir neden").check();
      await talepler.getByLabel("Açıklama").fill("Başka bir işyeriyle görüşüyorum.");
      await talepler.getByRole("button", { name: "Talebi gönder" }).click();
      await expect(talepler.getByText("Karar bekliyor")).toBeVisible();
      await page.goto("/hoca/basvurular");
      await page.getByRole("button", { name: /^Talepler 1$/ }).click();
      await page.getByRole("link", { name: "Deniz Uydurma başvurusunu incele" }).click();
      await page.getByRole("button", { name: "Kabul etme" }).click();
      await expect(page.getByText("Talebi neden kabul etmediğini yaz; öğrenci bunu görecek.")).toBeVisible();
      await page.getByRole("textbox", { name: /Öğrenciye not/ }).fill("Bu neden yeterli değil.");
      await page.getByRole("button", { name: "Kabul etme" }).click();
      await expect(page.getByText("Talep kabul edilmedi; öğrenciye bildirildi.")).toBeVisible();
      await ogrenci.goto("/basvurum/sonuc");
      await expect(talepler.getByText("Bu neden yeterli değil.")).toBeVisible();
      await expect(talepler.getByText("Kabul edilmedi", { exact: true })).toBeVisible();
      await yatayKaydirmaYok(ogrenci);
    } finally {
      await ogrenci.close();
    }
  });

  test("staj sonu: öğrenci defteri ve vlogu yüklüyor, komisyon elden teslimi işaretleyip stajı kabul ediyor", async ({ browser }) => {
    // Deniz Uydurma'nın stajı 19 Temmuz - 13 Ağustos 2027
    await page.request.put("/api/gelistirme/bugun", { data: { bugun: "2027-08-16" } });
    const ogrenci = await browser.newPage({ viewport: { width: 390, height: 844 }, storageState: oturum1 });
    try {
      await ogrenci.goto("/basvurum");
      await expect(ogrenci.getByRole("heading", { name: "Stajın bitti, belgelerini teslim et" })).toBeVisible();
      await ogrenci.getByRole("link", { name: "Staj sonu sayfası" }).click();
      await expect(ogrenci.getByRole("heading", { name: "Staj sonu", level: 1 })).toBeVisible();
      await expect(ogrenci.getByText("Son teslim günü henüz belli değil")).toBeVisible();
      await expect(ogrenci.getByRole("button", { name: "Belgelerimi gönder" })).toBeDisabled();
      // Az sayfalı defter uyarılır
      const defter = kart(ogrenci, "Staj defteri");
      await defter.locator('input[type="file"]').setInputFiles({ name: "defter.pdf", mimeType: "application/pdf", buffer: bosPdf(5) });
      await expect(defter.getByText(/Defterin 5 sayfa/)).toBeVisible();
      await defter.locator('input[type="file"]').setInputFiles({ name: "defter.pdf", mimeType: "application/pdf", buffer: bosPdf(20) });
      await expect(defter.getByText(/20 sayfa/)).toBeVisible();
      await ogrenci.getByLabel("Vlog bağlantısı").fill("https://video.ornek.test/staj-vlogum");
      await ogrenci.getByLabel("Danışmanın").selectOption({ label: "Danışman Hoca (deneme)" });
      await ogrenci.getByRole("button", { name: "Kaydet", exact: true }).click();
      await expect(ogrenci.getByText("Kaydedildi.")).toBeVisible();
      await ogrenci.getByRole("button", { name: "Belgelerimi gönder" }).click();
      await expect(ogrenci.getByText("Belgelerini gönderdin")).toBeVisible();
      await yatayKaydirmaYok(ogrenci);

      await page.goto("/hoca/basvurular");
      await page.getByRole("button", { name: /^Değerlendirme/ }).click();
      await page.getByRole("link", { name: "Deniz Uydurma başvurusunu incele" }).click();
      const bolum = kart(page, "Staj sonu");
      await expect(bolum.getByText("https://video.ornek.test/staj-vlogum")).toBeVisible();
      // Defterde düzeltme istenir, öğrenci yeniden gönderir
      await bolum.getByRole("button", { name: "Defterde düzeltme iste" }).click();
      await bolum.getByLabel(/Öğrenci neyi düzeltsin/).fill("3. haftanın sayfalarında kaşe eksik.");
      await bolum.getByRole("button", { name: "Öğrenciye gönder" }).click();
      await ogrenci.reload();
      await expect(ogrenci.getByText("3. haftanın sayfalarında kaşe eksik.")).toBeVisible();
      await ogrenci.getByRole("button", { name: "Belgelerimi gönder" }).click();
      await expect(ogrenci.getByText("Belgelerini gönderdin")).toBeVisible();

      await page.reload();
      await bolum.getByRole("button", { name: "Islak imzalı başvuru belgesi: teslim alındı" }).click();
      await expect(bolum.getByRole("button", { name: "Islak imzalı başvuru belgesi: teslim işaretini kaldır" })).toBeVisible();
      await bolum.getByRole("button", { name: "Sicil fişi (kapalı zarf): teslim alındı" }).click();
      await expect(bolum.getByRole("button", { name: "Sicil fişi (kapalı zarf): teslim işaretini kaldır" })).toBeVisible();
      for (const ad of ["Devam durumu", "Sorumluluk duygusu", "İşi vaktinde ve tam yapma", "Grup çalışmasına yatkınlık", "Kendisini geliştirme isteği"]) {
        await bolum.getByLabel(ad).selectOption("B");
      }
      await bolum.getByRole("button", { name: "Notları kaydet" }).click();
      await expect(bolum.getByText("Ortalama:")).toContainText("3");
      await bolum.getByRole("button", { name: "Stajı kabul et" }).click();
      await expect(bolum.getByText("Staj kabul edildi")).toBeVisible();
      await yatayKaydirmaYok(page);

      await ogrenci.reload();
      await expect(ogrenci.getByText("Stajın kabul edildi")).toBeVisible();
      await expect(ogrenci.getByText(/Sorumluluk duygusu/)).toHaveCount(0);       // sicil fişi gizli

      // Zil okunmamışları sayar; Bildirimler sayfasında liste ve e-posta seçimi
      const zil = ogrenci.getByRole("link", { name: /^Bildirimler, \d+ okunmamış$/ });
      await expect(zil).toBeVisible();
      await zil.click();
      await expect(ogrenci.getByRole("heading", { name: "Bildirimler", level: 1 })).toBeVisible();
      await expect(kart(ogrenci, "Son bildirimler").getByRole("link", { name: "Stajın kabul edildi" })).toBeVisible();
      await expect(ogrenci.getByRole("link", { name: "Bildirimler", exact: true })).toBeVisible();      // okununca sayı kalkar
      const ayar = kart(ogrenci, "Bildirimler nereye gelsin?");
      await ayar.getByLabel(/E-posta/).uncheck();
      await expect(ayar.getByText("Kaydedildi.")).toBeVisible();
      await ogrenci.reload();
      await expect(ayar.getByLabel(/E-posta/)).not.toBeChecked();
      // Telegram ve telefon bildirimi ayarlanmadıkça "kurulmadı" yazar, bağlama düğmesi çıkmaz
      await expect(ayar.getByLabel("Telegram")).toBeVisible();
      await expect(ayar.getByLabel(/Telefon ya da bilgisayar bildirimi/)).toBeVisible();
      await expect(ayar.getByText("Sistemde henüz kurulmadı")).toHaveCount(3);
      await expect(ayar.getByRole("button", { name: "Telegram'ı bağla" })).toHaveCount(0);
      await yatayKaydirmaYok(ogrenci);
      await kart(ogrenci, "Son bildirimler").getByRole("link", { name: "Stajın kabul edildi" }).click();
      await expect(ogrenci).toHaveURL(/\/staj-sonu$/);
    } finally {
      await ogrenci.close();
      await page.request.put("/api/gelistirme/bugun", { data: { bugun: null } });
    }
  });

  test("dönem içi başvuruda ders programını, transkripti ve gün çakışmasını görüyor", async () => {
    await page.goto("/hoca/basvurular");
    await page.getByRole("link", { name: "Barış Hayalioğlu başvurusunu incele" }).first().click();
    await expect(page.getByRole("region", { name: "Ders programı" }).getByRole("link", { name: "Yeni sekmede aç" })).toBeVisible();
    await expect(page.getByRole("region", { name: "Transkript" }).getByRole("link", { name: "Yeni sekmede aç" })).toBeVisible();
    await expect(page.getByRole("region", { name: "Dikkat isteyenler" }).getByText(/ders günleriyle çakışıyor: salı/)).toBeVisible();
    await page.goto("/hoca/yonetim");
  });

  test("öğrenci geri çekebiliyor; incelemeye alınınca kilitleniyor, düzeltmede yalnızca istenen kısım açılıyor", async ({ browser }) => {
    const ogrenci = await browser.newPage({ viewport: { width: 390, height: 844 }, storageState: oturum10 });
    try {
      await ogrenci.goto("/basvurum/sonuc");
      await ogrenci.getByRole("button", { name: "Başvurumu geri çek" }).click();
      await expect(ogrenci.getByText("gönderim tarihin silinir")).toBeVisible();
      await yatayKaydirmaYok(ogrenci);
      await ogrenci.getByRole("button", { name: "Evet, geri çek" }).click();
      await expect(ogrenci).toHaveURL(/\/basvurum\/ek3$/);
      await ogrenci.getByRole("button", { name: "Başvuruyu gönder" }).click();
      await expect(ogrenci.getByRole("heading", { name: "Başvurun gönderildi" })).toBeVisible();

      // Öğrencinin ekranı açıkken komisyon incelemeye alır: geri çekme artık reddedilir.
      await page.goto("/hoca/basvurular");
      await page.getByRole("searchbox", { name: "Öğrenci ara" }).fill("Barış");
      await page.getByRole("link", { name: "Barış Hayalioğlu başvurusunu incele" }).first().click();
      await incelemeyeAl(page);
      await expect(page.getByText(/^Komisyon Üyesi \(deneme\), .* tarihinde incelemeye aldı\.$/)).toBeVisible();
      await ogrenci.getByRole("button", { name: "Başvurumu geri çek" }).click();
      await ogrenci.getByRole("button", { name: "Evet, geri çek" }).click();
      await expect(ogrenci.getByText("Karar verilene kadar geri çekemez")).toBeVisible();
      await expect(ogrenci.getByRole("button", { name: /geri çek/i })).toHaveCount(0);
      await ogrenci.goto("/basvurum");
      await expect(kart(ogrenci, "Bildirimler").getByText("Başvurun incelemeye alındı")).toBeVisible();
      await expect(kart(ogrenci, "Bildirimler").getByText("Yeni", { exact: true })).toBeVisible();

      await page.getByRole("button", { name: "Düzeltme İste" }).click();
      await page.getByRole("textbox", { name: /Öğrenci neyi düzeltsin/ }).fill("Transkriptin eksik sayfası var.");
      await page.getByRole("button", { name: "Öğrenciye gönder" }).click();
      await expect(page.getByText("Öğrencinin hangi kısmı düzelteceğini seç.")).toBeVisible();
      await page.getByRole("checkbox", { name: "Okul belgeleri" }).check();
      await page.getByRole("button", { name: "Öğrenciye gönder" }).click();
      await expect(page.getByText("Öğrenciden istenen: Okul belgeleri.")).toBeVisible();
      await yatayKaydirmaYok(page);

      await ogrenci.reload();
      await expect(ogrenci.getByText(/Transkriptin eksik sayfası var\. Düzeltilecek: Okul belgeleri\./)).toBeVisible();
      await yatayKaydirmaYok(ogrenci);
      await ogrenci.goto("/basvurum/isyeri");
      await expect(ogrenci.getByText("Bu adım düzeltmeye kapalı")).toBeVisible();
      await expect(ogrenci.getByLabel("Firma adı")).toBeDisabled();
      await ogrenci.getByRole("link", { name: "Okul belgeleri adımına git" }).click();
      await expect(ogrenci.getByText("Hocan burada düzeltme istedi")).toBeVisible();
      await kart(ogrenci, "Transkript").getByLabel("Başka dosya yükle").setInputFiles(ornek("EK-1A_10_donem_ici.pdf"));
      await ogrenci.goto("/basvurum/ek3");
      await expect(ogrenci.getByRole("button", { name: /bilgisini düzelt/ })).toHaveCount(0);
      await onaylaVeGonder(ogrenci);
    } finally {
      await ogrenci.close();
    }
  });

  test("duyuru ekliyor, girişsiz ana sayfada görünüyor; kaldırınca kayboluyor", async ({ browser }) => {
    await page.goto("/hoca/duyurular");
    await page.getByLabel("Başlık").fill("Staj toplantısı");
    await page.getByLabel("Metin").fill("Toplantı pazartesi yapılacak.");
    await page.getByRole("button", { name: "Yayınla" }).click();
    await expect(page.getByText("Duyuru yayınlandı.")).toBeVisible();

    const ziyaretci = await browser.newPage();
    await ziyaretci.goto("/");
    await expect(ziyaretci.getByRole("heading", { name: "Staj toplantısı" })).toBeVisible();

    await page.getByRole("button", { name: "Staj toplantısı: yayından kaldır" }).click();
    await expect(page.getByText("Yayında değil")).toBeVisible();
    await ziyaretci.reload();
    await expect(ziyaretci.getByText("Şu an duyuru yok.")).toBeVisible();
    await ziyaretci.close();
  });

  test("soru-cevap: öğrenci soruyor, komisyon cevaplıyor; cevap herkese açık listede, soranın adı yok", async ({ browser }) => {
    const ogrenci = await browser.newPage({ storageState: oturum1 });
    try {
      await ogrenci.goto("/soru-cevap");
      await ogrenci.getByLabel("Sorun", { exact: true }).fill("Staj yerini değiştirmek istersem ne yapmalıyım?");
      await ogrenci.getByRole("button", { name: "Sor", exact: true }).click();
      // Deneme ortamında yapay zekâ kapalı: soru komisyona gider
      await expect(ogrenci.getByText("Sorun komisyona gönderildi")).toBeVisible();
      await expect(kart(ogrenci, "Sorularım").getByText("Komisyonun cevabı bekleniyor")).toBeVisible();
      await yatayKaydirmaYok(ogrenci);

      await page.goto("/hoca/soru-cevap");
      await expect(page.getByRole("button", { name: "Bekleyen 1" })).toBeVisible();
      await expect(page.getByText("Yapay zekâ kapalı")).toBeVisible();
      await expect(page.getByText("Deniz Uydurma")).toHaveCount(0);
      await page.getByLabel("Cevap").fill("Önce komisyona iptal ya da tarih değişikliği talebi gönder.");
      await page.getByRole("button", { name: "Cevapla", exact: true }).click();
      await expect(page.getByText("Soru cevaplandı.")).toBeVisible();
      await yatayKaydirmaYok(page);

      const csv = "Soru;Cevap;Yıl\nStaj sigortasını kim yapar?;Üniversite yapar.;2025\n";
      await page.getByLabel("Dosya").setInputFiles({ name: "gecmis.csv", mimeType: "text/csv", buffer: Buffer.from(csv) });
      await page.getByRole("button", { name: "Yükle" }).click();
      await expect(page.getByText("1 soru eklendi.")).toBeVisible();

      await ogrenci.reload();
      await expect(kart(ogrenci, "Sorularım").getByText("Önce komisyona iptal ya da tarih değişikliği talebi gönder.")).toBeVisible();
      // Aynı soru yeniden sorulunca eski cevap gösterilir
      await ogrenci.getByLabel("Sorun", { exact: true }).fill("Staj yerimi değiştirmek istersem ne yapmalıyım?");
      await ogrenci.getByRole("button", { name: "Sor", exact: true }).click();
      await expect(ogrenci.getByText("Daha önce soruldu, böyle cevaplandı")).toBeVisible();

      const ziyaretci = await browser.newPage();
      await ziyaretci.goto("/soru-cevap");
      await expect(ziyaretci.getByText("Soru sormak için")).toBeVisible();
      await ziyaretci.getByLabel("Ara").fill("sigorta");
      await ziyaretci.getByText("Staj sigortasını kim yapar?").click();
      await expect(ziyaretci.getByText("Üniversite yapar.")).toBeVisible();
      await expect(ziyaretci.getByText("Deniz Uydurma")).toHaveCount(0);
      await ziyaretci.close();
    } finally {
      await ogrenci.close();
    }
  });

  test("panelden teslim süresini değiştiriyor, değişiklik geçmişte görünüyor", async () => {
    await page.getByRole("link", { name: "Yönetim paneli" }).click();
    await expect(page.getByRole("heading", { name: "Yönetim paneli" })).toBeVisible();
    const kutu = page.getByRole("textbox", { name: /^Defter ve sicil fişi teslim süresi/ });
    await expect(kutu).toHaveValue("30");
    await kutu.fill("45");
    await kutu.press("Enter");
    const cubuk = page.getByRole("region", { name: "Kaydedilmemiş değişiklik" });
    await expect(cubuk.getByText("Defter ve sicil fişi teslim süresi: 30 gün → 45 gün")).toBeVisible();
    await expect(cubuk.getByText(/başvurunun durumu değişmez/)).toBeVisible();
    await cubuk.getByRole("button", { name: "Kaydet" }).click();
    await expect(page.getByText("Defter ve sicil fişi teslim süresi kaydedildi.")).toBeVisible();

    const satir = page.getByRole("region", { name: "Son değişiklikler" }).getByRole("row", { name: /Defter ve sicil fişi teslim süresi/ });
    await expect(satir.getByRole("cell", { name: "30 gün" })).toBeVisible();
    await expect(satir.getByRole("cell", { name: "45 gün" })).toBeVisible();
    await expect(satir.getByText("Komisyon Üyesi (deneme)")).toBeVisible();
    await expect(page.getByRole("textbox", { name: /^Defter ve sicil fişi teslim süresi/ })).toHaveValue("45");
  });

  test("resmî tatil ekliyor, onaylanmamış başvuruların bitişi yenileniyor; sonra siliyor", async () => {
    await page.goto("/hoca/yonetim");
    const tatiller = page.getByRole("region", { name: "Resmî tatiller" });
    const cubuk = page.getByRole("region", { name: "Kaydedilmemiş değişiklik" });
    await expect(tatiller.getByLabel("Tatil yılı")).toHaveValue("2027");
    await expect(tatiller.getByRole("switch", { name: /Yarım günleri/ })).toBeChecked();
    await tatiller.getByLabel("Tarih").fill("2027-07-22");
    await tatiller.getByLabel("Tatilin adı").fill("Deneme tatili");
    await tatiller.getByRole("button", { name: "Tatili kaydet…" }).click();
    await expect(cubuk.getByText(/bitiş/)).toBeVisible();
    await cubuk.getByRole("button", { name: "Kaydet" }).click();
    await expect(tatiller.getByRole("row", { name: /22 Temmuz Perşembe.*Deneme tatili/ })).toBeVisible();

    await tatiller.getByRole("button", { name: "22 Temmuz Perşembe tatilini sil" }).click();
    await cubuk.getByRole("button", { name: "Kaydet" }).click();
    await expect(tatiller.getByRole("row", { name: /Deneme tatili/ })).toHaveCount(0);
    await yatayKaydirmaYok(page);
  });

  test("06: dönem kapandıktan sonra bir öğrenciye açıyor, süreyi esnetip onaylıyor; öğrenci görmüyor", async ({ browser }) => {
    // Staj 2 Ağustos'ta; 24 Temmuz'da hem dönem kapalı hem 10 günden az var.
    await page.request.put("/api/gelistirme/bugun", { data: { bugun: "2027-07-24" } });
    const ogrenci = await browser.newPage({ viewport: { width: 390, height: 844 } });
    try {
      await girisYap(ogrenci, "ogrenci6@ornek.test");
      await expect(ogrenci.getByText("Başvuru dönemi kapalı")).toBeVisible();
      await ilkUcAdim(ogrenci, "EK-1_06_kase_yok.pdf");
      await gunleriSec(ogrenci, "2 Ağustos", false);
      await imzaliFormYukle(ogrenci, "EK-1_06_kase_yok.pdf");
      await expect(kart(ogrenci, "EK-1 kabul formu").getByText("Düzeltme gerekiyor", { exact: true })).toBeVisible();
      const [{ id }] = await (await ogrenci.request.get("/api/basvurular")).json();
      await ogrenci.request.put(`/api/basvurular/${id}/duzeltme`, { data: { belge: "EK-1", alan: "isyeri_kasesi", deger: "var" } });

      await ogrenci.goto("/basvurum");
      await expect(ogrenci.getByText("Başvuru dönemi kapalı")).toBeVisible();
      await expect(ogrenci.getByText("Stajınız geçersiz sayılabilir")).toBeVisible();
      await expect(ogrenci.getByText(/izin iste/i)).toHaveCount(0);
      await yatayKaydirmaYok(ogrenci);

      // Komisyon bu öğrenciye açar
      await page.goto(`/hoca/basvurular/${id}`);
      await page.getByRole("button", { name: "Bu öğrenci için dönemi aç" }).click();
      await expect(page.getByText("Öğrenci bu notu ve dönemin açıldığını görmez.")).toBeVisible();
      await page.getByRole("button", { name: "Bu öğrenciye aç" }).click();
      await expect(page.getByText("Dönemi neden açtığını yaz.")).toBeVisible();
      await page.getByRole("textbox", { name: /Dönemi neden açıyorsun/ }).fill("Raporluydu.");
      await page.getByRole("button", { name: "Bu öğrenciye aç" }).click();
      await expect(page.getByText("Dönem bu öğrenci için açıldı")).toBeVisible();

      await ogrenci.reload();
      await expect(ogrenci.getByText("Başvuru dönemi kapalı")).toHaveCount(0);
      await expect(ogrenci.getByText("Raporluydu")).toHaveCount(0);
      await ogrenci.goto("/basvurum/ek3");
      await expect(ogrenci.getByText("Stajınız geçersiz sayılabilir")).toBeVisible();
      await onaylaVeGonder(ogrenci);

      // Geç başvuruyu onaylamak gerekçe ister
      await page.reload();
      await incelemeyeAl(page);
      await page.getByRole("button", { name: "Onayla", exact: true }).click();
      await page.getByRole("textbox", { name: /Süreyi neden esnetiyorsun/ }).fill("İşyeri geç imzaladı.");
      await page.getByRole("button", { name: "Süreyi esnet ve onayla" }).click();
      await expect(page.getByRole("status").getByText("Başvuru onaylandı.")).toBeVisible();
      await expect(page.getByText("İşyeri geç imzaladı.").first()).toBeVisible();
      await yatayKaydirmaYok(page);

      await ogrenci.goto("/basvurum/sonuc");
      await expect(ogrenci.getByText("Onaylandı").first()).toBeVisible();
      await expect(ogrenci.getByText(/esnet|geç imzaladı|geçersiz sayılabilir/)).toHaveCount(0);
    } finally {
      await ogrenci.close();
      await page.request.put("/api/gelistirme/bugun", { data: { bugun: null } });
    }
  });
});
