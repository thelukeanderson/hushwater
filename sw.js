// Hushwater service worker: makes the app and any session you've played work offline.
//
// - App files (page, script, icons, session list): network first, so updates show
//   straight away when online; the cached copy is used when offline.
// - Audio: the page saves each track it plays into the 'hushwater-audio' cache
//   (see saveForOffline in index.html). Here, a request for a saved track is
//   answered from that cache, including the byte-range requests that audio
//   players (Safari especially) use. Unsaved tracks stream from the network.
'use strict';
var SHELL = 'hushwater-shell-v2';
var AUDIO = 'hushwater-audio';
var SHELL_FILES = ['./', 'index.html', 'stats.js', 'manifest.webmanifest', 'audio/sessions.json',
  'icons/icon.svg', 'icons/icon-180.png', 'icons/icon-192.png', 'icons/icon-512.png'];

self.addEventListener('install', function (event) {
  event.waitUntil(caches.open(SHELL).then(function (c) { return c.addAll(SHELL_FILES); }).then(function () {
    return self.skipWaiting();
  }));
});

self.addEventListener('activate', function (event) {
  event.waitUntil(caches.keys().then(function (keys) {
    return Promise.all(keys.filter(function (k) { return k.indexOf('hushwater-shell-') === 0 && k !== SHELL; })
      .map(function (k) { return caches.delete(k); }));
  }).then(function () { return self.clients.claim(); }));
});

function rangeResponse(res, range) {
  return res.arrayBuffer().then(function (buf) {
    var size = buf.byteLength, m = /bytes=(\d*)-(\d*)/.exec(range || ''), start, end;
    if (!m || (m[1] === '' && m[2] === '')) { start = 0; end = size - 1; }
    else if (m[1] === '') { start = Math.max(0, size - Number(m[2])); end = size - 1; }
    else { start = Number(m[1]); end = m[2] === '' ? size - 1 : Math.min(Number(m[2]), size - 1); }
    if (start >= size || start > end) {
      return new Response(null, { status: 416, headers: { 'Content-Range': 'bytes */' + size } });
    }
    return new Response(buf.slice(start, end + 1), {
      status: 206,
      headers: {
        'Content-Type': res.headers.get('Content-Type') || 'audio/mp4',
        'Content-Range': 'bytes ' + start + '-' + end + '/' + size,
        'Content-Length': String(end - start + 1),
        'Accept-Ranges': 'bytes'
      }
    });
  });
}

function audio(request) {
  return caches.open(AUDIO).then(function (cache) { return cache.match(request.url); }).then(function (hit) {
    if (!hit) return fetch(request);
    var range = request.headers.get('Range');
    return range ? rangeResponse(hit, range) : hit;
  });
}

function shell(request) {
  return fetch(request).then(function (res) {
    if (res.ok && res.status === 200) {
      var copy = res.clone();
      caches.open(SHELL).then(function (c) { c.put(request, copy); });
    }
    return res;
  }).catch(function () {
    return caches.match(request, { ignoreSearch: true }).then(function (hit) {
      if (hit) return hit;
      if (request.mode === 'navigate') return caches.match('index.html');
      return Response.error();
    });
  });
}

self.addEventListener('fetch', function (event) {
  var req = event.request;
  if (req.method !== 'GET') return;
  var url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  if (/\/audio\/.+\.m4a$/.test(url.pathname)) event.respondWith(audio(req));
  else event.respondWith(shell(req));
});
