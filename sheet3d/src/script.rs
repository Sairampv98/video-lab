//! Write the engine scripts: Sculpta for characters, sculta for props.

use crate::img::{bleed, Img, Mask};
use crate::prep::{Kind, Views};
use crate::skel::Chain;
use crate::trace;
use std::fmt::Write as _;

fn f(x: f64) -> String {
    let s = format!("{x:.4}");
    let s = s.trim_end_matches('0').trim_end_matches('.').to_string();
    if s == "-0" || s.is_empty() {
        "0".into()
    } else {
        s
    }
}

pub fn mean_color(v: &Views) -> [f64; 3] {
    let c = v.front.as_ref().unwrap_or(&v.left);
    let (mut s, mut n) = ([0.0; 3], 0.0);
    for i in 0..c.mask.m.len() {
        if c.mask.m[i] {
            for k in 0..3 {
                s[k] += c.img.px[i][k] as f64 / 255.0;
            }
            n += 1.0;
        }
    }
    if n == 0.0 {
        return [0.7; 3];
    }
    [s[0] / n, s[1] / n, s[2] / n]
}

type P3 = [f64; 3];
fn add(a: P3, b: P3) -> P3 {
    [a[0] + b[0], a[1] + b[1], a[2] + b[2]]
}
fn sub(a: P3, b: P3) -> P3 {
    [a[0] - b[0], a[1] - b[1], a[2] - b[2]]
}
fn scale(a: P3, k: f64) -> P3 {
    [a[0] * k, a[1] * k, a[2] * k]
}
fn dot(a: P3, b: P3) -> f64 {
    a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
}
fn unit(a: P3) -> P3 {
    scale(a, 1.0 / dot(a, a).sqrt().max(1e-12))
}
fn p3(a: P3) -> String {
    format!("({}, {}, {})", f(a[0]), f(a[1]), f(a[2]))
}
fn p4(a: P3, r: f64) -> String {
    format!("({}, {}, {}, {})", f(a[0]), f(a[1]), f(a[2]), f(r))
}

struct Hand {
    wrist: P3,
    /// the arm's middle line from the wrist up
    up: Vec<P3>,
    tip: P3,
    side: &'static str,
    parent: String,
    /// forearm radius measured in the front picture
    r_arm: f64,
    /// the same at the wrist itself
    r_wrist: f64,
    /// the hand's middle line in the front picture, from the wrist to the fingertips (empty: not seen)
    line: Vec<P3>,
}

/// Is a model point (y, z) inside the front outline?
fn front_in(v: &Views, y: f64, z: f64) -> Option<bool> {
    let c = v.front.as_ref()?;
    let (w, h) = (v.size[1], v.size[2]);
    let u = ((y / w + 0.5) * c.mask.w as f64).floor() as i64;
    let r = ((1.0 - z / h) * c.mask.h as f64).floor() as i64;
    Some(c.mask.at(u, r))
}

/// From `tip`, go on away from `el` while the front outline lasts (at most 0.08 of the height).
fn reach_end(v: &Views, el: P3, tip: P3, h: f64) -> P3 {
    let dir = unit([0.0, tip[1] - el[1], tip[2] - el[2]]);
    let step = 0.002 * h;
    let mut last = tip;
    for k in 1..=40 {
        let q = add(tip, scale(dir, step * k as f64));
        if front_in(v, q[1], q[2]) != Some(true) {
            break;
        }
        last = q;
    }
    last
}

/// The forearm's radius: half its width across, in the front picture, a third of the way from
/// the wrist to the elbow. Where the arm touches the body on one side, the free side is used.
fn arm_radius(v: &Views, el: P3, wr: P3, h: f64) -> f64 {
    let q = add(wr, scale(sub(el, wr), 0.35));
    let along = unit([0.0, el[1] - wr[1], el[2] - wr[2]]);
    let perp = [0.0, -along[2], along[1]];
    let reach = |sgn: f64| {
        let mut d = 0.0;
        while d < 0.06 * h {
            let p = add(q, scale(perp, sgn * (d + 0.001 * h)));
            if front_in(v, p[1], p[2]) != Some(true) {
                break;
            }
            d += 0.001 * h;
        }
        d
    };
    let (a, b) = (reach(1.0), reach(-1.0));
    let r = if a >= 0.05 * h || b >= 0.05 * h { a.min(b) } else { 0.5 * (a + b) };
    r.clamp(0.008 * h, 0.04 * h)
}

/// The outline across the direction `d` at the point q in the front picture: how far it reaches to both sides, up to
/// `most`. A point just outside is moved in first (up to a third of `most`). None where there is nothing.
fn across(v: &Views, q: P3, d: P3, most: f64, h: f64) -> Option<(P3, f64, f64)> {
    let perp = [0.0, -d[2], d[1]];
    let step = 0.0005 * h;
    let is = |p: P3| front_in(v, p[1], p[2]) == Some(true);
    let q = (0..(most / 3.0 / step) as i64).flat_map(|k| [k, -k]).map(|k| add(q, scale(perp, k as f64 * step))).find(|&p| is(p))?;
    let reach = |s: f64| (1..).map(|k| k as f64 * step).take_while(|&x| x <= most && is(add(q, scale(perp, s * x)))).last().unwrap_or(0.0);
    Some((q, reach(1.0), reach(-1.0)))
}

/// The wrist's radius: half the outline's width there, the least of three places close together.
fn wrist_radius(v: &Views, wr: P3, tip: P3, r_arm: f64, h: f64) -> f64 {
    let d = unit([0.0, tip[1] - wr[1], tip[2] - wr[2]]);
    let r = [-0.01, 0.0, 0.01].iter().filter_map(|k| across(v, add(wr, scale(d, k * h)), d, 0.05 * h, h)).filter(|a| a.1.max(a.2) < 0.045 * h).map(|a| 0.5 * (a.1 + a.2)).fold(f64::INFINITY, f64::min);
    if r.is_finite() { r.clamp(0.5 * r_arm, r_arm) } else { r_arm }
}

/// The middle line of a hand in the front picture, where a hanging hand is seen on its narrow side: how far it is bent
/// and where the fingers end. Followed from the wrist in small steps; empty when it is hidden, or when it does not end at a hand's
/// length from the wrist (a hand against the body, a long glove, a held thing).
fn hand_line(v: &Views, wr: P3, tip: P3, h: f64) -> Vec<P3> {
    let step = 0.004 * h;
    let mut d = unit([0.0, tip[1] - wr[1], tip[2] - wr[2]]);
    let first = d;
    let mut line = vec![wr];
    loop {
        let last = line[line.len() - 1];
        let Some((q, a, b)) = across(v, add(last, scale(d, step)), d, 0.05 * h, h) else { break };
        if a.max(b) > 0.045 * h || line.len() > 45 {
            return Vec::new();
        }
        let mid = add(q, scale([0.0, -d[2], d[1]], 0.5 * (a - b)));
        line.push(mid);
        // the way it goes, over the last tenth of the hand's length and never far from the arm's own
        let from = line[line.len().saturating_sub(6)];
        let went = unit([0.0, mid[1] - from[1], mid[2] - from[2]]);
        d = if dot(went, first) > 0.5 { unit(add(scale(d, 0.6), scale(went, 0.4))) } else { d };
    }
    // a little smoother than the outline's pixels
    let n = line.len();
    let line: Vec<P3> = (0..n)
        .map(|i| {
            let r = i.min(n - 1 - i).min(4);
            let w = &line[i - r..=i + r];
            let m = [0, 1, 2].map(|k| w.iter().map(|q| q[k]).sum::<f64>() / w.len() as f64);
            // how far forward the hand hangs, the front picture doesn't show
            [wr[0] + (tip[0] - wr[0]) * i as f64 / (n - 1).max(1) as f64, m[1], m[2]]
        })
        .collect();
    let long = line.windows(2).map(|q| len(sub(q[1], q[0]))).sum::<f64>();
    if (0.085 * h..0.15 * h).contains(&long) { line } else { Vec::new() }
}

fn len(v: P3) -> f64 {
    dot(v, v).sqrt()
}

/// The place this far along a line, and straight on past its end.
fn along(line: &[P3], dist: f64) -> P3 {
    let mut left = dist;
    for q in line.windows(2) {
        let l = len(sub(q[1], q[0]));
        if l >= left && l > 0.0 {
            return add(q[0], scale(sub(q[1], q[0]), left / l));
        }
        left -= l;
    }
    let (z, y) = (line[line.len() - 1], line[line.len().saturating_sub(6)]);
    add(z, scale(unit(sub(z, y)), left))
}

