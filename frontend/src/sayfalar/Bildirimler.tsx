// Bildirimler: üst çubuktaki zil (okunmamış sayısı), "Bildirimler" sayfası (bütün liste ve kanal ayarları) ve
// öğrencinin ana sayfasındaki, komisyonun başvurular sayfasındaki kısa liste. Görülünce okundu sayılır.
import { useCallback, useEffect, useState } from "react";
import {
  bildirimAyarlari, bildirimAyarlariniKaydet, bildirimleriGetir, bildirimleriOku, bildirimSayisi,
  telegramBaglantisi, telegramiCoz, type Bildirim, type BildirimAyarlari, type KanalBilgisi,
} from "../api";
import { buCihazdaAc, buCihazdaKapat, buCihazdakiAbonelik, iosTarayicisi, telefonDestekli } from "../telefon";
import { gunSaat } from "../bicim";
import { Kutu, Rozet, SayfaBasi, Yukleniyor } from "../ortak";
import { ADRESLER, Bag, useAdres } from "../yonlendirme";

const OKUNDU = "bildirim-okundu";
const SORMA_ARALIGI_MS = 60_000;

/** Görülen bildirimleri okundu sayar; zil hemen güncellenir. */
function okunduSay(liste: Bildirim[], okunmamis: number) {
  if (okunmamis > 0 && liste.length > 0) {
    bildirimleriOku(liste[0].id).then(() => window.dispatchEvent(new Event(OKUNDU))).catch(() => undefined);
  }
}

/** Okunmamış bildirim sayısı. Dakikada bir, sayfa değişince ve bildirimler okununca yenilenir. */
export function useOkunmamis(acik: boolean): number {
  const [sayi, setSayi] = useState(0);
  const adres = useAdres();
  const yenile = useCallback(() => {
    if (document.visibilityState === "visible") bildirimSayisi().then((c) => setSayi(c.okunmamis)).catch(() => undefined);
  }, []);
  useEffect(() => {
    if (!acik) return;
    yenile();
    const z = window.setInterval(yenile, SORMA_ARALIGI_MS);
    window.addEventListener(OKUNDU, yenile);
    document.addEventListener("visibilitychange", yenile);
    return () => {
      window.clearInterval(z);
      window.removeEventListener(OKUNDU, yenile);
      document.removeEventListener("visibilitychange", yenile);
    };
  }, [acik, yenile, adres]);
  return acik ? sayi : 0;
}

/** Üst çubuktaki zil. */
export function Zil({ sayi }: { sayi: number }) {
  const etiket = sayi > 0 ? `Bildirimler, ${sayi} okunmamış` : "Bildirimler";
  return (
    <Bag className="yuvarlak zil" href={ADRESLER.bildirimler} aria-label={etiket} title={etiket}>
      <svg viewBox="0 0 20 20" aria-hidden="true">
        <path d="M5 8a5 5 0 0 1 10 0c0 4 1.5 5.5 2 6H3c.5-.5 2-2 2-6zM8 16.5a2 2 0 0 0 4 0" />
      </svg>
      {sayi > 0 && <span className="zil-sayi" aria-hidden="true">{sayi > 99 ? "99+" : sayi}</span>}
    </Bag>
  );
}

function Satir({ b }: { b: Bildirim }) {
  return (
    <li>
      <div>
        <div className="ad">{b.adres ? <Bag href={b.adres}>{b.baslik}</Bag> : b.baslik}</div>
        <div className="ac">{b.metin}</div>
        <div className="ac">{gunSaat(b.zaman)}</div>
      </div>
      {!b.okundu && <Rozet renk="bilgi">Yeni</Rozet>}
    </li>
  );
}

/** Kısa liste. ilk: açılışta kaç bildirim görünür; kalanı "Bildirimler" sayfasında. */
export function Bildirimler({ ilk = 3 }: { ilk?: number }) {
  const [liste, setListe] = useState<Bildirim[]>([]);

  useEffect(() => {
    let iptal = false;
    bildirimleriGetir().then((c) => {
      if (iptal) return;
      setListe(c.bildirimler);           // "Yeni" yazısı bu ziyarette kalır, sonraki ziyarette kalkar
      okunduSay(c.bildirimler, c.okunmamis);
    }).catch(() => undefined);           // bildirimler gelmezse sayfanın kalanı yine çalışır
    return () => { iptal = true; };
  }, []);

  if (liste.length === 0) return null;
  return (
    <section className="kart" aria-labelledby="bildirim-baslik">
      <h2 id="bildirim-baslik">Bildirimler</h2>
      <ul className="adimlar">{liste.slice(0, ilk).map((b) => <Satir key={b.id} b={b} />)}</ul>
      {liste.length > ilk && <Bag href={ADRESLER.bildirimler}>Bütün bildirimler</Bag>}
    </section>
  );
}

