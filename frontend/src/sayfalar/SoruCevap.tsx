// Soru-cevap: herkes komisyonun onayladığı cevapları okur, öğrenci soru sorar. Soranın adı hiçbir yerde görünmez.
import { useCallback, useEffect, useState, type FormEvent } from "react";
import {
  soruCevapListesi, soruSor, sorularim, tatminOlmadim,
  type Kullanici, type SorumBilgisi, type SoruSonucu, type YayindakiSoru,
} from "../api";
import { gunSaat, tamTarih } from "../bicim";
import { Kutu, Rozet, SayfaBasi, Yukleniyor } from "../ortak";
import { ADRESLER, Bag } from "../yonlendirme";
import { Sohbet } from "./Sohbet";

const SORU_EN_COK = 1000;
const YAPAY_ZEKA_NOTU = "Bu cevabı yapay zekâ, bölümün staj kurallarına bakarak verdi. Komisyon inceleyip değiştirebilir; değişirse sana bildirim gelir.";

function SoruListesi({ sorular }: { sorular: YayindakiSoru[] }) {
  return (
    <ul className="bag-listesi soru-listesi">
      {sorular.map((s) => (
        <li key={s.id}>
          <details>
            <summary>{s.soru}</summary>
            <p>{s.cevap}</p>
            {(s.yil || s.tarih) && <p className="soluk">{s.yil ? `${s.yil} yılında soruldu` : `Cevap: ${tamTarih(s.tarih!)}`}</p>}
          </details>
        </li>
      ))}
    </ul>
  );
}

const DURUM_RENGI = { komisyonda: "uyari", yapay_zeka: "bilgi", cevaplandi: "tamam" } as const;

function Sorularim({ liste, tatminOlmadi }: { liste: SorumBilgisi[]; tatminOlmadi: (id: number) => void }) {
  if (liste.length === 0) return null;
  return (
    <section className="kart" aria-labelledby="sorularim">
      <h2 id="sorularim">Sorularım</h2>
      <ul className="bag-listesi soru-listesi">
        {liste.map((s) => (
          <li key={s.id} className="dikey">
            <div className="kart-basi">
              <strong>{s.soru}</strong>
              <Rozet renk={DURUM_RENGI[s.durum]}>{s.durum_metni}</Rozet>
            </div>
            <time className="soluk" dateTime={s.zaman}>{gunSaat(s.zaman)}</time>
            {s.cevap && <p>{s.cevap}</p>}
            {s.durum === "yapay_zeka" && s.yapay_zeka_cevabi && (
              <>
                <p>{s.yapay_zeka_cevabi}</p>
                <p className="soluk">{YAPAY_ZEKA_NOTU}</p>
                <div><button type="button" className="ikincil kucuk" onClick={() => tatminOlmadi(s.id)}>Tatmin olmadım, komisyona sor</button></div>
              </>
            )}
          </li>
        ))}
      </ul>
    </section>
  );
}

