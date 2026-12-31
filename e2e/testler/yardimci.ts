// Senaryoların ortak adımları. Bütün hesaplar ve belgeler uydurmadır (ornek_formlar/).
import fs from "node:fs";
import path from "node:path";
import { expect, type Page } from "@playwright/test";

const ORNEK_FORMLAR = process.env.ORNEK_FORMLAR ?? path.resolve("../ornek_formlar");
// docker-compose.e2e.yml'deki E2E_GIRIS_KODU ile aynı
const GIRIS_KODU = "246810";

export const ornek = (dosya: string) => path.join(ORNEK_FORMLAR, dosya);

/** Sayfa yatay kaydırma gerektirmiyor. */
export async function yatayKaydirmaYok(page: Page) {
  const fazla = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(fazla, "sayfa yatay kaydırma gerektirmemeli").toBeLessThanOrEqual(0);
}

/** Giriş ekranından öğrenci numarası ya da e-posta ve kodla girer; ana sayfaya gelir. */
export async function girisYap(page: Page, kullaniciAdi: string) {
  await page.goto("/basvurum");
  await expect(page).toHaveURL(/\/giris/);
  await page.getByLabel("Öğrenci numarası ya da e-posta").fill(kullaniciAdi);
  await page.getByRole("button", { name: "Kod gönder" }).click();
  await page.getByLabel("6 haneli kod").fill(GIRIS_KODU);
  await page.getByRole("button", { name: "Giriş yap" }).click();
  await expect(page).toHaveURL(/\/basvurum$/);
}

type Yazilan = Record<string, string | null>;

/** Örnek formda yazan bilgiler (ornek_formlar/beklenen.json). */
function formdaYazan(dosya: string): Yazilan {
  const { formlar } = JSON.parse(fs.readFileSync(ornek("beklenen.json"), "utf-8"));
  const form = formlar.find((f: { dosya: string }) => f.dosya === dosya);
  return Object.fromEntries(Object.entries<{ deger: string | null }>(form.alanlar).map(([k, v]) => [k, v.deger]));
}

const devamEt = (page: Page) => page.getByRole("button", { name: "Kaydet ve devam et" }).click();

async function bilgileriYaz(page: Page, y: Yazilan) {
  await expect(page.getByRole("heading", { name: "Bilgilerin", level: 1 })).toBeVisible();
  await page.getByLabel("T.C. kimlik no").fill(y.tc_kimlik_no!);
  await page.getByLabel("Doğum tarihi").fill(y.dogum_tarihi!);
  await page.getByRole("group", { name: "Daha önce kabul edilen stajın var mı?" }).getByLabel("Hayır").check();
}

async function isyeriniYaz(page: Page, y: Yazilan, ek2: Yazilan | null) {
  await expect(page.getByRole("heading", { name: "İşyeri", level: 1 })).toBeVisible();
  const [sayi, alanlar] = /^(\d+) \((.+)\)$/.exec(y.muhendis_sayisi_alani!)!.slice(1);
  await page.getByLabel("Firma adı").fill(y.isyeri_adi!);
  await page.getByLabel("Faaliyet alanı").fill(y.faaliyet_alani!);
  await page.getByLabel("İşyeri telefonu").fill(y.isyeri_telefon!);
  await page.getByLabel("İşyeri e-postası").fill(y.isyeri_eposta!);
  await page.getByLabel("Çalışan sayısı").fill(y.calisan_sayisi!);
  await page.getByLabel("İşyeri adresi").fill(ek2?.firma_adresi ?? "Uydurma Cad. No:1 Balıkesir");
  await page.getByRole("group", { name: "İşyerinde sorumlu mühendis var mı?" }).getByLabel("Evet").check();
  await page.getByLabel("Mühendis sayısı").fill(sayi);
  await page.getByLabel("Mühendislerin alanları").fill(alanlar);
  await page.getByLabel("Sorumlu mühendisin adı soyadı").fill("Tolga Uydurur");
  await page.getByLabel("Sorumlu mühendisin unvanı").fill("Yazılım Mühendisi");
  if (y.ucret_aliyor_mu === "E") await page.getByLabel("İşyeri staj ücreti ödeyecek").check();
  if (!ek2) return;
  await page.getByLabel("İşyeri ücretin bir kısmını devletten isteyecek (EK-2)").check();
  await expect(page.getByText("Kamu kurumları bu katkıdan yararlanamaz.")).toBeVisible();
  await expect(page.getByText("banka dekontlarını sakla")).toBeVisible();
  await page.getByLabel("Ödenecek ücret (TL)").fill(ek2.ucret!);
  await page.getByLabel("Vergi numarası").fill(ek2.vergi_no!);
  await page.getByLabel("Vergi dairesi").fill(ek2.vergi_dairesi!);
  await page.getByLabel("İşyeri SGK sicil numarası").fill(ek2.sgk_no!);
  await page.getByLabel("Banka ve şube").fill(ek2.banka_sube!);
  await page.getByLabel("İşyerinin IBAN'ı").fill(ek2.iban!);
}

async function yetkiliyiYaz(page: Page, y: Yazilan) {
  await expect(page.getByRole("heading", { name: "Yetkili", level: 1 })).toBeVisible();
  await page.getByLabel("Adı soyadı").fill(y.yetkili_ad!);
  await page.getByLabel("Unvanı").fill(y.yetkili_unvan!);
  await page.getByLabel("E-postası").fill(y.yetkili_eposta!);
  await page.getByLabel("Telefonu").fill(y.yetkili_telefon!);
}

