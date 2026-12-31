// Gönderimden sonraki sonuç ekranı: başvurunun durumu, hocaya işaretli giden bilgiler, sonraki adımlar.
import { useState } from "react";
import { gunSaat, okunur, tamTarih, tamTarihGun } from "../bicim";
import { OGRENCIDE, STAJ_ADI } from "../durum";
import { useBasvuru } from "../kancalar";
import { belgeAdresi, geriCek, type Basvuru, type BelgeTuru } from "../api";
import { Kutu, SayfaBasi, SureUyarisi, Yukleniyor } from "../ortak";
import { ADRESLER, Bag, git } from "../yonlendirme";
import { Talepler } from "./Talepler";

const DURUM_ACIKLAMASI: Record<string, string> = {
  komisyonda: "Hocan henüz incelemeye almadı.",
  incelemede: "Hocan başvurunu inceliyor. Karar verilene kadar geri çekemez ve değiştiremezsin.",
  duzeltme_istendi: "Hocan bir düzeltme istedi. Ana sayfadan neyin düzeltileceğine bakabilirsin.",
  onaylandi: "Başvurun onaylandı. Listen staj bürosuna gönderilecek. Kabul formunun ıslak imzalı ve kaşeli aslını bölüm sekreterliğine ver.",
  buroda: "Başvurun onaylandı ve staj bürosuna iletildi. Büro SGK girişini yapınca durumun \"Stajda\" olur.",
  stajda: "SGK girişin yapıldı. İyi stajlar!",
  reddedildi: "Başvurun reddedildi.",
  belgeler_bekleniyor: "Stajın bitti. Defterini ve diğer belgelerini \"Staj sonu\" sayfasından teslim et.",
  degerlendirmede: "Staj sonu belgelerin komisyonda.",
  tamamlandi: "Stajın kabul edildi. OBS'ye danışmanın işleyecek.",
  basarisiz: "Stajın kabul edilmedi. Ayrıntısı \"Staj sonu\" sayfasında.",
};

/** Hoca incelemeye almadan başvuru geri çekilir. Bu arada incelemeye alındıysa sunucu reddeder, ekran yenilenir. */
function GeriCek({ basvuru, yenile }: { basvuru: Basvuru; yenile: () => Promise<void> }) {
  const [soruluyor, setSoruluyor] = useState(false);
  const [bekle, setBekle] = useState(false);
  const [hata, setHata] = useState("");

  async function cek() {
    setBekle(true);
    setHata("");
    try {
      const b = await geriCek(basvuru.id);
      git(b.durum === "duzeltme_istendi" ? ADRESLER.form : ADRESLER.ek3);
    } catch (e) {
      setHata((e as Error).message);
      setBekle(false);
      await yenile();
    }
  }

  return (
    <section className="kart" aria-labelledby="geri-cek-baslik">
      <h2 id="geri-cek-baslik">Bir şeyi değiştirmek mi istiyorsun?</h2>
      <p className="soluk">Hocan incelemeye alana kadar başvurunu geri çekip değiştirebilirsin.</p>
      {soruluyor && (
        <Kutu renk="uyari" baslik="Başvurun geri çekilsin mi?">
          <p>{basvuru.geri_cekme_uyarisi ?? "Düzeltip yeniden göndermen gerekir."}</p>
        </Kutu>
      )}
      {hata && <Kutu renk="hata">{hata}</Kutu>}
      <div className="dugmeler">
        {soruluyor ? (
          <>
            <button type="button" className="dugme" disabled={bekle} onClick={cek}>Evet, geri çek</button>
            <button type="button" className="ikincil" disabled={bekle} onClick={() => setSoruluyor(false)}>Vazgeç</button>
          </>
        ) : <button type="button" className="ikincil" onClick={() => setSoruluyor(true)}>Başvurumu geri çek</button>}
      </div>
    </section>
  );
}

