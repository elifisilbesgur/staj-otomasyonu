// Arka uçla konuşan küçük yardımcılar. Çerez tarayıcı tarafından otomatik gönderilir;
// JWT'yi JavaScript hiç görmez (httpOnly).

export type Kullanici = {
  eposta: string;
  ad_soyad: string | null;
  ogrenci_no: string | null;
  telefon: string | null;
  rol: string;
  /** Menüde görünen rol: Öğrenci, Komisyon başkanı, Komisyon üyesi, Danışman, Staj bürosu */
  rol_metni: string;
  profil_eksik: boolean;
};

/** Karar ve ayar yetkisi aynı olan iki rol */
export const KOMISYON_ROLLERI = ["baskan", "uye"];
export const HOCA_ROLLERI = [...KOMISYON_ROLLERI, "danisman", "buro"];

export type Profil = { ad_soyad: string; ogrenci_no: string; telefon: string };

export type OkumaDurumu = "sirada" | "okunuyor" | "okundu" | "okuma_bekliyor" | "hata";

export type Alan = { etiket: string; deger: string | null; okunan: string | null; durum: string; duzeltildi: boolean; gizli?: boolean };
export type Isaret = { etiket: string; deger: string | null; okunan: string | null; duzeltildi: boolean };

export type BelgeBilgisi = {
  id: number;
  tur: string;
  ad: string | null;
  yukleme: string;
  okuma_durumu: OkumaDurumu;
  okuma_hatasi: string | null;
  sonraki_deneme: string | null;
  okunabildi?: boolean;
  okunamama_nedenleri?: string[];
  alanlar?: Record<string, Alan>;
  isaretler?: Record<string, Isaret>;
  /** İmzalı formda (EK-1, EK-1A) yapay zekânın imza ve kaşe kontrolü; öteki belgelerde null */
  imza_kontrolu?: ImzaKontrolu | null;
};

export type ImzaKontrolu = {
  durum: "bekliyor" | "tamam" | "elle";
  metin: string;
  neden?: string | null;
  uyari: boolean;
  zaman?: string | null;
  maddeler: { ad: string; soru: string; sonuc: "var" | "yok" | "emin_degil" | "islak" | "resim"; sonuc_metni: string; gerekce: string }[];
};

export type Kontrol = {
  no: number;
  belge: string;
  aciklama: string;
  sonuc: "gecti" | "ogrenci_duzeltmeli" | "hocaya_duser" | "durur";
  mesaj: string | null;
  alanlar: { belge: string; alan: string; etiket: string }[];
  duzeltilebilir: boolean;
  dikkat: boolean;
};

export type StajTuru = "yaz" | "donem_ici";
export type KabulFormu = "EK-1" | "EK-1A";
export type BelgeTuru = KabulFormu | "EK-2";
/** Dönem içi stajda öğrencinin durumu ve buna göre istenen okul belgeleri */
export type DersDurumu = "devam" | "mezun";
export type OkulBelgeTuru = "PROGRAM" | "TRANSKRIPT";
export type OkulBelgesi = { tur: OkulBelgeTuru; ad: string; belge: BelgeBilgisi | null };

/** Başvurunun düzeltmeye ayrı ayrı açılan kısımları (basvuru_islemleri.KISIMLAR) */
export type Kisim = YaziliAdim | "tarihler" | "okul" | "form";

export type BasvuruOzeti = {
  id: number;
  staj_turu: StajTuru;
  kacinci_staj: number;
  baslangic: string;
  bitis: string;
  cumartesi: boolean;
  gun_sayisi: number;
  /** Staj önerilen günde (pazartesi) başlamıyorsa öğrencinin yazdığı gerekçe */
  baslangic_gerekcesi: string | null;
  /** Dönem içi stajda çalışılan günler: 0 pazartesi ... 5 cumartesi. Yaz stajında null. */
  isaretli_gunler: number[] | null;
  /** İşyerinin imzaladığı form: yaz stajında EK-1, dönem içi stajda EK-1A */
  kabul_formu: KabulFormu;
  durum: string;
  durum_metni: string;
  siradaki_adim: string | null;
  donem_kapanis: string | null;
  son_teslim: string | null;
  /** "Teslim süresi staj bittikten sonra 30 gündür." gibi; son gün henüz hesaplanamıyorsa gösterilir */
  teslim_kurali: string;
  eksik_sayisi: number;
  gonderim_zamani: string | null;
  /** Hoca düzeltme istediyse ya da reddettiyse yazdığı gerekçe */
  hoca_notu: string | null;
  /** Öğrencinin şu an değiştirebildiği kısımlar; gönderilen başvuruda boş */
  acik_kisimlar: Kisim[];
  /** Hocanın düzeltilmesini istediği kısımlar; düzeltme istenmediyse null */
  duzeltme_kisimlari: Kisim[] | null;
  /** Gönderildi, henüz incelemeye alınmadı */
  geri_cekilebilir: boolean;
  geri_cekme_uyarisi: string | null;
  inceleme_zamani: string | null;
  /** Başvuru staja 10 günden az kala yapılıyorsa açıklaması; başvuruyu durdurmaz */
  sure_uyarisi: string | null;
};

