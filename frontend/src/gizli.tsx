// TC kimlik no ve IBAN önce gizlenmiş gelir. "Göster" denince tamamı sunucudan ayrıca istenir;
// bunu yalnızca bilginin sahibi öğrenci ve komisyon yapabilir.
import { useState } from "react";
import type { GizliBilgiler } from "./api";

export function GizliDeger({ alan, etiket, gizli, getir }: {
  alan: string; etiket: string; gizli: string; getir: () => Promise<GizliBilgiler>;
}) {
  const [tam, setTam] = useState<string | null>(null);
  const [hata, setHata] = useState("");
  const [bekle, setBekle] = useState(false);

  async function tikla() {
    if (tam !== null) { setTam(null); return; }
    setBekle(true);
    setHata("");
    try {
      setTam((await getir())[alan] ?? "Boş");
    } catch (e) {
      setHata((e as Error).message);
    } finally {
      setBekle(false);
    }
  }

  return (
    <span className="gizli-deger">
      <span className="bolunmez">{tam ?? gizli}</span>
      <button type="button" className="baglanti" disabled={bekle} onClick={tikla}
        aria-label={`${etiket}: ${tam === null ? "tamamını göster" : "gizle"}`}>
        {tam === null ? "Göster" : "Gizle"}
      </button>
      {hata && <span className="hata-yazi" role="alert">{hata}</span>}
    </span>
  );
}
