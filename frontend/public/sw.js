// Telefon ve bilgisayar bildirimi (Web Push). Sayfaları önbelleğe almaz; yalnızca bildirimi gösterir
// ve tıklanınca ilgili sayfayı açar. Sunucunun gönderdiği: { baslik, metin, adres }.
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (olay) => olay.waitUntil(self.clients.claim()));

self.addEventListener("push", (olay) => {
  let veri = {};
  try { veri = olay.data ? olay.data.json() : {}; } catch (e) { veri = { metin: olay.data ? olay.data.text() : "" }; }
  olay.waitUntil(self.registration.showNotification(veri.baslik || "Staj Otomasyonu", {
    body: veri.metin || "",
    icon: "/simge-192.png",
    badge: "/simge-192.png",
    lang: "tr",
    data: { adres: veri.adres || "/bildirimler" },
  }));
});

self.addEventListener("notificationclick", (olay) => {
  olay.notification.close();
  const hedef = new URL(olay.notification.data && olay.notification.data.adres || "/", self.location.origin).href;
  olay.waitUntil((async () => {
    const pencereler = await self.clients.matchAll({ type: "window", includeUncontrolled: true });
    for (const p of pencereler) {
      if (new URL(p.url).origin === self.location.origin) {
        await p.focus();
        return p.navigate(hedef);
      }
    }
    return self.clients.openWindow(hedef);
  })());
});