export type Basvuru = BasvuruOzeti & {
  /** Yalnızca bu başvurunun formları bulunur: kabul formu (EK-1 ya da EK-1A) ve EK-2 */
  belgeler: Partial<Record<BelgeTuru, BelgeBilgisi | null>>;
  /** Dönem içi stajda öğrencinin durumuna göre istenen belgeler; yaz stajında boş liste */
  okul_belgeleri: OkulBelgesi[];
  /** Komisyonun imzaladığı kabul formu (toplu işlemde dağıtılır) */
  imzali_ek1: BelgeBilgisi | null;
  ek2_gerekli: boolean;
  /** Öğrenci başvuru adımlarını doldurdu mu (eski başvurularda doldurulmamış olabilir) */
  form_var: boolean;
  kontroller: Kontrol[];
  onay: { zaman: string } | null;
  onay_gerekli: boolean;
  gonderilebilir: boolean;
  engeller: string[];
  hocaya_isaretli: boolean;
  duzeltilen_bilgiler: { belge: string; alan: string; okunan: string | null; duzeltilen: string | null }[];
  /** Dönem kapalı ya da staj başlamış: bu başvuru şu an gönderilemez */
  donem_engeli: boolean;
};

export type Donem = {
  yil: number;
  staj_turleri: { tur: StajTuru }[];
  /** Dönem içi stajda haftada en az kaç gün işaretlenir */
  donem_ici_en_az_gun: number;
  acilis: string | null;
  kapanis: string;
  acik: boolean;
  kalan_gun: number | null;
  en_erken_baslangic: string | null;
  baslangic_secenekleri: string[];
  zorunlu_staj_sayisi: number;
  /** Kuraldaki staj süresi (iş günü) */
  gun_sayisi: number;
  bugun: string;
};

export type SayilmamaNedeni = "tatil" | "yarim_gun" | "cumartesi" | "calisilmayan" | "pazar";
export type TakvimGunu = { tarih: string; sayilir: boolean; sira: number | null; neden: SayilmamaNedeni | null; tatil: string | null };
export type StajGunleri = {
  baslangic: string;
  bitis: string;
  cumartesi: boolean;
  gun_sayisi: number;
  /** Yazılan gün sayısı kurala uymuyorsa açıklaması; bu durumda kaydedilemez */
  gun_sayisi_sorunu: string | null;
  gerekce_gerekli: boolean;
  gunler: TakvimGunu[];
  /** Başlangıç ile bitiş arasında sayılmayan günler, nedenine göre */
  sayilmayanlar: { neden: SayilmamaNedeni; baslik: string; gunler: { tarih: string; ad: string | null }[] }[];
  sure_uyarisi: string | null;
};

export type GunSecimi = {
  staj_turu: StajTuru;
  baslangic: string;
  cumartesi: boolean;
  isaretli_gunler: number[] | null;
  gun_sayisi: number;
  baslangic_gerekcesi: string | null;
  ders_durumu: DersDurumu | null;
  /** Dersi devam eden öğrencinin ders günleri: 0 pazartesi ... 5 cumartesi */
  ders_gunleri: number[] | null;
  ders_beyani: boolean;
};

// --- başvuru formu (adım adım) ---

/** Evet/hayır soruları boolean, ders günleri sayı listesi, kalanı metin. TC ve IBAN gizlenmiş gelir. */
export type FormDegeri = string | boolean | number[] | null;
export type FormBilgileri = Record<string, FormDegeri>;
export type YaziliAdim = "bilgiler" | "isyeri" | "yetkili";
export type AdimBilgisi = {
  adim: YaziliAdim;
  /** Bu adımda en az bir bilgi yazılmış */
  baslandi: boolean;
  tamam: boolean;
  hatalar: Record<string, string>;
  eksikler: { alan: string; etiket: string }[];
};
export type BasvuruFormu = {
  id: number;
  basvuru_id: number | null;
  guncelleme: string;
  bilgiler: FormBilgileri;
  adimlar: AdimBilgisi[];
};
export type FormCevabi = { form: BasvuruFormu | null; basvuru: Basvuru | null; yeni_baslatabilir: boolean };

/** Sunucunun ya da bağlantının hatası. mesaj öğrenciye olduğu gibi gösterilir. */
export class ApiHatasi extends Error {
  constructor(
    public durum: number,
    mesaj: string,
    public ayrinti: Record<string, unknown> = {},
  ) {
    super(mesaj);
  }
}

// Oturum bitince (401) uygulama giriş sayfasına döner; main.tsx bunu dinler.
export const OTURUM_BITTI = "oturum-bitti";

const DURUM_MESAJI: Record<number, string> = {
  403: "Bu sayfaya erişim yetkin yok.",
  404: "Aradığın kayıt bulunamadı.",
  413: "Dosya çok büyük.",
  415: "Bu dosya türü yüklenemez. PDF, JPG ya da PNG yükle.",
};

async function istek<T>(yol: string, govde?: unknown, yontem = "POST"): Promise<T> {
  const form = govde instanceof FormData;
  let cevap: Response;
  try {
    cevap = await fetch(yol, {
      method: yontem,
      headers: govde === undefined || form ? undefined : { "Content-Type": "application/json" },
      body: govde === undefined ? undefined : form ? govde : JSON.stringify(govde),
      credentials: "same-origin",
    });
  } catch {
    throw new ApiHatasi(0, "Sunucuya ulaşılamadı. İnternet bağlantını kontrol edip yeniden dene.");
  }
  const veri = await cevap.json().catch(() => ({}));
  if (!cevap.ok) {
    const detay = veri?.detail;
    let mesaj: string | undefined;
    let ayrinti: Record<string, unknown> = {};
    if (typeof detay === "string") mesaj = detay;
    else if (detay && typeof detay === "object" && !Array.isArray(detay)) {
      ayrinti = detay;
      if (typeof detay.mesaj === "string") mesaj = detay.mesaj;
    } else if (cevap.status === 422) mesaj = "Girdiğin bilgilerden biri geçersiz. Kontrol edip yeniden dene.";
    // Açılıştaki /api/ben 401 alırsa kullanıcı zaten giriş yapmamıştır; "oturum bitti" denmez.
    if (cevap.status === 401 && !yol.startsWith("/api/giris") && yol !== "/api/ben") {
      window.dispatchEvent(new Event(OTURUM_BITTI));
      mesaj = "Oturumun sona erdi. Yeniden giriş yap.";
    }
    if (cevap.status >= 500) mesaj = "Sunucuda bir sorun çıktı. Biraz sonra yeniden dene.";
    throw new ApiHatasi(cevap.status, mesaj ?? DURUM_MESAJI[cevap.status] ?? "Bir hata oluştu.", ayrinti);
  }
  return veri as T;
}

