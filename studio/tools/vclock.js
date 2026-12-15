// vclock.js — a virtual clock for libraries that only know the wall clock.
// Load it as the FIRST script on a page (before the library), then call vclock.advanceTo(ms).
//
// Why: libraries such as Ola, Konva.Animation, p5's draw loop or lottie autoplay ask the browser
// "what time is it?" (performance.now, Date.now) and "call me before the next paint"
// (requestAnimationFrame). We replace those three with our own versions: time only moves when we
// say so, and rAF callbacks run when we advance. The library cannot tell the difference, so its
// animation becomes a pure function of our frame number. (Chrome DevTools has the same idea built
// in: Emulation.setVirtualTimePolicy.)
(function () {
  let now = 0;                       // virtual milliseconds since page start
  let queue = new Map(); let nextId = 1;
  const epoch = 1767225600000;       // a fixed Date (2026-01-01) so Date.now() is deterministic too
  performance.now = () => now;
  const RealDate = Date;                 // `new Date()` with no arguments must also read virtual time
  class VDate extends RealDate { constructor(...a) { if (a.length) super(...a); else super(epoch + now); } static now() { return epoch + now; } }
  window.Date = VDate;
  window.requestAnimationFrame = (cb) => { const id = nextId++; queue.set(id, cb); return id; };
  window.cancelAnimationFrame = (id) => queue.delete(id);
  const timers = [];                 // setTimeout/setInterval on virtual time
  window.setTimeout = (fn, ms = 0, ...args) => { const id = nextId++; timers.push({ id, at: now + ms, fn, args }); return id; };
  window.clearTimeout = (id) => { const i = timers.findIndex((x) => x.id === id); if (i >= 0) timers.splice(i, 1); };
  window.vclock = {
    get now() { return now; },
    // Advance in small steps (default 1000/60 ms) so libraries that integrate per tick stay stable.
    advanceTo(ms, step = 1000 / 60) {
      while (now < ms - 1e-6) {
        now = Math.min(ms, now + step);
        timers.sort((a, b) => a.at - b.at);
        while (timers.length && timers[0].at <= now) { const t = timers.shift(); t.fn(...t.args); }
        const cbs = [...queue.values()]; queue = new Map();
        for (const cb of cbs) cb(now);
      }
    },
  };
})();
