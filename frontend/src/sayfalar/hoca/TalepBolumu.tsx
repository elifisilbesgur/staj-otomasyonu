// Onaydan sonraki iptal ve tarih değişikliği talepleri. Karar yalnızca komisyondadır; kabul edilmeyen talepte not
// zorunludur ve öğrenci onu görür. Danışman ve büro talebin nedenini görmez.
import { useRef, useState } from "react";
import { basvuruIncele, talepKarari, type HocaTalebi, type Inceleme } from "../../api";
import { gunSaat, tamTarihGun } from "../../bicim";
import { Kutu, Rozet } from "../../ortak";

const RENK = { bekliyor: "uyari", onaylandi: "tamam", reddedildi: "hata", geri_alindi: "sade" } as const;

function TalepBilgisi({ t }: { t: HocaTalebi }) {
  return (
    <>
      <div className="karsilastir">
        <dl>
          <div><dt>{t.tur === "tarih" ? "Onaylanan tarih" : "Staj"}</dt><dd>{tamTarihGun(t.eski_baslangic)} – {tamTarihGun(t.eski_bitis)}</dd></div>
          {t.yeni_baslangic && t.yeni_bitis && (
            <div><dt>İstenen tarih</dt><dd>{tamTarihGun(t.yeni_baslangic)} – {tamTarihGun(t.yeni_bitis)}</dd></div>
          )}
        </dl>
      </div>
      {t.aciklama === null ? <p className="soluk">Nedenini yalnızca öğrenci ve komisyon görür.</p> : (
        <p><b>{t.neden}:</b> {t.aciklama}</p>
      )}
      {t.baslangic_gerekcesi && <p><b>Önerilen günde başlamama gerekçesi:</b> {t.baslangic_gerekcesi}</p>}
    </>
  );
}

export function TalepBolumu({ veri, degisti }: { veri: Inceleme; degisti: (v: Inceleme) => void }) {
  const [notu, setNotu] = useState("");
  const [hata, setHata] = useState("");
  const [sonuc, setSonuc] = useState("");
  const [bekle, setBekle] = useState(false);
  const kutu = useRef<HTMLTextAreaElement>(null);
  const baslik = useRef<HTMLHeadingElement>(null);
  const bekleyen = veri.talepler.find((t) => t.durum === "bekliyor");
  const eskiler = veri.talepler.filter((t) => t !== bekleyen).reverse();

  async function karar(kabul: boolean) {
    if (!bekleyen) return;
    if (!kabul && !notu.trim()) {
      setHata("Talebi neden kabul etmediğini yaz; öğrenci bunu görecek.");
      kutu.current?.focus();
      return;
    }
    setBekle(true);
    setHata("");
    try {
      degisti(await talepKarari(veri.id, bekleyen.id, kabul, notu.trim() || null));
      setNotu("");
      setSonuc(!kabul ? "Talep kabul edilmedi; öğrenciye bildirildi."
        : bekleyen.tur === "iptal" ? "Staj iptal edildi; öğrenciye bildirildi." : "Staj tarihi değişti; öğrenciye bildirildi.");
      baslik.current?.focus();
    } catch (e) {
      setHata((e as Error).message);
      // Öğrenci bu arada geri almış ya da diğer üye karar vermiş olabilir.
      basvuruIncele(veri.id).then(degisti).catch(() => undefined);
    } finally {
      setBekle(false);
    }
  }

  return (
    <section className={`kart${bekleyen ? " vurgulu" : ""}`} aria-labelledby="talep-baslik">
      <h2 id="talep-baslik" ref={baslik} tabIndex={-1}>
        {bekleyen ? (bekleyen.tur === "iptal" ? "Öğrenci stajını iptal etmek istiyor" : "Öğrenci tarihini değiştirmek istiyor") : "Öğrencinin talepleri"}
      </h2>
      {sonuc && <Kutu renk="tamam">{sonuc}</Kutu>}
      {hata && <div id="talep-hata"><Kutu renk="hata">{hata}</Kutu></div>}
      {bekleyen && (
        <>
          <p className="soluk">{gunSaat(bekleyen.zaman)} tarihinde gönderdi.</p>
          <TalepBilgisi t={bekleyen} />
          {bekleyen.uyarilar.length > 0 && (
            <Kutu renk="uyari" baslik="Karar vermeden önce bak">
              <ul>{bekleyen.uyarilar.map((u) => <li key={u}>{u}</li>)}</ul>
            </Kutu>
          )}
          {veri.talebe_karar_verebilir ? (
            <>
              <label>
                Öğrenciye not (kabul etmezsen zorunlu)
                <textarea ref={kutu} rows={3} maxLength={1000} value={notu} onChange={(e) => setNotu(e.target.value)}
                  aria-invalid={!!hata} aria-describedby={hata ? "talep-hata" : undefined} />
              </label>
              <p className="ipucu">
                {bekleyen.tur === "iptal" ? "Kabul edersen başvuru iptal olur ve bu geri alınamaz."
                  : "Kabul edersen yeni tarih kaydedilir ve öğrenci yeni haftasının SGK listesine girer."}
              </p>
              <div className="dugmeler">
                <button type="button" className="dugme" disabled={bekle} onClick={() => karar(true)}>
                  {bekleyen.tur === "iptal" ? "İptali kabul et" : "Yeni tarihi kabul et"}
                </button>
                <button type="button" className="ikincil" disabled={bekle} onClick={() => karar(false)}>Kabul etme</button>
              </div>
            </>
          ) : <p className="soluk">Kararı komisyon üyeleri verir.</p>}
        </>
      )}
      {eskiler.length > 0 && (
        <ul className="maddeler">
          {eskiler.map((t) => (
            <li key={t.id}>
              <div>
                <div><b>{t.tur_metni}</b>, {gunSaat(t.zaman)}</div>
                <TalepBilgisi t={t} />
                {t.cevap_zamani && <p className="soluk kucuk-yazi">Karar: {t.cevaplayan}, {gunSaat(t.cevap_zamani)}</p>}
                {t.cevap_notu && <p className="soluk">Not: {t.cevap_notu}</p>}
              </div>
              <Rozet renk={RENK[t.durum]}>{t.durum_metni}</Rozet>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
