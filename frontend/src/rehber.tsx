// Staj rehberinin 17 adımı. Sıra bölümün staj süreci sayfasından gelir; metinler bu sistemin işleyişine ve
// docs/güncel_ayarlar.md'deki kurallara göre yazıldı. Sayı ve tarihler yönetim panelindeki ayarlardan okunur.
import type { ReactNode } from "react";
import type { Portal } from "./api";
import { gunAy } from "./bicim";
import { OKUL_BELGELERI, SGK_EPOSTA } from "./bilgiler";
import { ADRESLER, Bag } from "./yonlendirme";

export type RehberAdimi = {
  ad: string;
  aciklama: ReactNode;
  maddeler?: ReactNode[];
  dikkat?: string;
  /** Komisyon bu şartı panelden kapattıysa adım "Bu dönem istenmiyor" yazar */
  istenmiyor?: boolean;
};
export type RehberBolumu = { ad: string; adimlar: RehberAdimi[] };

type Kurallar = NonNullable<Portal["kurallar"]>;

const dis = (adres: string, yazi: string) => <a href={adres} target="_blank" rel="noopener noreferrer">{yazi}</a>;

export function rehber(k: Kurallar, yaz: Portal["yaz"]): RehberBolumu[] {
  const { sartlar } = k;
  const teslim = [sartlar.staj_defteri && "defteri", sartlar.sicil_fisi && "sicil fişini"].filter(Boolean).join(" ve ");
  return [
    {
      ad: "Hazırlık",
      adimlar: [
        {
          ad: "Yönergeyi ve duyuruları oku",
          aciklama: <>{dis(OKUL_BELGELERI.elKitabi, "Staj El Kitabı")} ve {dis(OKUL_BELGELERI.yonerge, "Staj Yönergesi")} kuralların kaynağıdır. Duyurular <Bag href={ADRESLER.portal}>ana sayfada</Bag> çıkar.</>,
        },
        {
          ad: "Staj türünü seç",
          aciklama: "Stajını yazın ya da ders dönemi içinde yapabilirsin.",
          maddeler: [
            `Mezun olmak için ${k.staj_sayisi} staj gerekir, her biri ${k.is_gunu} iş günüdür.`,
            `Dönem içi stajda haftada en az ${k.haftalik_en_az_gun} gün çalışırsın. Bu günlerde devam zorunluluğu olan dersin olamaz.`,
          ],
        },
        {
          ad: "Başvuru tarihini kontrol et",
          aciklama: yaz?.acilis && yaz.kapanis
            ? `Yaz stajı başvurusu ${gunAy(yaz.acilis)} - ${gunAy(yaz.kapanis)} arasında yapılır. Dönem içi stajın açılış ve kapanış günü yoktur.`
            : "Yaz stajının başvuru tarihleri ana sayfada yazar. Dönem içi stajın açılış ve kapanış günü yoktur.",
          maddeler: [`İki stajda da başvurunu staj başlamadan en az ${k.en_az_gun_once} gün önce gönder.`, "Staj başladıktan sonra başvuru alınmaz."],
          dikkat: "Geç kalırsan yine başvurabilirsin ama stajın geçersiz sayılabilir.",
        },
        {
          ad: "Uygun bir staj yeri bul",
          aciklama: "Staj yerini sen bulursun, uygun olup olmadığına komisyon karar verir.",
          maddeler: ["İşyeri yazılım ya da donanım alanında çalışmalı.", "İşyerinde sorumlu bir mühendis bulunmalı."],
          dikkat: "Sorumlu mühendis yoksa o işyerinde staj yapılamaz.",
        },
        {
          ad: "Staj günlerini belirle",
          aciklama: "Başlangıç gününü yazınca bitiş gününü sistem hesaplar ve sayılmayan günleri nedeniyle gösterir.",
          maddeler: [
            "Pazar ve resmî tatiller sayılmaz. Cumartesi, işyeri çalışıyorsa sayılır.",
            "Pazartesi başlaman önerilir. Başka bir gün seçersen gerekçe yazarsın.",
          ],
        },
      ],
    },
    {
      ad: "Başvuru",
      adimlar: [
        {
          ad: "Bilgilerini yaz, dolu formu indir",
          aciklama: <>Kendi bilgilerini, işyerini ve yetkiliyi <Bag href={ADRESLER.form}>başvuru formuna</Bag> yaz. Yazın EK-1, dönem içinde EK-1A dolu olarak iner.</>,
          maddeler: [
            ...(sartlar.ek2 ? ["İşyeri staj ücretinin bir kısmını devletten isteyecekse EK-2 de iner."] : []),
            "Dönem içi stajda transkript de yüklenir. Derslerin sürüyorsa ders programı da gerekir.",
          ],
        },
        {
          ad: "Formu imzalat ve kaşelet",
          aciklama: "Formu yazdırıp imzala, işyeri yetkilisine de imzalatıp kaşelet.",
          maddeler: ["İmza ve kaşe ıslak olmalı.", "Hepsini tek PDF olarak tara."],
          dikkat: "Resim olarak yapıştırılmış imza ya da kaşe kabul edilmez.",
        },
        {
          ad: "Formu yükle, başvurunu gönder",
          aciklama: "Yüklediğin form okunur, eksik ya da hatalı yer varsa ekranda görürsün. Son adımda bilgileri gözden geçirip gönderirsin.",
        },
        {
          ad: "Komisyonun kararını bekle",
          aciklama: "Komisyon belgeni, tarihlerini ve işyerini inceler. Başvurun incelemeye alınana kadar geri çekip değiştirebilirsin.",
          dikkat: "Onay gelmeden staja başlama.",
        },
        {
          ad: "Onayı takip et",
          aciklama: <>Komisyonun kararı <Bag href={ADRESLER.anaSayfa}>Başvurum</Bag> sayfana bildirim olarak düşer. Düzeltme istenirse yalnızca istenen kısmı değiştirip yeniden gönderirsin.</>,
          maddeler: [
            "Onay gelince kabul formunun ıslak imzalı ve kaşeli aslını bölüm sekreterliğine ver.",
            <>Staja 10 gün kala hâlâ onay gelmediyse <Bag href={ADRESLER.bizeUlasin}>komisyona yaz</Bag>.</>,
          ],
        },
      ],
    },
    {
      ad: "Staj",
      adimlar: [
        {
          ad: "SGK girişini kontrol et",
          aciklama: "Staja yaklaşık 3 gün kala e-Devlet'te \"4A İşe Giriş/Çıkış Bildirimi\" sayfasına bak.",
          maddeler: [<>Kayıt görünmüyorsa <a href={`mailto:${SGK_EPOSTA}`}>{SGK_EPOSTA}</a> adresine yaz.</>],
          dikkat: "SGK girişin yapılmadan staja başlama.",
        },
        {
          ad: "Staja başla",
          aciklama: "Komisyon onayı ve SGK girişi tamamsa bildirdiğin günde başla.",
          maddeler: [<>Tarih değişikliğini ya da vazgeçmeyi en az {k.talep_en_az_gun} gün önce <Bag href={ADRESLER.anaSayfa}>Başvurum</Bag> sayfasından iste. Formda ayrıca <a href={`mailto:${SGK_EPOSTA}`}>{SGK_EPOSTA}</a> adresine dilekçe yazman isteniyor.</>],
        },
        {
          ad: "Stajını OBS'ye gir",
          aciklama: "Sigorta belgen oluşunca OBS'deki staj alanına işyerini ve tarihleri yaz. Bu sistem OBS'ye bağlı değildir, kaydı kendin girersin.",
        },
        {
          ad: "Staj defterini her gün doldur",
          aciklama: "Yaptığın işi teknik ayrıntılarıyla anlat, gerekirse ekran görüntüsü ve kod ekle.",
          maddeler: ["Her staj günü için en az bir sayfa yaz, yazı 12 punto olsun.", "Her sayfayı işyerine imzalatıp kaşelet.", <>Kapak ve sayfa şablonu <Bag href={ADRESLER.formlar}>Belgeler</Bag> sayfasında.</>],
          istenmiyor: !sartlar.staj_defteri,
        },
      ],
    },
    {
      ad: "Staj sonu",
      adimlar: [
        {
          ad: "Sicil fişini işyerine doldurt",
          aciklama: <>Boş fişi <Bag href={ADRESLER.formlar}>Belgeler</Bag> sayfasından indirip işyerine ver. İşyeri doldurup imzalar, kapalı zarfa koyar.</>,
          maddeler: ["Zarfın üstüne adını, numaranı, bölümünü, staj yerini ve tarihlerini yaz."],
          dikkat: "Sicil fişi gizlidir, zarfı açma.",
          istenmiyor: !sartlar.sicil_fisi,
        },
        {
          ad: "Staj vlogunu hazırla",
          aciklama: `İşyerini, yaptığın işleri ve deneyimini anlatan en az ${k.vlog_dakika} dakikalık bir video çek.`,
          maddeler: ["Stajın ilk, orta ve son gününden bölümler olsun.", "Yalnızca izin verilen yerlerde çek.", "Bağlantısını ve karekodunu defterin son sayfasına ekle."],
          istenmiyor: !sartlar.vlog,
        },
        {
          ad: "Belgelerini teslim et",
          aciklama: teslim ? `Yaz stajında güz yarıyılı başladıktan, dönem içi stajda staj bittikten sonra ${k.teslim_gun} gün içinde ${teslim} teslim et.` : "Bu dönem teslim edilecek defter ya da sicil fişi yok.",
          maddeler: [
            ...(sartlar.staj_defteri ? [<>Defteri okunaklı biçimde tarayıp tek PDF yap, <Bag href={ADRESLER.stajSonu}>Staj sonu</Bag> sayfasından yükle. Komisyon istemedikçe defterin kendisini getirmezsin.</>] : []),
            ...(sartlar.sicil_fisi ? ["Sicil fişinin zarfını komisyona elden ver. Senin yerine bir arkadaşın da getirebilir, kargo kabul edilmez."] : []),
            <>Son teslim günün <Bag href={ADRESLER.anaSayfa}>Başvurum</Bag> sayfanda yazar.</>,
          ],
          istenmiyor: !teslim,
        },
      ],
    },
  ];
}
