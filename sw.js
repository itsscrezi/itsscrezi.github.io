// Shows the 404 screen whenever the site is opened without internet.
const CACHE = 'crezi-offline-v3';
const FILES = ['404.html', 'dm-sans.woff2', 'space-grotesk.woff2'];
self.addEventListener('install', (event) => {
  event.waitUntil(caches.open(CACHE).then(async (cache) => {
    await cache.add(new Request(FILES[0], { cache: 'reload' }));
    await Promise.all(FILES.slice(1).map((file) => cache.add(file).catch(() => {})));
  }));
  self.skipWaiting();
});
self.addEventListener('activate', (event) => event.waitUntil(
  caches.keys().then((keys) => Promise.all(keys.filter((k) => k.startsWith('crezi-') && k !== CACHE).map((k) => caches.delete(k)))).then(() => self.clients.claim())
));
self.addEventListener('fetch', (event) => {
  const page = event.request.mode === 'navigate';
  if (!page && !event.request.url.endsWith('.woff2')) return;
  event.respondWith(fetch(event.request).catch(async () => (await caches.match(page ? '404.html' : event.request, { ignoreVary: true })) || Response.error()));
});
