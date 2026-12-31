// Bölümün iletişim bilgileri; staj soruları Soru-cevap bölümüne yönlenir (hocanın bilgi sayfası gibi). Değerler bilgiler.ts'ten gelir.
import { ILETISIM, SGK_EPOSTA } from "../bilgiler";
import { Kutu, SayfaBasi } from "../ortak";
import { ADRESLER, Bag } from "../yonlendirme";

const telefonBagi = (t: string) => `tel:${t.replace(/[^\d+]/g, "")}`;

export function BizeUlasin() {
  return (
    <>
      <SayfaBasi baslik="Bize ulaşın">Staj sorularını Soru-cevap bölümünden sorabilir, bölüme yazabilir ya da uğrayabilirsin.</SayfaBasi>

      <Kutu renk="bilgi" baslik="Staj kuralları ve başvurular">
        <p>Sisteme girip <Bag href={ADRESLER.soruCevap}>Soru-cevap</Bag> bölümünden sor. Yanıt bulunamazsa sorun staj komisyonuna gider.</p>
      </Kutu>

      <div className="kart">
        <h2>E-posta adresleri</h2>
        <dl className="ozet iletisim">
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
            <dt>Adres</dt>
            <dd>{ILETISIM.adres}</dd>
          </div>
        </dl>
      </div>

      <p><Bag className="dugme" href={ADRESLER.soruCevap}>Soru sor</Bag></p>
    </>
  );
}
