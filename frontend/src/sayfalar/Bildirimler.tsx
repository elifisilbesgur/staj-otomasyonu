// Bildirimler: öğrencinin ana sayfasında, komisyonun ve büronun başvurular sayfasında. Görülünce okundu sayılır.
import { useEffect, useState } from "react";
import { bildirimleriGetir, bildirimleriOku, type Bildirim } from "../api";
import { gunSaat } from "../bicim";
import { Rozet } from "../ortak";

/** ilk: açılışta kaç bildirim görünür; kalanı düğmeyle açılır. */
export function Bildirimler({ ilk = 3 }: { ilk?: number }) {
  const [liste, setListe] = useState<Bildirim[]>([]);
  const [hepsi, setHepsi] = useState(false);

  useEffect(() => {
    let iptal = false;
    bildirimleriGetir().then((c) => {
      if (iptal) return;
      setListe(c.bildirimler);           // "Yeni" yazısı bu ziyarette kalır, sonraki ziyarette kalkar
      if (c.okunmamis > 0) bildirimleriOku(c.bildirimler[0].id).catch(() => undefined);
    }).catch(() => undefined);           // bildirimler gelmezse sayfanın kalanı yine çalışır
    return () => { iptal = true; };
  }, []);

  if (liste.length === 0) return null;
  return (
    <section className="kart" aria-labelledby="bildirim-baslik">
      <h2 id="bildirim-baslik">Bildirimler</h2>
      <ul className="adimlar">
        {(hepsi ? liste : liste.slice(0, ilk)).map((b) => (
          <li key={b.id}>
            <div>
              <div className="ad">{b.baslik}</div>
              <div className="ac">{b.metin}</div>
              <div className="ac">{gunSaat(b.zaman)}</div>
            </div>
            {!b.okundu && <Rozet renk="bilgi">Yeni</Rozet>}
          </li>
        ))}
      </ul>
      {!hepsi && liste.length > ilk && (
        <button type="button" className="baglanti" onClick={() => setHepsi(true)}>Öncekileri göster</button>
      )}
    </section>
  );
}
