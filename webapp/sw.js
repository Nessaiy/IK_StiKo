// Offline-Betrieb: App-Dateien werden zwischengespeichert. Neue Version -> CACHE hochzählen.
const CACHE = "ikstiko-v9";
const DATEIEN = ["./", "index.html", "manifest.json", "logo.png", "icon-180.png", "icon-192.png", "icon-512.png"];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(DATEIEN.map(d => new Request(d, { cache: "reload" })))));
  self.skipWaiting();
});
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k)))));
  self.clients.claim();
});
self.addEventListener("fetch", e => {
  if (e.request.method !== "GET") return;
  if (e.request.mode === "navigate") {
    // Seite: erst Netz (für Updates), ohne Netz aus dem Zwischenspeicher
    e.respondWith(fetch(e.request.url, { cache: "no-cache" }).then(r => {
      if (r.ok) { const kopie = r.clone(); caches.open(CACHE).then(c => c.put("index.html", kopie)); } return r;
    }).catch(() => caches.match("index.html")));
    return;
  }
  e.respondWith(caches.match(e.request, { ignoreSearch: true }).then(r => r || fetch(e.request)));
});
