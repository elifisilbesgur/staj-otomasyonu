// Duyurular: komisyon portalın ana sayfasında görünen duyuruları ekler, düzeltir, yayından kaldırır.
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { duyuruDegistir, duyuruEkle, duyurulariGetir, type Duyuru, type DuyuruIstegi } from "../../api";
import { gunSaat } from "../../bicim";
import { Kutu, Rozet, SayfaBasi, Yukleniyor } from "../../ortak";

const BOS: DuyuruIstegi = { baslik: "", metin: "", yayinda: true };

function DuyuruFormu({ ilk, dugme, kaydet, vazgec }: {
  ilk: DuyuruIstegi; dugme: string; kaydet: (d: DuyuruIstegi) => Promise<void>; vazgec?: () => void;
}) {
  const [d, setD] = useState(ilk);
  const [hata, setHata] = useState("");
  const [bekle, setBekle] = useState(false);

  async function gonder(e: FormEvent) {
    e.preventDefault();
    if (!d.baslik.trim() || !d.metin.trim()) {
      setHata("Başlığı ve metni yaz.");
      return;
    }
    setHata("");
    setBekle(true);
    try {
      await kaydet(d);
      setD(ilk);
    } catch (err) {
      setHata((err as Error).message);
    } finally {
      setBekle(false);
    }
  }

  return (
    <form className="dikey" onSubmit={gonder}>
      <label>Başlık<input type="text" value={d.baslik} maxLength={150} required autoFocus={!!vazgec} onChange={(e) => setD({ ...d, baslik: e.target.value })} /></label>
      <label>Metin<textarea value={d.metin} maxLength={5000} rows={5} required onChange={(e) => setD({ ...d, metin: e.target.value })} /></label>
      {hata && <Kutu renk="hata">{hata}</Kutu>}
      <div className="dugmeler">
        <button type="submit" className="dugme" disabled={bekle}>{dugme}</button>
        {vazgec && <button type="button" className="ikincil" onClick={vazgec}>Vazgeç</button>}
      </div>
    </form>
  );
}

export function Duyurular() {
  const [liste, setListe] = useState<Duyuru[] | null>(null);
  const [duzenlenen, setDuzenlenen] = useState<number | null>(null);
  const [mesaj, setMesaj] = useState("");
  const [hata, setHata] = useState("");

  const yenile = useCallback(async () => {
    try {
      setListe(await duyurulariGetir());
      setHata("");
    } catch (e) {
      setHata((e as Error).message);
    }
  }, []);
  useEffect(() => { void yenile(); }, [yenile]);

  async function bitti(m: string) {
    setMesaj(m);
    setDuzenlenen(null);
    await yenile();
  }

  async function yayin(d: Duyuru) {
    try {
      await duyuruDegistir(d.id, { baslik: d.baslik, metin: d.metin, yayinda: !d.yayinda });
      await bitti(d.yayinda ? "Duyuru yayından kaldırıldı." : "Duyuru yeniden yayınlandı.");
    } catch (e) {
      setMesaj("");
      setHata((e as Error).message);
    }
  }

  return (
    <>
      <SayfaBasi baslik="Duyurular">Eklediğin duyuru ana sayfada hemen görünür. Ana sayfayı giriş yapmayanlar da açabilir, kişisel bilgi yazma.</SayfaBasi>
      <div aria-live="polite">
        {hata && <Kutu renk="hata">{hata}</Kutu>}
        {mesaj && <Kutu renk="tamam">{mesaj}</Kutu>}
      </div>
      <section className="kart" aria-labelledby="yeni-duyuru">
        <h2 id="yeni-duyuru">Yeni duyuru</h2>
        <DuyuruFormu ilk={BOS} dugme="Yayınla" kaydet={async (d) => { await duyuruEkle(d); await bitti("Duyuru yayınlandı."); }} />
      </section>
      {!liste && !hata && <Yukleniyor />}
      {liste && (
        <section className="kart" aria-labelledby="duyuru-listesi">
          <h2 id="duyuru-listesi">Bütün duyurular</h2>
          {liste.length === 0 && <p className="soluk">Henüz duyuru eklenmedi.</p>}
          <ul className="bag-listesi">
            {liste.map((d) => (
              <li key={d.id} className="duyuru">
                {duzenlenen === d.id ? (
                  <DuyuruFormu ilk={{ baslik: d.baslik, metin: d.metin, yayinda: d.yayinda }} dugme="Kaydet"
                    kaydet={async (y) => { await duyuruDegistir(d.id, y); await bitti("Duyuru düzeltildi."); }}
                    vazgec={() => setDuzenlenen(null)} />
                ) : (
                  <div className="dikey">
                    <div>
                      <div className="kart-basi">
                        <h3>{d.baslik}</h3>
                        <Rozet renk={d.yayinda ? "tamam" : "uyari"}>{d.yayinda ? "Yayında" : "Yayında değil"}</Rozet>
                      </div>
                      <time dateTime={d.zaman}>
                        {gunSaat(d.zaman)}, {d.ekleyen}{d.degisiklik_zamani && `. Son değişiklik ${gunSaat(d.degisiklik_zamani)}`}
                      </time>
                      <p>{d.metin}</p>
                    </div>
                    <div className="dugmeler">
                      <button type="button" className="ikincil kucuk" aria-label={`${d.baslik}: düzelt`} onClick={() => setDuzenlenen(d.id)}>Düzelt</button>
                      <button type="button" className="ikincil kucuk" aria-label={`${d.baslik}: ${d.yayinda ? "yayından kaldır" : "yeniden yayınla"}`}
                        onClick={() => yayin(d)}>{d.yayinda ? "Yayından kaldır" : "Yeniden yayınla"}</button>
                    </div>
                  </div>
                )}
              </li>
            ))}
          </ul>
        </section>
      )}
    </>
  );
}
