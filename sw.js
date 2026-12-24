// Service worker: keeps the whole app on the phone so it opens without internet.
// The AI models themselves run on Hugging Face and are never cached here.
const VERSION = "v5.7";
const SHELL = `taswira-shell-${VERSION}`;
const RUNTIME = "taswira-runtime";
const PRECACHE = [
  "./", "index.html", "styles.css", "app.js", "manifest.webmanifest",
  "js/media.js", "js/moves.js", "js/db.js", "js/remote.js", "js/lite.js", "js/quality.js", "js/pipeline.js", "js/agent.js", "js/learn.js",
  "fonts/Cairo.woff2",
  "icons/icon-192.png", "icons/icon-512.png", "icons/maskable-512.png", "icons/apple-touch-icon.png", "icons/favicon-64.png",
  "js/phonegpu.js", "js/server.js", "lib/gradio-client.js",
  "studio.html", "studio.css", "js/studio.js", "js/sounds.js",
  "chat.css", "js/chat.js", "js/helper.js", "js/library.js", "js/words.js", "js/orders.js", "js/captions.js", "js/person.js", "js/voice.js", "js/effects.js", "js/motion.js", "js/brief.js", "js/memory.js", "js/follow.js", "js/arrange.js", "js/film.js", "js/films.js", "js/filmdesk.js", "js/copy.js", "js/entrances.js", "js/review.js", "js/shelf.js", "js/finder.js", "library/sounds.json", "library/more.json", "library/skills.json",
];
// The big libraries (the face model, the 3D viewer) are not downloaded again at every update: that made the
// first open after an update heavy. They are kept once in their own cache, when first used or a while after
// opening, quietly, one at a time. Their names never change, so they never need refreshing.
const LIBS = "taswira-libs-v1";
const BIG = [
  "lib/human/human.esm.js",
  "lib/human/models/blazeface.json", "lib/human/models/blazeface.bin",
  "lib/human/models/facemesh.json", "lib/human/models/facemesh.bin",
  "lib/model-viewer.min.js",
];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(SHELL).then(c => c.addAll(PRECACHE.map(u => new Request(u, { cache: "reload" })))));
  // a new version takes over as soon as it is downloaded; the page reloads when it is not busy
  self.skipWaiting();
});

self.addEventListener("activate", e => {
  e.waitUntil((async () => {
    for (const k of await caches.keys()) if (k.startsWith("taswira-shell-") && k !== SHELL) await caches.delete(k);
    await self.clients.claim();
  })());
});

self.addEventListener("message", e => {
  if (e.data === "skip") self.skipWaiting();
  if (e.data === "warm") e.waitUntil((async () => {
    const c = await caches.open(LIBS);
    for (const u of BIG) {
      const url = new URL(u, self.registration.scope).href;
      if (await c.match(url)) continue;
      try { const r = await fetch(url); if (r.ok) await c.put(url, r); } catch { return; }
    }
  })());
});

async function cacheFirst(req, name) {
  const cache = await caches.open(name);
  const hit = await cache.match(req);
  if (hit) return hit;
  const res = await fetch(req);
  if (res.ok) cache.put(req, res.clone()).catch(() => {});
  return res;
}

self.addEventListener("fetch", e => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);

  // Telegram's script: keep a copy so the app still opens offline inside Telegram
  if (url.hostname === "telegram.org") {
    e.respondWith(staleWhileRevalidate(req, RUNTIME));
    return;
  }
  // Pyodide's numpy / opencv for the phone-GPU engine: pinned version, checked by Pyodide; kept so it works offline
  if (url.hostname === "cdn.jsdelivr.net" && url.pathname.startsWith("/pyodide/v0.29.0/")) {
    e.respondWith(cacheFirst(req, RUNTIME));
    return;
  }
  if (url.origin !== self.location.origin) return; // Hugging Face etc.: straight to the network
  // the phone-GPU engine's big libraries: kept once fetched, never re-downloaded (their names carry the version)
  if (url.pathname.includes("/lib/human/") || url.pathname.endsWith("/lib/mediabunny.js") || url.pathname.endsWith("/lib/model-viewer.min.js")) {
    e.respondWith(cacheFirst(req, LIBS));
    return;
  }
  if (url.pathname.endsWith(".tflite")) { e.respondWith(cacheFirst(req, LIBS)); return; }      // the small models: once
  if (url.pathname.includes("/lib/talkinghead/vendor/")) {
    e.respondWith(cacheFirst(req, RUNTIME));
    return;
  }

  if (req.mode === "navigate") {
    const page = url.pathname.endsWith("/studio.html") ? "studio.html" : "index.html";
    e.respondWith((async () => {
      try {
        const fresh = await fetch(req);
        if (fresh.ok) (await caches.open(SHELL)).put(page, fresh.clone());
        return fresh;
      } catch {
        return (await caches.match(page, { cacheName: SHELL })) || (await caches.match("./")) || Response.error();
      }
    })());
    return;
  }
  e.respondWith(staleWhileRevalidate(req, SHELL));
});

async function staleWhileRevalidate(req, cacheName) {
  const cache = await caches.open(cacheName);
  const hit = await cache.match(req, { ignoreSearch: true });
  const net = fetch(req).then(res => {
    if (res && (res.ok || res.type === "opaque")) cache.put(req, res.clone());
    return res;
  }).catch(() => null);
  return hit || (await net) || new Response("offline", { status: 503 });
}
