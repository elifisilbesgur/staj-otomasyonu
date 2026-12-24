// Başvurunun ekranda nasıl görüneceğini sunucunun verisinden çıkarır. Karar burada verilmez:
// gönderilebilirlik, engeller ve kontrol sonuçları sunucudan gelir; burada yalnızca adlandırılır.
import type { Basvuru, BasvuruFormu, BelgeTuru, Kisim, Kontrol, StajTuru } from "./api";
import { gunAy } from "./bicim";
import { ADRESLER } from "./yonlendirme";

export type { BelgeTuru } from "./api";

export type Renk = "tamam" | "hata" | "uyari" | "bilgi" | "sade";

/**
 * Bir belgenin hali. Üç sorun birbirinden ayrı tutulur:
 * - okunamadi: belge okunamadı, yeni dosya gerekir
 * - bekliyor: okuma servisine ulaşılamadı, öğrenci bir şey yapmaz, kendiliğinden denenir
 * - hatali: belge okundu ama bir ya da birkaç alan kurala uymuyor
 */
export type BelgeHali = {
  tur: "gerekmiyor" | "yok" | "okunuyor" | "bekliyor" | "okunamadi" | "hatali" | "tamam";
  rozet: string;
  renk: Renk;
  aciklama: string;
};

export const BELGE_ADI: Record<BelgeTuru, string> = {
  "EK-1": "EK-1 kabul formu", "EK-1A": "EK-1A kabul formu", "EK-2": "EK-2 ücret formu",
};

export const STAJ_ADI: Record<StajTuru, string> = { yaz: "Yaz stajı", donem_ici: "Dönem içi staj" };

/** Dönem içi stajda işaretlenebilen günler (0 pazartesi ... 5 cumartesi) */
export const STAJ_GUNLERI = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi"];

export const ENGELLEYEN = new Set(["ogrenci_duzeltmeli", "durur"]);

export const OGRENCIDE = new Set(["taslak", "eksik_var", "onay_bekliyor", "duzeltme_istendi"]);

/** Düzeltmeye ayrı ayrı açılan kısımlar, adımların sırasıyla */
export const KISIMLAR: { kisim: Kisim; ad: string; adres: string }[] = [
  { kisim: "bilgiler", ad: "Bilgilerin", adres: ADRESLER.bilgiler },
  { kisim: "isyeri", ad: "İşyeri", adres: ADRESLER.isyeri },
  { kisim: "yetkili", ad: "Yetkili", adres: ADRESLER.yetkili },
  { kisim: "tarihler", ad: "Staj tarihleri", adres: ADRESLER.gunler },
  { kisim: "okul", ad: "Okul belgeleri", adres: ADRESLER.okulBelgeleri },
  { kisim: "form", ad: "İmzalı form", adres: ADRESLER.belgeler },
];

/** Bu adım şu an değiştirilemez: başvuru gönderildi ya da hoca bu kısmın düzeltilmesini istemedi. */
export function adimKilitli(b: Basvuru | null, adres: string): boolean {
  if (!b) return false;
  const k = KISIMLAR.find((x) => x.adres === adres);
  return k && OGRENCIDE.has(b.durum) ? !b.acik_kisimlar.includes(k.kisim) : !OGRENCIDE.has(b.durum);
}

/** Hocanın düzeltilmesini istediği kısımlar; düzeltme istenmediyse boş. */
export const istenenKisimlar = (b: Basvuru | null) =>
  KISIMLAR.filter((k) => b?.duzeltme_kisimlari?.includes(k.kisim));

/** Bu belgeye ait kontrol: alanlarından biri bu belgede ya da yalnızca bu belge için yazılmış. */
export function belgeninMi(k: Kontrol, tur: BelgeTuru): boolean {
  if (k.alanlar.length) return k.alanlar.some((a) => a.belge === tur);
  // Maddenin belge sütununda "EK-1, EK-1A" yazıyorsa kabul formuna, "EK-1, EK-2" yazıyorsa ikisine birden aittir.
  const adlar = k.belge.split(", ");
  const kabul = adlar.some((a) => a.startsWith("EK-1"));
  const ek2 = adlar.includes("EK-2");
  return tur === "EK-2" ? ek2 && !kabul : kabul && !ek2;
}

/** Belgede düzeltilecek sorunlar: yeni belgeyle ya da "yanlış okunmuş" diyerek giderilir. */
export function belgeSorunlari(b: Basvuru, tur: BelgeTuru): Kontrol[] {
  return b.kontroller.filter((k) => k.sonuc === "ogrenci_duzeltmeli" && belgeninMi(k, tur));
}