/// The arm's depth (model x) at each point of its line. First from the side picture, where the arm's colour stands out from
/// the body (`prep::side_depth`): a reading counts when a neighbour's agrees, and three have to. Elsewhere the median of
/// the pictures taken part way round, where two read it and agree within 3% of the height. Smoothed along the arm, kept
/// within 8% of the height of the skeleton's place; points nobody reads take their nearest read neighbour's depth.
/// None when fewer than half the points are read.
fn arm_depths(v: &Views, line: &[P3], views: &[(f64, &crate::sheet::Cut, i64)], h: f64) -> Option<Vec<f64>> {
    if line.is_empty() {
        return None;
    }
    let seen: Vec<(usize, f64)> = line.iter().enumerate().filter_map(|(i, q)| crate::prep::side_depth(v, q[1], q[2]).filter(|x| (x - q[0]).abs() <= 0.08 * h).map(|x| (i, x))).collect();
    let agree = |a: &(usize, f64), b: &(usize, f64)| (a.1 - b.1).abs() <= 0.02 * h + 0.5 * (line[a.0][2] - line[b.0][2]).abs();
    let mut side: Vec<Option<f64>> = vec![None; line.len()];
    for (k, r) in seen.iter().enumerate() {
        if (k > 0 && agree(r, &seen[k - 1])) || seen.get(k + 1).map_or(false, |n| agree(r, n)) {
            side[r.0] = Some(r.1);
        }
    }
    if side.iter().flatten().count() < 3 {
        side.fill(None);
    }
    if views.len() < 2 && side.iter().all(|x| x.is_none()) {
        return None;
    }
    let mut got: Vec<Option<f64>> = line
        .iter()
        .zip(&side)
        .map(|(q, s)| {
            if s.is_some() {
                return *s;
            }
            let mut xs: Vec<f64> = views.iter().filter_map(|(d, c, sh)| crate::prep::angled_depth(v, *d, c, *sh, q[1], q[2], q[0])).collect();
            if xs.len() < 2 {
                return None;
            }
            xs.sort_by(|a, b| a.total_cmp(b));
            if xs[xs.len() - 1] - xs[0] > 0.03 * h {
                return None;
            }
            let x = xs[xs.len() / 2];
            ((x - q[0]).abs() <= 0.08 * h).then_some(x)
        })
        .collect();
    if got.iter().filter(|x| x.is_some()).count() * 2 < got.len() {
        return None;
    }
    // fill the gaps from the nearest reading
    for i in 0..got.len() {
        if got[i].is_none() {
            let near = (1..got.len()).find_map(|d| {
                let a = i.checked_sub(d).and_then(|k| got[k]);
                let b = got.get(i + d).copied().flatten();
                a.or(b)
            });
            got[i] = near;
        }
    }
    let x: Vec<f64> = got.into_iter().map(|g| g.unwrap_or(0.0)).collect();
    // a running median of five, then a running mean of three
    let n = x.len();
    let med: Vec<f64> = (0..n)
        .map(|i| {
            let mut w: Vec<f64> = x[i.saturating_sub(2)..(i + 3).min(n)].to_vec();
            w.sort_by(|a, b| a.total_cmp(b));
            w[w.len() / 2]
        })
        .collect();
    Some((0..n).map(|i| {
        let w = &med[i.saturating_sub(1)..(i + 2).min(n)];
        w.iter().sum::<f64>() / w.len() as f64
    }).collect())
}

/// A hand's frame: d from the wrist to the fingertips, b across the knuckles (front to back for a
/// hanging arm), c toward the palm (the body's middle).
struct HandFrame {
    w: P3,
    d: P3,
    b: P3,
    c: P3,
    len: f64,
}

impl HandFrame {
    fn at(&self, along: f64, across: f64, palm: f64) -> P3 {
        add(add(add(self.w, scale(self.d, along)), scale(self.b, across)), scale(self.c, palm))
    }
}

impl Hand {
    /// The place this far up the arm, on its middle line: an arm rarely runs on straight from the hand.
    fn above(&self, dist: f64) -> P3 {
        let mut left = dist;
        for q in self.up.windows(2) {
            let s = sub(q[1], q[0]);
            let l = s.iter().map(|x| x * x).sum::<f64>().sqrt();
            if l >= left && l > 0.0 {
                return add(q[0], scale(s, left / l));
            }
            left -= l;
        }
        self.up.last().copied().unwrap_or(self.wrist)
    }

    fn frame(&self) -> HandFrame {
        // the palm goes the way the hand's line goes up to the knuckles; without a line, straight to the fingertips
        let long: f64 = self.line.windows(2).map(|q| len(sub(q[1], q[0]))).sum();
        let v = if self.line.is_empty() { sub(self.tip, self.wrist) } else { sub(along(&self.line, 0.5 * long), self.wrist) };
        let len = if self.line.is_empty() { len(v).max(1e-9) } else { long };
        let d = unit(v);
        let x = [1.0, 0.0, 0.0];
        let b = unit(sub(x, scale(d, dot(x, d))));
        let inward = [0.0, -self.wrist[1].signum(), 0.0];
        let c = unit(sub(sub(inward, scale(d, dot(inward, d))), scale(b, dot(inward, b))));
        HandFrame { w: self.wrist, d, b, c, len }
    }
}

/// The hands' colour (sRGB) from the front picture: the hands themselves (so a glove keeps its colour), else the
/// forearms just above the wrists.
///
/// The front picture often shows the palm in the shade of the hand itself, so the back picture and the close-up of the
/// back of the hand are read too, and the brightest of them counts: shade only ever darkens.
fn skin_color(v: &Views, hands: &[Hand], h: f64, close_up: Option<[f64; 3]>) -> [f64; 3] {
    let len = hands.iter().map(|q| q.frame().len).sum::<f64>() / hands.len().max(1) as f64;
    brightest([hand_color(v, hands, h, (0.08 * len, 0.53 * len), 1), close_up])
        .or_else(|| hand_color(v, hands, h, (-0.045 * h, -0.005 * h), 2))
        .unwrap_or([0.95, 0.84, 0.77])
}

fn brightest<const N: usize>(cs: [Option<[f64; 3]>; N]) -> Option<[f64; 3]> {
    let lum = |c: &[f64; 3]| 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2];
    cs.into_iter().flatten().max_by(|a, b| lum(a).total_cmp(&lum(b)))
}

/// Where a picture of the arm runs over into the built hand's flat colour: on fur or skin the pictures show no edge there.
pub struct WristFade {
    /// the wrist and a place further up the arm
    pub wrist: [f64; 3],
    pub up: [f64; 3],
    /// how thick the arm is there (radius)
    pub r: f64,
    pub colour: [f64; 3],
}

/// The colours of the built wrist's three pieces: just above the wrist, just below it, and where it runs into the palm.
/// One colour for the whole hand ended in a hard edge on an arm with fur. A piece keeps the hand's own colour where the
/// pictures don't tell, and above the wrist where a sleeve ends there.
/// Also: does the arm run on without a sleeve's edge?
fn wrist_colors(v: &Views, hands: &[Hand], h: f64, skin: [f64; 3]) -> ([[f64; 3]; 3], bool) {
    let at = |a: f64, b: f64| hand_color(v, hands, h, (a * h, b * h), 1);
    let below = at(0.003, 0.028).unwrap_or(skin);
    let near = |a: [f64; 3], b: [f64; 3]| (0..3).map(|k| (a[k] - b[k]).powi(2)).sum::<f64>().sqrt() < 0.25;
    let bare = at(-0.03, -0.003).filter(|c| near(*c, below));
    let above = bare.unwrap_or(below);
    let palm = [0, 1, 2].map(|k| 0.5 * (below[k] + skin[k]));
    ([above, below, palm], bare.is_some())
}

/// The colour of the hands between two distances from the wrist (toward the fingertips; negative: up the arm), from
/// the front or the back picture, whichever shows it brighter.
fn hand_color(v: &Views, hands: &[Hand], h: f64, span: (f64, f64), r: i64) -> Option<[f64; 3]> {
    brightest([hand_color_in(v, v.front.as_ref(), 1.0, hands, h, span, r), hand_color_in(v, v.back.as_ref(), -1.0, hands, h, span, r)])
}

fn hand_color_in(v: &Views, c: Option<&crate::sheet::Cut>, right: f64, hands: &[Hand], h: f64, span: (f64, f64), r: i64) -> Option<[f64; 3]> {
    let c = c?;
    let w = v.size[1];
    let mut px: Vec<[u8; 3]> = Vec::new();
    for hd in hands {
        let fr = hd.frame();
        for k in 0..24 {
            let p = fr.at(span.0 + (span.1 - span.0) * k as f64 / 23.0, 0.0, 0.0);
            let u = ((right * p[1] / w + 0.5) * c.mask.w as f64).floor() as i64;
            let vv = ((1.0 - p[2] / h) * c.mask.h as f64).floor() as i64;
            for dy in -r..=r {
                for dx in -r..=r {
                    let (x, y) = (u + dx, vv + dy);
                    if x < 0 || y < 0 || x >= c.mask.w as i64 || y >= c.mask.h as i64 {
                        continue;
                    }
                    let i = y as usize * c.mask.w + x as usize;
                    let q = c.img.px[i];
                    // inside the outline, and not the white background bleeding in at the edge
                    if c.mask.m[i] && (q[0] as u32 + q[1] as u32 + q[2] as u32) < 735 {
                        px.push([q[0], q[1], q[2]]);
                    }
                }
            }
        }
    }
    if px.len() < 20 {
        return None;
    }
    // Outlines and shading are the darkest pixels, and a sleeve's edge can be among them: keep the middle of
    // the brightness range (relative to this skin, so dark and green skins work as well as light ones).
    px.sort_by_key(|q| q[0] as u32 * 299 + q[1] as u32 * 587 + q[2] as u32 * 114);
    let (lo, hi) = (px.len() * 35 / 100, px.len() * 95 / 100);
    let px = &px[lo..hi.max(lo + 1)];
    let mut out = [0.0; 3];
    for (k, o) in out.iter_mut().enumerate() {
        let mut ch: Vec<u8> = px.iter().map(|p| p[k]).collect();
        ch.sort_unstable();
        *o = ch[ch.len() / 2] as f64 / 255.0;
    }
    Some(out)
}

