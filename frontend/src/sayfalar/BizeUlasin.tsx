// Staj komisyonunun ve bölümün iletişim bilgileri. Değerler bilgiler.ts'ten gelir.
import { ILETISIM, SGK_EPOSTA } from "../bilgiler";
import { Kutu, SayfaBasi } from "../ortak";
import { ADRESLER, Bag } from "../yonlendirme";

const telefonBagi = (t: string) => `tel:${t.replace(/[^\d+]/g, "")}`;

export function BizeUlasin() {
  return (
    <>
      <SayfaBasi baslik="Bize ulaşın">Staj komisyonuna Teams'ten ya da e-postayla yazabilir, bölüme uğrayabilirsin.</SayfaBasi>

      <Kutu renk="bilgi">Staj soruların için Microsoft Teams üzerinden komisyona yazabilirsin.</Kutu>

      <div className="kart">
        <h2>E-posta adresleri</h2>
        <dl className="ozet iletisim">
          <div>
            <dt>Staj soruları</dt>
            <dd><a href={`mailto:${ILETISIM.eposta}`}>{ILETISIM.eposta}</a></dd>
            <dd className="aciklama">Teams'ten yanıt alamazsan bu adrese yazabilirsin.</dd>
          </div>
          <div>
            <dt>Bölüm</dt>
            <dd><a href={`mailto:${ILETISIM.bolumEposta}`}>{ILETISIM.bolumEposta}</a></dd>
            <dd className="aciklama">Bilgisayar Mühendisliği Bölümü'nün genel yazışmaları için.</dd>
          </div>
          <div>
            <dt>SGK ve sigorta işlemleri</dt>
            <dd><a href={`mailto:${SGK_EPOSTA}`}>{SGK_EPOSTA}</a></dd>
            <dd className="aciklama">Staj sigortası (SGK girişi) için Mühendislik Fakültesi staj birimi.</dd>
          </div>
        </dl>
      </div>

      <div className="kart">
        <h2>Telefon ve adres</h2>
        <dl className="ozet iletisim">
          <div>
            <dt>Bölüm telefonu</dt>
            <dd><a href={telefonBagi(ILETISIM.bolumTelefon)}>{ILETISIM.bolumTelefon}</a></dd>
          </div>
          <div>
            <dt>Üniversite santrali</dt>
            <dd><a href={telefonBagi(ILETISIM.santral)}>{ILETISIM.santral}</a></dd>
          </div>
          <div>
            <dt>Komisyon odası</dt>
            <dd>{ILETISIM.oda}</dd>
          </div>
          <div>
            <dt>Adres</dt>
            <dd>{ILETISIM.adres}</dd>
          </div>
        </dl>
      </div>

      <p><Bag className="dugme" href={ADRESLER.soruCevap}>Soru sor</Bag></p>
    </>
  );
}
