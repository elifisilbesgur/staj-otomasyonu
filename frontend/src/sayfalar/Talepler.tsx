// Onaylanmış stajın iptali ya da tarihinin değişmesi için talep. Neden yazmak zorunlu, karar komisyonda. Başvuru,
// karar verilene kadar aynen kalır. Talep açılabilecek staj yoksa hiçbir şey göstermez.
import { useEffect, useState, type FormEvent } from "react";
import {
  stajGunleri, talepAc, talepGeriAl, taleplerimiGetir, type NedenTuru, type StajGunleri, type Talep, type TalepliStaj, type TalepTuru,
} from "../api";
import { gunSaat, tamTarih, tamTarihGun } from "../bicim";
import { STAJ_ADI } from "../durum";
import { Kutu, Rozet } from "../ortak";

const NEDENLER: [NedenTuru, string][] = [
  ["isyeri", "İşyerinden kaynaklı"], ["saglik", "Sağlık"], ["diger", "Başka geçerli bir neden"],
];
const RENK = { bekliyor: "uyari", onaylandi: "tamam", reddedildi: "hata", geri_alindi: "sade" } as const;

function TalepFormu({ staj, tur, vazgec, bitti }: {
  staj: TalepliStaj; tur: TalepTuru; vazgec: () => void; bitti: (s: TalepliStaj[]) => void;
}) {
  const [neden, setNeden] = useState<NedenTuru | null>(null);
  const [aciklama, setAciklama] = useState("");
  const [baslangic, setBaslangic] = useState("");
  const [gunler, setGunler] = useState<StajGunleri | null>(null);
  const [gunHatasi, setGunHatasi] = useState("");
  const [gerekce, setGerekce] = useState("");
  const [hata, setHata] = useState("");
  const [bekle, setBekle] = useState(false);

  // Bitişi sunucu hesaplar; tarih kurala uymuyorsa nedenini burada yazar.
  useEffect(() => {
    setGunler(null);
    setGunHatasi("");
    if (!baslangic) return;
    let iptal = false;
    stajGunleri({ staj_turu: staj.staj_turu, baslangic, cumartesi: staj.cumartesi, isaretli_gunler: staj.isaretli_gunler, gun_sayisi: staj.gun_sayisi })
      .then((g) => { if (!iptal) setGunler(g); })
      .catch((e: Error) => { if (!iptal) setGunHatasi(e.message); });
    return () => { iptal = true; };
  }, [baslangic, staj]);

  async function gonder(e: FormEvent) {
    e.preventDefault();
    if (tur === "tarih" && !baslangic) return setHata("Yeni başlangıç tarihini seç.");
    if (!neden) return setHata("Talebinin nedenini seç.");
    if (!aciklama.trim()) return setHata("Nedenini açıkla; komisyon buna bakarak karar verir.");
    setBekle(true);
    setHata("");
    try {
      bitti(await talepAc(staj.basvuru_id, {
        tur, neden_turu: neden, aciklama: aciklama.trim(), yeni_baslangic: tur === "tarih" ? baslangic : null,
        baslangic_gerekcesi: gunler?.gerekce_gerekli ? gerekce.trim() : null,
      }));
    } catch (err) {
      setHata((err as Error).message);
      setBekle(false);
    }
  }

  return (
    <form className="dikey" onSubmit={gonder} noValidate>
      <h3>{tur === "iptal" ? "Stajı iptal etme talebi" : "Tarih değişikliği talebi"}</h3>
      {staj.gec && (
        <Kutu renk="uyari">
          <p>Talep staj başlamadan en az {staj.en_az_gun} gün önce yapılmalı. Yine de gönderebilirsin; komisyon geç kaldığını görür.</p>
        </Kutu>
      )}
      {tur === "tarih" && (
        <>
          <label>
            Yeni başlangıç günü
            <input type="date" value={baslangic} onChange={(e) => setBaslangic(e.target.value)} />
          </label>
          <div aria-live="polite">
            {gunHatasi && <Kutu renk="hata">{gunHatasi}</Kutu>}
            {gunler && <p>Staj <b>{tamTarihGun(gunler.bitis)}</b> günü biter ({gunler.gun_sayisi} iş günü).</p>}
          </div>
          {gunler?.gerekce_gerekli && (
            <label>
              Neden bu gün başlayacaksın? (zorunlu)
              <textarea rows={2} maxLength={500} value={gerekce} onChange={(e) => setGerekce(e.target.value)} />
            </label>
          )}
        </>
      )}
      <fieldset>
        <legend>Talebinin nedeni ne? (zorunlu)</legend>
        <div className="evet-hayir">
          {NEDENLER.map(([n, ad]) => (
            <label key={n}>
              <input type="radio" name="talep-nedeni" checked={neden === n} onChange={() => { setNeden(n); setHata(""); }} />
              {ad}
            </label>
          ))}
        </div>
      </fieldset>
      <label>
        Açıklama (zorunlu)
        <textarea rows={4} maxLength={1000} value={aciklama} onChange={(e) => setAciklama(e.target.value)} />
      </label>
      <p className="ipucu">
        Yalnızca çok geçerli nedenler kabul edilir.
        {neden === "saglik" && " Hastalığının ayrıntısını yazman gerekmez, raporun olduğunu yazman yeterli."}
        {" "}Açıklamanı yalnızca komisyon görür.
      </p>
      {hata && <Kutu renk="hata">{hata}</Kutu>}
      <div className="dugmeler">
        <button type="submit" className="dugme" disabled={bekle || !!gunHatasi}>{bekle ? "Gönderiliyor…" : "Talebi gönder"}</button>
        <button type="button" className="ikincil" onClick={vazgec}>Vazgeç</button>
      </div>
    </form>
  );
}