const al = <T,>(yol: string) => istek<T>(yol, undefined, "GET");

// --- giriş ve profil ---

/** kullaniciAdi: öğrenci numarası ya da e-posta */
export const kodIste = (kullaniciAdi: string) =>
  istek<{ mesaj: string }>("/api/giris/kod-iste", { kullanici_adi: kullaniciAdi });

export const kodGir = (kullaniciAdi: string, kod: string) =>
  istek<{ ad_soyad: string; rol: string }>("/api/giris/kod-gir", { kullanici_adi: kullaniciAdi, kod });

/** Okul Microsoft ayarını verdiyse Microsoft düğmesi görünür. */
export const girisSecenekleri = () => al<{ microsoft: boolean }>("/api/giris/secenekler");
export const MICROSOFT_ADRESI = "/api/giris/microsoft";

export type Uyelik = { ogrenci_no: string; ad_soyad: string; telefon: string; eposta: string };

export const uyeOl = (bilgi: Uyelik) => istek<{ mesaj: string }>("/api/giris/uye-ol", bilgi);
export const uyelikTamamla = (bilgi: Uyelik, kod: string) => istek("/api/giris/uyelik-tamamla", { ...bilgi, kod });

export const cikis = () => istek("/api/giris/cikis");

export const ben = () => al<Kullanici>("/api/ben");

export const profilDoldur = (profil: Profil) => istek<Kullanici>("/api/ben/profil", profil, "PUT");

export const telefonDegistir = (telefon: string) => istek<Kullanici>("/api/ben/telefon", { telefon }, "PUT");

// --- başvuru ---

export const basvuruDonemi = () => al<Donem>("/api/basvuru-donemi");

export function stajGunleri(secim: Pick<GunSecimi, "staj_turu" | "baslangic" | "cumartesi" | "isaretli_gunler" | "gun_sayisi">) {
  const p = new URLSearchParams({
    staj_turu: secim.staj_turu, baslangic: secim.baslangic, cumartesi: String(secim.cumartesi), gun_sayisi: String(secim.gun_sayisi),
  });
  secim.isaretli_gunler?.forEach((g) => p.append("gun", String(g)));
  return al<StajGunleri>(`/api/takvim/staj-gunleri?${p}`);
}

/** Süren taslak ya da son başvuru (iptal edilenler dışında). */
export const basvuruFormu = () => al<FormCevabi>("/api/basvuru-formu");
/** Yeni taslak açar; süren taslak ya da başvuru varsa onu döndürür. */
export const formBaslat = () => istek<FormCevabi>("/api/basvuru-formu");
export const adimKaydet = (formId: number, adim: YaziliAdim, bilgiler: FormBilgileri) =>
  istek<FormCevabi>(`/api/basvuru-formu/${formId}/${adim}`, bilgiler, "PUT");
export const tarihleriKaydet = (formId: number, secim: GunSecimi) =>
  istek<FormCevabi>(`/api/basvuru-formu/${formId}/tarihler`, secim, "PUT");
export const doluFormAdresi = (formId: number, tur: BelgeTuru) => `/api/basvuru-formu/${formId}/resmi-form/${tur}`;

/** İmzalı formların tek PDF taraması. EK-2 de gerekiyorsa sunucu ilk sayfayı kabul formu, kalanını EK-2 sayar. */
export function imzaliFormYukle(id: number, dosya: File) {
  const form = new FormData();
  form.append("dosya", dosya);
  return istek<Basvuru>(`/api/basvurular/${id}/imzali-form`, form);
}

export function belgeYukle(id: number, tur: string, dosya: File) {
  const form = new FormData();
  form.append("dosya", dosya);
  return istek<{ belge: BelgeBilgisi; basvuru_durumu: string }>(`/api/basvurular/${id}/belgeler/${tur}`, form);
}

export const duzeltmeYap = (id: number, belge: string, alan: string, deger: string | null) =>
  istek<Basvuru>(`/api/basvurular/${id}/duzeltme`, { belge, alan, deger }, "PUT");

export type Ek3Hucresi = {
  sutun: string;
  baslik: string;
  belge: string;
  alan: string;
  deger: string | null;
  okunan: string | null;
  sari: boolean;
  duzeltildi: boolean;
  belge_hazir: boolean;
  /** TC ve IBAN: değer gizlenmiş gelir, düzeltme kutusu boş açılır. */
  gizli?: boolean;
};

export type Ek3 = {
  ucretli: boolean;
  ogrenci_bilgileri: Ek3Hucresi[];
  isletme_bilgileri: Ek3Hucresi[];
  sari_alanlar: string[];
  tamam: boolean;
  onay: { zaman: string } | null;
};

export const ek3Getir = (id: number) => al<Ek3>(`/api/basvurular/${id}/ek3`);
export const onayVer = (id: number) => istek<Basvuru>(`/api/basvurular/${id}/onay`);
export const gonder = (id: number) => istek<Basvuru>(`/api/basvurular/${id}/gonder`);
export const geriCek = (id: number) => istek<Basvuru>(`/api/basvurular/${id}/geri-cek`);

// --- onaydan sonra iptal ve tarih değişikliği talebi ---