/** Ana sayfadan başvuruya başlar; ilk üç adımı örnek formda yazanlarla doldurup staj tarihlerine gelir. */
export async function ilkUcAdim(page: Page, dosya: string, ek2Dosya?: string) {
  await page.getByRole("link", { name: "Başvuruya başla" }).click();
  await ucAdimiYaz(page, dosya, ek2Dosya);
}

/** "Bilgilerin" adımından başlayıp üç adımı doldurur; staj tarihlerine gelir. */
export async function ucAdimiYaz(page: Page, dosya: string, ek2Dosya?: string) {
  const y = formdaYazan(dosya);
  await bilgileriYaz(page, y);
  await yatayKaydirmaYok(page);
  await devamEt(page);
  await isyeriniYaz(page, y, ek2Dosya ? formdaYazan(ek2Dosya) : null);
  await yatayKaydirmaYok(page);
  await devamEt(page);
  await yetkiliyiYaz(page, y);
  await yatayKaydirmaYok(page);
  await devamEt(page);
  await expect(page.getByRole("heading", { name: "Staj tarihleri", level: 1 })).toBeVisible();
}

/** Yaz stajında başlangıç pazartesisini ve cumartesiyi seçip kaydeder; imzalı form adımına gelir. */
export async function gunleriSec(page: Page, baslangic: string, cumartesi: boolean) {
  await page.getByRole("button", { name: baslangic, exact: true }).click();
  await expect(page.getByRole("button", { name: baslangic, exact: true })).toHaveAttribute("aria-pressed", "true");
  if (cumartesi) await page.getByLabel("İşyerim cumartesi de çalışıyor").check();
  await gunleriKaydet(page);
}

export async function gunleriKaydet(page: Page) {
  await expect(page.getByText("Stajın son günü")).toBeVisible();
  await yatayKaydirmaYok(page);
  await devamEt(page);
  await expect(page).toHaveURL(/\/basvurum\/belgeler$/);
}

/** Dolu resmî formu indirir. */
export async function doluFormIndir(page: Page, tur: string) {
  const indirme = page.waitForEvent("download");
  await page.getByRole("button", { name: `Dolu ${tur} formunu indir` }).click();
  return (await indirme).suggestedFilename();
}

/** İmzalı formların tek PDF taramasını yükler. */
export async function imzaliFormYukle(page: Page, dosya: string) {
  await page.getByLabel("İmzalı PDF'i seç").setInputFiles(ornek(dosya));
}

/** Belge kartı (EK-1 kabul formu, EK-2 ücret formu). */
export const kart = (page: Page, ad: string) => page.getByRole("region", { name: ad });

/** Son adımda bilgileri onaylayıp başvuruyu gönderir; sonuç ekranına gelir. */
export async function onaylaVeGonder(page: Page) {
  const kutu = page.getByLabel("EK-3'ü okudum, onayladım");
  await kutu.click();
  await expect(kutu).toBeChecked();
  await expect(kutu).toBeDisabled();
  const gonder = page.getByRole("button", { name: /^(Başvuruyu gönder|Geç teslim et)$/ });
  await expect(gonder).toBeEnabled();
  await gonder.click();
  await expect(page).toHaveURL(/\/basvurum\/sonuc$/);
  await expect(page.getByRole("heading", { name: "Başvurun gönderildi" })).toBeVisible();
}

/** Öğretmen sekmesinden girer; hoca hesabı başvuru listesine gelir. */
export async function hocaGirisi(page: Page, eposta: string) {
  await page.goto("/giris");
  await page.getByLabel("Öğretmen", { exact: true }).check();
  await page.getByLabel("Öğretmen e-postası").fill(eposta);
  await page.getByRole("button", { name: "Kod gönder" }).click();
  await page.getByLabel("6 haneli kod").fill(GIRIS_KODU);
  await page.getByRole("button", { name: "Giriş yap" }).click();
  await expect(page).toHaveURL(/\/hoca\/basvurular$/);
}

/** Komisyon başvuruyu incelemeye alır; karar düğmeleri açılır. */
export async function incelemeyeAl(page: Page) {
  await page.getByRole("button", { name: "İncelemeye Al" }).click();
  await expect(page.getByText("Başvuru incelemeye alındı; öğrenciye bildirildi.")).toBeVisible();
}

/** Uydurma, boş sayfalı bir PDF: staj defterinin taraması yerine. */
export function bosPdf(sayfa: number): Buffer {
  const nesneler = ["<< /Type /Catalog /Pages 2 0 R >>",
    `<< /Type /Pages /Count ${sayfa} /Kids [${Array.from({ length: sayfa }, (_, i) => `${i + 3} 0 R`).join(" ")}] >>`,
    ...Array.from({ length: sayfa }, () => "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] >>")];
  let metin = "%PDF-1.4\n";
  const yerler: number[] = [];
  nesneler.forEach((n, i) => { yerler.push(metin.length); metin += `${i + 1} 0 obj\n${n}\nendobj\n`; });
  const xref = metin.length;
  metin += `xref\n0 ${nesneler.length + 1}\n0000000000 65535 f \n${yerler.map((y) => `${String(y).padStart(10, "0")} 00000 n \n`).join("")}`;
  metin += `trailer\n<< /Size ${nesneler.length + 1} /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF\n`;
  return Buffer.from(metin, "latin1");
}
