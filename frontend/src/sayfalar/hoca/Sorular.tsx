// Soru-cevap (komisyon): bekleyen soruları cevaplar, yapay zekânın cevabını onaylar ya da değiştirir,
// cevapları yayına alır ya da kaldırır, geçmiş yılların sorularını toplu yükler. Soranın kim olduğu burada da görünmez.
import { useCallback, useEffect, useState, type FormEvent } from "react";
import {
  komisyonSorulari, ORNEK_SORU_DOSYASI, soruYayini, soruyuCevapla, topluSoruYukle,
  type KomisyonSorusu, type TopluSoruSonucu,
} from "../../api";
import { gunSaat } from "../../bicim";
import { Kutu, Rozet, SayfaBasi, Yukleniyor } from "../../ortak";

const YAPAY_ZEKA_METNI: Record<string, { yazi: string; renk: "bilgi" | "uyari" | "sade" }> = {
  emin: { yazi: "Yapay zekâ cevapladı, öğrenciye gösterildi", renk: "bilgi" },
  emin_degil: { yazi: "Yapay zekâ emin olamadı", renk: "uyari" },
  hata: { yazi: "Yapay zekâ çalışmadı", renk: "uyari" },
  kapali: { yazi: "Yapay zekâ kapalı", renk: "sade" },
};

function SoruKarti({ s, bitti }: { s: KomisyonSorusu; bitti: (mesaj: string) => Promise<void> }) {
  const [soru, setSoru] = useState(s.soru);
  const [cevap, setCevap] = useState(s.cevap ?? s.yapay_zeka_cevabi ?? "");
  const [yayinla, setYayinla] = useState(s.durum === "cevaplandi" ? s.yayinda : true);
  const [duzenle, setDuzenle] = useState(s.durum !== "cevaplandi");
  const [hata, setHata] = useState("");
  const [bekle, setBekle] = useState(false);
  const onay = s.durum !== "cevaplandi" && !!s.yapay_zeka_cevabi && cevap.trim() === s.yapay_zeka_cevabi.trim();
  const yz = s.yapay_zeka_sonucu ? YAPAY_ZEKA_METNI[s.yapay_zeka_sonucu] : null;

  async function calis(is: () => Promise<unknown>, mesaj: string) {
    setHata("");
    setBekle(true);
    try {
      await is();
      await bitti(mesaj);
    } catch (e) {
      setHata((e as Error).message);
    } finally {
      setBekle(false);
    }
  }

  function gonder(e: FormEvent) {
    e.preventDefault();
    void calis(() => soruyuCevapla(s.id, cevap, soru !== s.soru ? soru : null, yayinla),
      onay ? "Yapay zekânın cevabı onaylandı." : s.durum === "cevaplandi" ? "Cevap kaydedildi." : "Soru cevaplandı.");
  }

  return (
    <li className="dikey soru-karti">
      <div className="kart-basi">
        <span className="soluk"><time dateTime={s.zaman}>{gunSaat(s.zaman)}</time>{s.kaynak === "gecmis_yil" && ` · Geçmiş yıl${s.yil ? ` (${s.yil})` : ""}`}</span>
        <span className="dugmeler">
          {s.tatmin_olmadi && <Rozet renk="uyari">Öğrenci tatmin olmadı</Rozet>}
          {yz && <Rozet renk={yz.renk}>{yz.yazi}</Rozet>}
          {s.durum === "cevaplandi" && <Rozet renk={s.yayinda ? "tamam" : "sade"}>{s.yayinda ? "Yayında" : "Yayında değil"}</Rozet>}
        </span>
      </div>
      {s.yapay_zeka_gerekcesi && <p className="soluk">Yapay zekânın gerekçesi: {s.yapay_zeka_gerekcesi}</p>}
      {duzenle ? (
        <form className="dikey" onSubmit={gonder}>
          <label>Soru<textarea value={soru} rows={2} maxLength={1000} onChange={(e) => setSoru(e.target.value)} /></label>
          {s.yapay_zeka_cevabi && s.durum !== "cevaplandi" && cevap.trim() !== s.yapay_zeka_cevabi.trim() && (
            <p className="soluk">Yapay zekânın cevabı: {s.yapay_zeka_cevabi}</p>
          )}
          <label>Cevap<textarea value={cevap} rows={4} maxLength={4000} required onChange={(e) => setCevap(e.target.value)} /></label>
          <label className="onay-kutusu"><input type="checkbox" checked={yayinla} onChange={(e) => setYayinla(e.target.checked)} /> Herkesin gördüğü listeye ekle</label>
          {hata && <Kutu renk="hata">{hata}</Kutu>}
          <div className="dugmeler">
            <button type="submit" className="dugme" disabled={bekle || !cevap.trim()}>{onay ? "Onayla" : s.durum === "cevaplandi" ? "Kaydet" : "Cevapla"}</button>
            {s.durum === "cevaplandi" && <button type="button" className="ikincil" onClick={() => setDuzenle(false)}>Vazgeç</button>}
          </div>
        </form>
      ) : (
        <>
          <strong>{s.soru}</strong>
          <p>{s.cevap}</p>
          {hata && <Kutu renk="hata">{hata}</Kutu>}
          <div className="dugmeler">
            <button type="button" className="ikincil kucuk" onClick={() => setDuzenle(true)}>Düzelt</button>
            <button type="button" className="ikincil kucuk" disabled={bekle}
              onClick={() => void calis(() => soruYayini(s.id, !s.yayinda), s.yayinda ? "Cevap yayından kaldırıldı." : "Cevap yayınlandı.")}>
              {s.yayinda ? "Yayından kaldır" : "Yayınla"}
            </button>
          </div>
        </>
      )}
    </li>
  );
}