export type TalepTuru = "iptal" | "tarih";
export type NedenTuru = "isyeri" | "saglik" | "diger";

export type Talep = {
  id: number;
  tur: TalepTuru;
  tur_metni: string;
  neden_turu: NedenTuru | null;
  neden: string;
  aciklama: string | null;
  eski_baslangic: string;
  eski_bitis: string;
  yeni_baslangic: string | null;
  yeni_bitis: string | null;
  baslangic_gerekcesi: string | null;
  durum: "bekliyor" | "onaylandi" | "reddedildi" | "geri_alindi";
  durum_metni: string;
  zaman: string;
  cevap_zamani: string | null;
  cevap_notu: string | null;
};

/** Komisyonun gördüğü talep: kararı veren üye ve bakılması gerekenler */
export type HocaTalebi = Talep & { cevaplayan: string | null; uyarilar: string[] };

/** Öğrencinin talep açabildiği ya da daha önce talep açtığı staj */
export type TalepliStaj = {
  basvuru_id: number;
  staj_turu: StajTuru;
  kacinci_staj: number;
  baslangic: string;
  bitis: string;
  cumartesi: boolean;
  isaretli_gunler: number[] | null;
  gun_sayisi: number;
  durum: string;
  acilabilen: TalepTuru[];
  /** Talep staj başlangıcından en az bu kadar gün önce yapılmalı */
  en_az_gun: number;
  gec: boolean;
  talepler: Talep[];
};

export type YeniTalep = {
  tur: TalepTuru; neden_turu: NedenTuru; aciklama: string; yeni_baslangic: string | null; baslangic_gerekcesi: string | null;
};

export const taleplerimiGetir = () => al<TalepliStaj[]>("/api/talepler");
export const talepAc = (basvuruId: number, yeni: YeniTalep) => istek<TalepliStaj[]>(`/api/basvurular/${basvuruId}/talep`, yeni);
export const talepGeriAl = (basvuruId: number) => istek<TalepliStaj[]>(`/api/basvurular/${basvuruId}/talep/geri-al`);

export type BildirimKategorisi = "durum" | "duzeltme" | "hatirlatma" | "soru" | "komisyon";
export type Bildirim = {
  id: number; baslik: string; metin: string; zaman: string; okundu: boolean;
  kategori: BildirimKategorisi;
  /** Sitede açılacak sayfa */
  adres: string | null;
};
type BildirimCevabi = { okunmamis: number; bildirimler: Bildirim[]; devami_var: boolean };
export const bildirimleriGetir = (once?: number) => al<BildirimCevabi>(`/api/bildirimler${once ? `?once=${once}` : ""}`);
export const bildirimSayisi = () => al<{ okunmamis: number }>("/api/bildirimler/sayi");

export type KanalBilgisi = { ad: string; metin: string; hazir: boolean; hedef: string | null; baglanabilir: boolean };
export type BildirimAyarlari = {
  kanallar: Record<string, boolean>;
  kategoriler: Record<string, boolean>;
  kanal_bilgileri: KanalBilgisi[];
  kategori_adlari: Record<string, string>;
  /** Komisyona: bütün komisyona giden ortak kanallar (Teams); kişi seçmez */
  ortak_kanallar: { ad: string; metin: string; hazir: boolean }[];
};
export const telegramBaglantisi = () => istek<{ adres: string; gecerlilik_dk: number }>("/api/bildirimler/telegram/bagla");
export const telegramiCoz = () => istek<BildirimAyarlari>("/api/bildirimler/telegram", undefined, "DELETE");
export const telefonAnahtari = () => al<{ acik_anahtar: string | null }>("/api/bildirimler/telefon/anahtar");
export const telefonAboneOl = (abonelik: PushSubscriptionJSON) => istek<BildirimAyarlari>("/api/bildirimler/telefon", abonelik);
export const telefonAboneligiSil = (endpoint: string) => istek<BildirimAyarlari>("/api/bildirimler/telefon/sil", { endpoint });
export const bildirimAyarlari = () => al<BildirimAyarlari>("/api/bildirimler/ayarlar");
export const bildirimAyarlariniKaydet = (secim: Pick<BildirimAyarlari, "kanallar" | "kategoriler">) =>
  istek<BildirimAyarlari>("/api/bildirimler/ayarlar", secim, "PUT");
export const bildirimleriOku = (enSonId: number) => istek<BildirimCevabi>("/api/bildirimler/okundu", { en_son_id: enSonId });

/** TC kimlik no ve IBAN'ın tamamı; anahtar alanın adıdır. */
export type GizliBilgiler = Record<string, string | null>;
export const gizliBilgiler = (id: number) => al<GizliBilgiler>(`/api/basvurular/${id}/gizli-bilgiler`);
export const hocaGizliBilgiler = (id: number) => al<GizliBilgiler>(`/api/hoca/basvurular/${id}/gizli-bilgiler`);

export const belgeAdresi = (belgeId: number) => `/api/belgeler/${belgeId}/dosya`;
export const bosFormAdresi = (tur: BelgeTuru | "SICIL-FISI" | "DEFTER-KAPAGI" | "DEFTER-SAYFASI") => `/api/bos-formlar/${tur}`;

// --- hesaplar (yalnızca komisyon başkanı) ---

export type Hesap = {
  id: number;
  eposta: string;
  ad_soyad: string | null;
  ogrenci_no: string | null;
  rol: string;
  rol_metni: string;
  aktif: boolean;
  /** Başkan kendi hesabını kapatamaz. */
  kapatilabilir: boolean;
};

export type HesapListesi = { gorevliler: Hesap[]; ogrenciler: Hesap[]; roller: { rol: string; metin: string }[] };

