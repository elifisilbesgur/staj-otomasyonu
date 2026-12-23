// Sayfalarda görünen ve sonradan doldurulacak bilgiler. Değerler uydurmadır.
export const ILETISIM = {
  eposta: "staj.komisyonu@ornek.test",
  oda: "Mühendislik Fakültesi, A Blok, Oda 000",
};

/** Okulun öğrenci adresleri numara@… biçimindedir; üye olurken e-posta bundan yazılır. */
export const OGRENCI_ALAN_ADI = "ogr.balikesir.edu.tr";

/** Giriş ekranındaki kutunun örnek yazısı. */
export const ORNEK_EPOSTA = {
  ogrenci: "202313709001",
  ogretmen: "ogretmen@ornek.test",
};

/** Okulun sitesindeki resmî belgeler; güncel sürümü her zaman oradan açılır. */
const OKUL_DOSYALARI = "https://baunwebapi.balikesir.edu.tr/uploads";
export const OKUL_BELGELERI = {
  elKitabi: `${OKUL_DOSYALARI}/1777569601865.pdf`,
  yonerge: `${OKUL_DOSYALARI}/1737451478850.pdf`,
  zorunluluk: `${OKUL_DOSYALARI}/1737451599930.pdf`,
  defterKapagi: `${OKUL_DOSYALARI}/1737451725959.docx`,
  defterSayfasi: `${OKUL_DOSYALARI}/1737451849741.docx`,
  stajSayfasi: "https://ceng.balikesir.edu.tr/staj",
};
/** Fakültenin SGK işlemleri için verdiği adres */
export const SGK_EPOSTA = "mfstaj@balikesir.edu.tr";
