// Hand-drawn cards and doodles (Rough.js) for tools/story/page.html and card.html.
// From the story channel's long1 stage 4 (grown from its pilot's card.html); every doodle is drawn in code, no copied art. Every element carries absolute times
// (data-a, data-b in seconds), so a whole page is a pure function of t: Studio.seekAll(svg, t).
(function () {
const NS = "http://www.w3.org/2000/svg";
const PALETTES = {
  cream:       { paper: "#f4ead2", ink: "#2b2118", accent: "#a5521b" },
  note_yellow: { paper: "#f7e27a", ink: "#222222", accent: "#8a5a00" },
  note_blue:   { paper: "#a9d3ee", ink: "#1b2733", accent: "#1f4e79" },
  note_pink:   { paper: "#f4b6c2", ink: "#2a1a1e", accent: "#8c2a43" },
  amber:       { paper: "#f6c27a", ink: "#3a1f0a", accent: "#b3261e" },
  green:       { paper: "#bfe3b4", ink: "#1d3a1a", accent: "#2e7d32" },
  palm:        { paper: "#e3c88f", ink: "#3b2a14", accent: "#8a4b12" },
  night:       { paper: "#1d2433", ink: "#efe6d0", accent: "#f2b84b" }
};
const ease = p => p <= 0 ? 0 : p >= 1 ? 1 : 1 - Math.pow(1 - p, 3);
const span = (t, a, b) => b <= a ? (t >= a ? 1 : 0) : ease((t - a) / (b - a));
const el = (tag, attrs, parent) => {
  const e = document.createElementNS(NS, tag);
  for (const k in attrs) e.setAttribute(k, attrs[k]);
  if (parent) parent.appendChild(e);
  return e;
};

function measure(text, font) {
  const c = measure.c || (measure.c = document.createElement("canvas").getContext("2d"));
  c.font = font; return c.measureText(text).width;
}
function wrap(text, font, maxW) {
  const words = text.split(" "), lines = [];
  let cur = "";
  for (const w of words) {
    const test = cur ? cur + " " + w : w;
    if (measure(test, font) > maxW && cur) { lines.push(cur); cur = w; } else cur = test;
  }
  if (cur) lines.push(cur);
  return lines.map(s => ({ s, w: measure(s, font) }));
}
function wrapBalanced(text, font, maxW) {
  let best = wrap(text, font, maxW);
  if (best.length < 2) return best;
  for (let w = maxW; w > 100; w -= 10) {
    const t = wrap(text, font, w);
    if (t.length !== best.length) break;
    best = t;
  }
  return best;
}

// Times: phase [a, b] in units of the card's draw, mapped to t0 + a*d .. t0 + b*d.
function timed(node, t0, d, ph, kind) {
  const set = p => {
    const filled = p.getAttribute("fill") && p.getAttribute("fill") !== "none";
    p.dataset.kind = kind || (filled ? "fill" : "stroke");
    p.dataset.a = t0 + ph[0] * d; p.dataset.b = t0 + ph[1] * d;
    p.setAttribute("stroke-linecap", "round");
    p.setAttribute("stroke-linejoin", "round");
  };
  if (node.tagName === "path") set(node); else node.querySelectorAll("path").forEach(set);
  return node;
}

// ---------- doodles, drawn in a 200x200 box ----------
function poly(pts) { return "M" + pts.map(p => p.join(",")).join(" L") + " Z"; }
function line(pts) { return "M" + pts.map(p => p.join(",")).join(" L"); }
function jackal(flip) {
  const P = [[40,185],[52,150],[66,112],[86,84],[98,60],[100,28],[113,50],[121,24],[128,54],[160,66],[166,74],[150,81],[131,84],[123,102],[128,140],[140,185]];
  const f = p => flip ? [200 - p[0], p[1]] : p;
  return { body: poly(P.map(f)), tail: line([[54,176],[26,170],[14,146]].map(f)), leg: line([[124,128],[118,185]].map(f)), eye: f([126,62]) };
}
const DOODLES = {
  pothi(rc, g, o, pal, T) {
    T(rc.rectangle(10, 92, 180, 26, o({ fill: "#c9a15a", fillStyle: "solid", strokeWidth: 4 })), [0.0, 0.5]);
    T(rc.rectangle(14, 80, 172, 14, o({ fill: "#e7cf96", fillStyle: "solid", strokeWidth: 3 })), [0.1, 0.55]);
    T(rc.rectangle(14, 116, 172, 14, o({ fill: "#e7cf96", fillStyle: "solid", strokeWidth: 3 })), [0.1, 0.55]);
    for (const x of [60, 140]) T(rc.circle(x, 105, 10, o({ fill: pal.ink, fillStyle: "solid", strokeWidth: 2 })), [0.4, 0.6]);
    T(rc.curve([[60,105],[48,140],[70,165],[100,160],[120,140]], o({ stroke: "#9b2d1f", strokeWidth: 4 })), [0.5, 0.9]);
    for (let i = 0; i < 5; i++) T(rc.line(24 + i * 34, 86, 44 + i * 34, 86, o({ strokeWidth: 2, roughness: 2 })), [0.6, 0.8]);
  },
  jackals(rc, g, o, pal, T) {
    for (const [fl, dx, ph] of [[false, -38, [0, 0.5]], [true, 38, [0.2, 0.7]]]) {
      const j = jackal(fl), sub = el("g", { transform: `translate(${dx},0) scale(0.95)` }, g);
      T(rc.path(j.body, o({ fill: fl ? "#b98a4e" : "#a67a42", fillStyle: "hachure", hachureGap: 9, fillWeight: 2.5, strokeWidth: 4 })), ph, sub);
      T(rc.path(j.tail, o({ strokeWidth: 4 })), ph, sub);
      T(rc.path(j.leg, o({ strokeWidth: 3 })), ph, sub);
      T(rc.circle(j.eye[0], j.eye[1], 7, o({ fill: pal.ink, fillStyle: "solid", strokeWidth: 1 })), [0.5, 0.7], sub);
    }
    // whisper marks between the two snouts
    for (let i = 0; i < 3; i++) T(rc.line(92, 40 + i * 12, 108, 36 + i * 12, o({ strokeWidth: 3, stroke: pal.accent })), [0.7 + i * 0.05, 0.85 + i * 0.05]);
  },
  crows(rc, g, o, pal, T) {
    T(rc.ellipse(92, 128, 78, 52, o({ fill: "#2a2a2e", fillStyle: "solid", strokeWidth: 4 })), [0, 0.4]);
    T(rc.circle(132, 96, 42, o({ fill: "#2a2a2e", fillStyle: "solid", strokeWidth: 4 })), [0.1, 0.45]);
    T(rc.polygon([[150,90],[180,97],[150,104]], o({ fill: "#5a4a2a", fillStyle: "solid", strokeWidth: 3 })), [0.3, 0.5]);
    T(rc.polygon([[56,130],[20,150],[30,122]], o({ fill: "#2a2a2e", fillStyle: "solid", strokeWidth: 3 })), [0.2, 0.5]);
    T(rc.line(88, 152, 84, 182, o({ strokeWidth: 4 })), [0.4, 0.6]);
    T(rc.line(104, 152, 108, 182, o({ strokeWidth: 4 })), [0.4, 0.6]);
    T(rc.circle(138, 92, 8, o({ fill: "#f4ead2", fillStyle: "solid", stroke: "none" })), [0.5, 0.6]);
    // a stick pointing at a plan drawn on the ground
    T(rc.line(70, 112, 30, 70, o({ strokeWidth: 4, stroke: "#6b4a26" })), [0.5, 0.7]);
    // two crows overhead
    for (const [x, y, s] of [[40, 30, 1], [150, 22, 0.8]]) {
      T(rc.path(`M${x - 24 * s},${y + 4 * s} Q${x - 10 * s},${y - 12 * s} ${x},${y + 2 * s} Q${x + 10 * s},${y - 12 * s} ${x + 24 * s},${y + 4 * s}`, o({ strokeWidth: 4 })), [0.6, 0.85]);
    }
  },
  lion_hare_well(rc, g, o, pal, T) {
    T(rc.line(40, 120, 40, 188, o({ strokeWidth: 5 })), [0, 0.3]);
    T(rc.line(160, 120, 160, 188, o({ strokeWidth: 5 })), [0, 0.3]);
    T(rc.rectangle(40, 120, 120, 68, o({ fill: "#b07a5a", fillStyle: "cross-hatch", hachureGap: 14, fillWeight: 1.5, stroke: "none" })), [0.1, 0.4]);
    T(rc.ellipse(100, 120, 124, 34, o({ fill: "#3c6e91", fillStyle: "solid", strokeWidth: 5 })), [0.15, 0.4]);
    T(rc.ellipse(100, 121, 38, 16, o({ fill: "#d9a441", fillStyle: "solid", stroke: "none" })), [0.6, 0.8]); // the reflection
    T(rc.circle(100, 70, 92, o({ fill: "#d9a441", fillStyle: "zigzag", hachureGap: 8, fillWeight: 2, strokeWidth: 5 })), [0.3, 0.6]);
    T(rc.circle(100, 74, 54, o({ fill: "#f0c46a", fillStyle: "solid", strokeWidth: 4 })), [0.35, 0.6]);
    T(rc.circle(90, 68, 6, o({ fill: pal.ink, fillStyle: "solid", strokeWidth: 1 })), [0.55, 0.65]);
    T(rc.circle(110, 68, 6, o({ fill: pal.ink, fillStyle: "solid", strokeWidth: 1 })), [0.55, 0.65]);
    // the hare, small and pleased, beside the well
    T(rc.ellipse(186, 168, 30, 36, o({ fill: "#e8e1d0", fillStyle: "solid", strokeWidth: 3 })), [0.6, 0.8]);
    T(rc.circle(186, 142, 22, o({ fill: "#e8e1d0", fillStyle: "solid", strokeWidth: 3 })), [0.62, 0.82]);
    T(rc.ellipse(180, 116, 8, 30, o({ fill: "#e8e1d0", fillStyle: "solid", strokeWidth: 3 })), [0.65, 0.85]);
    T(rc.ellipse(192, 114, 8, 30, o({ fill: "#e8e1d0", fillStyle: "solid", strokeWidth: 3 })), [0.65, 0.85]);
  },
  tortoise_monkey(rc, g, o, pal, T) {
    for (let i = 0; i < 3; i++) T(rc.curve([[0, 160 + i * 14], [40, 152 + i * 14], [80, 164 + i * 14], [120, 152 + i * 14], [160, 164 + i * 14], [200, 154 + i * 14]], o({ strokeWidth: 3, stroke: "#3c6e91" })), [0.0 + i * 0.05, 0.3 + i * 0.05]);
    T(rc.path("M32,156 Q100,74 168,156 Z", o({ fill: "#6f8f4e", fillStyle: "solid", strokeWidth: 5 })), [0.15, 0.45]);
    T(rc.path("M60,150 L80,118 L120,118 L140,150 M80,118 L100,98 L120,118 M100,98 L100,150", o({ strokeWidth: 2.5, stroke: "#2e3f1f" })), [0.35, 0.55]);
    T(rc.ellipse(180, 146, 30, 22, o({ fill: "#8aa865", fillStyle: "solid", strokeWidth: 4 })), [0.3, 0.5]);
    T(rc.circle(184, 142, 5, o({ fill: pal.ink, fillStyle: "solid", strokeWidth: 1 })), [0.45, 0.55]);
    // the monkey, sitting on the shell
    T(rc.ellipse(100, 82, 34, 40, o({ fill: "#8a5a32", fillStyle: "solid", strokeWidth: 4 })), [0.45, 0.7]);
    T(rc.circle(102, 50, 32, o({ fill: "#8a5a32", fillStyle: "solid", strokeWidth: 4 })), [0.5, 0.72]);
    T(rc.ellipse(106, 54, 18, 14, o({ fill: "#d9785a", fillStyle: "solid", strokeWidth: 2 })), [0.6, 0.78]);
    T(rc.curve([[84, 96], [62, 108], [56, 86], [70, 80]], o({ strokeWidth: 4, stroke: "#5c3a1c" })), [0.65, 0.85]);
  },
  croc(rc, g, o, pal, T) {
    T(rc.path("M10,120 Q60,96 120,104 L188,110 Q196,118 186,124 L120,130 Q60,140 10,120 Z", o({ fill: "#5f7a3a", fillStyle: "hachure", hachureGap: 8, fillWeight: 2, strokeWidth: 4 })), [0, 0.5]);
    T(rc.path("M40,106 L50,96 L60,104 L70,94 L80,102 L90,92 L100,102", o({ strokeWidth: 3 })), [0.4, 0.7]);
    T(rc.circle(140, 100, 12, o({ fill: "#f4ead2", fillStyle: "solid", strokeWidth: 3 })), [0.5, 0.7]);
    T(rc.line(60, 132, 52, 150, o({ strokeWidth: 4 })), [0.5, 0.7]);
    T(rc.line(110, 130, 118, 150, o({ strokeWidth: 4 })), [0.5, 0.7]);
  },
  question(rc, g, o, pal, T, t0, d) {
    T(rc.circle(100, 100, 170, o({ stroke: pal.accent, strokeWidth: 5 })), [0, 0.6]);
    const q = el("text", { x: 100, y: 138, "text-anchor": "middle", "font-family": "Kalam", "font-weight": 700, "font-size": 120, fill: pal.accent }, g);
    q.textContent = "?"; q.dataset.kind = "fade"; q.dataset.a = t0 + 0.4 * d; q.dataset.b = t0 + 0.7 * d;
  }
};
DOODLES.firefly = function (rc, g, o, pal, T) {
  T(rc.circle(100, 112, 110, o({ fill: "rgba(255,214,90,0.45)", fillStyle: "solid", stroke: "none" })), [0, 0.4]);
  T(rc.ellipse(100, 112, 46, 30, o({ fill: "#ffd24a", fillStyle: "solid", strokeWidth: 4 })), [0.1, 0.5]);
  T(rc.ellipse(70, 104, 34, 26, o({ fill: "#4a3a2a", fillStyle: "solid", strokeWidth: 4 })), [0.2, 0.55]);
  T(rc.ellipse(92, 84, 50, 26, o({ fill: "rgba(220,235,255,0.7)", fillStyle: "solid", strokeWidth: 3 })), [0.3, 0.6]);
  T(rc.ellipse(116, 84, 50, 26, o({ fill: "rgba(220,235,255,0.7)", fillStyle: "solid", strokeWidth: 3 })), [0.3, 0.6]);
  T(rc.curve([[58, 96], [44, 76], [38, 70]], o({ strokeWidth: 3 })), [0.5, 0.7]);
};
DOODLES.car = function (rc, g, o, pal, T) {
  T(rc.path("M14,140 L24,108 L58,104 L84,74 L138,72 L166,104 L188,110 L190,140 Z", o({ fill: "#c8d3dc", fillStyle: "hachure", hachureGap: 9, fillWeight: 2, strokeWidth: 5 })), [0, 0.5]);
  T(rc.path("M64,104 L88,80 L112,80 L112,104 Z M120,104 L120,80 L136,80 L154,104 Z", o({ fill: "#3c6e91", fillStyle: "solid", strokeWidth: 3 })), [0.3, 0.6]);
  T(rc.circle(56, 142, 38, o({ fill: pal.ink, fillStyle: "solid", strokeWidth: 3 })), [0.4, 0.7]);
  T(rc.circle(150, 142, 38, o({ fill: pal.ink, fillStyle: "solid", strokeWidth: 3 })), [0.4, 0.7]);
};
DOODLES.two_jackals = DOODLES.jackals;

// Draw a named doodle into the box (x, y, size) inside parent; returns the group.
function doodle(svg, parent, name, x, y, size, opt) {
  const pal = PALETTES[opt.style || "cream"];
  const rc = rough.svg(svg);
  const g = el("g", { transform: `translate(${x},${y}) scale(${size / 200})` }, parent);
  const sw = 200 / size;
  const o = extra => Object.assign({ seed: opt.seed || 7, roughness: 1.3, bowing: 1.1, stroke: pal.ink, strokeWidth: 4 }, extra,
    { strokeWidth: ((extra && extra.strokeWidth) || 4) * Math.min(1.6, Math.max(0.8, sw)) });
  const T = (node, ph, into) => { (into || g).appendChild(node); return timed(node, opt.t0 || 0, opt.d || 1, ph); };
  DOODLES[name](rc, g, o, pal, T, opt.t0 || 0, opt.d || 1);
  return g;
}

// Write text on with a clip reveal. Returns the group.
function writeText(svg, parent, text, x, y, opt) {
  const size = opt.size || 64, weight = opt.weight || 700;
  const font = `${weight} ${size}px Kalam`;
  const lines = opt.maxW ? wrapBalanced(text, font, opt.maxW) : [{ s: text, w: measure(text, font) }];
  const lh = size * 1.12, anchor = opt.anchor || "middle";
  const g = el("g", {}, parent);
  const total = lines.reduce((a, l) => a + l.w, 0);
  let acc = 0;
  const defs = svg.querySelector("defs") || el("defs", {}, svg);
  lines.forEach((l, i) => {
    const ly = y + lh * i - (lines.length - 1) * lh / 2 * (opt.vcenter ? 1 : 0);
    const id = (opt.prefix || "w") + "_" + (writeText.n = (writeText.n || 0) + 1);
    const cp = el("clipPath", { id }, defs);
    const x0 = anchor === "middle" ? x - l.w / 2 : anchor === "end" ? x - l.w : x;
    const r = el("rect", { x: x0 - 20, y: ly - size, height: size * 1.5, width: 0 }, cp);
    r.dataset.kind = "reveal"; r.dataset.full = l.w + 40;
    r.dataset.a = opt.t0 + opt.dur * (acc / total); r.dataset.b = opt.t0 + opt.dur * ((acc + l.w) / total);
    acc += l.w;
    const tEl = el("text", { x, y: ly, "text-anchor": anchor, "font-family": "Kalam", "font-weight": weight, "font-size": size,
      fill: opt.fill || "#2b2118", "clip-path": `url(#${id})` }, g);
    if (opt.stroke) { tEl.setAttribute("stroke", opt.stroke); tEl.setAttribute("stroke-width", opt.strokeW || 6); tEl.setAttribute("paint-order", "stroke"); }
    tEl.textContent = l.s;
  });
  return g;
}

// A full card at (0,0)-(w,h) in its own group; t0 = when its draw starts.
function card(svg, parent, c, variant, t0) {
  const d = c.draw_s || 1.0;
  const pal = PALETTES[c.style];
  const rc = rough.svg(svg);
  const seed = c.seed + variant * 101;
  const note = c.style.startsWith("note");
  const m = note ? 90 : 60;
  const W = c.w - 2 * m, H = c.h - 2 * m;
  const g = el("g", { transform: `rotate(${c.tilt || 0} ${c.w / 2} ${c.h / 2})` }, parent);
  const o = extra => Object.assign({ seed, roughness: 1.4, bowing: 1.2, stroke: pal.ink, strokeWidth: 5 }, extra);
  const T = (node, ph, into) => { (into || g).appendChild(node); return timed(node, t0, d, ph); };
  T(rc.rectangle(m, m, W, H, o({ fill: pal.paper, fillStyle: "solid", stroke: "none" })), [0.0, 0.2]);
  T(rc.rectangle(m + 4, m + 4, W - 8, H - 8, o({ strokeWidth: 6 })), [0.08, 0.5]);
  if (!note) T(rc.rectangle(m + 26, m + 26, W - 52, H - 52, o({ strokeWidth: 2.5, roughness: 1.8, stroke: pal.accent })), [0.2, 0.55]);
  if (note) {
    const tw = 260, th = 70;
    T(rc.rectangle(c.w / 2 - tw / 2, m - th / 2, tw, th, o({ fill: "rgba(255,255,255,0.55)", fillStyle: "solid", stroke: "rgba(0,0,0,0.25)", strokeWidth: 2, roughness: 2 })), [0.15, 0.3]);
  }
  let textTop = m + 40, textBottom = c.h - m - 40, textX = c.w / 2, textW = W - 160;
  const D = c.doodle || "none";
  if (D === "halfway") {
    const y = c.h - m - 230, x0 = m + 90, x1 = c.w - m - 90, mid = (x0 + x1) / 2;
    T(rc.curve([[x0, y + 90], [x0 + 50, y - 10], [x0 + 120, y - 25], [x0 + 190, y + 20]], o({ strokeWidth: 6 })), [0.3, 0.8]);
    T(rc.curve([[x1 - 190, y + 20], [x1 - 120, y - 25], [x1 - 50, y - 10], [x1, y + 90]], o({ strokeWidth: 6 })), [0.3, 0.8]);
    T(rc.curve([[x0 + 170, y + 25], [mid - 200, y + 45], [mid, y + 25], [mid + 200, y + 45], [x1 - 170, y + 25]], o({ strokeWidth: 3, stroke: "#3c6e91", roughness: 2 })), [0.3, 0.8]);
    const segs = 16, sx0 = x0 + 150, sx1 = x1 - 150, sl = (sx1 - sx0) / segs;
    for (let i = 0; i < segs; i++) { const a = 0.45 + 0.4 * i / segs; T(rc.line(sx0 + i * sl, y - 30, sx0 + i * sl + sl * 0.55, y - 30, o({ strokeWidth: 3, roughness: 0.8 })), [a, a + 0.05]); }
    T(rc.circle(mid, y - 30, 46, o({ fill: pal.accent, fillStyle: "solid", stroke: pal.accent })), [0.75, 0.9]);
    textBottom = y - 50;
  } else if (D === "question") {
    doodle(svg, g, "question", c.w - m - 230, m + 50, 180, { style: c.style, seed, t0: t0 + 0.3 * d, d: 0.6 * d });
    textX = m + (W - 200) / 2; textW = W - 360; textBottom = c.h - m - 90;
  } else if (D === "pothi") {
    const s = Math.min(620, W * 0.5);
    doodle(svg, g, D, c.w / 2 - s / 2, m + 40 - 0.36 * s, s, { style: c.style, seed, t0: t0 + 0.25 * d, d: 0.6 * d });
    textTop = m + 40 + 0.5 * s;
  } else if (D !== "none") {
    const s = Math.min(c.dsize || 320, H * 0.55);
    doodle(svg, g, D, c.w / 2 - s / 2, m + 50, s, { style: c.style, seed, t0: t0 + 0.25 * d, d: 0.6 * d });
    textTop = m + 60 + s;
  }
  const size = c.size || (note ? 112 : 104);
  const font = `700 ${size}px Kalam`;
  const lines = wrapBalanced(c.text, font, textW);
  const lh = size * 1.12, cy = (textTop + textBottom) / 2;
  const defs = svg.querySelector("defs") || el("defs", {}, svg);
  const total = lines.reduce((a, l) => a + l.w, 0);
  let acc = 0;
  lines.forEach((l, i) => {
    const y = cy - lines.length * lh / 2 + lh * (i + 0.78);
    const id = `c${c.id}_${variant}_${i}`;
    const cp = el("clipPath", { id }, defs);
    const r = el("rect", { x: textX - l.w / 2 - 20, y: y - size, height: size * 1.5, width: 0 }, cp);
    r.dataset.kind = "reveal"; r.dataset.full = l.w + 40;
    r.dataset.a = t0 + d * (0.35 + 0.6 * (acc / total)); r.dataset.b = t0 + d * (0.35 + 0.6 * ((acc + l.w) / total));
    acc += l.w;
    const tEl = el("text", { x: textX, y, "text-anchor": "middle", "font-family": "Kalam", "font-weight": 700, "font-size": size, fill: pal.ink, "clip-path": `url(#${id})` }, g);
    tEl.textContent = l.s;
  });
  return g;
}

function prepare(svg) {
  svg.querySelectorAll('path[data-kind="stroke"]').forEach(p => {
    if (p.dataset.len) return;
    const L = p.getTotalLength();
    p.dataset.len = L; p.style.strokeDasharray = `${L} ${L}`;
  });
}
function seekAll(svg, t) {
  svg.querySelectorAll("[data-kind]").forEach(e => {
    const p = span(t, +e.dataset.a, +e.dataset.b), k = e.dataset.kind;
    if (k === "stroke") { const L = +e.dataset.len; e.style.strokeDashoffset = L * (1 - p); e.style.opacity = p > 0 ? 1 : 0; }
    else if (k === "fill" || k === "fade") e.style.opacity = p;
    else if (k === "reveal") e.setAttribute("width", +e.dataset.full * p);
  });
}
window.Studio = { NS, PALETTES, ease, span, el, card, doodle, writeText, prepare, seekAll, measure };
})();