function TopluYukleme({ bitti }: { bitti: (mesaj: string) => Promise<void> }) {
  const [dosya, setDosya] = useState<File | null>(null);
  const [yayinla, setYayinla] = useState(true);
  const [sonuc, setSonuc] = useState<TopluSoruSonucu | null>(null);
  const [hata, setHata] = useState("");
  const [bekle, setBekle] = useState(false);

  async function gonder(e: FormEvent) {
    e.preventDefault();
    if (!dosya) return;
    setHata("");
    setBekle(true);
    try {
      const s = await topluSoruYukle(dosya, yayinla);
      setSonuc(s);
      await bitti(`${s.eklenen} soru eklendi.`);
    } catch (err) {
      setSonuc(null);
      setHata((err as Error).message);
    } finally {
      setBekle(false);
    }
  }

  return (
    <section className="kart" aria-labelledby="toplu-soru">
      <h2 id="toplu-soru">Geçmiş yılların soruları</h2>
      <p>Excel ya da CSV dosyasının ilk satırında "Soru" ve "Cevap" başlıkları olsun, "Yıl" isteğe bağlı. <a href={ORNEK_SORU_DOSYASI} download>Örnek dosyayı indir</a>.</p>
      <form className="dikey" onSubmit={gonder}>
        <label>Dosya<input type="file" accept=".xlsx,.csv" onChange={(e) => setDosya(e.target.files?.[0] ?? null)} /></label>
        <label className="onay-kutusu"><input type="checkbox" checked={yayinla} onChange={(e) => setYayinla(e.target.checked)} /> Herkesin gördüğü listeye ekle</label>
        <div className="dugmeler"><button type="submit" className="dugme" disabled={!dosya || bekle}>Yükle</button></div>
      </form>
      <div aria-live="polite">
        {hata && <Kutu renk="hata">{hata}</Kutu>}
        {sonuc && sonuc.atlanan.length > 0 && (
          <Kutu renk="uyari" baslik={`${sonuc.atlanan.length} satır eklenmedi`}>
            <ul>{sonuc.atlanan.slice(0, 20).map((a) => <li key={a.satir}>{a.satir}. satır: {a.neden}</li>)}</ul>
          </Kutu>
        )}
      </div>
    </section>
  );
}

export function HocaSorular() {
  const [sekme, setSekme] = useState<"bekleyen" | "cevaplandi">("bekleyen");
  const [veri, setVeri] = useState<{ sorular: KomisyonSorusu[]; bekleyen: number } | null>(null);
  const [mesaj, setMesaj] = useState("");
  const [hata, setHata] = useState("");

  const yenile = useCallback(async () => {
    try {
      setVeri(await komisyonSorulari(sekme));
      setHata("");
    } catch (e) {
      setHata((e as Error).message);
    }
  }, [sekme]);
  useEffect(() => { setVeri(null); void yenile(); }, [yenile]);

  async function bitti(m: string) {
    setMesaj(m);
    await yenile();
  }

  return (
    <>
      <SayfaBasi baslik="Sorular">Öğrencilerin soruları. Soranın kim olduğu görünmez. Cevabınız soran öğrenciye bildirilir.</SayfaBasi>
      <div aria-live="polite">
        {hata && <Kutu renk="hata">{hata}</Kutu>}
        {mesaj && <Kutu renk="tamam">{mesaj}</Kutu>}
      </div>
      <div className="sekmeler" role="group" aria-label="Soru durumu">
        <button type="button" aria-pressed={sekme === "bekleyen"} onClick={() => setSekme("bekleyen")}>
          Bekleyen {veri && <span className="sayi">{veri.bekleyen}</span>}
        </button>
        <button type="button" aria-pressed={sekme === "cevaplandi"} onClick={() => setSekme("cevaplandi")}>Cevaplananlar</button>
      </div>
      {!veri && !hata && <Yukleniyor />}
      {veri && (
        <section className="kart" aria-label={sekme === "bekleyen" ? "Bekleyen sorular" : "Cevaplanan sorular"}>
          {veri.sorular.length === 0 && <p className="soluk">{sekme === "bekleyen" ? "Cevap bekleyen soru yok." : "Henüz cevaplanmış soru yok."}</p>}
          <ul className="bag-listesi">
            {veri.sorular.map((s) => <SoruKarti key={`${s.id}-${s.durum}-${s.cevap_zamani}`} s={s} bitti={bitti} />)}
          </ul>
        </section>
      )}
      <TopluYukleme bitti={bitti} />
    </>
  );
}
