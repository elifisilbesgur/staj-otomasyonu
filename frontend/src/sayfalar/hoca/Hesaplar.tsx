// Hesaplar: yalnızca komisyon başkanı. Görevli hesabı açar, hesabı kapatır ya da açar, öğrencinin yanlış
// yazılmış adını ve numarasını düzeltir. Karar ve ayar yetkisinde başkan ile üye aynıdır.
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { hesapAc, hesapDurumu, hesaplariGetir, ogrenciDuzelt, type Hesap, type HesapListesi } from "../../api";
import { Kutu, Rozet, SayfaBasi, Yukleniyor } from "../../ortak";

function DurumDugmesi({ hesap, bitti, hatali }: { hesap: Hesap; bitti: (mesaj: string) => void; hatali: (m: string) => void }) {
  const [sor, setSor] = useState(false);
  const [bekle, setBekle] = useState(false);
  const ad = hesap.ad_soyad ?? hesap.eposta;

  async function degistir() {
    setBekle(true);
    try {
      await hesapDurumu(hesap.id, !hesap.aktif);
      bitti(hesap.aktif ? `${ad} hesabı kapatıldı.` : `${ad} hesabı açıldı.`);
      setSor(false);
    } catch (e) {
      hatali((e as Error).message);
    } finally {
      setBekle(false);
    }
  }

  if (!hesap.kapatilabilir) return <span className="soluk">Senin hesabın</span>;
  if (sor) {
    return (
      <div className="dugmeler">
        <button type="button" className="dugme kucuk" disabled={bekle} onClick={degistir} autoFocus>Evet, kapat</button>
        <button type="button" className="ikincil kucuk" onClick={() => setSor(false)}>Vazgeç</button>
      </div>
    );
  }
  return (
    <button type="button" className="ikincil kucuk" disabled={bekle} onClick={() => (hesap.aktif ? setSor(true) : degistir())}
      aria-label={`${ad}: hesabı ${hesap.aktif ? "kapat" : "aç"}`}>
      {hesap.aktif ? "Hesabı kapat" : "Hesabı aç"}
    </button>
  );
}

function OgrenciDuzelt({ hesap, bitti, vazgec }: { hesap: Hesap; bitti: (mesaj: string) => void; vazgec: () => void }) {
  const [ad, setAd] = useState(hesap.ad_soyad ?? "");
  const [no, setNo] = useState(hesap.ogrenci_no ?? "");
  const [hata, setHata] = useState("");

  async function kaydet(e: FormEvent) {
    e.preventDefault();
    setHata("");
    try {
      await ogrenciDuzelt(hesap.id, ad, no);
      bitti(`${ad.trim()} bilgileri düzeltildi.`);
    } catch (err) {
      setHata((err as Error).message);
    }
  }

  return (
    <form className="hesap-form" onSubmit={kaydet}>
      <label>Ad soyad<input type="text" value={ad} maxLength={200} onChange={(e) => setAd(e.target.value)} required autoFocus /></label>
      <label>Öğrenci numarası<input type="text" inputMode="numeric" value={no} maxLength={12} onChange={(e) => setNo(e.target.value)} required /></label>
      <div className="dugmeler">
        <button type="submit" className="dugme kucuk">Kaydet</button>
        <button type="button" className="ikincil kucuk" onClick={vazgec}>Vazgeç</button>
      </div>
      {hata && <Kutu renk="hata">{hata}</Kutu>}
    </form>
  );
}

function YeniHesap({ roller, bitti }: { roller: HesapListesi["roller"]; bitti: (mesaj: string) => void }) {
  const bos = { ad_soyad: "", eposta: "", rol: roller[0]?.rol ?? "" };
  const [yeni, setYeni] = useState(bos);
  const [hata, setHata] = useState("");
  const [bekle, setBekle] = useState(false);

  async function ac(e: FormEvent) {
    e.preventDefault();
    setHata("");
    setBekle(true);
    try {
      const h = await hesapAc(yeni);
      setYeni(bos);
      bitti(`${h.ad_soyad} için ${h.rol_metni.toLocaleLowerCase("tr")} hesabı açıldı. ${h.eposta} adresiyle girebilir.`);
    } catch (err) {
      setHata((err as Error).message);
    } finally {
      setBekle(false);
    }
  }

  return (
    <section className="kart" aria-labelledby="yeni-hesap-baslik">
      <h2 id="yeni-hesap-baslik">Görevli hesabı aç</h2>
      <form className="hesap-form" onSubmit={ac}>
        <label>Ad soyad<input type="text" value={yeni.ad_soyad} maxLength={200} onChange={(e) => setYeni({ ...yeni, ad_soyad: e.target.value })} required /></label>
        <label>Okul e-postası<input type="email" value={yeni.eposta} maxLength={255} onChange={(e) => setYeni({ ...yeni, eposta: e.target.value })} required /></label>
        <label>
          Görevi
          <select value={yeni.rol} onChange={(e) => setYeni({ ...yeni, rol: e.target.value })}>
            {roller.map((r) => <option key={r.rol} value={r.rol}>{r.metin}</option>)}
          </select>
        </label>
        <div className="dugmeler"><button type="submit" className="dugme" disabled={bekle}>Hesap aç</button></div>
        {hata && <Kutu renk="hata">{hata}</Kutu>}
      </form>
    </section>
  );
}

