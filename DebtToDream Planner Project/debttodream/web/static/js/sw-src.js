/* DebtToDream Planner service worker - Developer: Syed Abue Tayeb Al-Zeyed
   Caches only static assets. Pages with personal data are never cached; offline navigation shows offline.html. */
var CACHE = "debttodream-__VERSION__";
var ASSETS = ["/static/css/app.css?v=__VERSION__", "/static/js/app.js?v=__VERSION__", "/static/js/charts.js?v=__VERSION__",
  "/static/vendor/chart.umd.min.js", "/static/icons/favicon.svg", "/static/icons/icon-192.png", "/static/offline.html"];
self.addEventListener("install", function (e) {
  e.waitUntil(caches.open(CACHE).then(function (c) { return c.addAll(ASSETS); }).then(function () { return self.skipWaiting(); }));
});
self.addEventListener("activate", function (e) {
  e.waitUntil(caches.keys().then(function (keys) {
    return Promise.all(keys.filter(function (k) { return k !== CACHE; }).map(function (k) { return caches.delete(k); }));
  }).then(function () { return self.clients.claim(); }));
});
self.addEventListener("fetch", function (e) {
  var req = e.request;
  if (req.method !== "GET") { return; }
  var url = new URL(req.url);
  if (url.origin !== self.location.origin) { return; }
  if (req.mode === "navigate") {
    e.respondWith(fetch(req).catch(function () { return caches.match("/static/offline.html"); }));
    return;
  }
  if (url.pathname.indexOf("/static/") === 0) {
    e.respondWith(caches.match(req).then(function (hit) {
      return hit || fetch(req).then(function (res) {
        if (res.ok) { var copy = res.clone(); caches.open(CACHE).then(function (c) { c.put(req, copy); }); }
        return res;
      });
    }));
  }
});