/// One hand as its own part: palm, four fingers and a thumb, each finger a chain of three bones
/// under the hand bone, which hangs from the forearm bone. Sizes follow the figure's height.
fn hand_part(hd: &Hand, h: f64, skin: [f64; 3], wrist: [[f64; 3]; 3], shape: Option<&crate::handref::HandShape>, spread: f64) -> String {
    let fr = hd.frame();
    let l = fr.len;
    let s = hd.side;
    // proportions: from the hand close-ups where given (kept within sensible bounds), else typical ones
    let hb = shape.map_or(0.021 * h, |sh| (0.5 * sh.palm_w * l).clamp(0.012 * h, 0.035 * h));
    let ht = shape.and_then(|sh| sh.thick).map_or(0.0075 * h, |t| (0.5 * t * l).clamp(0.004 * h, 0.014 * h));
    let knuckle = shape.map_or(0.47, |sh| (sh.palm - 0.05).clamp(0.35, 0.65));
    let (d, b, c) = (fr.d, fr.b, fr.c);
    let mut out: Vec<String> = Vec::new();
    // fingers and thumb join each other only with a small fillet (a wide one webs them into a
    // mitten); the group then joins the palm with the wide one
    let mut digits: Vec<String> = Vec::new();
    out.push(format!("chain([{}, {}], name=\"hand{s}\", parent=\"{}\")", p4(fr.w, ht * 0.9), p4(fr.at(0.45 * l, 0.0, 0.0), ht * 0.9), hd.parent));
    // the wrist, tapering from the forearm into the palm
    // full width past the point where the body's arm is cut off, so the cut's rim stays inside it. Further up it is slimmer
    // than the arm and follows the arm's middle: at full width its round end stood out of the arm like a tongue. It ends
    // inside the palm, at the knuckles: thicker than the palm there, it was a knob on the back of the hand
    let rw = 1.15 * hd.r_wrist;
    let spans = [(hd.above(0.03 * h), fr.w, 0.5 * hd.r_wrist, rw), (fr.w, fr.at(0.03 * h, 0.0, 0.0), rw, rw), (fr.at(0.03 * h, 0.0, 0.0), fr.at(knuckle * l, 0.0, 0.0), rw, 0.6 * ht)];
    for ((a, b, ra, rb), col) in spans.into_iter().zip(wrist) {
        let col = format!("color({}, {}, {})", f(col[0]), f(col[1]), f(col[2]));
        out.push(format!("(capsule({}, {}, {}, {}) | {col})", p3(a), p3(b), f(ra), f(rb)));
    }
    out.push(format!(
        "loft([{}, {}], [(0, {}, {}, 2.5), (0.5, {}, {}, 2.5), (1, {}, {}, 2.5)], up={}, cap=0.6)",
        p3(fr.at(-0.02 * l, 0.0, 0.0)),
        p3(fr.at(knuckle * l, 0.0, 0.0)),
        f(0.62 * hb),
        f(0.75 * ht),
        f(hb),
        f(ht),
        f(0.95 * hb),
        f(0.85 * ht),
        p3(c)
    ));
    // a finger is about as wide as a quarter of the palm: four of them side by side
    let fr_r = 0.22 * hb;
    let mut digits_spec = [("index", 0.70, 0.50, 1.0), ("middle", 0.24, 0.55, 1.0), ("ring", -0.23, 0.51, 0.95), ("pinky", -0.68, 0.40, 0.82)];
    let mut radii = [None; 4];
    if let Some(sh) = shape {
        for k in 0..4 {
            // the visible part below the web, plus the part hidden in the web, plus a little for the curl
            digits_spec[k].2 = ((sh.fingers[k] + 0.05) * 1.05).clamp(0.2, 0.75);
            radii[k] = Some((0.5 * sh.widths[k] * l).clamp(0.0015 * h, 0.008 * h));
        }
    }
    for (k, (name, off, ln, rs)) in digits_spec.into_iter().enumerate() {
        // spread fans the fingers out from the middle: a wider angle, and knuckles a little further apart
        let mut pts = vec![fr.at(knuckle * l, off * hb * 0.92 * (1.0 + 0.12 * (spread - 1.0)).max(0.8), 0.0)];
        let mut dir = unit(add(d, scale(b, off * 0.16 * spread)));
        let root = pts[0];
        let mut gone = 0.0;
        for (i, sg) in [0.42, 0.33, 0.25].iter().enumerate() {
            if !hd.line.is_empty() {
                // the picture shows how the fingers are bent: along the hand's middle line
                gone += sg * ln * l;
                let on = sub(along(&hd.line, knuckle * l + gone), along(&hd.line, knuckle * l));
                pts.push(add(add(root, on), scale(b, off * 0.16 * spread * gone)));
                continue;
            }
            let a = (12.0 + 6.0 * i as f64).to_radians();
            dir = unit(add(scale(dir, a.cos()), scale(c, a.sin())));
            let last = *pts.last().unwrap();
            pts.push(add(last, scale(dir, sg * ln * l)));
        }
        let r = radii[k].unwrap_or(fr_r * rs);
        let rad = [r, r * 0.95, r * 0.88, r * 0.78];
        let j: Vec<String> = pts.iter().zip(rad).map(|(p, r)| p4(*p, r)).collect();
        digits.push(format!("chain([{}], name=\"{name}{s}\", parent=\"hand{s}\")", j.join(", ")));
    }
    let step = |from: P3, dir: P3, len: f64| add(from, scale(unit(dir), len));
    let t0 = fr.at(0.12 * l, 0.55 * hb, 0.25 * ht);
    let t1 = step(t0, add(add(scale(d, 0.45), scale(b, 0.75)), scale(c, 0.25)), 0.16 * l);
    let t2 = step(t1, add(add(scale(d, 0.85), scale(b, 0.35)), scale(c, 0.3)), 0.16 * l);
    let t3 = step(t2, add(add(scale(d, 0.8), scale(b, 0.15)), scale(c, 0.45)), 0.12 * l);
    let tr = fr_r * 1.2;
    digits.push(format!("chain([{}, {}, {}, {}], name=\"thumb{s}\", parent=\"hand{s}\")", p4(t0, tr * 1.3), p4(t1, tr * 1.05), p4(t2, tr), p4(t3, tr * 0.85)));
    out.push(format!("blend({},\n        {},\n    )", f(0.0012 * h), digits.join(",\n        ")));
    // a bone without flesh just off the palm, where a held prop goes (sheet3d attach --bone grip_l)
    let grip = fr.at(0.3 * l, 0.0, 1.8 * ht);
    let grip_tail = add(grip, scale(c, 0.02 * h));
    let grip_line = format!("bone(\"grip{s}\", {}, {}, parent=\"hand{s}\")\n", p3(grip), p3(grip_tail));
    grip_line + &format!(
        "\nhand{s} = blend({},\n    {},\n)\n  | mesh(voxel={})\n  | mat(\"skin{s}\", color=({}, {}, {}), roughness=0.75)\n",
        f(0.006 * h),
        out.join(",\n    "),
        f(0.001 * h),
        f(skin[0]),
        f(skin[1]),
        f(skin[2])
    )
}

/// Where the face is in the front picture: the skin run down the centre line below the hair, its
/// chin (where the skin narrows into the neck) and the eye line (the row with the most non-skin
/// inside the face: eyes, lashes). Returns (eye z, eye y offset, chin z) in model units.
fn find_face(v: &Views) -> Option<(f64, f64, f64)> {
    // the strict skin test first (bright skin, and fur such as a lion's, which the loose one would take for skin all
    // over); the loose one only when that finds no face (skin in shade, a stubbled face)
    find_face_with(v, false).or_else(|| find_face_with(v, true))
}

