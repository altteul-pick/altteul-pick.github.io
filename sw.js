/* 알뜰픽 서비스워커 — 배포 시 SW_VERSION만 올리면 구버전 캐시가 정리된다 */
const SW_VERSION = '20261225-phones1';
const CACHE_NAME = 'altteul-pick-' + SW_VERSION;

/* install: 최소 필수 파일(manifest·아이콘)만 프리캐시한다.
   대용량 index.html(약 2MB)은 프리캐시하지 않고 fetch 시 네트워크 우선으로 처리한다.
   캐시 추가 실패가 설치 자체를 막지 않도록 모두 catch로 삼킨다. */
const CORE_ASSETS = [
  '/manifest.json',
  '/icon-192.png',
  '/icon-512.png',
  '/apple-touch-icon.png'
];

self.addEventListener('install', event => {
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then(cache => Promise.all(
        CORE_ASSETS.map(url =>
          cache.add(new Request(url, { cache: 'reload' })).catch(() => {})
        )
      ))
      .catch(() => {})
      .then(() => self.skipWaiting())
  );
});

/* activate: 이전 버전 캐시를 삭제하고 즉시 제어권을 가져온다. */
self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys()
      .then(keys => Promise.all(
        keys.filter(key => key !== CACHE_NAME).map(key => caches.delete(key))
      ))
      .then(() => self.clients.claim())
  );
});

/* fetch: 동일 오리진 GET만 처리한다(네트워크 우선, 실패 시에만 캐시 폴백).
   - HTML·manifest.json·history.json 등 변경 잦은 리소스는 항상 네트워크에서 최신을 받는다.
     (네비게이션은 cache: 'reload'로 HTTP 디스크 캐시까지 무시)
   - 외부 요청(googletagmanager.com, google-analytics.com 등)·chrome-extension:·POST·range 요청은
     가로채지도, 캐시하지도 않는다.
   - sw.js 자체는 브라우저가 별도로 갱신하므로 가로채지 않는다. */
self.addEventListener('fetch', event => {
  const request = event.request;
  if (request.method !== 'GET') return;
  if (request.headers.has('range')) return;

  let url;
  try {
    url = new URL(request.url);
  } catch (e) {
    return;
  }
  if (url.protocol !== 'http:' && url.protocol !== 'https:') return;
  if (url.origin !== self.location.origin) return;
  if (url.pathname === '/sw.js') return;

  const isNavigation = request.mode === 'navigate' ||
    url.pathname === '/' ||
    url.pathname.endsWith('/index.html');

  event.respondWith(
    fetch(request, isNavigation ? { cache: 'reload', credentials: 'same-origin' } : undefined)
      .then(response => {
        if (response && response.ok && response.type === 'basic' && response.status === 200) {
          const copy = response.clone();
          event.waitUntil(
            caches.open(CACHE_NAME)
              .then(cache => cache.put(request, copy))
              .catch(() => {})
          );
        }
        return response;
      })
      .catch(() =>
        caches.match(request, { ignoreSearch: true })
          .then(cached => {
            if (cached) return cached;
            if (!isNavigation) return Response.error();
            return caches.match('/', { ignoreSearch: true })
              .then(root => root || caches.match('/index.html', { ignoreSearch: true }))
              .then(fallback => fallback || Response.error());
          })
      )
  );
});
