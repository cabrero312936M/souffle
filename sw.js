// Mode hors ligne : ne s'active qu'en HTTPS (GitHub Pages) ou sur localhost, pas en http sur le WiFi.
// Stratégie : réseau d'abord (pour recevoir les mises à jour), cache en secours quand il n'y a pas de connexion.
// Changer VERSION force le renouvellement du cache.
const VERSION = "souffle-v3";
const CORE = ["./", "index.html", "manifest.webmanifest", "apple-touch-icon.png", "icon-192.png", "icon-512.png", "favicon.png",
              "https://cdn.jsdelivr.net/npm/nosleep.js@0.12.0/dist/NoSleep.min.js",
              // version casque (Quest) : la page et Three.js, pour qu'elle démarre sans connexion
              "vr/", "vr/index.html", "vr/manifest.webmanifest",
              "vr/panos/lakeside_night.jpg", "vr/panos/lakeside_night_apercu.jpg",
              "https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js"];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(VERSION).then(c => c.addAll(CORE)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", e => {
  e.waitUntil(caches.keys()
    .then(keys => Promise.all(keys.filter(k => k !== VERSION).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener("fetch", e => {
  if (e.request.method !== "GET") return;
  e.respondWith(
    fetch(e.request)
      .then(res => { const copy = res.clone(); caches.open(VERSION).then(c => c.put(e.request, copy)); return res; })
      .catch(() => caches.match(e.request, {ignoreSearch: true}))
  );
});
