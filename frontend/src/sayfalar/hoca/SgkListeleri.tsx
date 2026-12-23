// Haftalara göre SGK giriş listeleri: her satır o hafta başlayacak stajların Excel'i. Son gün, haftanın
// pazartesisinden önceki çarşambadır; bütün dönemlerin stajları birlikte listelenir.
import { useEffect, useState } from "react";
import { sgkListeleri, type SgkHaftasi } from "../../api";
import { gunAy, gunAyHafta } from "../../bicim";
import type { Renk } from "../../durum";
import { Kutu, Rozet } from "../../ortak";

function hal(h: SgkHaftasi): [string, Renk] {
  if (h.ogrenci === 0) return h.karar_bekleyen > 0 ? ["Karar bekleniyor", "sade"] : ["SGK gerekmiyor", "sade"];
  if (h.iletilmeyen === 0) return ["İletildi", "tamam"];
  if (h.kalan_gun < 0) return ["Gecikti", "hata"];
  if (h.kalan_gun === 0) return ["Bugün son gün", "uyari"];
  return [`${h.kalan_gun} gün var`, h.kalan_gun <= 2 ? "uyari" : "bilgi"];
}

function aciklama(h: SgkHaftasi): string {
  const cumleler = h.ogrenci > 0 ? [`${h.ogrenci} öğrenci listede`] : [];
  if (h.iletilmeyen > 0 && h.iletilmeyen < h.ogrenci) cumleler.push(`${h.iletilmeyen} tanesi henüz iletilmedi`);
  if (h.karar_bekleyen > 0) cumleler.push(`${h.karar_bekleyen} başvuru kararını bekliyor`);
  if (h.talep_bekleyen > 0) cumleler.push(`${h.talep_bekleyen} öğrencinin talebi var, önce onu karara bağla`);
  if (h.yurt_disi > 0) cumleler.push(`${h.yurt_disi} yurt dışı stajı listede yok, SGK girişi istenmez`);
  return `${cumleler.join(". ")}.`;
}

/** surum değişince liste yenilenir (indirme durumları değiştirir). */
export function SgkListeleri({ surum, indir, isleniyor }: {
  surum: unknown; indir: (hafta: string) => void; isleniyor: string | null;
}) {
  const [haftalar, setHaftalar] = useState<SgkHaftasi[] | null>(null);
  const [hata, setHata] = useState("");

  useEffect(() => {
    let iptal = false;
    sgkListeleri()
      .then((h) => { if (!iptal) { setHaftalar(h); setHata(""); } })
      .catch((e: Error) => { if (!iptal) setHata(e.message); });
    return () => { iptal = true; };
  }, [surum]);

  if (hata) return <Kutu renk="hata">{hata}</Kutu>;
  if (!haftalar) return null;
  if (haftalar.length === 0) return <p className="tam-satir">SGK girişi bekleyen staj yok.</p>;
  return (
    <ul className="adimlar tam-satir" aria-label="Haftalık SGK giriş listeleri">
      {haftalar.map((h) => {
        const [yazi, renk] = hal(h);
        return (
          <li key={h.hafta}>
            <div>
              <div className="ad">{gunAyHafta(h.hafta)} haftası</div>
              <div className="ac">{aciklama(h)}</div>
              {h.iletilmeyen > 0 && <div className="ac">En geç {gunAyHafta(h.son_gun)} hazır olmalı.</div>}
            </div>
            <Rozet renk={renk}>{yazi}</Rozet>
            {h.ogrenci > 0 && (
              <button type="button" className={`dugme kucuk${h.iletilmeyen === 0 ? " ikincil" : ""}`} disabled={isleniyor !== null}
                onClick={() => indir(h.hafta)} aria-label={`${gunAy(h.hafta)} haftasının SGK listesini indir`}>
                {isleniyor === `sgk-${h.hafta}` ? "Hazırlanıyor…" : h.iletilmeyen === 0 ? "Yeniden indir" : "Listeyi indir"}
              </button>
            )}
          </li>
        );
      })}
    </ul>
  );
}
