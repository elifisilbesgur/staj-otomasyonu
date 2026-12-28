// Sayfaların ortak veri yükleme kancaları: dönem bilgisi, öğrencinin taslağı ve başvurusu.
import { useCallback, useEffect, useRef, useState } from "react";
import {
  adimKaydet, basvuruDonemi, basvuruFormu, type Basvuru, type BasvuruFormu, type Donem, type FormBilgileri,
  portalGetir, type FormCevabi, type FormDegeri, type Portal, type YaziliAdim,
} from "./api";
import { okumaSuruyor } from "./durum";

export type BasvuruVerisi = {
  donem: Donem | null;
  donemHatasi: string;
  form: BasvuruFormu | null;
  basvuru: Basvuru | null;
  yeniBaslatabilir: boolean;
  yukleniyor: boolean;
  hata: string;
  yenile: () => Promise<void>;
  koy: (b: Basvuru) => void;
  /** Form uçlarının cevabını (form ve başvuru birlikte) ekrana koyar. */
  cevabiKoy: (c: FormCevabi) => void;
};

// Okuma sürerken ekran kendiliğinden yenilenir. Okuma servise ulaşamadıysa daha seyrek bakılır.
const OKUNURKEN_MS = 3000;
const BEKLERKEN_MS = 20000;
const YAZMA_ARASI_MS = 700;
const BOS: FormCevabi = { form: null, basvuru: null, yeni_baslatabilir: false };

// Adım değiştirilirken süren kayıt: yeni sayfa verisini bu kayıt bitince ister.
let sonKayit: Promise<unknown> = Promise.resolve();

export function useBasvuru(): BasvuruVerisi {
  const [donem, setDonem] = useState<Donem | null>(null);
  const [donemHatasi, setDonemHatasi] = useState("");
  const [veri, setVeri] = useState<FormCevabi>(BOS);
  const [yukleniyor, setYukleniyor] = useState(true);
  const [hata, setHata] = useState("");
  const zamanlayici = useRef<number>(undefined);
  const { basvuru } = veri;

  const yenile = useCallback(async () => {
    try {
      await sonKayit;
      setVeri(await basvuruFormu());
      setHata("");
    } catch (e) {
      setHata((e as Error).message);
    }
  }, []);
  const koy = useCallback((b: Basvuru) => setVeri((v) => ({ ...v, basvuru: b })), []);

  useEffect(() => {
    let iptal = false;
    Promise.all([
      basvuruDonemi().then(setDonem).catch((e: Error) => !iptal && setDonemHatasi(e.message)),
      yenile(),
    ]).finally(() => !iptal && setYukleniyor(false));
    return () => { iptal = true; };
  }, [yenile]);

  // Belge okunurken kendiliğinden yenile.
  useEffect(() => {
    window.clearTimeout(zamanlayici.current);
    const imzaBekliyor = !!basvuru && Object.values(basvuru.belgeler).some((x) => x?.imza_kontrolu?.durum === "bekliyor");
    if (!basvuru || (!okumaSuruyor(basvuru) && !imzaBekliyor)) return;
    const bekliyor = Object.values(basvuru.belgeler).some((x) => x?.okuma_durumu === "okuma_bekliyor");
    zamanlayici.current = window.setTimeout(yenile, bekliyor ? BEKLERKEN_MS : OKUNURKEN_MS);
    return () => window.clearTimeout(zamanlayici.current);
  }, [basvuru, yenile]);

  return {
    donem, donemHatasi, form: veri.form, basvuru, yeniBaslatabilir: veri.yeni_baslatabilir,
    yukleniyor, hata, yenile, koy, cevabiKoy: setVeri,
  };
}

export type KayitHali = "bos" | "kaydediliyor" | "kaydedildi" | "hata";


/** Bir adımda yazılanlar: her değişiklik kısa bir bekleyişten sonra taslağa kaydedilir. */
export function useAdimKaydi(form: BasvuruFormu, adim: YaziliAdim, cevabiKoy: (c: FormCevabi) => void) {
  const [degerler, setDegerler] = useState<FormBilgileri>(form.bilgiler);
  const [hal, setHal] = useState<KayitHali>("bos");
  const [hata, setHata] = useState("");
  const bekleyen = useRef<FormBilgileri>({});
  const zamanlayici = useRef<number>(undefined);
  const sira = useRef<Promise<unknown>>(Promise.resolve());
  const { id } = form;

  /** Bekleyen değişiklikleri kaydeder. İstekler sırayla gider; eski cevap yenisinin üstüne yazmaz. */
  const kaydet = useCallback((): Promise<FormCevabi | null> => {
    window.clearTimeout(zamanlayici.current);
    const is = sira.current.then(async () => {
      const gidecek = bekleyen.current;
      if (Object.keys(gidecek).length === 0) return null;
      bekleyen.current = {};
      setHal("kaydediliyor");
      try {
        const cevap = await adimKaydet(id, adim, gidecek);
        cevabiKoy(cevap);
        setHata("");
        setHal("kaydedildi");
        return cevap;
      } catch (e) {
        bekleyen.current = { ...gidecek, ...bekleyen.current };      // yazılan kaybolmaz, yeniden denenir
        setHata((e as Error).message);
        setHal("hata");
        throw e;
      }
    });
    sira.current = sonKayit = is.catch(() => undefined);
    return is;
  }, [id, adim, cevabiKoy]);

  const yaz = useCallback((alan: string, deger: FormDegeri) => {
    setDegerler((d) => ({ ...d, [alan]: deger }));
    bekleyen.current[alan] = deger;
    window.clearTimeout(zamanlayici.current);
    zamanlayici.current = window.setTimeout(() => { kaydet().catch(() => undefined); }, YAZMA_ARASI_MS);
  }, [kaydet]);

  // Sayfadan çıkarken son yazılan da kaydedilir.
  useEffect(() => () => { kaydet().catch(() => undefined); }, [kaydet]);

  return { degerler, yaz, kaydet, hal, hata };
}

/** Girişsiz sayfaların ortak verisi: başvuru dönemi, kurallar, duyurular. */
// Açılışta oturum sorusuyla aynı anda başlatılan ilk portal isteği (main.tsx); ilk usePortal bunu kullanır.
let onceIstenen: Promise<Portal> | null = null;
export function portaliOnceIste(): void {
  onceIstenen ??= portalGetir();
}

export function usePortal(): { veri: Portal | null; hata: string } {
  const [veri, setVeri] = useState<Portal | null>(null);
  const [hata, setHata] = useState("");
  useEffect(() => {
    let iptal = false;
    const istek = onceIstenen ?? portalGetir();
    onceIstenen = null;
    istek.then((v) => { if (!iptal) setVeri(v); }).catch((e) => { if (!iptal) setHata((e as Error).message); });
    return () => { iptal = true; };
  }, []);
  return { veri, hata };
}
