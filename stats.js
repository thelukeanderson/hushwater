// Hushwater: practice stats (streak, total minutes, sessions), kept on this device only.
// Pure functions plus a thin localStorage wrapper, so the logic can be tested in tests.html.
(function (root) {
  'use strict';
  var KEY = 'hushwater.stats.v1';

  function empty() {
    return { sessions: 0, minutes: 0, streak: 0, best: 0, last: null };
  }

  // Local calendar day as "YYYY-MM-DD", so a late-night sit counts for the day it happened.
  function dayKey(date) {
    var m = date.getMonth() + 1, d = date.getDate();
    return date.getFullYear() + '-' + (m < 10 ? '0' : '') + m + '-' + (d < 10 ? '0' : '') + d;
  }

  // Whole days from key a to key b (b later is positive). Uses UTC so DST shifts don't matter.
  function daysBetween(a, b) {
    function utc(k) { var p = k.split('-'); return Date.UTC(+p[0], +p[1] - 1, +p[2]); }
    return Math.round((utc(b) - utc(a)) / 86400000);
  }

  // The streak as it stands today: it survives until a full day is missed.
  function currentStreak(stats, now) {
    if (!stats.last) return 0;
    var gap = daysBetween(stats.last, dayKey(now));
    return gap <= 1 ? stats.streak : 0;
  }

  // A new stats object with one completed session of `minutes` added.
  function recordSession(stats, minutes, now) {
    var today = dayKey(now);
    var next = {
      sessions: stats.sessions + 1,
      minutes: stats.minutes + minutes,
      streak: stats.streak,
      best: stats.best,
      last: today
    };
    if (!stats.last) next.streak = 1;
    else {
      var gap = daysBetween(stats.last, today);
      if (gap === 1) next.streak = stats.streak + 1;
      else if (gap !== 0) next.streak = 1; // missed a day, or the clock went backwards
    }
    next.best = Math.max(next.best, next.streak);
    return next;
  }

  function sanitize(raw) {
    var s = empty();
    if (!raw || typeof raw !== 'object') return s;
    ['sessions', 'minutes', 'streak', 'best'].forEach(function (k) {
      var v = Number(raw[k]);
      if (isFinite(v) && v >= 0) s[k] = Math.floor(v);
    });
    if (typeof raw.last === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(raw.last)) s.last = raw.last;
    return s;
  }

  function load(storage) {
    try { return sanitize(JSON.parse(storage.getItem(KEY))); } catch (e) { return empty(); }
  }

  function save(storage, stats) {
    try { storage.setItem(KEY, JSON.stringify(stats)); } catch (e) { /* private mode: keep going */ }
  }

  root.HushStats = {
    KEY: KEY, empty: empty, dayKey: dayKey, daysBetween: daysBetween,
    currentStreak: currentStreak, recordSession: recordSession,
    sanitize: sanitize, load: load, save: save
  };
})(this);