export function Sonuc() {
  const { basvuru, yukleniyor, hata, yenile } = useBasvuru();
  if (yukleniyor) return <Yukleniyor />;
  if (hata) return <Kutu renk="hata" baslik="Başvurun yüklenemedi">{hata}</Kutu>;
  if (!basvuru || OGRENCIDE.has(basvuru.durum) && basvuru.durum !== "duzeltme_istendi") {
    return (
      <>
        <SayfaBasi baslik="Başvurunu henüz göndermedin" />
        <Kutu renk="bilgi" sag={<Bag className="dugme" href={ADRESLER.form}>{basvuru ? "Kaldığın adıma git" : "Başvuruya başla"}</Bag>}>
          <p>İmzalı formunu yükleyip bilgileri onayladıktan sonra başvurunu gönderebilirsin.</p>
        </Kutu>
      </>
    );
  }

  const b = basvuru;
  const etiket = (belge: string, alan: string) => {
    const x = b.belgeler[belge as BelgeTuru];
    return x?.alanlar?.[alan]?.etiket ?? x?.isaretler?.[alan]?.etiket ?? alan;
  };
  return (
    <>
      <section className="siradaki" aria-labelledby="sonuc-baslik">
        <div>
          <h1 id="sonuc-baslik">{b.durum === "komisyonda" ? "Başvurun gönderildi" : `Başvurun: ${b.durum_metni}`}</h1>
          <p>
            {b.gonderim_zamani && `${gunSaat(b.gonderim_zamani)} tarihinde gönderdin. `}
            {DURUM_ACIKLAMASI[b.durum] ?? ""}
          </p>
        </div>
        <Bag className="dugme" href={ADRESLER.anaSayfa}>Ana sayfaya dön</Bag>
      </section>

      {b.imzali_ek1 && (
        <Kutu renk="tamam" baslik={`Komisyonun imzaladığı ${b.kabul_formu} hazır`}
          sag={<a className="dugme ikincil" href={belgeAdresi(b.imzali_ek1.id)} target="_blank" rel="noopener">İmzalı formu aç</a>}>
          <p>Formunu işyerine verebilirsin.</p>
        </Kutu>
      )}

      {b.hoca_notu && (
        <Kutu renk={b.durum === "reddedildi" ? "hata" : "uyari"}
          baslik={b.durum === "reddedildi" ? "Hocanın ret gerekçesi" : "Hocanın düzeltme isteği"}>
          <p>{b.hoca_notu}</p>
        </Kutu>
      )}

      {b.sure_uyarisi && (b.durum === "komisyonda" || b.durum === "incelemede") && <SureUyarisi metin={b.sure_uyarisi} gonderildi />}

      {b.hocaya_isaretli && (b.duzeltilen_bilgiler.length > 0 || !b.sure_uyarisi) && (
        <Kutu renk="uyari" baslik="Başvurun hocana işaretli gitti">
          {b.duzeltilen_bilgiler.length > 0 ? (
            <>
              <p>Düzelttiğin bilgiler, okunan halleriyle birlikte hocana gösterilir:</p>
              <ul>
                {b.duzeltilen_bilgiler.map((d) => (
                  <li key={`${d.belge}-${d.alan}`}>
                    {etiket(d.belge, d.alan)}: okunan "{d.okunan ? okunur(d.alan, d.okunan) : "boş"}", senin yazdığın "{d.duzeltilen ? okunur(d.alan, d.duzeltilen) : "boş"}"
                  </li>
                ))}
              </ul>
            </>
          ) : (
            <p>Başvurunda hocanın ayrıca bakması gereken maddeler var.</p>
          )}
        </Kutu>
      )}

      {b.geri_cekilebilir && <GeriCek basvuru={b} yenile={yenile} />}

      <Talepler degisti={yenile} />

      <section className="kart" aria-labelledby="ozet-baslik">
        <h2 id="ozet-baslik">Stajın</h2>
        <dl className="ozet">
          <div><dt>Tür</dt><dd>{STAJ_ADI[b.staj_turu]}, {b.kacinci_staj}. staj</dd></div>
          <div><dt>Başlama ve bitiş</dt><dd>{tamTarih(b.baslangic)} – {tamTarih(b.bitis)}</dd></div>
          <div><dt>Defter ve vlog teslimi</dt><dd>{b.son_teslim ? `Son gün ${tamTarihGun(b.son_teslim)}` : b.teslim_kurali}</dd></div>
        </dl>
      </section>
    </>
  );
}
