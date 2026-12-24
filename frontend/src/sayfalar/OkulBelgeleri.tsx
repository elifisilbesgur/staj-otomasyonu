// Yalnızca dönem içi stajda çıkan adım: dersi devam eden öğrenci ders programını ve transkriptini, derslerini
// bitiren öğrenci transkriptini yükler. Bu belgeler okunmaz; komisyon açıp bakar.
import { useId, useState } from "react";
import { belgeAdresi, belgeYukle, type Basvuru, type OkulBelgesi } from "../api";
import { AdimBasi, AdimSayfasi, type AdimVerisi } from "../adimlar";
import { gunSaat } from "../bicim";
import { Kutu, Rozet } from "../ortak";
import { ADRESLER, Bag } from "../yonlendirme";
import { Birakma, DosyaSec, UYGUN } from "./Belgeler";

const ACIKLAMA: Record<OkulBelgesi["tur"], string> = {
  PROGRAM: "Bu dönem aldığın derslerin gün ve saatleri görünmeli.",
  TRANSKRIPT: "Güncel transkriptin, bütün sayfalarıyla.",
};

function OkulBelgesiKarti({ basvuru, okul, yenile, kilitli }: {
  basvuru: Basvuru; okul: OkulBelgesi; yenile: () => Promise<void>; kilitli: boolean;
}) {
  const [yukleniyor, setYukleniyor] = useState(false);
  const [hata, setHata] = useState("");
  const baslikId = useId();
  const { tur, ad, belge } = okul;

  async function yukle(dosya: File) {
    setHata("");
    if (!UYGUN.test(dosya.name)) {
      setHata("Bu dosya türü yüklenemez. Yalnızca PDF, JPG ya da PNG yükleyebilirsin.");
      return;
    }
    setYukleniyor(true);
    try {
      await belgeYukle(basvuru.id, tur, dosya);
      await yenile();
    } catch (e) {
      setHata((e as Error).message);
    } finally {
      setYukleniyor(false);
    }
  }

  return (
    <section className="kart" aria-labelledby={baslikId}>
      <div className="kart-basi">
        <h2 id={baslikId}>{ad}</h2>
        <Rozet renk={belge ? "tamam" : "uyari"}>{yukleniyor ? "Yükleniyor" : belge ? "Yüklendi" : "Yüklenmedi"}</Rozet>
      </div>
      <p className="soluk">{ACIKLAMA[tur]}</p>
      {hata && <Kutu renk="hata" baslik="Dosya yüklenemedi">{hata}</Kutu>}
      {belge ? (
        <>
          <div className="belge-alti">
            <span>{belge.ad ?? ad}, {gunSaat(belge.yukleme)}</span>
            <a href={belgeAdresi(belge.id)} target="_blank" rel="noopener">Yüklediğin belgeyi aç</a>
          </div>
          {!kilitli && <div className="dugmeler"><DosyaSec yazi="Başka dosya yükle" yukle={yukle} devre={yukleniyor} /></div>}
        </>
      ) : !kilitli && <Birakma yazi={`${ad} dosyası seç`} yukle={yukle} devre={yukleniyor} />}
    </section>
  );
}

export function OkulBelgeleri() {
  return <AdimSayfasi>{(veri) => <Icerik veri={veri} />}</AdimSayfasi>;
}

function Icerik({ veri }: { veri: AdimVerisi }) {
  const { basvuru, kilitli, yenile } = veri;
  const tarihlere = <Bag className="dugme" href={ADRESLER.gunler}>Staj tarihlerine git</Bag>;
  if (!basvuru || basvuru.staj_turu !== "donem_ici") {
    return (
      <>
        <AdimBasi veri={veri} baslik="Okul belgeleri" kilitYazisi="belgeleri" />
        <Kutu renk="bilgi" baslik="Bu belgeler yalnızca dönem içi stajda istenir" sag={tarihlere}>
          <p>Dönem içi staj yapacaksan staj türünü Staj tarihleri adımında seç.</p>
        </Kutu>
      </>
    );
  }
  const liste = basvuru.okul_belgeleri;
  const eksik = liste.some((x) => !x.belge);
  return (
    <>
      <AdimBasi veri={veri} baslik="Okul belgeleri" kilitYazisi="belgeleri">
        {liste.length === 1
          ? "Derslerini bitirdiğin için transkriptini yükle. Belgeyi yalnızca sen ve komisyon görür."
          : "Derslerin devam ettiği için ders programını ve transkriptini yükle. Belgeleri yalnızca sen ve komisyon görür."}
      </AdimBasi>
      {liste.length === 0 && (
        <Kutu renk="uyari" baslik="Önce derslerinin durumunu seç" sag={tarihlere}>
          <p>Hangi belgelerin gerektiği, derslerinin devam edip etmediğine göre belli olur.</p>
        </Kutu>
      )}
      {liste.map((x) => <OkulBelgesiKarti key={x.tur} basvuru={basvuru} okul={x} yenile={yenile} kilitli={kilitli} />)}
      <div className="dugmeler">
        <Bag className="ikincil" href={ADRESLER.gunler}>Geri</Bag>
        <Bag className={eksik ? "ikincil" : "dugme"} href={ADRESLER.belgeler}>{eksik ? "Sonra yüklerim, forma geç" : "Devam et"}</Bag>
      </div>
      {eksik && liste.length > 0 && !kilitli && <p className="ipucu">Eksik belgeyle başvuru gönderilemez.</p>}
    </>
  );
}
