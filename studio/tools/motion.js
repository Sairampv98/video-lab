// motion.js — the studio's own time helpers, written from first principles (no licence strings attached).
// Every function is pure: same inputs -> same output. That is what makes seek(t) deterministic.

export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const mix = (a, b, p) => a + (b - a) * p;
export const seg = (t, a, b) => clamp((t - a) / (b - a));          // 0 before a, 1 after b, linear between
export const mixArr = (A, B, p) => A.map((x, i) => mix(x, B[i], p));

// ---- easing: maps progress p in [0,1] to eased progress ----
export const linear = (p) => p;
export const smooth = (p) => p * p * (3 - 2 * p);                   // smoothstep: zero speed at both ends
export const smoother = (p) => p * p * p * (p * (p * 6 - 15) + 10);  // also zero acceleration at both ends
export const outCubic = (p) => 1 - Math.pow(1 - p, 3);              // fast start, gentle landing
export const inOutCubic = (p) => (p < 0.5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2);
export const outExpo = (p) => (p >= 1 ? 1 : 1 - Math.pow(2, -10 * p));
// Critically damped approach from rest: no overshoot, no jerk on frame 1 (good for fades and colour)
export const settle = (p) => { const f = (q) => 1 - Math.exp(-7 * q) * (1 + 7 * q); return p <= 0 ? 0 : p >= 1 ? 1 : f(p) / f(1); };
// Under-damped spring from rest: x(t) = 1 - e^{-zeta w t}(cos(wd t) + (zeta w / wd) sin(wd t)), normalised to land at 1
export function springEase(zeta = 0.55, omega = 12) {
  const wd = omega * Math.sqrt(1 - zeta * zeta);
  const raw = (p) => 1 - Math.exp(-zeta * omega * p) * (Math.cos(wd * p) + ((zeta * omega) / wd) * Math.sin(wd * p));
  return (p) => (p <= 0 ? 0 : p >= 1 ? 1 : raw(p) / raw(1));
}
// CSS-style cubic bezier(x1,y1,x2,y2): solve x(s)=p by Newton steps, return y(s)
export function bezier(x1, y1, x2, y2) {
  const cx = 3 * x1, bx = 3 * (x2 - x1) - cx, ax = 1 - cx - bx, cy = 3 * y1, by = 3 * (y2 - y1) - cy, ay = 1 - cy - by;
  const X = (s) => ((ax * s + bx) * s + cx) * s, Y = (s) => ((ay * s + by) * s + cy) * s, dX = (s) => (3 * ax * s + 2 * bx) * s + cx;
  return (p) => { let s = p; for (let i = 0; i < 8; i++) { const d = dX(s); if (Math.abs(d) < 1e-6) break; s -= (X(s) - p) / d; } return Y(clamp(s)); };
}
export const uiEase = bezier(0.2, 0.8, 0.2, 1);       // the taste rule's UI step curve
export const travelEase = bezier(0.65, 0, 0.35, 1);   // long travel

// Log-space zoom: scale changes by equal *ratios* per frame, so a 1x -> 100x zoom feels even.
export const logLerp = (a, b, p) => Math.exp(mix(Math.log(a), Math.log(b), p));

// ---- keyframes: [[t, value, easeFn?], ...] value may be a number or an array ----
export function keys(list, t) {
  if (t <= list[0][0]) return list[0][1];
  for (let i = 0; i < list.length - 1; i++) {
    const [t0, v0] = list[i], [t1, v1, e = smoother] = list[i + 1];
    if (t <= t1) { const p = e((t - t0) / (t1 - t0)); return Array.isArray(v0) ? mixArr(v0, v1, p) : mix(v0, v1, p); }
  }
  return list[list.length - 1][1];
}

// ---- camera paths: Catmull-Rom spline through points, re-timed by arc length so speed is even ----
export function catmull(p0, p1, p2, p3, s) {
  const s2 = s * s, s3 = s2 * s;
  return p1.map((_, i) => 0.5 * (2 * p1[i] + (-p0[i] + p2[i]) * s + (2 * p0[i] - 5 * p1[i] + 4 * p2[i] - p3[i]) * s2 + (-p0[i] + 3 * p1[i] - 3 * p2[i] + p3[i]) * s3));
}
export function splinePath(points, samples = 400) {
  const P = [points[0], ...points, points[points.length - 1]];
  const pts = [], len = [0];
  for (let k = 0; k <= samples; k++) {
    const u = (k / samples) * (points.length - 1), i = Math.min(Math.floor(u), points.length - 2);
    pts.push(catmull(P[i], P[i + 1], P[i + 2], P[i + 3], u - i));
    if (k) len.push(len[k - 1] + Math.hypot(...pts[k].map((x, j) => x - pts[k - 1][j])));
  }
  const total = len[len.length - 1];
  return (p) => {                                    // p = fraction of the distance travelled
    const d = clamp(p) * total; let i = 1; while (i < len.length - 1 && len[i] < d) i++;
    const f = (d - len[i - 1]) / Math.max(1e-9, len[i] - len[i - 1]);
    return mixArr(pts[i - 1], pts[i], f);
  };
}
// Focal length (mm, 36 mm-wide sensor like Blender) -> vertical field of view in degrees for an aspect
export const lensToFovY = (mm, aspect = 16 / 9) => (2 * Math.atan(Math.tan(Math.atan(18 / mm)) / aspect) * 180) / Math.PI;

// Deterministic pseudo-random numbers (mulberry32): same seed -> same sequence, every render
export function rng(seed = 1) { return () => { seed |= 0; seed = (seed + 0x6d2b79f5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }

// ---- the channel palette (scripts/STYLE.md) ----
export const PAL = {
  paper: '#F7F3EA', paper2: '#EDE6D8', ink: '#1B1F2A', ink2: '#4A5262', slate: '#3A4558', night: '#0F1420', night2: '#18202F',
  low: '#3B82F6', high: '#EF4444', mid: '#F5B731', window: '#22C55E', found: '#2EC4B6', accent: '#8B5CF6', hash: '#F97316', cream: '#FFFBF2',
};

// Canvas text does not trigger font loading the way DOM text does: ask for each face explicitly.
export const loadFonts = () => Promise.all(['400 30px Inter', '600 30px Inter', '700 30px Inter', '800 30px Inter',
  '400 30px "JetBrains Mono"', '700 30px "JetBrains Mono"', '400 30px Caveat', '700 30px Caveat', '400 30px Fraunces', '700 30px Fraunces']
  .map((f) => document.fonts.load(f))).then(() => document.fonts.ready).then(() => true);