fn find_face_with(v: &Views, loose: bool) -> Option<(f64, f64, f64)> {
    let c = v.front.as_ref()?;
    let (w, h) = (v.size[1], v.size[2]);
    let (mw, mh) = (c.mask.w, c.mask.h);
    let skin = |x: usize, y: usize| -> bool {
        if !c.mask.m[y * mw + x] {
            return false;
        }
        let [r, g, b] = c.img.get(x * c.img.w / mw, y * c.img.h / mh);
        let (r, g, b) = (r as i32, g as i32, b as i32);
        if loose {
            // skin in shade too (a stubbled or shaded face reads darker): warm, red above green above blue
            r > 95 && r > g + 8 && g >= b && r - b < 120 && r - b > 15
        } else {
            r > 150 && r > g + 8 && g > b && r - b < 110 && r - b > 15
        }
    };
    let z_of = |j: usize| h * (1.0 - (j as f64 + 0.5) / mh as f64);
    let y_of = |i: f64| w * ((i + 0.5) / mw as f64 - 0.5);
    let ic = mw / 2;
    let half = ((0.012 * h / w) * mw as f64).max(2.0) as usize;
    let top = mh / 4;
    // rows where the centre strip is mostly skin; the longest run is the face
    let rows: Vec<usize> = (0..top)
        .filter(|&j| {
            let n = (ic.saturating_sub(half)..=(ic + half).min(mw - 1)).filter(|&i| skin(i, j)).count();
            n as f64 > 0.6 * (2 * half + 1) as f64
        })
        .collect();
    let mut best: (usize, usize) = (0, 0);
    let mut start = *rows.first()?;
    for k in 1..=rows.len() {
        // rows broken by a beard, a shadow or lines drawn on the face are stepped over (up to 3% of the picture)
        if k == rows.len() || rows[k] > rows[k - 1] + 2 + if loose { mh / 33 } else { 0 } {
            if rows[k - 1] - start > best.1.saturating_sub(best.0) || best == (0, 0) {
                best = (start, rows[k - 1]);
            }
            if k < rows.len() {
                start = rows[k];
            }
        }
    }
    let (fa, fb) = best;
    if fb < fa + 10 {
        return None;
    }
    let span = |j: usize| -> (usize, usize) {
        // grow outwards over skin, stepping over gaps of up to 4 pixels (lines drawn on the face)
        let (mut a, mut b) = (ic, ic);
        let gap = if loose { (mw / 60).max(5) } else { 5 };
        while a > 0 && (a.saturating_sub(gap)..a).any(|k| skin(k, j)) {
            a -= 1;
        }
        while b + 1 < mw && (b + 1..=(b + gap).min(mw - 1)).any(|k| skin(k, j)) {
            b += 1;
        }
        (a, b)
    };
    let spans: Vec<(usize, usize)> = (fa..=fb).map(span).collect();
    // widths, with a median over five rows (eyes, brows and a beard break single rows)
    let raw: Vec<usize> = spans.iter().map(|(a, b)| b - a).collect();
    let wid: Vec<usize> = if !loose {
        raw.clone()
    } else {
        (0..raw.len())
        .map(|k| {
            let mut w: Vec<usize> = raw[k.saturating_sub(2)..(k + 3).min(raw.len())].to_vec();
            w.sort();
            w[w.len() / 2]
        })
        .collect()
    };
    let wmax = *wid.iter().max()?;
    let jmax = wid.iter().position(|&x| x == wmax)?;
    // the chin: where the skin narrows under half the face, or else where it is narrowest before it widens again
    // into the shoulders (a neck as wide as half the face)
    let chin = match (jmax..wid.len()).find(|&k| (wid[k] as f64) < 0.5 * wmax as f64) {
        Some(k) => fa + k,
        None if !loose => fb,
        None => {
            let mut kmin = jmax;
            for k in jmax..wid.len() {
                if wid[k] < wid[kmin] {
                    kmin = k;
                } else if wid[k] as f64 > wid[kmin] as f64 * 1.15 {
                    break;
                }
            }
            if (wid[kmin] as f64) < 0.8 * wmax as f64 { fa + kmin } else { fb }
        }
    };
    if chin < fa + 8 {
        return None;
    }
    let lim = fa + (0.6 * (chin - fa) as f64) as usize;
    // the first rows below the hair are often broken by fringe strands: start a little lower
    let mut eye = (0usize, fa);
    for j in fa + (0.12 * (chin - fa) as f64) as usize..=lim {
        let (a, b) = spans[j - fa];
        let n = (a + 1..b).filter(|&i| !skin(i, j)).count();
        if n > eye.0 {
            eye = (n, j);
        }
    }
    let je = eye.1;
    let (a, b) = spans[je - fa];
    let mid = (a + b) as f64 / 2.0;
    let holes: Vec<f64> = (a..=b).filter(|&i| !skin(i, je)).map(|i| i as f64).collect();
    let med = |v: Vec<f64>| -> Option<f64> {
        let mut v = v;
        if v.is_empty() {
            return None;
        }
        v.sort_by(|x, y| x.total_cmp(y));
        Some(v[v.len() / 2])
    };
    let l = med(holes.iter().cloned().filter(|&i| i < mid).collect())?;
    let r = med(holes.iter().cloned().filter(|&i| i >= mid).collect())?;
    let ye = 0.5 * (y_of(r) - y_of(l));
    let (ze, mut zc) = (z_of(je), z_of(chin));
    // the chin is rarely further below the eyes than 1.3 times the top of the head is above them (a neck as wide as
    // the face can pull the found chin down onto it)
    if loose {
        if let Some(top) = top_of(v) {
            zc = zc.max(ze - 1.3 * (top - ze));
        }
    }
    // sanity: eyes apart by a fifth to two thirds of the face width, above the chin
    let fw = w * wmax as f64 / mw as f64;
    if !(ye > 0.1 * fw && ye < 0.34 * fw && ze > zc) {
        return None;
    }
    Some((ze, ye, zc))
}

/// The front of the body at (y, z): an ellipse between the front and side outlines, as the hull makes it.
fn front_x(v: &Views, y: f64, z: f64) -> Option<f64> {
    let [l, w, h] = v.size;
    let row = |m: &crate::img::Mask| -> Option<(usize, usize)> {
        let j = (((1.0 - z / h) * m.h as f64) as usize).min(m.h - 1);
        let cols: Vec<usize> = (0..m.w).filter(|&i| m.m[j * m.w + i]).collect();
        Some((*cols.first()?, *cols.last()?))
    };
    let s = &v.left.mask;
    let (u0, u1) = row(s)?;
    let xf = l * (0.5 - (u0 as f64 + 0.5) / s.w as f64);
    let xb = l * (0.5 - (u1 as f64 + 0.5) / s.w as f64);
    let fm = &v.front.as_ref()?.mask;
    let (a0, a1) = row(fm)?;
    let ya = w * ((a0 as f64 + 0.5) / fm.w as f64 - 0.5);
    let yb = w * ((a1 as f64 + 0.5) / fm.w as f64 - 0.5);
    let (x0, a, y0, b) = ((xf + xb) / 2.0, (xf - xb) / 2.0, (ya + yb) / 2.0, ((yb - ya) / 2.0).max(1e-6));
    let t = ((y - y0) / b).abs().min(0.99);
    Some(x0 + a * (1.0 - t * t).sqrt())
}

/// A light face relief: the outlines can't show shapes that face the camera, so the eye sockets
/// are pressed in a little and a nose ridge runs down from between the eyes, placed from the eyes
/// and chin found in the front picture. Strokes, so they can be edited or deleted in the script.
fn face_strokes(v: &Views, ridge: bool) -> Option<String> {
    let (ze, s, zc) = find_face(v)?;
    let zn = ze - 0.5 * (ze - zc);
    let mut out = String::from("  # face relief, placed from the eyes and chin in the front picture (delete these lines to leave the face flat)\n");
    for sy in [1.0, -1.0] {
        let z = ze + 0.15 * s;
        let x = front_x(v, sy * s, z)?;
        let _ = writeln!(out, "  | deflate(({}, {}, {}), {}, {})", f(x), f(sy * s), f(z), f(0.8 * s), f(0.16 * s));
    }
    if !ridge {
        // the face template has added the nose already
        return Some(out);
    }
    let za = ze - 0.15 * s;
    let _ = writeln!(out, "  | ridge([({}, 0, {}), ({}, 0, {})], {}, {})", f(front_x(v, 0.0, za)?), f(za), f(front_x(v, 0.0, zn)?), f(zn), f(0.22 * s), f(0.10 * s));
    Some(out)
}

pub struct CharOpts {
    pub resolution: f64,
    pub round: f64,
    /// rounding of the body's sections, as a fraction of local thickness (0 = boxy hull)
    pub oval: f64,
    /// superellipse exponent for cross-sections (0 = off, 2 = ellipse)
    pub section: f64,
    /// section exponents by height (share, front half, back half); empty = `section` everywhere
    pub section_rows: Vec<(f64, f64, f64)>,
    /// weight a colour view keeps where another body part is in its way (0 = skip it)
    pub hidden: f64,
    /// blur of the outlines, in mask pixels
    pub soften: f64,
    pub power: f64,
    /// how far inside a view's outline its colours are fully trusted (model units)
    pub edge: f64,
    /// standing figures: arms get round cross-sections from the front view, wrist this far up
    /// from the fingertips (model units; 0 = off)
    pub wrist: f64,
    /// bake a picture texture (sharp faces and prints) instead of only vertex colours
    pub texture: bool,
    /// standing figures: replace the hull's hands with built hands that have fingers and finger bones
    pub hands: bool,
    /// proportions read from hand close-ups, if given
    pub hand_shape: Option<crate::handref::HandShape>,
    /// angled pictures that disagree with the straight ones: they colour the model but do not shape it
    pub colour_only: Vec<String>,
    /// how far apart the built fingers fan (1 = the usual, about 9 degrees for the outer ones)
    pub finger_spread: f64,
    /// a nose found in the side outline: the hull uses left_hull_mask.png (without it) and the nose is added back
    pub nose: Option<crate::face::Nose>,
    /// a short round tail found in the side outline: taken out of left_hull_mask.png and added back as a ball
    pub puff: Option<crate::tail::Puff>,
    /// a tail that hangs behind the legs: its part above the gap, taken out of left_hull_mask.png and added back as a tube
    pub hanging: Option<crate::tail::Hanging>,
    /// a four-legged character's outline from above, worked out from the other pictures (top_hull_mask.png)
    pub top_hull: bool,
    /// shapes cut out of the hull: the arms' outline carried through the depth of a long body
    pub cuts: Vec<String>,
    /// the hull uses left_hull_mask.png for the side outline (without the nose, or at the front mask's scale)
    pub left_hull: bool,
    /// a four-legged character's body as a round barrel the hull is kept inside, and the rounding of the cut
    pub barrel: Option<(String, f64)>,
    /// wings as a hull of their own (wing_front_mask.png, wing_top_mask.png), blended into the body over this distance
    pub wings: Option<(f64, bool)>,
    /// the hull takes all three outlines from *_hull_mask.png (a body without legs: one scale, thin fins widened)
    pub own_masks: bool,
    /// the hair is a piece of its own (skull.rs): the body takes *_face_mask.png, the hair hair_*_mask.png and its own pictures
    pub hair: bool,
}

