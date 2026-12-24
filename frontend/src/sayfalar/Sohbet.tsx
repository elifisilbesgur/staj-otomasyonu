// Sayfanın içindeki staj sohbeti (yüzen balon değil). Yapay zekâ açıksa kaynaklı cevap verir; kapalıysa ya da
// giriş yapılmamışsa rehberde ve soru-cevapta arar. Cevaplanamayan soruyu öğrenci komisyona gönderebilir.
import { useEffect, useRef, useState, type FormEvent } from "react";
import { ApiHatasi, sohbetSor, soruCevapListesi, soruSor, type Kullanici, type SohbetCevabi } from "../api";
import { usePortal } from "../kancalar";
import { Kutu } from "../ortak";
import { rehber } from "../rehber";
import { rehberdeAra, type Bulunan } from "../sohbet";
import { ADRESLER, Bag } from "../yonlendirme";

type Mesaj = {
  soru: string;
  durum: SohbetCevabi["durum"] | "yerel" | "bekliyor";
  cevap: string;
  kaynaklar: string[];
  bulunanlar: Bulunan[];
  komisyona?: "gonderildi" | "hata";
  /** "Komisyona sor" denince daha önce cevaplanmış aynı soru çıktıysa */
  oncekiCevap?: string;
};

const ORNEKLER = ["Başvuruyu kaç gün önce yapmalıyım?", "Cumartesi çalışırsam sayılır mı?", "Staj defterini nasıl teslim ederim?"];