function Ayarlar() {
  const [veri, setVeri] = useState<BildirimAyarlari | null>(null);
  const [hata, setHata] = useState("");
  const [mesaj, setMesaj] = useState("");
  useEffect(() => { bildirimAyarlari().then(setVeri).catch((e: Error) => setHata(e.message)); }, []);

  async function degistir(tur: "kanallar" | "kategoriler", ad: string, acik: boolean) {
    if (!veri) return;
    const onceki = veri;
    setVeri({ ...veri, [tur]: { ...veri[tur], [ad]: acik } });       // seçim hemen görünür, sunucu ardından kaydeder
    setHata("");
    setMesaj("");
    try {
      setVeri(await bildirimAyarlariniKaydet({ kanallar: {}, kategoriler: {}, [tur]: { [ad]: acik } }));
      setMesaj("Kaydedildi.");
    } catch (e) {
      setVeri(onceki);
      setHata((e as Error).message);
    }
  }

  if (!veri) return hata ? <Kutu renk="hata">{hata}</Kutu> : null;
  return (
    <section className="kart" aria-labelledby="bildirim-ayar">
      <h2 id="bildirim-ayar">Bildirimler nereye gelsin?</h2>
      <p className="soluk">Bildirimlerin hepsi bu sayfada her zaman görünür. Ayrıca seçtiğin yerlere de gönderilir.</p>
      <fieldset>
        <legend>Kanallar</legend>
        <ul className="adimlar">
          {veri.kanal_bilgileri.map((k) => (
            <li key={k.ad}>
              <div>
                <label className="onay-kutusu">
                  <input type="checkbox" checked={veri.kanallar[k.ad]} onChange={(e) => degistir("kanallar", k.ad, e.target.checked)} />
                  <span>{k.metin}{k.hedef && <small>{k.hedef}</small>}</span>
                </label>
              </div>
              {!k.hazir ? <Rozet renk="sade">Sistemde henüz kurulmadı</Rozet>
                : k.ad === "telegram" ? <TelegramBagla k={k} degisti={setVeri} hata={setHata} />
                : k.ad === "telefon" ? <TelefonAc degisti={setVeri} hata={setHata} /> : null}
            </li>
          ))}
        </ul>
      </fieldset>
      {veri.ortak_kanallar.length > 0 && (
        <p className="ipucu">
          {veri.ortak_kanallar.map((k) => k.hazir
            ? `${k.metin}: komisyona gelen bildirimler ortak kanala da bir kez gönderilir.`
            : `${k.metin}: ortak kanal henüz kurulmadı.`).join(" ")}
        </p>
      )}
      <fieldset>
        <legend>Konular</legend>
        <div className="dikey">
          {Object.entries(veri.kategori_adlari).map(([ad, metin]) => (
            <label key={ad} className="onay-kutusu">
              <input type="checkbox" checked={veri.kategoriler[ad]} onChange={(e) => degistir("kategoriler", ad, e.target.checked)} />
              {metin}
            </label>
          ))}
        </div>
        <p className="ipucu">Kapattığın konular yalnızca bu sayfada görünür, dışarıya gönderilmez.</p>
      </fieldset>
      {mesaj && <Kutu renk="tamam">{mesaj}</Kutu>}
      {hata && <Kutu renk="hata">{hata}</Kutu>}
    </section>
  );
}

