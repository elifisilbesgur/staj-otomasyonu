// Başvuru adımlarının ortak parçaları: üstteki adım çubuğu, sayfa başlığı ve taslağı hazırlayan sarmalayıcı.
import { useEffect, useState, type ReactNode } from "react";
import { formBaslat, type BasvuruFormu } from "./api";
import { adimKilitli, basvuruAdimlari, istenenKisimlar, OGRENCIDE } from "./durum";
import type { BasvuruVerisi } from "./kancalar";
import { useBasvuru } from "./kancalar";
import { Kutu, SayfaBasi, Yukleniyor } from "./ortak";
import { ADRESLER, Bag, useAdres } from "./yonlendirme";

const HAL_YAZISI = { bitti: "tamam", simdi: "bitmedi", sorun: "düzeltme gerekiyor", sirada: "başlanmadı" };

/** Bütün adımlar her zaman görülür; öğrenci istediğine geçer. */
function AdimCubugu({ veri }: { veri: Pick<BasvuruVerisi, "form" | "basvuru"> }) {
  const adres = useAdres();
  const adimlar = basvuruAdimlari(veri.form, veri.basvuru);
  const no = adimlar.findIndex((a) => a.adres === adres);
  return (
    <nav className="adim-cubugu" aria-label="Başvuru adımları">
      <ol>
        {adimlar.map((a, i) => (
          <li key={a.adres} className={a.hal}>
            <Bag href={a.adres} aria-current={i === no ? "step" : undefined} aria-label={`${i + 1}. adım, ${a.ad}: ${HAL_YAZISI[a.hal]}`}>
              <span className="nokta" aria-hidden="true">{a.hal === "bitti" ? "✓" : a.hal === "sorun" ? "!" : i + 1}</span>
              <span className="ad" aria-hidden="true">{a.ad}</span>
            </Bag>
          </li>
        ))}
      </ol>
    </nav>
  );
}

export function AdimBasi({ veri, baslik, kilitYazisi, children }: {
  veri: Pick<BasvuruVerisi, "form" | "basvuru">; baslik: string; kilitYazisi: string; children?: ReactNode;
}) {
  const adres = useAdres();
  const b = veri.basvuru;
  const istenen = istenenKisimlar(b);
  const kisim = istenen.find((k) => k.adres === adres);
  const gonderildi = b !== null && !OGRENCIDE.has(b.durum);
  return (
    <>
      <AdimCubugu veri={veri} />
      <SayfaBasi baslik={baslik}>{children}</SayfaBasi>
      {gonderildi && (
        <Kutu renk="uyari" baslik="Başvurun kilitli" sag={<Bag className="ikincil" href={ADRESLER.sonuc}>Başvurunun durumu</Bag>}>
          <p>{b.geri_cekilebilir
            ? `Başvurunu gönderdin. Hocan incelemeye almadan geri çekersen ${kilitYazisi} değiştirebilirsin.`
            : `Başvurunu gönderdin; ${kilitYazisi} artık değiştiremezsin.`}</p>
        </Kutu>
      )}
      {kisim && (
        <Kutu renk="uyari" baslik="Hocan burada düzeltme istedi"><p>{b?.hoca_notu}</p></Kutu>
      )}
      {!gonderildi && !kisim && istenen.length > 0 && adimKilitli(b, adres) && (
        <Kutu renk="bilgi" baslik="Bu adım düzeltmeye kapalı" sag={<Bag className="dugme" href={istenen[0].adres}>{istenen[0].ad} adımına git</Bag>}>
          <p>Hocan yalnızca şunların düzeltilmesini istedi: {istenen.map((k) => k.ad).join(", ")}.</p>
        </Kutu>
      )}
    </>
  );
}

export type AdimVerisi = BasvuruVerisi & { form: BasvuruFormu; kilitli: boolean };

/** Adım sayfası: başvuruyu yükler, taslak yoksa açar. Hazır olunca içeriği çizer. */
export function AdimSayfasi({ children }: { children: (veri: AdimVerisi) => ReactNode }) {
  const veri = useBasvuru();
  const { yukleniyor, hata, form, basvuru, cevabiKoy } = veri;
  const [acmaHatasi, setAcmaHatasi] = useState("");
  const gonderildi = basvuru !== null && !OGRENCIDE.has(basvuru.durum);
  const kilitli = adimKilitli(basvuru, useAdres());
  const taslakGerek = !yukleniyor && !hata && form === null && !gonderildi;

  useEffect(() => {
    if (!taslakGerek) return;
    formBaslat().then(cevabiKoy).catch((e: Error) => setAcmaHatasi(e.message));
  }, [taslakGerek, cevabiKoy]);

  if (hata || acmaHatasi) return <Kutu renk="hata" baslik="Başvurun yüklenemedi">{hata || acmaHatasi}</Kutu>;
  if (form) return children({ ...veri, form, kilitli });
  if (!yukleniyor && gonderildi) {
    return (
      <Kutu renk="bilgi" baslik="Bu başvuruda adım bilgisi yok" sag={<Bag className="ikincil" href={ADRESLER.sonuc}>Başvurunun durumu</Bag>}>
        <p>Başvurun, adım adım form gelmeden önce gönderilmiş.</p>
      </Kutu>
    );
  }
  return <Yukleniyor />;
}
