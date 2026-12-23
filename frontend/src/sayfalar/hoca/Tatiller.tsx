// Yönetim paneli: yıl yıl resmî tatiller ve yarım günler. Her değişiklik panelin önizleme çubuğundan kaydedilir.
import { useState, type FormEvent } from "react";
import type { PanelDegisikligi, ResmiTatil } from "../../api";
import { gunAyHafta } from "../../bicim";

const TUR_ADI = { tam: "Tam gün", yarim: "Yarım gün" } as const;

function YilEkle({ ilkYil, onizle }: { ilkYil: number; onizle: (d: PanelDegisikligi) => void }) {
  const [yil, setYil] = useState(String(ilkYil));
  const [ramazan, setRamazan] = useState("");
  const [kurban, setKurban] = useState("");
  function gonder(e: FormEvent) {
    e.preventDefault();
    onizle({ tur: "tatil_yili", anahtar: yil.trim(), deger: { ramazan, kurban } });
  }
  return (
    <form className="tatil-ekle" onSubmit={gonder}>
      <h3>Yeni yıl ekle</h3>
      <p className="ipucu" id="yil-ipucu">
        23 Nisan gibi her yıl aynı olan tatiller kendiliğinden gelir. Bayramların yalnızca ilk gününü yaz; kalan günleri ve arifeleri sistem ekler.
      </p>
      <div className="panel-izgara">
        <label className="panel-girdi">Yıl
          <input inputMode="numeric" maxLength={4} value={yil} required aria-describedby="yil-ipucu" onChange={(e) => setYil(e.target.value)} />
        </label>
        <label className="panel-girdi">Ramazan Bayramı'nın 1. günü
          <input type="date" value={ramazan} required onChange={(e) => setRamazan(e.target.value)} />
        </label>
        <label className="panel-girdi">Kurban Bayramı'nın 1. günü
          <input type="date" value={kurban} required onChange={(e) => setKurban(e.target.value)} />
        </label>
      </div>
      <button type="submit" className="dugme ikincil">Yılı ekle…</button>
    </form>
  );
}

function TatilYaz({ yil, onizle }: { yil: number; onizle: (d: PanelDegisikligi) => void }) {
  const [tarih, setTarih] = useState("");
  const [ad, setAd] = useState("");
  const [tur, setTur] = useState<ResmiTatil["tur"]>("tam");
  function gonder(e: FormEvent) {
    e.preventDefault();
    onizle({ tur: "tatil", anahtar: tarih, deger: { ad, tur } });
  }
  return (
    <form className="tatil-ekle" onSubmit={gonder}>
      <h3>Gün ekle ya da değiştir</h3>
      <div className="panel-izgara">
        <label className="panel-girdi">Tarih
          <input type="date" value={tarih} min={`${yil}-01-01`} max={`${yil}-12-31`} required onChange={(e) => setTarih(e.target.value)} />
        </label>
        <label className="panel-girdi">Tatilin adı
          <input value={ad} maxLength={100} required onChange={(e) => setAd(e.target.value)} />
        </label>
        <label className="panel-girdi">Türü
          <select value={tur} onChange={(e) => setTur(e.target.value as ResmiTatil["tur"])}>
            {Object.entries(TUR_ADI).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select>
        </label>
      </div>
      <button type="submit" className="dugme ikincil">Tatili kaydet…</button>
    </form>
  );
}

export function Tatiller({ tatiller, donemYili, onizle }: {
  tatiller: ResmiTatil[]; donemYili: number; onizle: (d: PanelDegisikligi) => void;
}) {
  const yillar = [...new Set(tatiller.map((t) => Number(t.tarih.slice(0, 4))))].sort();
  const [secilen, setSecilen] = useState(donemYili);
  const yil = yillar.includes(secilen) ? secilen : yillar[yillar.length - 1];
  const gunler = tatiller.filter((t) => t.tarih.startsWith(`${yil}-`));
  return (
    <>
      <p className="ipucu">
        Tatiller bütün dönemlerde ortaktır. Değişince onaylanmamış başvuruların bitiş tarihi yeniden hesaplanır.
      </p>
      {yil !== undefined && (
        <>
          <label className="panel-girdi yil-sec">Yıl
            <select value={yil} aria-label="Tatil yılı" onChange={(e) => setSecilen(Number(e.target.value))}>
              {yillar.map((y) => <option key={y} value={y}>{y}</option>)}
            </select>
          </label>
          <table className="tatil-tablosu">
            <thead><tr><th scope="col">Gün</th><th scope="col">Tatil</th><th scope="col"><span className="gorunmez">İşlem</span></th></tr></thead>
            <tbody>
              {gunler.map((t) => (
                <tr key={t.tarih}>
                  <th scope="row">{gunAyHafta(t.tarih)}</th>
                  <td>{t.ad}{t.tur === "yarim" && <span className="soluk"> · Yarım gün</span>}</td>
                  <td>
                    <button type="button" className="dugme ikincil kucuk" aria-label={`${gunAyHafta(t.tarih)} tatilini sil`}
                      onClick={() => onizle({ tur: "tatil", anahtar: t.tarih, deger: null })}>Sil…</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <TatilYaz key={yil} yil={yil} onizle={onizle} />
        </>
      )}
      <YilEkle ilkYil={(yillar[yillar.length - 1] ?? donemYili - 1) + 1} onizle={onizle} />
    </>
  );
}
