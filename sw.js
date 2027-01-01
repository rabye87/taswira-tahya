// Service worker: keeps the whole app on the phone so it opens without internet.
// The AI models themselves run on Hugging Face and are never cached here.
const VERSION = "v10.8.1";
const SHELL = `taswira-shell-${VERSION}`;
const RUNTIME = "taswira-runtime";
const PRECACHE = [
  "./", "index.html", "styles.css", "app.js", "manifest.webmanifest",
  "js/media.js", "js/moves.js", "js/db.js", "js/remote.js", "js/lite.js", "js/quality.js", "js/pipeline.js", "js/agent.js", "js/learn.js",
  "fonts/Cairo.woff2",
  "icons/icon-192.png", "icons/icon-512.png", "icons/maskable-512.png", "icons/apple-touch-icon.png", "icons/favicon-64.png",
  "js/phonegpu.js", "js/server.js", "js/keys.js", "lib/gradio-client.js",
  "studio.html", "studio.css", "js/studio.js", "js/sounds.js", "js/puppet.js", "js/backdrop.js", "js/atelier.js", "js/oneplace.js", "js/motionpro.js", "js/turns.js", "js/goal.js",
  "chat.css", "js/chat.js", "js/helper.js", "js/maker.js", "js/talker.js", "js/actor.js", "js/mouth.js", "js/stage.js", "js/talkface.js", "js/voices.js", "js/actordesk.js", "js/pilot.js", "js/scripts.js", "js/direct.js", "js/director.js", "js/fazat.js", "js/fazatdesk.js", "server/fazat.fx", "server/fazat.json", "js/slate.js", "js/frames.js", "js/grade.js", "js/level.js", "js/srt.js", "js/prodesk.js", "js/band.js", "js/prowords.js", "js/ideas.js", "js/places.js", "js/mate.js", "js/bring.js", "js/library.js", "js/words.js", "js/orders.js", "js/clear.js", "js/pen.js", "js/workshop.js", "js/cloud.js", "js/grown.js", "js/sense.js", "js/captions.js", "js/painter.js", "js/engineer.js", "js/fastbrush.js", "js/overdraw.js", "js/alive.js", "js/alivedesk.js", "js/alivewords.js", "js/doctor.js", "js/forge.js", "js/forgedesk.js", "js/steady.js", "js/trouble.js", "js/person.js", "js/speech.js", "js/speechdesk.js", "js/layers.js", "js/layersdesk.js", "js/scenario.js", "js/score.js", "js/epicart.js", "js/cast.js", "js/shots.js", "js/epicdesk.js", "js/board.js", "js/voice.js", "js/effects.js", "js/motion.js", "js/brief.js", "js/memory.js", "js/follow.js", "js/hear.js", "js/clause.js", "js/pip.js", "js/duo.js", "js/pass.js", "js/tiles.js", "js/ink.js", "js/looks.js", "js/mould.js", "js/pace.js", "js/arrange.js", "js/film.js", "js/films.js", "js/filmdesk.js", "js/give.js", "js/ready.js", "js/copy.js", "js/entrances.js", "js/review.js", "js/shelf.js", "js/finder.js", "js/eye.js", "js/say.js", "js/fit.js", "js/sights.js", "js/renew.js", "js/projects.js", "js/taste.js", "js/gym.js", "server/drawings.json", "js/known.js", "js/grasp.js", "js/daily.js", "server/orders.json", "js/letters.js", "js/lines.js", "js/remix.js", "js/remixdesk.js", "js/retouch.js", "js/read.js", "js/readwork.js", "library/sounds.json", "library/more.json", "library/skills.json",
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
  // the reader of the writing in a video (lib/read) and the other letters (js/letters.js) too: the first time they are wanted
  if (url.pathname.includes("/lib/human/") || url.pathname.includes("/lib/read/") || /\/fonts\/(wide|round|book|hand)-/.test(url.pathname) || url.pathname.endsWith("/lib/mediabunny.js") || url.pathname.endsWith("/lib/model-viewer.min.js")) {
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
    // 5.8 the page is asked for again each time (never an old copy that the browser kept), for at most 5 s; it is not stored: the kept
    // page and the kept files are always of one version. A newer page sees by itself that its files are missing (top of the html)
    e.respondWith((async () => {
      const kept = async () => (await caches.match(page, { cacheName: SHELL })) || (await caches.match("./", { cacheName: SHELL }));
      const net = fetch(url.href, { cache: "no-cache", credentials: "same-origin" }).then(r => r.ok ? r : null).catch(() => null);
      const first = await Promise.race([net, new Promise(r => setTimeout(r, 5000, null))]);
      return first || (await kept()) || (await net) || Response.error();
    })());
    return;
  }
  // what grows by itself is refreshed behind; the app's own files come from this version only
  if (/\/library\/(?:pics|deep)\/[^/]+\.(?:webp|json)$/.test(url.pathname) && !url.pathname.endsWith("index.json")) { e.respondWith(cacheFirst(req, RUNTIME)); return; }      // 9.2 our photos and their depth never change: brought once
  if (url.pathname.includes("/library/")) { e.respondWith(staleWhileRevalidate(req, RUNTIME, SHELL)); return; }
  e.respondWith((async () => {
    const cache = await caches.open(SHELL), hit = await cache.match(req, { ignoreSearch: true }); if (hit) return hit;
    try { const res = await fetch(req); if (res.status === 200) cache.put(req, res.clone()).catch(() => {}); return res; } catch { return new Response("offline", { status: 503 }); }
  })());
});

async function staleWhileRevalidate(req, cacheName, first = "") {
  const cache = await caches.open(cacheName);
  const hit = (await cache.match(req, { ignoreSearch: true })) || (first && (await (await caches.open(first)).match(req, { ignoreSearch: true })));
  const net = fetch(req).then(res => {
    if (res && (res.status === 200 || res.type === "opaque")) cache.put(req, res.clone()).catch(() => {});
    return res;
  }).catch(() => null);
  return hit || (await net) || new Response("offline", { status: 503 });
}
