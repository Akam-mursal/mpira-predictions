const CACHE_NAME = 'akam-stats-public-v1';
const SCOPE_URL = self.registration.scope;
const APP_SHELL = [
  new URL('./', SCOPE_URL).href,
  new URL('./manifest.webmanifest', SCOPE_URL).href,
  new URL('./icons/akam-stats.svg', SCOPE_URL).href,
];

self.addEventListener('install', event => {
  event.waitUntil(caches.open(CACHE_NAME).then(cache => cache.addAll(APP_SHELL)));
  self.skipWaiting();
});

self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys()
      .then(names => Promise.all(names
        .filter(name => name.startsWith('akam-stats-public-') && name !== CACHE_NAME)
        .map(name => caches.delete(name))))
      .then(() => self.clients.claim()),
  );
});

self.addEventListener('fetch', event => {
  const { request } = event;
  if (request.method !== 'GET') return;

  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;
  const cacheKey = new Request(`${url.origin}${url.pathname}`);
  const isPublicData = url.pathname.includes('/data/') && url.pathname.endsWith('.json');
  const isAppShell = request.mode === 'navigate';
  const isStatic = ['script', 'style', 'font', 'image'].includes(request.destination)
    || url.pathname.endsWith('.webmanifest');
  if (!isPublicData && !isAppShell && !isStatic) return;

  event.respondWith((async () => {
    const cache = await caches.open(CACHE_NAME);
    const cached = await cache.match(cacheKey);
    if (cached && !isPublicData && !isAppShell) return cached;

    try {
      const response = await fetch(request);
      if (response.ok && response.type === 'basic') {
        await cache.put(cacheKey, response.clone()).catch(error => {
          console.warn('Public offline cache update failed:', error);
        });
      }
      return response;
    } catch (error) {
      if (cached) return cached;
      throw error;
    }
  })());
});