/** Dönem içi stajda ders programı ve transkriptin yüklenip yüklenmediğine bakan kontrol */
const OKUL_BELGESI_MADDESI = 57;

/** Belgeyle düzeltilemeyen engeller: sabit kurallar ("durur"; ör. dönem kapalı, bütünleme bitmedi)
 *  ve hiçbir belgeye bağlanamayan maddeler. Okul belgelerinin kendi adımı vardır, burada yer almaz. */
export function genelSorunlar(b: Basvuru): Kontrol[] {
  return b.kontroller.filter((k) => k.sonuc === "durur"
    || (k.no !== OKUL_BELGESI_MADDESI && k.sonuc === "ogrenci_duzeltmeli" && !belgeninMi(k, b.kabul_formu) && !belgeninMi(k, "EK-2")));
}

export function belgeHali(b: Basvuru, tur: BelgeTuru): BelgeHali {
  const belge = b.belgeler[tur];
  if (tur === "EK-2" && !belge && !b.ek2_gerekli) {
    const kabul = b.belgeler[b.kabul_formu];
    const belli = b.form_var || (kabul?.okuma_durumu === "okundu" && kabul.okunabildi);
    return {
      tur: "gerekmiyor",
      rozet: belli ? "Gerekmiyor" : `${b.kabul_formu} bekleniyor`,
      renk: "sade",
      aciklama: belli
        ? "İşyeri ücretin bir kısmını devletten istemiyorsa bu form gerekmez."
        : `${b.kabul_formu} okununca gerekip gerekmediği belli olur.`,
    };
  }
  if (!belge) {
    return {
      tur: "yok", rozet: "Yüklenmedi", renk: "uyari",
      aciklama: tur === "EK-2" ? "İşyeri ücretin bir kısmını devletten isteyeceği için gerekiyor." : "İşyerine imzalatıp yükle.",
    };
  }
  switch (belge.okuma_durumu) {
    case "sirada":
    case "okunuyor":
      return { tur: "okunuyor", rozet: "Okunuyor", renk: "bilgi", aciklama: "Belgen okunuyor, birkaç saniye sürebilir." };
    case "okuma_bekliyor":
      return {
        tur: "bekliyor", rozet: "Okuma bekliyor", renk: "bilgi",
        aciklama: "Okuma servisine şu an ulaşılamadı. Belgen saklandı ve kendiliğinden yeniden okunacak; bir şey yapmana gerek yok.",
      };
    case "hata":
      return { tur: "okunamadi", rozet: "Belge okunamadı", renk: "hata", aciklama: "Belge okunamadı. Yeni bir dosya yüklemen gerekiyor." };
  }
  if (belge.okunabildi === false) {
    return { tur: "okunamadi", rozet: "Belge okunamadı", renk: "hata", aciklama: "Belge okunamadı. Daha net bir dosya yüklemen gerekiyor." };
  }
  const sorunlar = belgeSorunlari(b, tur);
  if (sorunlar.length) {
    return { tur: "hatali", rozet: "Düzeltme gerekiyor", renk: "hata", aciklama: `${sorunlar.length} sorun var` };
  }
  return { tur: "tamam", rozet: "Tamam", renk: "tamam", aciklama: "Okundu, sorun yok." };
}

/** Belgelerden biri hâlâ okunuyorsa ekran kendini yeniler. */
export function okumaSuruyor(b: Basvuru): boolean {
  return Object.values(b.belgeler).some((x) => x && (x.okuma_durumu === "sirada" || x.okuma_durumu === "okunuyor" || x.okuma_durumu === "okuma_bekliyor"));
}

/** Başvurunun gerekli formları, yüklenme sırasıyla. */
export const gerekliBelgeler = (b: Basvuru): BelgeTuru[] =>
  belgeHali(b, "EK-2").tur === "gerekmiyor" ? [b.kabul_formu] : [b.kabul_formu, "EK-2"];

// --- başvurunun adımları ---

/** bitti, simdi (öğrenciyi bekliyor), sorun ya da sirada */
export type AdimHali = "bitti" | "simdi" | "sorun" | "sirada";
export type BasvuruAdimi = {
  ad: string; adres: string; hal: AdimHali; rozet: string; renk: Renk; aciklama: string;
};

const YAZILI_ADIMLAR = [
  { adim: "bilgiler", ad: "Bilgilerin", adres: ADRESLER.bilgiler, aciklama: "Kimlik, telefon, önceki staj" },
  { adim: "isyeri", ad: "İşyeri", adres: ADRESLER.isyeri, aciklama: "Firma, sorumlu mühendis, ücret" },
  { adim: "yetkili", ad: "Yetkili", adres: ADRESLER.yetkili, aciklama: "Formu imzalayacak kişi" },
] as const;