export const hesaplariGetir = (ogrenci: string) => al<HesapListesi>(`/api/hesaplar?ogrenci=${encodeURIComponent(ogrenci)}`);
export const hesapAc = (yeni: { eposta: string; ad_soyad: string; rol: string }) => istek<Hesap>("/api/hesaplar", yeni);
export const hesapDurumu = (id: number, aktif: boolean) => istek<Hesap>(`/api/hesaplar/${id}/durum`, { aktif }, "PUT");
export const ogrenciDuzelt = (id: number, ad_soyad: string, ogrenci_no: string) =>
  istek<Hesap>(`/api/hesaplar/${id}/ogrenci`, { ad_soyad, ogrenci_no }, "PUT");

// --- hoca ---

export type HocaSatiri = {
  id: number;
  ogrenci: { ad_soyad: string | null; ogrenci_no: string | null };
  donem: { id: number; yil: number; staj_turu: string };
  kacinci_staj: number;
  baslangic: string;
  bitis: string;
  cumartesi: boolean;
  isyeri: string | null;
  durum: string;
  durum_metni: string;
  gonderim_zamani: string | null;
  /** Başvuruyu incelemeye alan komisyon üyesi */
  inceleyen: string | null;
  isaretli: boolean;
  dikkat: string[];
  rutin: string[];
};

export type HocaListesi = {
  sekme: string;
  sekmeler: { ad: string; metin: string; sayi: number }[];
  /** Onaylananların içinde iptal ya da tarih talebi karar bekleyenler */
  talep_sayisi: number;
  donemler: { id: number; yil: number; staj_turu: string; acilis: string | null; kapanis: string | null }[];
  basvurular: HocaSatiri[];
  karar_verebilir: boolean;
};

export type GecmisKaydi = {
  islem: string;
  /** Durum geçişi dışındaki kayıtların adı (süre esnetme, dönem açma) */
  baslik: string | null;
  eski: string | null;
  yeni: string | null;
  neden: string | null;
  zaman: string;
  kim: string;
  rol: string | null;
};

export type Inceleme = Omit<Basvuru, "belgeler"> & {
  belgeler: Partial<Record<BelgeTuru, (BelgeBilgisi & { mime_turu: string }) | null>>;
  /** Öğrencinin başvuru adımlarında yazdıkları; eski başvurularda boş */
  form_bilgileri: { adim: string; alan: string; etiket: string; deger: string | null }[];
  ogrenci: { ad_soyad: string | null; ogrenci_no: string | null; eposta: string; telefon: string | null };
  donem: { id: number; yil: number; staj_turu: string };
  ek3: Omit<Ek3, "onay">;
  gecmis: GecmisKaydi[];
  talepler: HocaTalebi[];
  talebe_karar_verebilir: boolean;
  denetim_raporu: DenetimMaddesi[];
  belge_acabilir: boolean;
  inceleyen: string | null;
  incelemeye_alabilir: boolean;
  karar_verebilir: boolean;
  /** Öğrencideki düzeltme isteğine kısım eklenip çıkarılabilir */
  duzeltme_degistirilebilir: boolean;
  /** Düzeltme isterken seçilebilecek kısımlar */
  kisimlar: { kisim: Kisim; ad: string }[];
  /** Dönem kapandı ve bu öğrencinin başvurusu komisyonca açılabilir */
  donem_acilabilir: boolean;
  /** Onaylanmış stajın teslim ve sonuç bölümü; onaylanmamış başvuruda null */
  staj_sonu: KomisyonStajSonu | null;
};

export type DenetimMaddesi = {
  no: number;
  baslik: string;
  yontem: string;
  karar: "doğru" | "yanlış" | "hocaya kaldı" | "değerlendirilemedi";
  gerekce: string;
  kontroller: number[];
};

export type Karar = "onayla" | "duzeltme" | "reddet";

export function hocaBasvurulari(suzgec: { sekme: string; ogrenci: string; donem_id: string }) {
  const p = new URLSearchParams({ sekme: suzgec.sekme });
  if (suzgec.ogrenci.trim()) p.set("ogrenci", suzgec.ogrenci.trim());
  if (suzgec.donem_id) p.set("donem_id", suzgec.donem_id);
  return al<HocaListesi>(`/api/hoca/basvurular?${p}`);
}

export const basvuruIncele = (id: number) => al<Inceleme>(`/api/hoca/basvurular/${id}`);

export const incelemeyeAl = (id: number) => istek<Inceleme>(`/api/hoca/basvurular/${id}/incelemeye-al`);

/** kisimlar: düzeltmede öğrencinin değiştirebileceği kısımlar */
export const kararVer = (id: number, karar: Karar, gerekce: string | null, kisimlar: Kisim[] = []) =>
  istek<Inceleme>(`/api/hoca/basvurular/${id}/karar`, { karar, gerekce, kisimlar });

export const donemAc = (id: number, gerekce: string) =>
  istek<Inceleme>(`/api/hoca/basvurular/${id}/donem-ac`, { gerekce });

export const talepKarari = (id: number, talep_id: number, kabul: boolean, notu: string | null) =>
  istek<Inceleme>(`/api/hoca/basvurular/${id}/talep-karari`, { talep_id, kabul, notu });

export const denetimRaporuAdresi = (donemId?: number) =>
  `/api/hoca/denetim-raporu.xlsx${donemId ? `?donem_id=${donemId}` : ""}`;