pub fn sculpta(v: &Views, views: &[&str], angled: &[(String, f64)], chains: &[Chain], o: &CharOpts, source: &str) -> (String, Vec<WristFade>) {
    let mut fades = Vec::new();
    let [l, w, h] = v.size;
    let mut s = String::new();
    let _ = writeln!(s, "# Made by sheet3d from {source}. Metres, Z up, +X is the front, +Y the model's left.");
    let _ = writeln!(s, "# Body = visual hull of the view silhouettes, with elliptical cross-sections (section=, oval=); colours projected from the view pictures.");
    let _ = writeln!(s, "# Kind: {}. Edit freely: add strokes (inflate, crease, ...) after the hull, or move bones.", v.kind.name());
    let _ = writeln!(s, "units(\"m\")");
    let _ = writeln!(s, "resolution({})", f(o.resolution));
    let _ = writeln!(s, "L = {}\nW = {}\nH = {}", f(l), f(w), f(h));
    let mut hull_views = Vec::new();
    for name in ["front", "left", "top"] {
        if name == "top" && (!v.top_shape_ok || o.own_masks) {
            continue;
        }
        if views.contains(&name) {
            if name == "left" && o.left_hull {
                hull_views.push("left=\"left_hull_mask.png\"".into());
            } else if name == "front" && (o.wings.is_some() || o.own_masks || o.hanging.is_some()) {
                hull_views.push("front=\"front_hull_mask.png\"".into());
            } else {
                hull_views.push(format!("{name}=\"{name}_mask.png\""));
            }
        }
    }
    if o.top_hull {
        hull_views.push("top=\"top_hull_mask.png\"".into());
    }
    if !views.contains(&"front") && views.contains(&"back") {
        hull_views.push("back=\"back_mask.png\"".into());
    }
    let shaping: Vec<&(String, f64)> = angled.iter().filter(|(n, _)| !o.colour_only.contains(n)).collect();
    if !shaping.is_empty() {
        // Pictures taken part way round: angle in degrees, 0 = front, 90 = the model's left.
        let l: Vec<String> = shaping.iter().map(|(n, d)| format!("(\"{n}_mask.png\", {})", f(*d))).collect();
        hull_views.push(format!("angled=[{}]", l.join(", ")));
    }
    let mut limbs = Vec::new();
    // the elbows moved to the arm's middle (the bones follow, so their flesh stays inside the arm)
    let depth_views: Vec<(f64, &crate::sheet::Cut, i64)> = v.angled.iter().map(|(d, c)| (*d, c, crate::prep::angled_agreement(v, *d, c).1)).collect();
    let mut elbows: Vec<(String, P3, f64, f64)> = Vec::new();
    let mut hands: Vec<Hand> = Vec::new();
    let mut slim = false;
    if o.wrist > 0.0 {
        // Arms: shoulder, elbow, wrist, fingertip. Pictures taken at an angle rarely hold the
        // arms the same way as the front view, so the arms are shaped from the front view alone.
        for c in chains.iter().filter(|c| c.name == "arm_l" || c.name == "arm_r") {
            if c.joints.len() < 3 {
                continue;
            }
            let p = |j: &[f64; 4]| [j[0], j[1], j[2]];
            let (sh, el, tip0) = (p(&c.joints[0]), p(&c.joints[c.joints.len() - 2]), p(&c.joints[c.joints.len() - 1]));
            // the skeleton keeps its joints inside the outline, so the last one can stop short of
            // the fingertips: carry it on to where the front outline ends
            let tip = reach_end(v, el, tip0, h);
            let d = [el[0] - tip[0], el[1] - tip[1], el[2] - tip[2]];
            let len = (d[0] * d[0] + d[1] * d[1] + d[2] * d[2]).sqrt().max(1e-9);
            let t = (o.wrist / len).min(0.75);
            let wr0 = [tip[0] + d[0] * t, tip[1] + d[1] * t, tip[2] + d[2] * t];
            let pt = |q: [f64; 3]| format!("({}, {}, {})", f(q[0]), f(q[1]), f(q[2]));
            // The limb's round sections are centred on these points, row by row, and a row whose point lies outside the
            // arm gets none (the angled pictures then cut it thin). So the line follows the arm's middle in the front
            // picture: the wrist is moved there, and points every 2% of the height are put in between.
            let mid = |q: [f64; 3]| -> [f64; 3] {
                // each arm in its own place in the picture (the skeleton's right arm is a copy of the left)
                match v.front.as_ref().and_then(|c| crate::skel::arm_mid(&c.mask, v.size[1], h, q[1], q[2], 0.03 * h)) {
                    Some(y) => [q[0], y, q[2]],
                    None => q,
                }
            };
            let mut wr = mid(wr0);
            let mut el_mid = mid(el);
            let mut tip = tip;
            let mut end_x = tip0[0];
            let mut top_x = sh[0];
            let mut line = vec![sh];
            for (a, b) in [(sh, el_mid), (el_mid, wr)] {
                let n = (((a[2] - b[2]).abs() / (0.02 * h)).ceil() as usize).clamp(1, 40);
                for k in 1..=n {
                    let q = [a[0] + (b[0] - a[0]) * k as f64 / n as f64, a[1] + (b[1] - a[1]) * k as f64 / n as f64, a[2] + (b[2] - a[2]) * k as f64 / n as f64];
                    line.push(if k == n && b == wr { wr } else { mid(q) });
                }
            }
            line.push(tip);
            // How far forward the arm hangs: the side outline can't tell (the arm lies over the body there), and the
            // skeleton puts it at the body's middle. The side picture's colours and the pictures taken part way round
            // can, and the line takes their depth (the CC0 walker's arms hung 5 to 8 cm behind where they were put).
            if let Some(depths) = arm_depths(v, &line[1..], &depth_views, h) {
                for (q, x) in line[1..].iter_mut().zip(depths) {
                    q[0] = x;
                }
                let n = line.len();
                let at = |p: P3, line: &[P3]| line.iter().min_by(|a, b| (a[2] - p[2]).abs().total_cmp(&(b[2] - p[2]).abs())).map_or(p[0], |q| q[0]);
                el_mid[0] = at(el_mid, &line);
                end_x = at(tip0, &line);
                top_x = line[1][0];
                wr[0] = line[n - 2][0];
                tip[0] = line[n - 1][0];
            }
            elbows.push((c.name.clone(), el_mid, end_x, top_x));
            let up: Vec<P3> = line[..line.len() - 1].iter().rev().copied().collect();
            let line: Vec<String> = line.iter().map(|q| pt(*q)).collect();
            limbs.push(format!("[{}]", line.join(", ")));
            if o.hands {
                let side = if c.name.ends_with("_l") { "_l" } else { "_r" };
                // measured as before the wrist was moved to the arm's middle, so the same characters get built hands
                // and from the middle of the whole arm, hand included, where the elbow was put at that time
                let r_arm = arm_radius(v, [0, 1, 2].map(|k| 0.5 * (sh[k] + tip0[k])), wr0, h);
                // only slim, human-like arms get built hands: chunky cartoon arms (mitten hands,
                // paws) keep the hand shape the pictures give
                slim |= r_arm <= 0.02 * h || (o.hand_shape.is_some() && r_arm <= 0.04 * h);
                let line = hand_line(v, wr, tip, h);
                hands.push(Hand { wrist: wr, up, tip, side, parent: format!("arm_{}{}", c.joints.len() - 1, side), r_arm, r_wrist: wrist_radius(v, wr, tip, r_arm, h), line });
            }
        }
        // both or none: one arm a hair over the limit left a police officer with one built hand
        if !slim {
            hands.clear();
        }
    }
    let mut limbs = if limbs.is_empty() { String::new() } else { format!(", limbs=[{}]", limbs.join(", ")) };
    // generated angled views rarely agree on where the feet stand: let them shape only the part
    // above the knees, or they cut thin strips off the legs
    if v.kind == Kind::Biped && hull_views.iter().any(|x| x.starts_with("angled=")) {
        limbs.push_str(", angled_above=0.35");
    }
    // between the legs and the neck, a fold or a pocket a few rows tall in one picture, or the place where an arm stops
    // covering the waist, may not become a level step across the body
    if v.kind == Kind::Biped && o.section > 0.0 {
        if let Some((a, b)) = crate::skel::trunk(v, chains) {
            if a > 0.0 && b < 1.0 && b - a > 0.1 {
                limbs.push_str(&format!(", trunk=({}, {})", f(a), f(b)));
            }
        }
    }
    // sections fitted from the 45 degree pictures (front and back halves, trunk and shoulders): see build.rs
    if o.section > 0.0 && !o.section_rows.is_empty() {
        let rows: Vec<String> = o.section_rows.iter().map(|&(t, a, b)| format!("({}, {}, {})", f(t), f(a), f(b))).collect();
        limbs.push_str(&format!(", section_rows=[{}]", rows.join(", ")));
    }
    let mut keep = String::new();
    if let Some((shape, k)) = &o.barrel {
        let _ = writeln!(s, "\n# The body is round in section: the hull is kept inside this barrel (and the boxes that let the legs, neck, head");
        let _ = writeln!(s, "# and tail through). Take \"| keep(barrel, ...)\" away to get the plain hull back.");
        let _ = writeln!(s, "barrel = {shape}");
        keep = format!(" | keep(barrel, k={})", f(*k));
    }
    for c in &o.cuts {
        keep.push_str(&format!(" | carve({c}, k={})", f(0.01 * h)));
    }
    let sides = hull_views.join(", ");
    let hull = |views: &str| format!("hull(size=(L, W, H), {views}, round={}{}, oval={}, soften={}{limbs}){keep}", f(o.round), if o.section > 0.0 { format!(", section={}", f(o.section)) } else { String::new() }, f(o.oval), f(o.soften));
    // the same hull with other front and side outlines (the first two in the list)
    let with = |kind: &str| std::iter::once(format!("front=\"front_{kind}_mask.png\", left=\"left_{kind}_mask.png\"")).chain(hull_views.iter().filter(|x: &&String| !x.starts_with("front=") && !x.starts_with("left=")).cloned()).collect::<Vec<_>>().join(", ");
    if o.hair {
        let _ = writeln!(s, "\n# Head and hair: _outer is the outline the pictures show, _skull the body without the hair, _cap the skull a little larger");
        let _ = writeln!(s, "# (the hair is nowhere thinner), _hair_zone where the pictures show hair.");
        let _ = writeln!(s, "_outer = {}\n_skull = {}\n_cap = {}", hull(&sides), hull(&with("face")), hull(&with("cap")));
        let _ = writeln!(s, "_hair_zone = hull(size=(L, W, H), front=\"hair_front_mask.png\", left=\"hair_left_mask.png\", section=12, round=0.001, soften=1)");
    }
    let _ = writeln!(s, "\nbody = blend(0,");
    let _ = writeln!(s, "    {},", if o.hair { "_skull".into() } else { hull(&sides) });
    for c in chains.iter().filter(|c| !c.name.starts_with("toe_")) {
        // A straight line from the shoulder to the fingertips runs along the lower edge of an arm in an A pose; the elbow's
        // flesh then stood out under the arm as a thin rod. It goes to the arm's middle, as the limb line above does.
        let mut joints = c.joints.clone();
        // The bone's end takes the arm's depth too: left at the body's middle, it stood out of the forearm like a thumb.
        // The shoulder too: the arm hangs from it, a little behind the body's middle.
        if let Some((.., top_x)) = elbows.iter().find(|(n, ..)| n.strip_prefix("arm") == c.name.strip_prefix("clavicle")) {
            joints.last_mut().unwrap()[0] = *top_x;
        }
        if let Some((_, e, end_x, top_x)) = elbows.iter().find(|(n, ..)| *n == c.name) {
            joints[0][0] = *top_x;
            let k = joints.len() - 2;
            joints[k] = [e[0], e[1], e[2], joints[k][3]];
            joints[k + 1][0] = *end_x;
        }
        let pts: Vec<String> = joints.iter().map(|j| format!("({}, {}, {}, {})", f(j[0]), f(j[1]), f(j[2]), f(j[3]))).collect();
        let par = c.parent.as_ref().map(|p| format!(", parent=\"{p}\"")).unwrap_or_default();
        let own = if wing(c) { ", bones=0" } else { "" };
        let _ = writeln!(s, "    chain([{}], name=\"{}\"{}{own}),", pts.join(", "), c.name, par);
    }
    let mc = mean_color(v);
    let _ = writeln!(s, ")");
    if let Some((k, tilted)) = o.wings {
        let _ = writeln!(s, "  | add(hull(size=(L, W, H), front=\"wing_front_mask.png\", top=\"wing_top_mask.png\"{}, round=0, soften=1), k={})  # the wings", if tilted { ", left=\"left_mask.png\"" } else { "" }, f(k));
    }
    // where outlines cross, the hull can leave specks beside the hands, horns or legs: anything under 1% of the body goes.
    // Where the hands are replaced, what is left of the old ones can be larger, up to about a hand's 4%
    let _ = writeln!(s, "  | mesh(crumbs={})", if hands.is_empty() { "0.01" } else { "0.04" });
    let _ = writeln!(s, "  | mat(\"body\", color=({}, {}, {}), roughness=0.75)", f(mc[0]), f(mc[1]), f(mc[2]));
    if let Some(n) = &o.nose {
        s.push_str(&crate::face::nose_strokes(n, &f));
    }
    if let Some(p) = &o.puff {
        s.push_str(&crate::tail::puff_strokes(p, &f));
    }
    if let Some(t) = &o.hanging {
        s.push_str(&crate::tail::hanging_strokes(t, &f));
    }
    if v.kind == Kind::Biped {
        if let Some(face) = face_strokes(v, o.nose.is_none()) {
            s.push_str(&face);
        }
    }
    // Hands: the pictures are far too small to shape fingers from, so the hull's hand is cut away
    // and a hand with real fingers (and finger bones) is built in its place. A smooth round wrist
    // is added to the body first, so the arm ends cleanly where the new hand starts. It is a little
    // thinner than the arm and joined over a short way: as thick as the arm, it swelled the forearm.
    for hd in &hands {
        let fr = hd.frame();
        let _ = writeln!(s, "  | add(capsule({}, {}, {}, {}), k={})", p3(hd.above(0.05 * h)), p3(fr.at(0.0125 * h, 0.0, 0.0)), f(0.7 * hd.r_arm), f(0.61 * hd.r_arm), f(0.0025 * h));
    }
    if v.kind == Kind::Biped {
        if let Some(cut) = coat_gap(v) {
            s.push_str(&cut);
        }
    }
    let mut paint: Vec<String> = views.iter().map(|n| format!("{n}=\"{n}.png\", {n}_mask=\"{n}_mask.png\"")).collect();
    if !angled.is_empty() {
        let l: Vec<String> = angled.iter().map(|(n, d)| format!("(\"{n}.png\", \"{n}_mask.png\", {})", f(*d))).collect();
        paint.push(format!("angled=[{}]", l.join(", ")));
    }
    // a standing figure's face (from a little above the neck's base) is painted from the front
    // picture alone, where it faces forward
    let face = match (v.kind, chains.iter().find(|c| c.name == "neck"), chains.iter().find(|c| c.name == "head")) {
        (Kind::Biped, Some(_), Some(hd)) if hd.joints.len() >= 2 && v.front.is_some() => {
            // measured from the neck's base to the middle of the head, as before the head bone moved down to the chin
            let a = hd.joints[0][2] - 0.02 * v.size[2];
            let b = 0.5 * (hd.joints[0][2] + hd.joints[hd.joints.len() - 1][2]) + 0.01 * v.size[2];
            let mut z = a + 0.2 * (b - a);
            // the chin found in the front picture, when it hangs lower (a mane or a beard hides
            // the neck, so the skeleton's neck sits high): paint the whole face from the front
            // a head is rarely longer than 16% of the height: start the face no higher than that
            // below the top (the face finder needs two eyes, so a cyclops falls back to this)
            if let Some(top) = top_of(v) {
                z = z.min(top - 0.16 * v.size[2]);
            }
            if let Some((ze, _, zc)) = find_face(v) {
                // the chin is about as far below the eyes as the top of the head is above them;
                // a muzzle or a beard can make the found chin too high, so go a little further
                let top = top_of(v).unwrap_or(v.size[2]);
                z = z.min(zc - 0.02 * v.size[2]).min(ze - 1.6 * (top - ze).max(0.0));
            }
            format!(", face={}", f(z))
        }
        _ => String::new(),
    };
    let _ = writeln!(s, "  | paint_views(size=(L, W, H), {}, power={}, edge={}{}{}{})", paint.join(", "), f(o.power), f(o.edge), if o.hidden > 0.0 { format!(", hidden={}", f(o.hidden)) } else { String::new() }, if o.texture { ", texture=1" } else { "" }, face);
    // the hair is written after the hands; its pictures hold nothing but hair, and the rule for faces does not count
    let hair = o.hair.then(|| {
        let own = paint.join(", ").replace(".png\"", "\u{1}").split('\u{1}').map(|x| match x.rfind('"') {
            Some(q) if !x[q + 1..].ends_with("_mask") => format!("{}\"hair_{}", &x[..q], &x[q + 1..]),
            _ => x.to_string(),
        }).collect::<Vec<_>>().join(".png\"");
        let c = mean_color(v);
        format!("\nhair = blend(0, _outer, _cap)\n  | keep(_hair_zone, k=0)\n  | carve(_skull, k=0)\n  | mesh(voxel={}, crumbs=0.03)\n  | mat(\"hair\", color=({}, {}, {}), roughness=0.6)\n  | paint_views(size=(L, W, H), {own}, power={}, edge={}{}{})\n", f(0.6 * o.resolution), f(c[0]), f(c[1]), f(c[2]), f(o.power), f(o.edge), if o.hidden > 0.0 { format!(", hidden={}", f(o.hidden)) } else { String::new() }, if o.texture { ", texture=1" } else { "" })
    });
    for hd in &hands {
        // after the colours are painted, so the side pictures still see the hand drawn over the body.
        // The hull's own hand is as deep front to back as the side pictures allow, and the side pictures see it over the
        // body, so it can be far deeper than the arm (on the sample person, 14 cm). A round cut that starts thin at the
        // wrist left that lump over the built hand. So everything past the end of the body's wrist goes, in a box that is
        // wide front to back, reaches past the fingertips and leans toward the body's middle, where a hanging hand bends.
        let fr = hd.frame();
        let far = add(hd.tip, scale(fr.d, 0.35 * fr.len));
        let across = (2.1 * hd.r_arm).max(0.02375 * h);
        let deep = (4.0 * hd.r_arm).max(0.06 * h);
        let _ = writeln!(
            s,
            "  | carve(loft([{}, {}], [(0, {}, {}, 8), (1, {}, {}, 8, {})], up={}, cap=0.1), k={})",
            p3(fr.at(0.0, 0.0, 0.0)),
            p3(far),
            f(deep),
            f(across),
            f(deep),
            f(2.0 * across),
            f(0.5 * across),
            p3(fr.c),
            f(0.004 * h)
        );
    }
    if !hands.is_empty() {
        let skin = skin_color(v, &hands, h, o.hand_shape.as_ref().map(|s| s.skin));
        let (wrist, bare) = wrist_colors(v, &hands, h, skin);
        for hd in &hands {
            if bare {
                let up = hd.above(0.06 * h);
                // the hand meets the arm where its first two colours run into each other
                let colour = [0, 1, 2].map(|k| 0.5 * (wrist[0][k] + wrist[1][k]));
                fades.push(WristFade { wrist: hd.wrist, up, r: hd.r_arm, colour });
            }
            s.push_str(&hand_part(hd, h, skin, wrist, o.hand_shape.as_ref(), o.finger_spread));
        }
    }
    if let Some(x) = hair {
        s.push_str(&x);
    }
    // Wings and fins are thin, and the engine gives a bone the reach of its own thickness: the thick spine beside them took
    // all their skin, and no clip could move them. So their bones are written apart, with a quarter of their length as
    // reach; the first one starts inside the body, and gets less there.
    for c in chains.iter().filter(|c| wing(c)) {
        let (stem, side) = c.name.split_once('_').unwrap_or((&c.name, "l"));
        for (i, q) in c.joints.windows(2).enumerate() {
            let len = (0..3).map(|k| (q[1][k] - q[0][k]).powi(2)).sum::<f64>().sqrt();
            let par = if i == 0 { c.parent.clone().unwrap_or_default() } else { format!("{stem}_{i}_{side}") };
            let p = |j: &[f64; 4]| format!("({}, {}, {})", f(j[0]), f(j[1]), f(j[2]));
            let _ = writeln!(s, "bone(\"{stem}_{}_{side}\", {}, {}, parent=\"{par}\", r={})", i + 1, p(&q[0]), p(&q[1]), f(if i == 0 { 0.1 } else { 0.25 } * len));
        }
    }
    // the toes: only a bone, with the reach of the foot's end
    for c in chains.iter().filter(|c| c.name.starts_with("toe_")) {
        let p = |j: &[f64; 4]| format!("({}, {}, {})", f(j[0]), f(j[1]), f(j[2]));
        let _ = writeln!(s, "bone(\"{}\", {}, {}, parent=\"{}\", r={})", c.name, p(&c.joints[0]), p(&c.joints[1]), c.parent.clone().unwrap_or_default(), f(c.joints[0][3]));
    }
    match v.kind {
        Kind::Quadruped => {
            if o.wings.is_some() {
                let _ = writeln!(s, "\npose(\"wings_up\", wing_1_l=(20, 0, 0), wing_2_l=(12, 0, 0), wing_1_r=(-20, 0, 0), wing_2_r=(-12, 0, 0))");
            }
            if chains.iter().any(|c| c.name == "leg_l") {
                let _ = writeln!(s, "pose(\"walk\", leg_1_l=(0, -25, 0), leg_2_l=(0, 20, 0), leg_1_r=(0, 20, 0))");
                let _ = writeln!(s, "pose(\"look\", neck_1=(0, -15, 20), neck_2=(0, -10, 10))");
                return (s, fades);
            }
            let _ = writeln!(
                s,
                "\npose(\"walk\", fleg_1_l=(0, -25, 0), fleg_2_l=(0, 20, 0), fleg_1_r=(0, 18, 0), hleg_1_l=(0, 20, 0), hleg_1_r=(0, -22, 0), hleg_2_r=(0, -20, 0), tail_1=(0, 0, 25))"
            );
            let _ = writeln!(s, "pose(\"look\", neck_1=(0, -15, 20), neck_2=(0, -10, 10))");
        }
        Kind::Legless => {
            let n = chains.iter().find(|c| c.name == "tail").map_or(0, |c| c.joints.len() - 1);
            let bend = |k: f64| (1..=n).map(|i| format!("tail_{i}=(0, 0, {})", f(k * (std::f64::consts::TAU * i as f64 / n as f64).cos()))).collect::<Vec<_>>().join(", ");
            if n > 0 {
                let _ = writeln!(s, "\npose(\"swim_left\", {})\npose(\"swim_right\", {})", bend(18.0), bend(-18.0));
            }
        }
        // written by legs.rs
        Kind::ManyLegs => {}
        Kind::Biped => {
            // from where the arms are drawn (T pose, A pose) down to 15 degrees from the body: a fixed turn, right for a T
            // pose, put the arms of an A pose inside the body
            let turn = chains.iter().find(|c| c.name == "arm_l" && c.joints.len() >= 2).map_or(65.0, |c| {
                let (a, b) = (c.joints[0], c.joints[c.joints.len() - 1]);
                ((b[1] - a[1]).atan2(a[2] - b[2]).to_degrees() - 15.0).clamp(0.0, 80.0).round()
            });
            // only the arms that have bones: crossed arms have none (cloud batch 41), and the engine warns of unknown bones
            let has = |n: &str| chains.iter().any(|c| c.name == n);
            let arms = format!(
                "{}{}",
                if has("arm_l") { format!(", arm_1_l=({}, 0, 0)", -turn) } else { String::new() },
                if has("arm_r") { format!(", arm_1_r=({turn}, 0, 0)") } else { String::new() }
            );
            if !arms.is_empty() {
                let _ = writeln!(s, "\npose(\"arms_down\"{arms})");
            }
            let _ = writeln!(s, "pose(\"walk\", leg_1_l=(0, -30, 0), leg_2_l=(0, 25, 0), leg_1_r=(0, 20, 0){arms})");
            if let Some(c) = chains.iter().find(|c| c.name == "tail") {
                // to the side: a tail that reaches back turns about the upright axis, one that hangs down about the x axis
                let (a, b) = (c.joints[0], c.joints[c.joints.len() - 1]);
                let turn = |d: f64| if a[2] - b[2] > (a[0] - b[0]).abs() { format!("({}, 0, 0)", f(d)) } else { format!("(0, 0, {})", f(d)) };
                let _ = writeln!(s, "pose(\"tail_side\", tail_1={}, tail_2={}, tail_3={})", turn(10.0), turn(15.0), turn(15.0));
            }
        }
        Kind::Prop => {}
    }
    (s, fades)
}

