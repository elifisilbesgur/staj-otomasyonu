// İmzalı formda yapay zekânın imza ve kaşe kontrolü. Öğrenci göndermeden önce, komisyon inceleme ekranında görür.
// Yalnızca bilgidir: başvuruyu yapay zekâ reddetmez, kararı komisyon verir.
import type { ReactNode } from "react";
import type { ImzaKontrolu as Sonuc } from "../api";
import { Kutu, Rozet } from "../ortak";

const RENK = { var: "tamam", islak: "tamam", yok: "hata", resim: "hata", emin_degil: "uyari" } as const;

export function ImzaKontrolu({ sonuc, ogrenci, sag }: { sonuc: Sonuc | null | undefined; ogrenci: boolean; sag?: ReactNode }) {
  if (!sonuc) return null;
  if (sonuc.durum === "bekliyor") return <Kutu renk="bilgi" baslik="İmza ve kaşe kontrolü">{sonuc.metin}</Kutu>;
  if (sonuc.durum === "elle") {
    return (
      <Kutu renk="uyari" baslik={`İmza ve kaşe: ${sonuc.metin}`} sag={sag}>
        <p>{sonuc.neden} {ogrenci ? "İmza ve kaşeleri komisyon kendisi kontrol edecek." : "İmza ve kaşelere belgeden bakın."}</p>
      </Kutu>
    );
  }
  const baslik = sonuc.uyari
    ? ogrenci ? "Formunda imza ya da kaşe eksik olabilir" : "Yapay zekâ imza ya da kaşede sorun gördü"
    : "İmza ve kaşe kontrolü";
  return (
    <Kutu renk={sonuc.uyari ? "uyari" : "bilgi"} baslik={baslik} sag={sag}>
      <ul className="imza-kontrolu">
        {sonuc.maddeler.map((m) => (
          <li key={m.ad}>
            <span className="kart-basi"><span>{m.soru}</span><Rozet renk={RENK[m.sonuc]}>{m.sonuc_metni}</Rozet></span>
            {m.gerekce && <span className="soluk">{m.gerekce}</span>}
          </li>
        ))}
      </ul>
      <p className="soluk">
        {ogrenci
          ? sonuc.uyari
            ? "Bu sonucu yapay zekâ verdi ve yanılabilir. Eksik varsa formu imzalatıp yeniden yükle; yine de gönderebilirsin, kararı komisyon verir."
            : "Bu sonucu yapay zekâ verdi. Kararı komisyon verir."
          : "Bu sonucu yapay zekâ verdi ve yanılabilir; başvuruyu kendisi reddetmez. Kararı siz verirsiniz."}
      </p>
    </Kutu>
  );
}