/** Giriş yapılmış sayfada kullanici verilir; StajGunleri gibi öğrenci sayfalarında "ogrenci" yeter. */
export function Sohbet({ kullanici, baglam = "", baslik = "Staj asistanına sor" }: {
  kullanici: Kullanici | "ogrenci" | null; baglam?: string; baslik?: string;
}) {
  const { veri: portal } = usePortal();
  const [mesajlar, setMesajlar] = useState<Mesaj[]>([]);
  const [soru, setSoru] = useState("");
  const [hata, setHata] = useState("");
  const liste = useRef<HTMLOListElement>(null);
  const ogrenci = kullanici === "ogrenci" || (kullanici?.rol === "ogrenci" && !kullanici.profil_eksik);
  const bekliyor = mesajlar.some((m) => m.durum === "bekliyor");

  useEffect(() => { liste.current?.lastElementChild?.scrollIntoView({ block: "nearest" }); }, [mesajlar]);
  // "Asistana sor" düğmesiyle gelindiyse kutuya inilir ve yazma alanı seçilir.
  useEffect(() => {
    if (window.location.hash !== "#asistan") return;
    const t = window.setTimeout(() => {
      document.getElementById("asistan")?.scrollIntoView({ block: "start", behavior: "smooth" });
      document.getElementById("sohbet-soru")?.focus({ preventScroll: true });
    }, 150);
    return () => window.clearTimeout(t);
  }, []);

  function guncelle(i: number, degisen: Partial<Mesaj>) {
    setMesajlar((eski) => eski.map((m, j) => (j === i ? { ...m, ...degisen } : m)));
  }

  async function yerelAra(metin: string): Promise<Partial<Mesaj>> {
    const bolumler = portal?.kurallar ? rehber(portal.kurallar, portal.yaz) : [];
    const rehberden = rehberdeAra(metin, bolumler);
    const sorular = await soruCevapListesi(metin).catch(() => []);
    const bulunanlar = [
      ...sorular.slice(0, 2).map((s) => ({ baslik: `Soru-cevap: ${s.soru}`, metin: s.cevap, puan: 1 })),
      ...rehberden,
    ];
    return { durum: "yerel", bulunanlar, cevap: bulunanlar.length ? "" : "Rehberde ve soru-cevapta buna uyan bir şey bulamadım." };
  }

  async function gonder(e?: FormEvent, hazir?: string) {
    e?.preventDefault();
    const metin = (hazir ?? soru).trim();
    if (metin.length < 3 || bekliyor) return;
    setHata("");
    setSoru("");
    const i = mesajlar.length;
    const gecmis = mesajlar.filter((m) => m.durum === "cevap").slice(-4).map((m) => ({ soru: m.soru, cevap: m.cevap }));
    setMesajlar((eski) => [...eski, { soru: metin, durum: "bekliyor", cevap: "", kaynaklar: [], bulunanlar: [] }]);
    try {
      if (!kullanici) {
        guncelle(i, await yerelAra(metin));
        return;
      }
      const c = await sohbetSor(metin, baglam, gecmis);
      if (c.durum === "kapali") guncelle(i, await yerelAra(metin));
      else guncelle(i, { durum: c.durum, cevap: c.cevap, kaynaklar: c.kaynaklar.map((k) => k.baslik) });
    } catch (hataNesnesi) {
      setMesajlar((eski) => eski.slice(0, i));
      setSoru(metin);
      setHata(hataNesnesi instanceof ApiHatasi ? hataNesnesi.message : "Soru gönderilemedi.");
    }
  }

  async function komisyonaSor(i: number) {
    try {
      const sonuc = await soruSor(mesajlar[i].soru);
      if (sonuc.tur === "benzer") guncelle(i, { oncekiCevap: sonuc.sorular[0]?.cevap ?? "" });
      else guncelle(i, { komisyona: "gonderildi" });
    } catch {
      guncelle(i, { komisyona: "hata" });
    }
  }

  return (
    <section className="kart sohbet" id="asistan" tabIndex={-1} aria-labelledby="sohbet-baslik">
      <h2 id="sohbet-baslik">{baslik}</h2>
      <p className="soluk">
        Staj kurallarıyla ilgili sorunu yaz. Cevaplar yapay zekâ ya da rehberden gelir ve hangi bölüme dayandığını gösterir;
        kesin karar her zaman komisyonundur.
      </p>
      {mesajlar.length === 0 && (
        <div className="sohbet-ornekler">
          {ORNEKLER.map((o) => <button key={o} type="button" className="ikincil kucuk" onClick={() => gonder(undefined, o)}>{o}</button>)}
        </div>
      )}
      <ol className="sohbet-mesajlar" ref={liste} aria-live="polite">
        {mesajlar.map((m, i) => (
          <li key={i}>
            <p className="sohbet-soru"><span className="gorunmez">Sen: </span>{m.soru}</p>
            <div className={`sohbet-cevap ${m.durum}`}>
              <span className="gorunmez">Cevap: </span>
              {m.durum === "bekliyor" ? <span className="soluk">Düşünüyor…</span> : <>
                {m.cevap && <p>{m.cevap}</p>}
                {m.durum === "cevap" && (
                  <p className="sohbet-kaynak">Yapay zekâ cevabı · Kaynak: {m.kaynaklar.join("; ")}</p>
                )}
                {m.bulunanlar.length > 0 && (
                  <>
                    <p>Bununla ilgili bulduklarım:</p>
                    <ul>
                      {m.bulunanlar.map((b) => (
                        <li key={b.baslik}><strong>{b.baslik}</strong><br />{b.metin.length > 400 ? `${b.metin.slice(0, 400)}…` : b.metin}</li>
                      ))}
                    </ul>
                    <p className="sohbet-kaynak">
                      Kaynak: <Bag href={ADRESLER.rehber}>staj rehberi</Bag> ve <Bag href={ADRESLER.soruCevap}>soru-cevap</Bag>
                    </p>
                  </>
                )}
                {m.durum !== "cevap" && m.durum !== "kapsam_disi" && ogrenci && (
                  m.oncekiCevap !== undefined
                    ? <p className="sohbet-kaynak">Bu daha önce soruldu, komisyon şöyle cevapladı: {m.oncekiCevap} Tatmin olmadıysan{" "}
                      <Bag href={ADRESLER.soruCevap}>soru-cevap</Bag> bölümünden yine de sorabilirsin.</p>
                    : m.komisyona === "gonderildi"
                    ? <p className="sohbet-kaynak">Soru komisyona gitti. Cevabı <Bag href={ADRESLER.soruCevap}>soru-cevap</Bag> bölümünde ve bildirimlerinde görürsün.</p>
                    : <p><button type="button" className="ikincil kucuk" onClick={() => komisyonaSor(i)}>Komisyona sor</button>
                      {m.komisyona === "hata" && <span className="hata-yazi"> Gönderilemedi, yeniden dene.</span>}</p>
                )}
              </>}
            </div>
          </li>
        ))}
      </ol>
      {hata && <Kutu renk="hata">{hata}</Kutu>}
      <form className="sohbet-girdi" onSubmit={gonder}>
        <label className="gorunmez" htmlFor="sohbet-soru">Asistana sorun</label>
        <input id="sohbet-soru" type="text" value={soru} maxLength={500} placeholder="Ör. Dönem içi stajda haftada kaç gün çalışırım?"
          onChange={(e) => setSoru(e.target.value)} />
        <button type="submit" className="dugme" disabled={bekliyor || soru.trim().length < 3}>Sor</button>
      </form>
    </section>
  );
}