/** Dosyayı indirir (Excel, PDF). Hata olursa sunucunun mesajıyla ApiHatasi fırlatır. */
export async function dosyaIndir(yol: string, varsayilanAd: string): Promise<void> {
  let cevap: Response;
  try {
    cevap = await fetch(yol, { credentials: "same-origin" });
  } catch {
    throw new ApiHatasi(0, "Sunucuya ulaşılamadı. İnternet bağlantını kontrol edip yeniden dene.");
  }
  if (!cevap.ok) {
    const veri = await cevap.json().catch(() => ({}));
    const detay = veri?.detail;
    const mesaj = typeof detay === "string" ? detay : detay?.mesaj;
    if (cevap.status === 401) window.dispatchEvent(new Event(OTURUM_BITTI));
    throw new ApiHatasi(cevap.status, mesaj ?? DURUM_MESAJI[cevap.status] ?? "Dosya indirilemedi.");
  }
  const ad = /filename="([^"]+)"/.exec(cevap.headers.get("Content-Disposition") ?? "")?.[1] ?? varsayilanAd;
  const adres = URL.createObjectURL(await cevap.blob());
  const baglanti = document.createElement("a");
  baglanti.href = adres;
  baglanti.download = ad;
  document.body.appendChild(baglanti);
  baglanti.click();
  baglanti.remove();
  setTimeout(() => URL.revokeObjectURL(adres), 1000);
}

// --- toplu işlem (taslak 7) ---

export type TopluSatir = {
  id: number;
  ogrenci: { ad_soyad: string | null; ogrenci_no: string | null };
  durum: string;
  durum_metni: string;
  baslangic: string;
  bitis: string;
  imzali_ek1: boolean;
  sgk: { kim: string; rol: string; zaman: string } | null;
  sgk_isaretlenebilir: boolean;
};

export type TopluDurum = {
  donem: { id: number; yil: number; staj_turu: string; kapanis: string | null };
  donemler: { id: number; yil: number; staj_turu: string }[];
  rol: string;
  basvurular: TopluSatir[];
  excel_sayisi: number;
  imzalanacak_sayisi: number;
  son_yazdirma: { zaman: string; form: number; sayfa: number } | null;
};

export type Dagilim = {
  tarama_id: number;
  toplam_sayfa: number;
  dagilim: { basvuru_id: number; ad_soyad: string | null; ogrenci_no: string | null; ilk_sayfa: number; son_sayfa: number }[];
};

const donemSorgusu = (donemId?: number) => (donemId ? `?donem_id=${donemId}` : "");

export const topluDurum = (donemId?: number) => al<TopluDurum>(`/api/hoca/toplu${donemSorgusu(donemId)}`);
export const ek3ExcelAdresi = (donemId?: number) => `/api/hoca/toplu/ek3.xlsx${donemSorgusu(donemId)}`;
/** Bir haftada başlayacak stajların SGK giriş listesi; bütün dönemler birlikte */
export type SgkHaftasi = {
  /** Haftanın pazartesisi */
  hafta: string;
  /** Listenin hazır olması gereken gün: bir önceki çarşamba */
  son_gun: string;
  kalan_gun: number;
  ogrenci: number;
  iletilmeyen: number;
  karar_bekleyen: number;
  talep_bekleyen: number;
  yurt_disi: number;
};

export const sgkListeleri = () => al<SgkHaftasi[]>("/api/hoca/toplu/sgk-listeleri");
export const sgkExcelAdresi = (hafta: string) => `/api/hoca/toplu/sgk.xlsx?hafta=${hafta}`;
export const ek1PdfAdresi = (donemId?: number) => `/api/hoca/toplu/ek1.pdf${donemSorgusu(donemId)}`;
export const taramaAdresi = (taramaId: number) => `/api/hoca/toplu/tarama/${taramaId}/dosya`;

export function taramaYukle(donemId: number, dosya: File) {
  const form = new FormData();
  form.append("dosya", dosya);
  return istek<Dagilim>(`/api/hoca/toplu/tarama?donem_id=${donemId}`, form);
}

export const taramaDagit = (taramaId: number) =>
  istek<{ dagitilan: number }>(`/api/hoca/toplu/tarama/${taramaId}/dagit`);

export const sgkIsaretle = (basvuruId: number) =>
  istek<{ durum: string; durum_metni: string; sgk: TopluSatir["sgk"] }>(`/api/hoca/toplu/basvurular/${basvuruId}/sgk`);

// --- yönetim paneli (taslak 8) ---

export type PanelMaddesi = {
  no: number;
  belge: string;
  aciklama: string;
  karar_veren: string;
  sorun_olursa: string;
  sabit: boolean;
  acik: boolean;
  eklenen: boolean;
  sartla_durdu: string | null;
};

export type FormSurumu = {
  form: string;
  dokuman_no?: string;
  revizyon_no?: string;
  revizyon_tarihi?: string | null;
  ilk_yayin_tarihi?: string | null;
  sayfa_no?: string;
  gecerli_surumler?: { revizyon_no: string; revizyon_tarihi: string | null }[];
};

export type PanelGecmisi = {
  id: number;
  tur: string;
  anahtar: string;
  etiket: string;
  eski: string;
  yeni: string;
  etkilenen: number;
  geri_alma: boolean;
  kim: string | null;
  zaman: string;
};

export type ResmiTatil = { tarih: string; ad: string; tur: "tam" | "yarim" };

export type Panel = {
  donem: { id: number; yil: number; staj_turu: string; acilis: string | null; kapanis: string | null; akademik_yil: string };
  donemler: { id: number; yil: number; staj_turu: string }[];
  donem_bilgisi: { butunleme_son_gun: string | null; en_erken: string | null; son_kabul: string | null; metin: string };
  sartlar: { ad: string; etiket: string; aciklama: string; acik: boolean; durdurdugu: number[] }[];
  sayilar: { ad: string; etiket: string; birim: string; en_kucuk: number; deger: number | null; bos_kalabilir: boolean }[];
  maddeler: PanelMaddesi[];
  kapatilabilir: number;
  takvim: { olay: string; etiket: string; baslangic: string; bitis: string }[];
  takvim_olaylari: { olay: string; etiket: string }[];
  takvim_anahtarlari: { ad: string; etiket: string; aciklama: string; acik: boolean }[];
  tatiller: ResmiTatil[];
  formlar: FormSurumu[];
  gecmis: PanelGecmisi[];
};

