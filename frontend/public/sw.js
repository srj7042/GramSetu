const SHELL_CACHE = "gramsetu-shell-v1";
const PUBLIC_DATA_CACHE = "gramsetu-public-v1";

const SHELL_ASSETS = ["/", "/dashboard", "/schemes", "/farms", "/crop-assistant", "/assistant", "/manifest.json"];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(SHELL_CACHE).then((cache) => cache.addAll(SHELL_ASSETS).catch(() => undefined))
  );
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(
        keys.filter((k) => k !== SHELL_CACHE && k !== PUBLIC_DATA_CACHE).map((k) => caches.delete(k))
      )
    )
  );
  self.clients.claim();
});

self.addEventListener("fetch", (event) => {
  const { request } = event;
  if (request.method !== "GET") return;

  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;

  // Never cache private farmer profile, auth, or signed media URLs
  if (
    url.pathname.startsWith("/api/v1/auth") ||
    url.pathname.startsWith("/api/v1/farmers") ||
    url.pathname.startsWith("/api/v1/farms") ||
    url.pathname.startsWith("/api/v1/crop-intelligence/media") ||
    url.pathname.startsWith("/api/v1/assistant") ||
    url.pathname.startsWith("/api/v1/admin")
  ) {
    return;
  }

  // Cache public non-PII scheme, crop, and language catalogues (network-first with cache fallback)
  if (
    url.pathname.startsWith("/api/v1/schemes") &&
    !url.pathname.includes("eligibility-results")
  ) {
    event.respondWith(
      fetch(request)
        .then((res) => {
          if (res.ok) {
            const copy = res.clone();
            caches.open(PUBLIC_DATA_CACHE).then((c) => c.put(request, copy));
          }
          return res;
        })
        .catch(() => caches.match(request))
    );
    return;
  }

  if (
    url.pathname.startsWith("/api/v1/languages") ||
    url.pathname.startsWith("/api/v1/crops")
  ) {
    event.respondWith(
      fetch(request)
        .then((res) => {
          if (res.ok) {
            const copy = res.clone();
            caches.open(PUBLIC_DATA_CACHE).then((c) => c.put(request, copy));
          }
          return res;
        })
        .catch(() => caches.match(request))
    );
    return;
  }

  // Navigation / shell fallback
  if (request.mode === "navigate") {
    event.respondWith(
      fetch(request).catch(() => caches.match(request).then((r) => r || caches.match("/")))
    );
  }
});
