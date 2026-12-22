/* Service worker de Xamsa Media (PWA installable + hors-ligne). Servi sur /sw.js. */
var CACHE = 'xamsa-v36';
var ESSENTIELS = [
  '/hors-ligne/',
  '/static/img/logo.png',
  '/static/img/icon-192.png',
  '/static/img/icon-512.png'
];

self.addEventListener('install', function (e) {
  e.waitUntil(
    caches.open(CACHE)
      .then(function (c) { return c.addAll(ESSENTIELS); })
      .then(function () { return self.skipWaiting(); })
  );
});

self.addEventListener('activate', function (e) {
  e.waitUntil(
    caches.keys().then(function (keys) {
      return Promise.all(keys.map(function (k) { if (k !== CACHE) return caches.delete(k); }));
    }).then(function () { return self.clients.claim(); })
  );
});

self.addEventListener('fetch', function (e) {
  var req = e.request;
  if (req.method !== 'GET') return;                    // pas les POST (chatbot, formulaires)
  var url = new URL(req.url);
  if (url.origin !== location.origin) return;          // pas les ressources externes (images RSS...)
  if (url.pathname.indexOf('/admin') === 0) return;    // jamais mettre l'admin en cache

  // Fichiers statiques : cache d'abord (ils sont versionnes par ?v=, donc surs a garder).
  if (url.pathname.indexOf('/static/') === 0) {
    e.respondWith(
      caches.match(req).then(function (hit) {
        return hit || fetch(req).then(function (res) {
          var copy = res.clone();
          caches.open(CACHE).then(function (c) { c.put(req, copy); });
          return res;
        });
      })
    );
    return;
  }

  // Pages : STALE-WHILE-REVALIDATE.
  // On renvoie le cache IMMEDIATEMENT (affichage <50 ms) tout en declenchant
  // un fetch en arriere-plan qui met a jour le cache pour la prochaine visite.
  // -> impression de site instantane meme avec un backend lent (Render gratuit).
  // Pas de cache pour les URLs personnalisees (profil, publier, commentaires, admin).
  if (req.mode === 'navigate') {
    var p = url.pathname;
    var prive = p.indexOf('/compte') === 0 || p.indexOf('/publier') === 0
             || p.indexOf('/favoris') === 0 || p.indexOf('/notifications') === 0
             || p.indexOf('/connexion') === 0 || p.indexOf('/inscription') === 0;
    if (prive) {
      // Reseau d'abord pour les pages privees (jamais de contenu perime partage).
      e.respondWith(
        fetch(req).catch(function () {
          return caches.match(req).then(function (hit) { return hit || caches.match('/hors-ligne/'); });
        })
      );
      return;
    }
    e.respondWith(
      caches.open(CACHE).then(function (c) {
        return c.match(req).then(function (hit) {
          var reseau = fetch(req).then(function (res) {
            if (res && res.status === 200) c.put(req, res.clone());
            return res;
          }).catch(function () { return hit || caches.match('/hors-ligne/'); });
          // Si on a une version cachee, on la sert tout de suite; sinon on attend le reseau.
          return hit || reseau;
        });
      })
    );
  }
});
