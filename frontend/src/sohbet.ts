// Sohbet kutusunun yapay zekâ kapalıyken kullandığı yerel arama: rehberdeki adımlar ve soru-cevaptaki cevaplar.
// Kelimeler sunucudaki soru-cevap aramasıyla aynı şekilde sadeleşir (küçük harf, Türkçe harfler, ilk 4 harf).
import { isValidElement, type ReactNode } from "react";
import type { RehberBolumu } from "./rehber";

const DONUSUM: Record<string, string> = { ç: "c", ğ: "g", ı: "i", ö: "o", ş: "s", ü: "u", â: "a", î: "i", û: "u" };
const GEREKSIZ = new Set(
  ("acaba ama bana ben beni benim bir biri bu bunu da daha de diye en gibi hangi hem her icin ile ise mi mu mudur midir " +
   "misin miyim musun nasil ne neden nedir nerede o olan olarak olur olmasi olursa sadece sey siz size soru stajda staj " +
   "stajim stajimi stajin stajimin sonra ve veya ya yani yok var kac zaman").split(" "));

export function kokler(metin: string): Set<string> {
  const sade = metin.replace(/İ/g, "i").replace(/I/g, "ı").toLocaleLowerCase("tr").replace(/[çğıöşüâîû]/g, (h) => DONUSUM[h]);
  return new Set((sade.match(/[a-z0-9]+/g) ?? []).filter((k) => k.length > 1 && !GEREKSIZ.has(k)).map((k) => k.slice(0, 4)));
}

/** JSX içindeki yazıyı düz metne çevirir (bağlantıların yazısı dahil). */
export function duzMetin(dugum: ReactNode): string {
  if (dugum === null || dugum === undefined || typeof dugum === "boolean") return "";
  if (typeof dugum === "string" || typeof dugum === "number") return String(dugum);
  if (Array.isArray(dugum)) return dugum.map(duzMetin).join("");
  if (isValidElement<{ children?: ReactNode }>(dugum)) return duzMetin(dugum.props.children);
  return "";
}

export type Bulunan = { baslik: string; metin: string; puan: number };

function puanla(soru: Set<string>, baslik: string, metin: string): number {
  if (soru.size === 0) return 0;
  const b = kokler(baslik), m = kokler(metin);
  let ortak = 0, eslesen = 0;
  soru.forEach((k) => {
    if (m.has(k) || b.has(k)) eslesen += 1;
    if (m.has(k)) ortak += 1;
    if (b.has(k)) ortak += 2;
  });
  // Tek bir kelimenin tutması yetmez ("yarın" ile "yarım gün" gibi rastlantılar)
  if (eslesen < Math.min(2, soru.size)) return 0;
  return ortak / soru.size;
}

/** Soruya en yakın rehber adımları; sorunun en az iki kelimesi ve kelimelerinin üçte biri geçmeli. */
export function rehberdeAra(soru: string, bolumler: RehberBolumu[], enCok = 2): Bulunan[] {
  const k = kokler(soru);
  const hepsi: Bulunan[] = [];
  let sira = 0;
  for (const bolum of bolumler) {
    for (const adim of bolum.adimlar) {
      sira += 1;
      const metin = [duzMetin(adim.aciklama), ...(adim.maddeler ?? []).map(duzMetin), adim.dikkat ?? ""].filter(Boolean).join(" ");
      hepsi.push({ baslik: `Staj rehberi, ${sira}. adım: ${adim.ad}`, metin, puan: puanla(k, adim.ad, metin) });
    }
  }
  return hepsi.filter((b) => b.puan >= 0.34).sort((a, b) => b.puan - a.puan).slice(0, enCok);
}
