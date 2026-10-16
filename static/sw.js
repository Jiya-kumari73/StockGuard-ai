// StockGuard AI - Offline & PWA Service Worker
const CACHE_NAME = 'stockguard-pwa-v1';

self.addEventListener('install', (event) => {
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  event.waitUntil(clients.claim());
});

self.addEventListener('fetch', (event) => {
  // Network-first strategy: prioritize fresh cloud database data, fallback to network cache
  event.respondWith(
    fetch(event.request).catch(() => caches.match(event.request))
  );
});
