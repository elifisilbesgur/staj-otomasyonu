// Sol menünün bütün öğeleri. Yeni sayfa eklemek için buraya bir satır eklemek ve sayfayı
// main.tsx'teki seçime yazmak yeterli. "hazir: false" olan öğeler menüde görünmez.
import { KOMISYON_ROLLERI } from "./api";
import { ADRESLER } from "./yonlendirme";

export type MenuOgesi = {
  ad: string;
  adres: string;
  /** herkes: giriş yapmadan da görünür; ogrenci: yalnızca öğrenciye; hoca: komisyona,
   *  danışmana ve staj bürosuna görünür. */
  kimin: "herkes" | "ogrenci" | "hoca";
  /** Hoca öğelerinde: yalnızca bu rollere görünür (verilmezse bütün hoca rollerine). */
  roller?: string[];
  hazir: boolean;
  /** Bu adreslerde de seçili görünür. */
  altSayfalar?: string[];
};

export const MENU: MenuOgesi[] = [
  { ad: "Ana sayfa", adres: ADRESLER.portal, kimin: "herkes", hazir: true },
  { ad: "Staj rehberi", adres: ADRESLER.rehber, kimin: "herkes", hazir: true },
  { ad: "Belgeler", adres: ADRESLER.formlar, kimin: "herkes", hazir: true },
  { ad: "Soru-cevap", adres: ADRESLER.soruCevap, kimin: "herkes", hazir: true },
  { ad: "Bize ulaşın", adres: ADRESLER.bizeUlasin, kimin: "herkes", hazir: true },

  { ad: "Başvurum", adres: ADRESLER.anaSayfa, kimin: "ogrenci", hazir: true },
  {
    ad: "Başvuru formu", adres: ADRESLER.form, kimin: "ogrenci", hazir: true,
    altSayfalar: [ADRESLER.bilgiler, ADRESLER.isyeri, ADRESLER.yetkili, ADRESLER.gunler, ADRESLER.okulBelgeleri, ADRESLER.belgeler, ADRESLER.ek3],
  },
  { ad: "Staj sonu", adres: ADRESLER.stajSonu, kimin: "ogrenci", hazir: true },

  { ad: "Başvurular", adres: ADRESLER.hocaBasvurular, kimin: "hoca", hazir: true },
  { ad: "Toplu işlem", adres: ADRESLER.topluIslem, kimin: "hoca", roller: [...KOMISYON_ROLLERI, "buro"], hazir: true },
  { ad: "Yönetim paneli", adres: ADRESLER.yonetim, kimin: "hoca", roller: KOMISYON_ROLLERI, hazir: true },
  { ad: "Sorular", adres: ADRESLER.hocaSorular, kimin: "hoca", roller: KOMISYON_ROLLERI, hazir: true },
  { ad: "Duyurular", adres: ADRESLER.duyurular, kimin: "hoca", roller: KOMISYON_ROLLERI, hazir: true },
  { ad: "Hesaplar", adres: ADRESLER.hesaplar, kimin: "hoca", roller: ["baskan"], hazir: true },
];

/** Kullanıcının bu öğeyi görüp açabildiği mi (yalnızca hoca öğeleri için). */
export function hocaOgesiAcik(o: MenuOgesi, rol: string): boolean {
  return o.kimin === "hoca" && (!o.roller || o.roller.includes(rol));
}