/// A chain of bones in a wing or a side fin.
fn wing(c: &Chain) -> bool {
    c.name.starts_with("wing_") || c.name.starts_with("fin_")
}

/// Build the 3 x 2 texture atlas (front, back, left / right, top, bottom) for sculta's project_views.
/// A missing view borrows the opposite one, mirrored.
pub fn atlas(v: &Views, tile: usize) -> Img {
    let get = |c: Option<&crate::sheet::Cut>| c.map(|c| bleed(&c.img, &c.mask, 16));
    let front = get(v.front.as_ref());
    let back = get(v.back.as_ref());
    let left = get(Some(&v.left));
    let right = get(v.right.as_ref());
    let top = get(v.top.as_ref());
    let bottom = get(v.bottom.as_ref());
    let pick = |a: &Option<Img>, b: &Option<Img>, flip: fn(&Img) -> Img| -> Img {
        match (a, b) {
            (Some(x), _) => x.clone(),
            (None, Some(y)) => flip(y),
            _ => Img::new(4, 4, [180, 180, 180]),
        }
    };
    let flipx = |i: &Img| i.flip_x();
    let flipy = |i: &Img| i.rot90(2).flip_x();
    let tiles = [
        pick(&front, &back, flipx),
        pick(&back, &front, flipx),
        pick(&left, &right, flipx),
        pick(&right, &left, flipx),
        pick(&top, &bottom, flipy),
        pick(&bottom, &top, flipy),
    ];
    let mut out = Img::new(tile * 3, tile * 2, [128; 3]);
    for (k, t) in tiles.iter().enumerate() {
        out.blit(&t.resize(tile, tile), (k % 3) * tile, (k / 3) * tile);
    }
    out
}

