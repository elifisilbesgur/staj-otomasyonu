// Girişsiz açılan staj rehberi: 17 adım, dört bölüm. Adımlar kapalı gelir, tıklayınca ayrıntısı açılır.
import { useState } from "react";
import type { Kullanici } from "../api";
import { usePortal } from "../kancalar";
import { Kutu, Rozet, SayfaBasi, Yukleniyor } from "../ortak";
import { rehber } from "../rehber";
import { Sohbet } from "./Sohbet";

export function Rehber({ kullanici }: { kullanici: Kullanici | null }) {
  const { veri, hata } = usePortal();
  const [acik, setAcik] = useState<Set<number>>(new Set([1]));
  const bolumler = veri?.kurallar ? rehber(veri.kurallar, veri.yaz) : [];
  const toplam = bolumler.reduce((t, b) => t + b.adimlar.length, 0);
  const hepsiAcik = toplam > 0 && acik.size === toplam;

  function ayarla(no: number, ac: boolean) {
    setAcik((eski) => {
      if (eski.has(no) === ac) return eski;
      const yeni = new Set(eski);
      if (ac) yeni.add(no); else yeni.delete(no);
      return yeni;
    });
  }

  let no = 0;
  return (
    <>
      <SayfaBasi baslik="Staj rehberi">Hazırlıktan teslime kadar 17 adım. Ayrıntısını görmek için adıma tıkla.</SayfaBasi>
      {hata && <Kutu renk="hata" baslik="Rehber yüklenemedi">{hata}</Kutu>}
      {!veri && !hata && <Yukleniyor />}
      {veri && !veri.kurallar && <Kutu renk="bilgi">Bu yılın staj kuralları henüz girilmedi. Girilince rehber burada görünecek.</Kutu>}
      {toplam > 0 && (
        <div>
          <button type="button" className="ikincil kucuk"
            onClick={() => setAcik(hepsiAcik ? new Set() : new Set(Array.from({ length: toplam }, (_, i) => i + 1)))}>
            {hepsiAcik ? "Hepsini kapat" : "Hepsini aç"}
          </button>
        </div>
      )}
      {bolumler.map((b) => (
        <section key={b.ad} className="kart" aria-label={b.ad}>
          <h2>{b.ad}</h2>
          <ol className="bag-listesi" start={no + 1}>
            {b.adimlar.map((a) => {
              const sira = ++no;
              return (
                <li key={a.ad}>
                  <details className="rehber-adim" open={acik.has(sira)} onToggle={(e) => ayarla(sira, e.currentTarget.open)}>
                    <summary>
                      <span className="nokta">{sira}</span>
                      <span>{a.ad}</span>
                      {a.istenmiyor && <Rozet renk="uyari">Bu dönem istenmiyor</Rozet>}
                    </summary>
                    <div className="rehber-icerik">
                      <p>{a.aciklama}</p>
                      {a.maddeler && a.maddeler.length > 0 && <ul>{a.maddeler.map((m, i) => <li key={i}>{m}</li>)}</ul>}
                      {a.dikkat && <p className="dikkat">{a.dikkat}</p>}
                    </div>
                  </details>
                </li>
              );
            })}
          </ol>
        </section>
      ))}
      <Sohbet kullanici={kullanici} />
    </>
  );
}