function SoruFormu({ sonra }: { sonra: () => Promise<void> }) {
  const [metin, setMetin] = useState("");
  const [sonuc, setSonuc] = useState<SoruSonucu | null>(null);
  const [hata, setHata] = useState("");
  const [bekle, setBekle] = useState(false);

  async function calistir(is: () => Promise<SoruSonucu | null>) {
    setHata("");
    setBekle(true);
    try {
      const s = await is();
      setSonuc(s);
      if (s && s.tur !== "benzer") setMetin("");
      await sonra();
    } catch (e) {
      setHata((e as Error).message);
    } finally {
      setBekle(false);
    }
  }

  function gonder(e: FormEvent) {
    e.preventDefault();
    void calistir(() => soruSor(metin));
  }

  return (
    <section className="kart" aria-labelledby="soru-sor">
      <h2 id="soru-sor">Soru sor</h2>
      <form className="dikey" onSubmit={gonder}>
        <label>Sorun
          <textarea value={metin} rows={3} maxLength={SORU_EN_COK} required onChange={(e) => setMetin(e.target.value)}
            aria-describedby="soru-ipucu" />
        </label>
        <div id="soru-ipucu" className="soru-ipucu">
          <span className="soluk">
            Adını, numaranı, telefonunu, T.C. kimlik numaranı ya da IBAN'ını yazma. Sorun cevabıyla birlikte herkese açık
            listeye eklenebilir.
          </span>
          <span className={`sayac${metin.length > SORU_EN_COK * 0.9 ? " dolu" : ""}`} aria-live="polite">
            {metin.length}/{SORU_EN_COK}
          </span>
        </div>
        <div className="dugmeler"><button type="submit" className="dugme" disabled={bekle}>{bekle ? "Bakılıyor…" : "Sor"}</button></div>
      </form>
      <div aria-live="polite">
        {hata && <Kutu renk="hata">{hata}</Kutu>}
        {sonuc?.tur === "benzer" && (
          <Kutu renk="bilgi" baslik="Daha önce soruldu, böyle cevaplandı">
            <SoruListesi sorular={sonuc.sorular} />
            <div className="dugmeler">
              <button type="button" className="ikincil kucuk" onClick={() => { setSonuc(null); setMetin(""); }}>Bu cevap işimi gördü</button>
              <button type="button" className="ikincil kucuk" disabled={bekle}
                onClick={() => void calistir(() => soruSor(metin, true))}>Tatmin olmadım, komisyona sor</button>
            </div>
          </Kutu>
        )}
        {sonuc?.tur === "yapay_zeka" && (
          <Kutu renk="bilgi" baslik="Yapay zekâ cevabı">
            <p>{sonuc.soru.yapay_zeka_cevabi}</p>
            <p className="soluk">{YAPAY_ZEKA_NOTU}</p>
            <button type="button" className="ikincil kucuk" disabled={bekle}
              onClick={() => void calistir(async () => { const s = await tatminOlmadim(sonuc.soru.id); return { tur: "komisyonda", soru: s }; })}>
              Tatmin olmadım, komisyona sor
            </button>
          </Kutu>
        )}
        {sonuc?.tur === "komisyonda" && (
          <Kutu renk="tamam" baslik="Sorun komisyona gönderildi">Cevaplanınca bildirim gelecek. Cevabı "Sorularım"da da görürsün.</Kutu>
        )}
      </div>
    </section>
  );
}

export function SoruCevap({ kullanici }: { kullanici: Kullanici | null }) {
  const ogrenci = kullanici?.rol === "ogrenci" && !kullanici.profil_eksik;
  const [ara, setAra] = useState("");
  const [liste, setListe] = useState<YayindakiSoru[] | null>(null);
  const [benim, setBenim] = useState<SorumBilgisi[]>([]);
  const [hata, setHata] = useState("");

  const yenile = useCallback(async (aranan: string) => {
    try {
      setListe(await soruCevapListesi(aranan));
      setHata("");
    } catch (e) {
      setHata((e as Error).message);
    }
  }, []);
  const benimkiler = useCallback(async () => {
    if (ogrenci) setBenim(await sorularim());
  }, [ogrenci]);

  useEffect(() => {
    const zaman = setTimeout(() => void yenile(ara.trim()), ara ? 300 : 0);
    return () => clearTimeout(zaman);
  }, [ara, yenile]);
  useEffect(() => { void benimkiler().catch(() => undefined); }, [benimkiler]);

  async function tatminOlmadi(id: number) {
    try {
      await tatminOlmadim(id);
      await benimkiler();
    } catch (e) {
      setHata((e as Error).message);
    }
  }

  return (
    <>
      <SayfaBasi baslik="Soru-cevap">Staj hakkında sorulan sorular ve komisyonun cevapları. Soranların adı hiçbir yerde görünmez.</SayfaBasi>
      {ogrenci ? <SoruFormu sonra={benimkiler} /> : !kullanici && (
        <Kutu renk="bilgi">Soru sormak için <Bag href={`${ADRESLER.giris}?sonra=${ADRESLER.soruCevap}`}>giriş yap</Bag>. Sorulmuş soruları giriş yapmadan da okuyabilirsin.</Kutu>
      )}
      {ogrenci && <Sorularim liste={benim} tatminOlmadi={tatminOlmadi} />}
      {/* Öğrencinin soru formu zaten önce benzer soruyu ve kuralları arar; asistan girişsiz okuyana ve hocalara gösterilir. */}
      {!ogrenci && <Sohbet kullanici={kullanici} baslik="Önce staj asistanına sor" />}
      <section className="kart" aria-labelledby="sorulanlar">
        <h2 id="sorulanlar">Sorulanlar</h2>
        <label>Ara<input type="search" value={ara} maxLength={200} onChange={(e) => setAra(e.target.value)} placeholder="ör. defter teslimi" /></label>
        {hata && <Kutu renk="hata">{hata}</Kutu>}
        {!liste && !hata && <Yukleniyor />}
        {liste && liste.length === 0 && <p className="soluk">{ara ? "Bu aramaya uyan soru yok." : "Henüz cevaplanmış soru yok."}</p>}
        {liste && liste.length > 0 && <SoruListesi sorular={liste} />}
      </section>
    </>
  );
}
