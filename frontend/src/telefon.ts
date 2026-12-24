// Telefon ve bilgisayar bildirimi (Web Push). Hizmet çalışanı (public/sw.js) yalnızca bildirim için kaydedilir.
import { telefonAboneligiSil, telefonAboneOl, telefonAnahtari, type BildirimAyarlari } from "./api";

export const telefonDestekli = () =>
  typeof window !== "undefined" && "serviceWorker" in navigator && "PushManager" in window && "Notification" in window;

/** iPhone ve iPad bildirimi yalnızca ana ekrana eklenmiş uygulamada açar. */
export const iosTarayicisi = () =>
  /iPad|iPhone|iPod/.test(navigator.userAgent) && !window.matchMedia("(display-mode: standalone)").matches;

export function hizmetCalisaniniKaydet() {
  if (telefonDestekli() && window.isSecureContext) {
    navigator.serviceWorker.register("/sw.js").catch((e) => console.warn("Bildirim hizmeti kaydedilemedi:", e));
  }
}

function anahtarBaytlari(b64: string): Uint8Array<ArrayBuffer> {
  const duz = (b64 + "=".repeat((4 - (b64.length % 4)) % 4)).replace(/-/g, "+").replace(/_/g, "/");
  const ham = atob(duz);
  const dizi = new Uint8Array(new ArrayBuffer(ham.length));
  for (let i = 0; i < ham.length; i++) dizi[i] = ham.charCodeAt(i);
  return dizi;
}

/** Neden açılamadığını söyler; açılabiliyorsa null. Güvenli olmayan (http, yerel ağ IP'si) adreste tarayıcı
 * serviceWorker'ı hiç vermez, bu yüzden önce o denetlenir. */
export function telefonEngeli(): string | null {
  if (typeof window === "undefined") return "Bu tarayıcı bildirimi desteklemiyor.";
  if (!window.isSecureContext) return "Bildirim yalnızca https adresinde açılır (bilgisayarda http://localhost da olur).";
  if (!telefonDestekli()) {
    return iosTarayicisi()
      ? "iPhone'da önce Safari'de Paylaş > Ana Ekrana Ekle ile siteyi ekle, oradan aç."
      : "Bu tarayıcı bildirimi desteklemiyor.";
  }
  return null;
}

export async function buCihazdakiAbonelik(): Promise<PushSubscription | null> {
  if (!telefonDestekli() || !window.isSecureContext) return null;
  const kayit = await navigator.serviceWorker.getRegistration();
  return kayit ? kayit.pushManager.getSubscription() : null;
}

/** İzin ister, aboneliği açar ve sunucuya kaydeder. */
export async function buCihazdaAc(): Promise<BildirimAyarlari> {
  if (!telefonDestekli()) throw new Error("Bu tarayıcı bildirimi desteklemiyor.");
  if (!window.isSecureContext) throw new Error("Bildirim yalnızca https adresinde açılır.");
  const { acik_anahtar } = await telefonAnahtari();
  if (!acik_anahtar) throw new Error("Telefon bildirimi sistemde henüz kurulmadı.");
  const izin = await Notification.requestPermission();
  if (izin !== "granted") throw new Error("Bildirime izin verilmedi. Tarayıcı ayarlarından izin verebilirsin.");
  const kayit = await navigator.serviceWorker.register("/sw.js");
  await navigator.serviceWorker.ready;
  const abonelik = (await kayit.pushManager.getSubscription())
    ?? await kayit.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: anahtarBaytlari(acik_anahtar) });
  return telefonAboneOl(abonelik.toJSON());
}

export async function buCihazdaKapat(): Promise<BildirimAyarlari | null> {
  const abonelik = await buCihazdakiAbonelik();
  if (!abonelik) return null;
  const endpoint = abonelik.endpoint;
  await abonelik.unsubscribe().catch(() => undefined);
  return telefonAboneligiSil(endpoint);
}