type Hal = Pick<BasvuruAdimi, "hal" | "rozet" | "renk">;
const BITTI: Hal = { hal: "bitti", rozet: "Tamam", renk: "tamam" };
const SIRADA: Hal = { hal: "sirada", rozet: "Sırada", renk: "sade" };

function tarihHali(b: Basvuru | null): Hal {
  if (!b) return SIRADA;
  // Başlangıç günü kuralları (15 ve 19): sonradan girilen tatil ya da yazılmamış gerekçe
  if (b.kontroller.some((k) => (k.no === 15 || k.no === 19) && k.sonuc === "durur")) {
    return { hal: "sorun", rozet: "Düzeltme gerekiyor", renk: "hata" };
  }
  return BITTI;
}

function belgelerHali(b: Basvuru | null): Hal {
  if (!b) return SIRADA;
  const haller = gerekliBelgeler(b).map((t) => belgeHali(b, t));
  const ilk = (...turler: BelgeHali["tur"][]) => haller.find((h) => turler.includes(h.tur));
  const sorun = ilk("okunamadi", "hatali");
  if (sorun) return { hal: "sorun", rozet: sorun.rozet, renk: "hata" };
  const bekleyen = ilk("yok", "okunuyor", "bekliyor");
  return bekleyen ? { hal: "simdi", rozet: bekleyen.rozet, renk: bekleyen.renk } : BITTI;
}

function okulHali(b: Basvuru): Hal {
  return b.kontroller.some((k) => k.no === OKUL_BELGESI_MADDESI && ENGELLEYEN.has(k.sonuc))
    ? { hal: "simdi", rozet: "Eksik var", renk: "uyari" } : BITTI;
}

/** Başvurunun adımları ve her birinin hali: yazın altı, dönem içi stajda okul belgeleriyle yedi. Adım çubuğu ve ana sayfa bunu kullanır. */
export function basvuruAdimlari(form: BasvuruFormu | null, b: Basvuru | null): BasvuruAdimi[] {
  const gitti = b !== null && !OGRENCIDE.has(b.durum);
  const yazili = YAZILI_ADIMLAR.map(({ adim, ...kalan }) => {
    const d = form?.adimlar.find((a) => a.adim === adim);
    const hal: Hal = gitti || d?.tamam ? BITTI
      : !d?.baslandi ? SIRADA
      : Object.keys(d.hatalar).length ? { hal: "sorun", rozet: "Düzeltme gerekiyor", renk: "hata" }
      : { hal: "simdi", rozet: "Eksik var", renk: "uyari" };
    return { ...kalan, ...hal };
  });
  const belgeler = gitti ? BITTI : belgelerHali(b);
  const okul: BasvuruAdimi[] = b?.staj_turu !== "donem_ici" ? [] : [{
    ad: "Okul belgeleri", adres: ADRESLER.okulBelgeleri, ...(gitti ? BITTI : okulHali(b)),
    aciklama: b.okul_belgeleri.map((x) => x.ad).join(", ") || "Transkript",
  }];
  const son: Hal = gitti ? { ...BITTI, rozet: "Gönderildi" }
    : belgeler.hal === "bitti" && [...yazili, ...okul].every((a) => a.hal === "bitti")
      ? { hal: "simdi", rozet: b?.onay ? "Gönderilmedi" : "Onay bekliyor", renk: "uyari" }
      : SIRADA;
  return [
    ...yazili,
    {
      ad: "Staj tarihleri", adres: ADRESLER.gunler, ...(gitti ? BITTI : tarihHali(b)),
      aciklama: b ? `${gunAy(b.baslangic)} – ${gunAy(b.bitis)}` : "Bitişi sistem hesaplar",
    },
    ...okul,
    { ad: "İmzalı form", adres: ADRESLER.belgeler, ...belgeler, aciklama: "Dolu formu indir, imzalat, yükle" },
    { ad: "Gözden geçir ve gönder", adres: ADRESLER.ek3, ...son, aciklama: "Son kontrol ve onay" },
  ];
}

/** Öğrencinin kaldığı adım: hocanın düzeltilmesini istediği ya da bitmemiş ilk adım. */
export const kalinanAdim = (form: BasvuruFormu | null, b: Basvuru | null): BasvuruAdimi => {
  const adimlar = basvuruAdimlari(form, b);
  const istenen = adimlar.find((a) => a.adres === istenenKisimlar(b)[0]?.adres);
  if (istenen) return istenen;
  return adimlar.find((a) => a.hal !== "bitti") ?? adimlar[adimlar.length - 1];
};