export type PanelDegisikligi = { tur: string; anahtar: string; deger: unknown };

export type Onizleme = {
  etkilenen: number;
  donemdeki: number;
  eksige_donen: number;
  ilerleyen: number;
  diger: number;
  metin: string;
  etiket: string;
  eski: string;
  yeni: string;
  degisiklik_yok: boolean;
};

export const panelGetir = (donemId?: number) => al<Panel>(`/api/yonetim/panel${donemSorgusu(donemId)}`);
export const panelOnizle = (donemId: number, d: PanelDegisikligi) =>
  istek<Onizleme>("/api/yonetim/onizle", { donem_id: donemId, ...d });
export const panelKaydet = (donemId: number, d: PanelDegisikligi) =>
  istek<{ gecmis_id: number; etkilenen: number }>("/api/yonetim/kaydet", { donem_id: donemId, ...d });
export const maddeEkle = (donemId: number, belge: string, aciklama: string) =>
  istek<{ gecmis_id: number; no: number }>("/api/yonetim/maddeler", { donem_id: donemId, belge, aciklama });
export const geriAlOnizle = (gecmisId: number) => istek<Onizleme>(`/api/yonetim/gecmis/${gecmisId}/geri-al/onizle`);
export const geriAl = (gecmisId: number) =>
  istek<{ gecmis_id: number; etkilenen: number }>(`/api/yonetim/gecmis/${gecmisId}/geri-al`);

// --- portal (giriş istemez) ve duyurular (komisyon) ---

export type Portal = {
  yaz: { yil: number; acilis: string | null; kapanis: string | null; acik: boolean; acilacak: boolean; kalan_gun: number | null;
    /** Yaz stajına başlanabilecek ilk gün (bütünlemeden sonraki ilk pazartesi); takvim girilmediyse boş */
    en_erken_baslangic: string | null } | null;
  kurallar: {
    staj_sayisi: number;
    is_gunu: number;
    en_az_gun_once: number;
    haftalik_en_az_gun: number;
    talep_en_az_gun: number;
    vlog_dakika: number;
    /** Defter ve sicil fişinin teslim süresi (gün) */
    teslim_gun: number;
    sartlar: { staj_defteri: boolean; vlog: boolean; sicil_fisi: boolean; ek2: boolean };
    form_surumleri: Record<string, { dokuman_no: string; revizyon_no: string; revizyon_tarihi: string | null }>;
  } | null;
  duyurular: { id: number; baslik: string; metin: string; zaman: string }[];
};

export type DuyuruIstegi = { baslik: string; metin: string; yayinda: boolean };
export type Duyuru = DuyuruIstegi & { id: number; zaman: string; degisiklik_zamani: string | null; ekleyen: string };

export const portalGetir = () => istek<Portal>("/api/portal", undefined, "GET");
export const duyurulariGetir = () => istek<Duyuru[]>("/api/duyurular", undefined, "GET");
export const duyuruEkle = (d: DuyuruIstegi) => istek<Duyuru>("/api/duyurular", d);
export const duyuruDegistir = (id: number, d: DuyuruIstegi) => istek<Duyuru>(`/api/duyurular/${id}`, d, "PUT");

// --- staj sonu: defter, vlog, elden teslim, sicil fişi, sonuç ---
export type StajSonuBelgesi = { tur: "DEFTER" | "DEKONT"; ad: string; belge: { id: number; ad: string | null; yukleme: string; mime_turu: string } | null };
export type EldenTeslim = { ne: "basvuru_belgesi" | "sicil_fisi" | "defter"; ad: string; gun: string | null };

type OrtakStajSonu = {
  basvuru_id: number;
  durum: string;
  kacinci_staj: number;
  staj_turu: StajTuru;
  baslangic: string;
  bitis: string;
  gun_sayisi: number;
  son_teslim: string | null;
  teslim_kurali: string;
  kalan_gun: number | null;
  belgeler: StajSonuBelgesi[];
  defter_sayfa: number | null;
  vlog_isteniyor: boolean;
  vlog_en_az_dakika: number;
  vlog_baglantisi: string | null;
  danisman: { id: number; ad: string } | null;
  elden: EldenTeslim[];
  defter_istek_notu: string | null;
  gonderim_zamani: string | null;
  duzeltme_notu: string | null;
  sonuc: { basarili: boolean; kabul_gun: number; red_gun: number; notu: string | null; zaman: string } | null;
};

export type StajSonu = OrtakStajSonu & {
  yuklenebilir: boolean;
  gonderilebilir: boolean;
  eksikler: string[];
  talep_bekliyor: boolean;
  en_buyuk_mb: number;
  danismanlar: { id: number; ad: string }[];
};

export type SicilBasligi = { ad: string; metin: string; deger: string | null };

/** gizli_gorur false ise (danışman, büro) sicil fişine ait alanlar gelmez. */
export type KomisyonStajSonu = OrtakStajSonu & {
  sonuc_uyesi: string | null;
  gizli_gorur: boolean;
  sicil_isteniyor?: boolean;
  sicil_belgesi?: { id: number; ad: string | null; yukleme: string; mime_turu: string } | null;
  sicil_basliklari?: SicilBasligi[];
  not_adlari?: Record<string, string>;
  ortalama?: number | null;
  gecme_siniri?: number | null;
  uyarilar?: string[];
  engeller?: string[];
  defter_istenebilir?: boolean;
  teslim_isaretlenebilir?: boolean;
  notlar_yazilabilir?: boolean;
  karar_verilebilir?: boolean;
  geri_alinabilir?: boolean;
};