/** Tek kullanımlık bağlantıyı açar; kullanıcı botta "Başlat"a basınca bağlanır. Bu sırada ayarlar yoklanır. */
function TelegramBagla({ k, degisti, hata }: { k: KanalBilgisi; degisti: (v: BildirimAyarlari) => void; hata: (m: string) => void }) {
  const [bekliyor, setBekliyor] = useState(false);
  useEffect(() => {
    if (!bekliyor || k.hedef) { setBekliyor(false); return; }
    let sayac = 0;
    const zaman = window.setInterval(() => {
      sayac += 1;
      bildirimAyarlari().then(degisti).catch(() => undefined);
      if (sayac >= 60) setBekliyor(false);                   // 5 dakika sonra yoklamayı bırakır
    }, 5000);
    return () => window.clearInterval(zaman);
  }, [bekliyor, k.hedef, degisti]);

  if (k.hedef) {
    return <button type="button" className="ikincil kucuk" onClick={() => telegramiCoz().then(degisti).catch((e: Error) => hata(e.message))}>Bağlantıyı kaldır</button>;
  }
  return (
    <div className="dikey">
      <button type="button" className="dugme kucuk" onClick={async () => {
        hata("");
        const pencere = window.open("", "_blank");              // açılır pencere engeline takılmasın diye önce açılır
        try {
          const { adres } = await telegramBaglantisi();
          if (pencere) pencere.location.href = adres; else window.location.href = adres;
          setBekliyor(true);
        } catch (e) {
          pencere?.close();
          hata((e as Error).message);
        }
      }}>Telegram'ı bağla</button>
      {bekliyor && <small className="soluk">Telegram'da botu açıp "Başlat"a bas. Bağlanınca burada "Bağlı" yazar.</small>}
    </div>
  );
}

/** Bu cihazda bildirimi açar ya da kapatır; her cihaz ayrı açılır. */
function TelefonAc({ degisti, hata }: { degisti: (v: BildirimAyarlari) => void; hata: (m: string) => void }) {
  const [acik, setAcik] = useState<boolean | null>(null);
  const [bekle, setBekle] = useState(false);
  useEffect(() => { buCihazdakiAbonelik().then((a) => setAcik(a !== null)).catch(() => setAcik(false)); }, []);
  if (!telefonDestekli()) {
    return <small className="soluk">{iosTarayicisi()
      ? "iPhone'da önce Safari'de Paylaş > Ana Ekrana Ekle ile siteyi ekle, oradan aç."
      : "Bu tarayıcı bildirimi desteklemiyor."}</small>;
  }
  if (acik === null) return null;
  return (
    <button type="button" className={acik ? "ikincil kucuk" : "dugme kucuk"} disabled={bekle} onClick={async () => {
      hata("");
      setBekle(true);
      try {
        const yeni = acik ? await buCihazdaKapat() : await buCihazdaAc();
        if (yeni) degisti(yeni);
        setAcik(!acik);
      } catch (e) {
        hata((e as Error).message);
      } finally {
        setBekle(false);
      }
    }}>{acik ? "Bu cihazda kapat" : "Bu cihazda aç"}</button>
  );
}

export function BildirimSayfasi() {
  const [liste, setListe] = useState<Bildirim[] | null>(null);
  const [devami, setDevami] = useState(false);
  const [hata, setHata] = useState("");
  const [bekle, setBekle] = useState(false);

  useEffect(() => {
    bildirimleriGetir().then((c) => {
      setListe(c.bildirimler);
      setDevami(c.devami_var);
      okunduSay(c.bildirimler, c.okunmamis);
    }).catch((e: Error) => setHata(e.message));
  }, []);

  async function eskiler() {
    if (!liste?.length) return;
    setBekle(true);
    try {
      const c = await bildirimleriGetir(liste[liste.length - 1].id);
      setListe([...liste, ...c.bildirimler]);
      setDevami(c.devami_var);
    } catch (e) {
      setHata((e as Error).message);
    } finally {
      setBekle(false);
    }
  }

  return (
    <>
      <SayfaBasi baslik="Bildirimler" />
      {hata && <Kutu renk="hata">{hata}</Kutu>}
      {!liste && !hata && <Yukleniyor />}
      {liste && (
        <section className="kart" aria-labelledby="bildirim-liste">
          <h2 id="bildirim-liste">Son bildirimler</h2>
          {liste.length === 0 ? <p className="soluk">Henüz bildirimin yok.</p> : (
            <ul className="adimlar">{liste.map((b) => <Satir key={b.id} b={b} />)}</ul>
          )}
          {devami && <button type="button" className="ikincil kucuk" disabled={bekle} onClick={eskiler}>Daha eskileri göster</button>}
        </section>
      )}
      <Ayarlar />
    </>
  );
}