fn poly_str(p: &[(f64, f64)]) -> String {
    let v: Vec<String> = p.iter().map(|(a, b)| format!("({}, {})", f(*a), f(*b))).collect();
    format!("[{}]", v.join(", "))
}

/// One view's silhouette as extrusions. `map` takes picture pixels to the 2D sketch plane.
fn extrusion(m: &Mask, map: &dyn Fn(f64, f64) -> (f64, f64), depth: f64, rot: &str, tol: f64) -> Option<String> {
    let min_area = (m.w * m.h) as f64 * 0.002;
    let shapes = trace::trace(m, tol, min_area, map);
    if shapes.is_empty() {
        return None;
    }
    let parts: Vec<String> = shapes
        .iter()
        .map(|sh| {
            let holes = if sh.holes.is_empty() {
                String::new()
            } else {
                let hs: Vec<String> = sh.holes.iter().map(|h| poly_str(h)).collect();
                format!(", holes=[{}]", hs.join(", "))
            };
            format!("extrude2d({}, {}, {}{})", poly_str(&sh.outer), f(-depth), f(depth), holes)
        })
        .collect();
    let body = if parts.len() == 1 { parts[0].clone() } else { format!("union([{}])", parts.join(", ")) };
    Some(if rot.is_empty() { body } else { format!("{body} | rot({rot})") })
}