export function Hesaplar() {
  const [liste, setListe] = useState<HesapListesi | null>(null);
  const [aranan, setAranan] = useState("");
  const [duzenlenen, setDuzenlenen] = useState<number | null>(null);
  const [mesaj, setMesaj] = useState("");
  const [hata, setHata] = useState("");

  const yenile = useCallback(async () => {
    try {
      setListe(await hesaplariGetir(aranan));
      setHata("");
    } catch (e) {
      setHata((e as Error).message);
    }
  }, [aranan]);

  // Yazarken her harfte değil, kısa bir duraklamadan sonra aranır.
  useEffect(() => {
    const z = setTimeout(() => void yenile(), aranan ? 250 : 0);
    return () => clearTimeout(z);
  }, [yenile, aranan]);

  const bitti = (m: string) => { setMesaj(m); setHata(""); setDuzenlenen(null); void yenile(); };
  const hatali = (m: string) => { setHata(m); setMesaj(""); };

  if (!liste && !hata) return <Yukleniyor />;

  return (
    <>
      <SayfaBasi baslik="Hesaplar">
        Bu sayfayı yalnızca komisyon başkanı görür. Kapatılan hesap giremez, kayıtları silinmez.
      </SayfaBasi>
      <div aria-live="polite">
        {hata && <Kutu renk="hata">{hata}</Kutu>}
        {mesaj && <Kutu renk="tamam">{mesaj}</Kutu>}
      </div>
      {liste && (
        <>
          <section className="kart" aria-labelledby="gorevli-baslik">
            <h2 id="gorevli-baslik">Görevliler</h2>
            <ul className="hesaplar">
              {liste.gorevliler.map((h) => (
                <li key={h.id}>
                  <div className="kim">
                    <b>{h.ad_soyad ?? h.eposta}</b>
                    <span className="soluk">{h.eposta}</span>
                  </div>
                  <Rozet renk={h.aktif ? "bilgi" : "sade"}>{h.aktif ? h.rol_metni : `${h.rol_metni}, kapalı`}</Rozet>
                  <DurumDugmesi hesap={h} bitti={bitti} hatali={hatali} />
                </li>
              ))}
            </ul>
          </section>
          <YeniHesap roller={liste.roller} bitti={bitti} />
          <section className="kart" aria-labelledby="ogrenci-baslik">
            <h2 id="ogrenci-baslik">Öğrenci bilgisi düzelt</h2>
            <label>
              Öğrenci ara
              <input type="search" placeholder="Ad, numara ya da e-posta" value={aranan} onChange={(e) => setAranan(e.target.value)} />
            </label>
            {aranan.trim() && liste.ogrenciler.length === 0 && <p className="soluk">Eşleşen öğrenci yok.</p>}
            <ul className="hesaplar">
              {liste.ogrenciler.map((h) => (
                <li key={h.id}>
                  <div className="kim">
                    <b>{h.ad_soyad ?? "Adını yazmamış"}</b>
                    <span className="soluk">{h.ogrenci_no ?? "Numarası yok"} · {h.eposta}</span>
                  </div>
                  {duzenlenen === h.id ? (
                    <OgrenciDuzelt hesap={h} bitti={bitti} vazgec={() => setDuzenlenen(null)} />
                  ) : (
                    <>
                      {!h.aktif && <Rozet renk="sade">Kapalı</Rozet>}
                      <button type="button" className="ikincil kucuk" onClick={() => setDuzenlenen(h.id)}
                        aria-label={`${h.ad_soyad ?? h.eposta}: bilgisini düzelt`}>Düzelt</button>
                      <DurumDugmesi hesap={h} bitti={bitti} hatali={hatali} />
                    </>
                  )}
                </li>
              ))}
            </ul>
          </section>
        </>
      )}
    </>
  );
}