export const stajSonlarim = () => al<StajSonu[]>("/api/staj-sonu");
export function stajSonuBelgesiYukle(id: number, tur: "DEFTER" | "DEKONT", dosya: File) {
  const form = new FormData();
  form.append("dosya", dosya);
  return istek<StajSonu>(`/api/basvurular/${id}/staj-sonu/belgeler/${tur}`, form);
}
export const stajSonuBilgisi = (id: number, vlog_baglantisi: string | null, danisman_id: number | null) =>
  istek<StajSonu>(`/api/basvurular/${id}/staj-sonu`, { vlog_baglantisi, danisman_id }, "PUT");
export const stajSonuGonder = (id: number) => istek<StajSonu>(`/api/basvurular/${id}/staj-sonu/gonder`);

const ss = (id: number, uc: string) => `/api/hoca/basvurular/${id}/staj-sonu/${uc}`;
export const eldenTeslim = (id: number, ne: EldenTeslim["ne"], alindi: boolean) => istek<Inceleme>(ss(id, "elden-teslim"), { ne, alindi });
export const defterIste = (id: number, notu: string) => istek<Inceleme>(ss(id, "defter-iste"), { notu });
export const defterDuzeltme = (id: number, notu: string) => istek<Inceleme>(ss(id, "duzeltme"), { notu });
export const sicilNotlari = (id: number, notlar: Record<string, string | null>) => istek<Inceleme>(ss(id, "sicil-notlari"), { notlar });
export function sicilFisiYukle(id: number, dosya: File) {
  const form = new FormData();
  form.append("dosya", dosya);
  return istek<Inceleme>(ss(id, "sicil-fisi"), form);
}
export const stajSonucu = (id: number, kabul_gun: number, notu: string | null) => istek<Inceleme>(ss(id, "sonuc"), { kabul_gun, notu });
export const sonucuGeriAl = (id: number, notu: string) => istek<Inceleme>(ss(id, "sonuc-geri-al"), { notu });

// --- soru-cevap ---

export type YayindakiSoru = { id: number; soru: string; cevap: string; yil: string | null; tarih: string | null };
export type SoruDurumu = "komisyonda" | "yapay_zeka" | "cevaplandi";
export type SorumBilgisi = {
  id: number; soru: string; durum: SoruDurumu; durum_metni: string; zaman: string; cevap: string | null;
  yayinda: boolean; yapay_zeka_cevabi: string | null; tatmin_olmadi: boolean;
};
export type SoruSonucu =
  | { tur: "benzer"; sorular: YayindakiSoru[] }
  | { tur: "yapay_zeka" | "komisyonda"; soru: SorumBilgisi };
export type KomisyonSorusu = {
  id: number; soru: string; durum: SoruDurumu; durum_metni: string; zaman: string; cevap: string | null;
  yapay_zeka_cevabi: string | null; yapay_zeka_gerekcesi: string | null;
  yapay_zeka_sonucu: "kapali" | "emin" | "emin_degil" | "hata" | null;
  tatmin_olmadi: boolean; kaynak: "ogrenci" | "gecmis_yil"; yil: string | null; yayinda: boolean;
  ogrenci_sordu: boolean; cevap_zamani: string | null;
};
export type TopluSoruSonucu = { eklenen: number; atlanan: { satir: number; neden: string }[] };

export const soruCevapListesi = (ara = "") => al<YayindakiSoru[]>(`/api/soru-cevap${ara ? `?ara=${encodeURIComponent(ara)}` : ""}`);
export type SohbetCevabi = {
  durum: "cevap" | "bilinmiyor" | "kapsam_disi" | "hata" | "kapali";
  cevap: string;
  kaynaklar: { baslik: string }[];
};
export const sohbetSor = (soru: string, baglam: string, gecmis: { soru: string; cevap: string }[]) =>
  istek<SohbetCevabi>("/api/sohbet", { soru, baglam, gecmis });
export const soruSor = (metin: string, yine_de_sor = false) => istek<SoruSonucu>("/api/soru-cevap/sorular", { metin, yine_de_sor });
export const sorularim = () => al<SorumBilgisi[]>("/api/soru-cevap/sorularim");
export const tatminOlmadim = (id: number) => istek<SorumBilgisi>(`/api/soru-cevap/sorular/${id}/tatmin-olmadim`);
export const komisyonSorulari = (durum: "bekleyen" | "cevaplandi" | "hepsi") =>
  al<{ sorular: KomisyonSorusu[]; bekleyen: number }>(`/api/hoca/soru-cevap?durum=${durum}`);
export const soruyuCevapla = (id: number, cevap: string, soru: string | null, yayinla: boolean) =>
  istek<KomisyonSorusu>(`/api/hoca/soru-cevap/${id}/cevap`, { cevap, soru, yayinla });
export const soruYayini = (id: number, yayinda: boolean) => istek<KomisyonSorusu>(`/api/hoca/soru-cevap/${id}/yayin`, { yayinda });
export function topluSoruYukle(dosya: File, yayinla: boolean) {
  const form = new FormData();
  form.append("dosya", dosya);
  form.append("yayinla", String(yayinla));
  return istek<TopluSoruSonucu>("/api/hoca/soru-cevap/toplu", form);
}
export const ORNEK_SORU_DOSYASI = "/api/hoca/soru-cevap/ornek.csv";

export const imzaKontroluYenile = (belgeId: number) => istek<ImzaKontrolu>(`/api/hoca/belgeler/${belgeId}/imza-kontrolu`);