pub fn sculta(v: &Views, source: &str, tol: f64) -> String {
    let [l, w, h] = v.size;
    let mut s = String::new();
    let _ = writeln!(s, "# Made by sheet3d from {source}. Metres, Z up, +X is the front, +Y the model's left.");
    let _ = writeln!(s, "# Prop = the view outlines extruded and intersected; the view pictures are box-projected as a texture.");
    let _ = writeln!(s, "units(\"m\")");
    let mut cuts = Vec::new();
    // Front: picture x -> +Y, picture y down -> -Z. Sketch plane (a, b) = (Y, Z), extruded along X.
    if let Some(c) = v.front.as_ref().or(v.back.as_ref()) {
        let (mw, mh) = (c.mask.w as f64, c.mask.h as f64);
        let is_back = v.front.is_none();
        let map = move |x: f64, y: f64| {
            let yy = w * (x / mw - 0.5);
            (if is_back { -yy } else { yy }, h * (1.0 - y / mh))
        };
        if let Some(e) = extrusion(&c.mask, &map, l, "90, 0, 90", tol) {
            let _ = writeln!(s, "_front = {e}");
            cuts.push("_front");
        }
    }
    // Left: picture x -> -X. Sketch plane (X, Z), extruded along Y.
    {
        let c = &v.left;
        let (mw, mh) = (c.mask.w as f64, c.mask.h as f64);
        let map = move |x: f64, y: f64| (l * (0.5 - x / mw), h * (1.0 - y / mh));
        if let Some(e) = extrusion(&c.mask, &map, w, "90, 0, 0", tol) {
            let _ = writeln!(s, "_side = {e}");
            cuts.push("_side");
        }
    }
    // Top: picture x -> +X, picture y down -> -Y. Sketch plane (X, Y), extruded along Z (from below the ground to above the top).
    if let Some(c) = &v.top {
        let (mw, mh) = (c.mask.w as f64, c.mask.h as f64);
        let map = move |x: f64, y: f64| (l * (x / mw - 0.5), w * (0.5 - y / mh));
        if let Some(e) = extrusion(&c.mask, &map, h * 2.0, "", tol) {
            let _ = writeln!(s, "_top = {e}");
            cuts.push("_top");
        }
    }
    let mc = mean_color(v);
    let _ = write!(s, "\nprop = {}", cuts[0]);
    for c in &cuts[1..] {
        let _ = write!(s, " | intersect({c})");
    }
    let _ = writeln!(s);
    let _ = writeln!(s, "  | mat(\"prop\", color=({}, {}, {}), roughness=0.6)", f(mc[0]), f(mc[1]), f(mc[2]));
    let _ = writeln!(s, "  | project_views(atlas=\"atlas.png\", size=({}, {}, {}), at=(0, 0, 0), z0=0)", f(l), f(w), f(h));
    s
}

/// Height of the top of the figure in the front picture (model units).
/// An open coat that hangs below the crotch: in the front picture the inside of its back shows between the legs, down to
/// its hem, so the front outline is closed there and the hull fills the gap between the legs from the front to the back,
/// painted as cloth. Found where, above the row where the outline's legs part, the middle of the front picture shows a colour
/// unlike the legs' with a run of the legs' colour on each side of it. The gap is cut out in front of a thin sheet at the
/// coat's back (the side outline's back edge), as a stroke that can be deleted. A long skirt or a closed coat shows no legs
/// beside the middle, so it is left as it is.
fn coat_gap(v: &Views) -> Option<String> {
    let c = v.front.as_ref()?;
    let [l, w, h] = v.size;
    let (m, mw, mh) = (&c.mask, c.mask.w, c.mask.h);
    let z_of = |j: usize| h * (1.0 - (j as f64 + 0.5) / mh as f64);
    let y_of = |i: f64| w * ((i + 0.5) / mw as f64 - 0.5);
    let px = |i: usize, j: usize| -> [f64; 3] {
        let q = c.img.get((i * c.img.w / mw).min(c.img.w - 1), (j * c.img.h / mh).min(c.img.h - 1));
        [q[0] as f64, q[1] as f64, q[2] as f64]
    };
    let dist = |a: [f64; 3], b: [f64; 3]| ((a[0] - b[0]).powi(2) + (a[1] - b[1]).powi(2) + (a[2] - b[2]).powi(2)).sqrt();
    let inside = |i: usize, j: usize| m.m[j * mw + i];
    let ic = mw / 2;
    let rows = |frac: f64| (frac * mh as f64).round().max(1.0) as usize;
    // the row where the legs part in the outline, going up from the feet
    let hem = (0..mh).rev().find(|&j| z_of(j) > 0.1 * h && inside(ic, j))?;
    if z_of(hem) > 0.6 * h {
        return None;
    }
    let below = (hem + rows(0.02)).min(mh - 1);
    // the legs' colour, from the middle of the two runs on each side of the gap just below the hem
    let run_out = |j: usize, from: usize, step: i64| -> Option<(usize, usize)> {
        let mut i = from as i64;
        while (0..mw as i64).contains(&i) && !inside(i as usize, j) {
            i += step;
        }
        if !(0..mw as i64).contains(&i) {
            return None;
        }
        let a = i;
        while (0..mw as i64).contains(&(i + step)) && inside((i + step) as usize, j) {
            i += step;
        }
        Some((a.min(i) as usize, a.max(i) as usize))
    };
    let (la, lb) = run_out(below, ic, -1)?;
    let (ra, rb) = run_out(below, ic, 1)?;
    let mut leg = [0.0; 3];
    let mut n = 0.0;
    for (a, b) in [(la, lb), (ra, rb)] {
        for i in a + (b - a) / 5..=b - (b - a) / 5 {
            let q = px(i, below);
            leg = [leg[0] + q[0], leg[1] + q[1], leg[2] + q[2]];
            n += 1.0;
        }
    }
    if n == 0.0 {
        return None;
    }
    let leg = leg.map(|x| x / n);
    let up1 = hem.saturating_sub(rows(0.01));
    let gap = px(ic, up1);
    if dist(gap, leg) < 60.0 {
        return None;
    }
    let is_leg = |i: usize, j: usize| inside(i, j) && dist(px(i, j), leg) < dist(px(i, j), gap);
    let need = rows(0.012).max(2);
    let mut found: Vec<(f64, f64, f64)> = Vec::new(); // (z, y of the gap's left edge, its right edge)
    let mut misses = 0;
    let mut j = hem;
    while j > mh / 4 {
        let mut ok = None;
        if inside(ic, j) && !is_leg(ic, j) {
            let mut a = ic;
            while a > 0 && inside(a - 1, j) && !is_leg(a - 1, j) {
                a -= 1;
            }
            let mut b = ic;
            while b + 1 < mw && inside(b + 1, j) && !is_leg(b + 1, j) {
                b += 1;
            }
            let left = (a.saturating_sub(need)..a).filter(|&i| is_leg(i, j)).count();
            let right = (b + 1..(b + 1 + need).min(mw)).filter(|&i| is_leg(i, j)).count();
            if a > need && 3 * left >= 2 * need && 3 * right >= 2 * need {
                ok = Some((z_of(j), y_of(a as f64 - 0.5), y_of(b as f64 + 0.5)));
            }
        }
        match ok {
            Some(r) => {
                found.push(r);
                misses = 0;
            }
            None => {
                misses += 1;
                if misses > 2 {
                    break;
                }
            }
        }
        j -= 1;
    }
    let (z0, z1) = (z_of(hem), found.last()?.0);
    if found.len() < 3 || z1 - z0 < 0.03 * h {
        return None;
    }
    // the coat's back, from the side outline at the hem
    let s = &v.left.mask;
    let sj = (((1.0 - z0 / h) * s.h as f64) as usize).min(s.h - 1);
    let cols: Vec<usize> = (0..s.w).filter(|&i| s.m[sj * s.w + i]).collect();
    let (xf, xb) = (l * (0.5 - (*cols.first()? as f64 + 0.5) / s.w as f64), l * (0.5 - (*cols.last()? as f64 + 0.5) / s.w as f64));
    let sheet = (0.015 * h).min(0.3 * (xf - xb));
    let (back, front) = (xb + sheet, xf + 0.05 * h);
    let (xc, hx) = (0.5 * (back + front), 0.5 * (front - back));
    // sections up the gap: its middle along a straight line, its half-width at a few heights
    let mid = |r: &(f64, f64, f64)| 0.5 * (r.1 + r.2);
    let (yc0, yc1) = (mid(&found[0]), mid(found.last()?));
    let start = z0 - 0.04 * h;
    let wide = |z: f64| {
        let k = found.iter().enumerate().min_by(|a, b| (a.1 .0 - z).abs().total_cmp(&(b.1 .0 - z).abs())).map(|(k, _)| k).unwrap_or(0);
        let near = &found[k.saturating_sub(2)..(k + 3).min(found.len())];
        let mut half: Vec<f64> = near.iter().map(|r| 0.5 * (r.2 - r.1)).collect();
        half.sort_by(f64::total_cmp);
        half[half.len() / 2]
    };
    let w_top = wide(z1).max(0.004 * h);
    let end = (z1 - 0.8 * w_top).max(z0 + 0.01 * h);
    let mut secs = Vec::new();
    for k in 0..=5 {
        let z = start + (end - start) * k as f64 / 5.0;
        let half = wide(z.max(z0)).max(0.004 * h);
        secs.push(format!("({}, {}, {}, 8)", f(k as f64 / 5.0), f(half), f(hx)));
    }
    Some(format!(
        "  # the gap between the legs under the open coat: the front picture shows the coat's back there, so it is cut out in front of it (delete this line to close it)\n  | carve(loft([{}, {}], [{}], up=(1, 0, 0), cap=1), k={})\n",
        p3([xc, yc0, start]),
        p3([xc, yc1, end]),
        secs.join(", "),
        f(0.004 * h)
    ))
}

fn top_of(v: &Views) -> Option<f64> {
    let c = v.front.as_ref()?;
    let m = &c.mask;
    let j = (0..m.h).find(|&j| (0..m.w).any(|i| m.m[j * m.w + i]))?;
    Some(v.size[2] * (1.0 - (j as f64 + 0.5) / m.h as f64))
}
