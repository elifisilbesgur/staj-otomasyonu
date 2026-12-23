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
  { ad: "Ana sayfa", adres: "/", kimin: "herkes", hazir: false },
  { ad: "Staj süreci", adres: "/staj-sureci", kimin: "herkes", hazir: false },
  { ad: "Soru sor", adres: "/soru-sor", kimin: "herkes", hazir: false },
  { ad: "Bize ulaşın", adres: ADRESLER.bizeUlasin, kimin: "herkes", hazir: true },

  { ad: "Başvurum", adres: ADRESLER.anaSayfa, kimin: "ogrenci", hazir: true },
  {
    ad: "Başvuru formu", adres: ADRESLER.form, kimin: "ogrenci", hazir: true,
    altSayfalar: [ADRESLER.bilgiler, ADRESLER.isyeri, ADRESLER.yetkili, ADRESLER.gunler, ADRESLER.okulBelgeleri, ADRESLER.belgeler, ADRESLER.ek3],
  },

  { ad: "Başvurular", adres: ADRESLER.hocaBasvurular, kimin: "hoca", hazir: true },
  { ad: "Toplu işlem", adres: ADRESLER.topluIslem, kimin: "hoca", roller: [...KOMISYON_ROLLERI, "buro"], hazir: true },
  { ad: "Yönetim paneli", adres: ADRESLER.yonetim, kimin: "hoca", roller: KOMISYON_ROLLERI, hazir: true },
  { ad: "Hesaplar", adres: ADRESLER.hesaplar, kimin: "hoca", roller: ["baskan"], hazir: true },
];

/** Kullanıcının bu öğeyi görüp açabildiği mi (yalnızca hoca öğeleri için). */
export function hocaOgesiAcik(o: MenuOgesi, rol: string): boolean {
  return o.kimin === "hoca" && (!o.roller || o.roller.includes(rol));
}
