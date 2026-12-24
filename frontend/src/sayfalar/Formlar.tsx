// Girişsiz açılan belgeler sayfası: boş resmî formlar sistemden iner, okulun belgeleri okulun sitesinde açılır.
import { bosFormAdresi } from "../api";
import { tamTarih } from "../bicim";
import { OKUL_BELGELERI } from "../bilgiler";
import { usePortal } from "../kancalar";
import { Kutu, SayfaBasi } from "../ortak";
import { ADRESLER, Bag } from "../yonlendirme";

const FORMLAR = [
  { tur: "EK-1", ad: "EK-1, yaz stajı kabul formu", ac: "Yaz stajı yapacak herkes doldurur." },
  { tur: "EK-1A", ad: "EK-1A, dönem içi staj kabul formu", ac: "Dönem içinde staj yapacak öğrenci EK-1 yerine bunu doldurur." },
  { tur: "EK-2", ad: "EK-2, işsizlik fonu katkısı bilgi formu", ac: "Yalnızca işyeri staj ücretinin bir kısmını devletten isteyecekse gerekir." },
  { tur: "SICIL-FISI", ad: "Staj sicil fişi", ac: "Staj sonunda işyeri doldurur, kapalı zarfla teslim edilir." },
  { tur: "DEFTER-KAPAGI", ad: "Staj defteri kapağı", ac: "Defterin ilk sayfası." },
  { tur: "DEFTER-SAYFASI", ad: "Staj defteri sayfası", ac: "Her staj günü için en az bir sayfa; işyerine imzalatıp kaşelet." },
] as const;

const OKUL = [
  { ad: "Staj El Kitabı", ac: "PDF", adres: OKUL_BELGELERI.elKitabi },
  { ad: "Staj Yönergesi", ac: "PDF", adres: OKUL_BELGELERI.yonerge },
  { ad: "Staj zorunluluk belgesi", ac: "PDF, işyeri isterse verilir", adres: OKUL_BELGELERI.zorunluluk },
  { ad: "Bölümün staj sayfası", ac: "Web sayfası", adres: OKUL_BELGELERI.stajSayfasi },
];

export function Formlar() {
  const { veri } = usePortal();
  const surumler = veri?.kurallar?.form_surumleri;
  return (
    <>
      <SayfaBasi baslik="Belgeler">Boş formları incelemek için indirebilirsin. İndirmek için giriş gerekmez.</SayfaBasi>
      <Kutu renk="bilgi" baslik="Başvururken boş form doldurman gerekmez">
        <p>Bilgilerini <Bag href={ADRESLER.form}>başvuru formuna</Bag> yazınca EK-1, EK-1A ve EK-2 dolu olarak iner. EK-3 listesini de sistem hazırlar.</p>
      </Kutu>
      <section className="kart" aria-labelledby="formlar-baslik">
        <h2 id="formlar-baslik">Boş formlar</h2>
        <ul className="bag-listesi">
          {FORMLAR.map((f) => {
            const s = surumler?.[f.tur];
            return (
              <li key={f.tur} className="form-satiri">
                <div>
                  <h3>{f.ad}</h3>
                  <p className="soluk">{f.ac}</p>
                  {s && (
                    <p className="ipucu">
                      {s.dokuman_no}, revizyon {s.revizyon_no}{s.revizyon_tarihi && ` (${tamTarih(s.revizyon_tarihi)})`}
                    </p>
                  )}
                </div>
                <a className="ikincil" href={bosFormAdresi(f.tur)} download aria-label={`${f.ad}: Word olarak indir`}>Word olarak indir</a>
              </li>
            );
          })}
        </ul>
      </section>
      <section className="kart" aria-labelledby="okul-baslik">
        <h2 id="okul-baslik">Okulun sitesindeki belgeler</h2>
        <ul className="bag-listesi">
          {OKUL.map((b) => (
            <li key={b.adres}>
              <a className="sayfa-bag" href={b.adres} target="_blank" rel="noopener noreferrer">
                <span><b>{b.ad}</b><small>{b.ac}, yeni sekmede açılır</small></span>
              </a>
            </li>
          ))}
        </ul>
      </section>
    </>
  );
}