function TalepSatiri({ t, geriAl }: { t: Talep; geriAl: () => void }) {
  return (
    <li>
      <div>
        <div className="ad">{t.tur === "iptal" ? "İptal talebi" : "Tarih değişikliği talebi"}</div>
        <div className="ac">{gunSaat(t.zaman)} tarihinde gönderdin. {t.neden}: {t.aciklama}</div>
        {t.yeni_baslangic && t.yeni_bitis && <div className="ac">İstediğin tarih: {tamTarih(t.yeni_baslangic)} – {tamTarih(t.yeni_bitis)}</div>}
        {t.cevap_notu && <div className="ac"><b>Komisyonun notu:</b> {t.cevap_notu}</div>}
        {t.durum === "bekliyor" && <button type="button" className="baglanti" onClick={geriAl}>Talebi geri al</button>}
      </div>
      <Rozet renk={RENK[t.durum]}>{t.durum_metni}</Rozet>
    </li>
  );
}

/** degisti: talep başvuruyu değiştirebilir (komisyon bu arada karar vermiş olabilir); sayfanın kalanı yenilenir. */
export function Talepler({ degisti }: { degisti?: () => Promise<void> }) {
  const [stajlar, setStajlar] = useState<TalepliStaj[]>([]);
  const [acik, setAcik] = useState<{ basvuru: number; tur: TalepTuru } | null>(null);
  const [mesaj, setMesaj] = useState("");
  const [hata, setHata] = useState("");

  useEffect(() => {
    let iptal = false;
    taleplerimiGetir().then((s) => { if (!iptal) setStajlar(s); }).catch((e: Error) => { if (!iptal) setHata(e.message); });
    return () => { iptal = true; };
  }, []);

  async function geriAl(s: TalepliStaj) {
    setMesaj("");
    setHata("");
    try {
      setStajlar(await talepGeriAl(s.basvuru_id));
      setMesaj("Talebini geri aldın; stajın onaylanan tarihlerle sürüyor.");
    } catch (e) {
      setHata((e as Error).message);
      taleplerimiGetir().then(setStajlar).catch(() => undefined);
      await degisti?.();
    }
  }

  if (stajlar.length === 0) return hata ? <Kutu renk="hata" baslik="Taleplerin yüklenemedi">{hata}</Kutu> : null;
  return (
    <section className="kart" aria-labelledby="talepler-baslik">
      <h2 id="talepler-baslik">İptal ve tarih değişikliği</h2>
      <div aria-live="polite">
        {mesaj && <Kutu renk="tamam">{mesaj}</Kutu>}
        {hata && <Kutu renk="hata">{hata}</Kutu>}
      </div>
      {stajlar.map((s) => (
        <div key={s.basvuru_id} className="dikey">
          <p><b>{s.kacinci_staj}. staj</b>, {STAJ_ADI[s.staj_turu]}: {tamTarih(s.baslangic)} – {tamTarih(s.bitis)}</p>
          {s.talepler.length > 0 && (
            <ul className="adimlar">{s.talepler.map((t) => <TalepSatiri key={t.id} t={t} geriAl={() => geriAl(s)} />)}</ul>
          )}
          {acik?.basvuru === s.basvuru_id && s.acilabilen.includes(acik.tur) ? (
            <TalepFormu staj={s} tur={acik.tur} vazgec={() => setAcik(null)}
              bitti={(yeni) => { setStajlar(yeni); setAcik(null); setMesaj("Talebin komisyona gönderildi. Karar verilene kadar stajın aynen geçerli."); }} />
          ) : s.acilabilen.length > 0 && (
            <>
              <p className="soluk">
                İşyerinden kaynaklı ya da sağlık gibi çok geçerli bir nedenin varsa talep gönderebilirsin. Staja en az{" "}
                {s.en_az_gun} gün kala yapmalısın. Kararı komisyon verir.
              </p>
              <div className="dugmeler">
                {s.acilabilen.includes("tarih") && (
                  <button type="button" className="ikincil" onClick={() => { setMesaj(""); setAcik({ basvuru: s.basvuru_id, tur: "tarih" }); }}>Tarih değişikliği iste</button>
                )}
                {s.acilabilen.includes("iptal") && (
                  <button type="button" className="ikincil" onClick={() => { setMesaj(""); setAcik({ basvuru: s.basvuru_id, tur: "iptal" }); }}>Stajı iptal etmek iste</button>
                )}
              </div>
            </>
          )}
        </div>
      ))}
    </section>
  );
}
