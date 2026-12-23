//! Many legs and tentacles: spiders, crabs, insects, octopuses (row 15b-11; taxonomy: insectoid, multi-legged, tentacled).
//!
//! From the front and the side the legs stand in front of each other, so the outlines leave no gap between them and the
//! hull filled the space with sheets. Only the picture from above shows every leg apart. So:
//!   1. the legs are traced in the picture from above: what is left when the thick body is taken out;
//!   2. their heights are read from the other pictures, all legs together first, then each mirrored pair;
//!   3. drawn pictures of such characters are taken from above by 5 to 25 degrees, and turned a little, although the
//!      prompt asks for a level camera; both angles are worked out for each picture along with the heights;
//!   4. every leg is a tube of its own with its own bones, and the body is a round loft;
//!   5. the pictures are drawn again as a level camera would see this model, so their colours land on the right leg.

use crate::img::{Img, Mask};
use crate::prep::Views;
use crate::sheet::Cut;
use crate::skel::Chain;
use std::fmt::Write;

/// points along a leg, and heights tried for each
const N: usize = 24;
const NZ: usize = 80;
/// longest side of the small pictures the fit works on; its unit is one pixel of the picture from above
const SIZE: usize = 300;

type P2 = [f64; 2];
type P3 = [f64; 3];

/// Distance from each pixel to the nearest pixel of `set` (exact, in pixels).
fn dist_to(set: &[bool], w: usize, h: usize) -> Vec<f64> {
    const FAR: f64 = 1e12;
    let line = |f: &[f64]| -> Vec<f64> {
        let n = f.len();
        let (mut v, mut z, mut k) = (vec![0usize; n], vec![0.0; n + 1], 0usize);
        (z[0], z[1]) = (-FAR, FAR);
        for q in 1..n {
            let at = |p: usize| ((f[q] + (q * q) as f64) - (f[p] + (p * p) as f64)) / (2.0 * (q - p) as f64);
            let mut s = at(v[k]);
            while k > 0 && s <= z[k] {
                k -= 1;
                s = at(v[k]);
            }
            if s <= z[k] {
                v[k] = q;
            } else {
                k += 1;
                v[k] = q;
                z[k] = s;
            }
            z[k + 1] = FAR;
        }
        let mut k = 0;
        (0..n)
            .map(|q| {
                while z[k + 1] < q as f64 {
                    k += 1;
                }
                let d = q as f64 - v[k] as f64;
                d * d + f[v[k]]
            })
            .collect()
    };
    let mut g: Vec<f64> = set.iter().map(|&b| if b { 0.0 } else { FAR / 4.0 }).collect();
    for x in 0..w {
        let col: Vec<f64> = (0..h).map(|y| g[y * w + x]).collect();
        line(&col).into_iter().enumerate().for_each(|(y, d)| g[y * w + x] = d);
    }
    for y in 0..h {
        let row = line(&g[y * w..(y + 1) * w]);
        g[y * w..(y + 1) * w].copy_from_slice(&row);
    }
    g.into_iter().map(f64::sqrt).collect()
}

fn pad(m: &Mask, p: usize) -> Mask {
    let (w, h) = (m.w + 2 * p, m.h + 2 * p);
    let mut out = Mask { w, h, m: vec![false; w * h] };
    for y in 0..m.h {
        out.m[(y + p) * w + p..(y + p) * w + p + m.w].copy_from_slice(&m.m[y * m.w..(y + 1) * m.w]);
    }
    out
}

/// The mask without its parts thinner than 2r, and of those only the largest piece.
fn body_of(m: &Mask, r: f64) -> Mask {
    let p = r as usize + 3;
    let q = pad(m, p);
    let inside = dist_to(&q.m.iter().map(|b| !b).collect::<Vec<_>>(), q.w, q.h);
    let core: Vec<bool> = inside.iter().map(|&d| d > r).collect();
    let mut out = Mask { w: m.w, h: m.h, m: vec![false; m.w * m.h] };
    if !core.iter().any(|&b| b) {
        return out;
    }
    let near = dist_to(&core, q.w, q.h);
    for y in 0..m.h {
        for x in 0..m.w {
            out.m[y * m.w + x] = m.m[y * m.w + x] && near[(y + p) * q.w + x + p] <= r;
        }
    }
    let (lab, sizes) = out.components();
    let big = sizes.iter().enumerate().max_by_key(|(_, &n)| n).map_or(0, |(i, _)| i as u32 + 1);
    out.m = lab.iter().map(|&k| k as u32 == big).collect();
    out
}

/// Legs in the picture from above for one thickness of the body: points (x, y, half width in pixels), root first.
fn trace(top: &Mask, r: f64) -> (Mask, Vec<Vec<[f64; 3]>>) {
    let body = body_of(top, r);
    let (w, h) = (top.w, top.h);
    let ring = body.dilate(2);
    let rest = Mask { w, h, m: (0..w * h).map(|i| top.m[i] && !body.m[i]).collect() };
    let (lab, sizes) = rest.components();
    let mut out = Vec::new();
    for (k, &n) in sizes.iter().enumerate() {
        if n < 30 {
            continue;
        }
        let own = |i: usize| lab[i] as usize == k + 1;
        // steps from the body, walking inside the leg only: four and eight neighbours in turn, which is close to round
        let mut d = vec![u32::MAX; w * h];
        let mut cur: Vec<usize> = (0..w * h).filter(|&i| own(i) && ring.m[i]).collect();
        cur.iter().for_each(|&i| d[i] = 0);
        let (mut step, mut far) = (0, 0);
        while !cur.is_empty() {
            step += 1;
            let mut next = Vec::new();
            for &i in &cur {
                let (x, y) = ((i % w) as i64, (i / w) as i64);
                for (dx, dy) in [(1i64, 0i64), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1)].into_iter().take(if step % 2 == 0 { 8 } else { 4 }) {
                    let (a, b) = (x + dx, y + dy);
                    if a >= 0 && b >= 0 && a < w as i64 && b < h as i64 {
                        let j = b as usize * w + a as usize;
                        if own(j) && d[j] == u32::MAX {
                            d[j] = step;
                            far = step;
                            next.push(j);
                        }
                    }
                }
            }
            // a pixel that only the other neighbourhood reaches is tried again in the next step
            if next.is_empty() && step % 2 == 1 {
                continue;
            }
            cur = next;
        }
        if (far as f64) < 0.12 * w.max(h) as f64 {
            continue;
        }
        let st = (far as f64 / 28.0).max(4.0);
        let bins = (far as f64 / st).ceil() as usize;
        let mut sum = vec![[0.0f64; 3]; bins + 1];
        let mut tip = [0.0f64; 3];
        for i in (0..w * h).filter(|&i| d[i] != u32::MAX) {
            let s = &mut sum[((d[i] as f64 / st) as usize).min(bins)];
            let q = [(i % w) as f64 + 0.5, (i / w) as f64 + 0.5, 1.0];
            (0..3).for_each(|c| s[c] += q[c]);
            if d[i] + 2 >= far {
                (0..3).for_each(|c| tip[c] += q[c]);
            }
        }
        let mut pts: Vec<[f64; 3]> = sum.iter().take(bins).filter(|s| s[2] >= 2.0).map(|s| [s[0] / s[2], s[1] / s[2], 0.5 * s[2] / st]).collect();
        pts.push([tip[0] / tip[2], tip[1] / tip[2], 1.0]);
        out.push(pts);
    }
    (body, out)
}

fn length(p: &[[f64; 3]]) -> f64 {
    p.windows(2).map(|q| (q[1][0] - q[0][0]).hypot(q[1][1] - q[0][1])).sum()
}

/// The body and the legs in the picture from above. The body's least thickness is the smallest that parts it from the
/// most legs, at nearly their full length: thinner, the legs count as body; thicker, the body falls apart.
fn find_legs(top: &Mask) -> Option<(Mask, Vec<Vec<[f64; 3]>>)> {
    let q = pad(top, 1);
    let deep = dist_to(&q.m.iter().map(|b| !b).collect::<Vec<_>>(), q.w, q.h).into_iter().fold(0.0, f64::max);
    let mut all: Vec<_> = (0..14).map(|i| trace(top, deep * (0.06 + 0.055 * i as f64))).collect();
    let most = all.iter().map(|t| t.1.len()).max()?;
    let sum = |t: &(Mask, Vec<Vec<[f64; 3]>>)| t.1.iter().map(|l| length(l)).sum::<f64>();
    let long = all.iter().filter(|t| t.1.len() == most).map(sum).fold(0.0, f64::max);
    let i = all.iter().position(|t| t.1.len() == most && sum(t) >= 0.93 * long)?;
    (most >= 3).then(|| all.swap_remove(i))
}

/// A camera level with nothing: turned by `yaw` around the vertical and looking down by `pitch`.
#[derive(Clone, Copy)]
struct Cam {
    right: P2,
    toward: P2,
    u0: f64,
    k: f64,
    sin: f64,
    cos: f64,
    base: f64,
    high: f64,
}

impl Cam {
    fn uv(&self, p: P3) -> P2 {
        let (u, d) = (p[0] * self.right[0] + p[1] * self.right[1], p[0] * self.toward[0] + p[1] * self.toward[1]);
        [(u - self.u0) * self.k, self.high - (p[2] * self.cos - d * self.sin - self.base) * self.k]
    }
}

/// One of the pictures around the character.
struct Pic {
    yaw: f64,
    m: Mask,
    /// distance inside the outline (negative outside), with a border of PAD pixels
    d: Vec<f64>,
    /// some pixels of the thin parts, the legs
    thin: Vec<P2>,
    turn: f64,
    pitch: f64,
}

const PAD: usize = 24;

fn small(m: &Mask) -> Mask {
    let k = SIZE as f64 / m.w.max(m.h) as f64;
    Mask::from_img(&crate::img::soft_mask(m, ((m.w as f64 * k).round() as usize).max(8), ((m.h as f64 * k).round() as usize).max(8)))
}

/// What the fit knows about the legs from above: points, half widths, and the outline's points for the pictures' widths.
struct Plan {
    p: Vec<[P2; N]>,
    r: Vec<[f64; N]>,
    rim: Vec<P2>,
    /// the body in the picture from above
    core: Vec<P2>,
}

impl Plan {
    fn tip(&self, i: usize) -> P2 {
        self.p[i][N - 1]
    }
    fn cam(&self, yaw: f64, pitch: f64, w: usize, h: usize) -> Cam {
        let (s, c) = yaw.to_radians().sin_cos();
        let (right, toward) = ([-s, c], [c, s]);
        let us = self.rim.iter().map(|p| p[0] * right[0] + p[1] * right[1]);
        let (u0, u1) = us.fold((f64::MAX, f64::MIN), |a, u| (a.0.min(u), a.1.max(u)));
        let (sin, cos) = pitch.to_radians().sin_cos();
        // the feet stand on the ground: the one nearest to the camera is the picture's lower edge
        let base = (0..self.p.len()).map(|i| -(self.tip(i)[0] * toward[0] + self.tip(i)[1] * toward[1]) * sin).fold(f64::MAX, f64::min);
        Cam { right, toward, u0, k: w as f64 / (u1 - u0).max(1e-6), sin, cos, base, high: h as f64 }
    }
    /// How far a leg points toward the camera: 1 = seen, 0 = on the far side, where a drawing often leaves it out.
    fn seen(&self, i: usize, c: &Cam) -> f64 {
        let (a, b) = (self.p[i][0], self.tip(i));
        let d = [b[0] - a[0], b[1] - a[1]];
        ((d[0] * c.toward[0] + d[1] * c.toward[1]) / d[0].hypot(d[1]).max(1e-9) + 0.35).clamp(0.0, 0.5) * 2.0
    }
}

impl Pic {
    fn new(yaw: f64, mask: &Mask, thick: f64, plan: &Plan) -> Pic {
        let m = small(mask);
        let q = pad(&m, PAD);
        let inn = dist_to(&q.m.iter().map(|b| !b).collect::<Vec<_>>(), q.w, q.h);
        let out = dist_to(&q.m, q.w, q.h);
        let d = inn.iter().zip(&out).map(|(a, b)| if *a > 0.0 { a - 0.5 } else { 0.5 - b }).collect();
        let k = plan.cam(yaw, 0.0, m.w, m.h).k;
        let body = body_of(&m, 1.35 * thick * k);
        let thin: Vec<P2> = (0..m.m.len()).filter(|&i| m.m[i] && !body.m[i]).map(|i| [(i % m.w) as f64 + 0.5, (i / m.w) as f64 + 0.5]).collect();
        // every n-th in a scattered order, so no rows are left out
        let n = thin.len();
        let thin = (0..n.min(350)).map(|i| thin[(i * 7919) % n]).collect();
        Pic { yaw, m, d, thin, turn: 0.0, pitch: 0.0 }
    }
    fn depth(&self, q: P2) -> f64 {
        let (w, h) = (self.m.w + 2 * PAD, self.m.h + 2 * PAD);
        let x = (q[0] + PAD as f64 - 0.5).clamp(0.0, w as f64 - 1.001);
        let y = (q[1] + PAD as f64 - 0.5).clamp(0.0, h as f64 - 1.001);
        let (i, j) = (x as usize, y as usize);
        let (a, b) = (x - i as f64, y - j as f64);
        let g = |i: usize, j: usize| self.d[j * w + i];
        (g(i, j) * (1.0 - a) + g(i + 1, j) * a) * (1.0 - b) + (g(i, j + 1) * (1.0 - a) + g(i + 1, j + 1) * a) * b
    }
    fn cam(&self, plan: &Plan, turn: f64, pitch: f64) -> Cam {
        plan.cam(self.yaw + turn, pitch, self.m.w, self.m.h)
    }
    /// How badly the legs fit this picture: their points outside its outline, and its thin parts no leg explains.
    fn misfit(&self, plan: &Plan, z: &[[f64; N]], c: &Cam) -> f64 {
        let (mut cost, mut sum) = (0.0, 1e-9);
        let mut uv = Vec::with_capacity(z.len() * N);
        for i in 0..z.len() {
            let mut s = 0.0;
            for t in 0..N {
                let q = c.uv([plan.p[i][t][0], plan.p[i][t][1], z[i][t]]);
                s += bad(self.depth(q) / c.k, plan.r[i][t]);
                uv.push((q, (plan.r[i][t] * c.k).max(2.0)));
            }
            let w = plan.seen(i, c);
            cost += w * s / N as f64;
            sum += w;
        }
        let left: f64 = self.thin.iter().map(|t| (uv.iter().map(|(q, r)| (q[0] - t[0]).hypot(q[1] - t[1]) / r).fold(f64::MAX, f64::min) - 1.0).clamp(0.0, 2.0)).sum();
        cost / sum + 0.5 * left / self.thin.len().max(1) as f64
    }
}

/// Cost of a leg of half width `r` at a spot `d` inside the outline: high outside it, and a little deep in the body, where
/// nothing shows that the leg is there.
fn bad(d: f64, r: f64) -> f64 {
    let s = r.max(2.0);
    ((r - d) / s).clamp(0.0, 2.0) + 0.25 * ((d - 1.3 * r) / s).clamp(0.0, 1.0)
}

/// Heights along the legs of each group (which share one course), the cheapest over all pictures.
fn heights(pics: &[Pic], plan: &Plan, high: f64, groups: &[Vec<usize>], prior: Option<&[[f64; N]]>) -> Vec<[f64; N]> {
    let zs: Vec<f64> = (0..NZ).map(|j| high * j as f64 / (NZ - 1) as f64).collect();
    let cams: Vec<Cam> = pics.iter().map(|p| p.cam(plan, p.turn, p.pitch)).collect();
    let mut out = vec![[0.0; N]; plan.p.len()];
    for g in groups {
        let mut cost = vec![[0.0f64; NZ]; N];
        let mut step = [0.0f64; N];
        for &i in g {
            let w: Vec<f64> = cams.iter().map(|c| plan.seen(i, c)).collect();
            let sum = w.iter().sum::<f64>().max(1e-9) * g.len() as f64;
            for t in 0..N {
                let (p, r) = (plan.p[i][t], plan.r[i][t]);
                if t > 0 {
                    step[t] += (p[0] - plan.p[i][t - 1][0]).hypot(p[1] - plan.p[i][t - 1][1]) / g.len() as f64;
                }
                for (j, &z) in zs.iter().enumerate() {
                    let seen: f64 = pics.iter().zip(&cams).zip(&w).filter(|(_, &w)| w > 0.0).map(|((q, c), w)| w * bad(q.depth(c.uv([p[0], p[1], z])) / c.k, r)).sum();
                    // not below the ground, and the tip on it
                    let mut a = seen / sum + 0.5 * ((0.9 * r - z) / r.max(2.0)).clamp(0.0, 2.0) / g.len() as f64;
                    if t == N - 1 {
                        a += 0.15 * ((z - 1.5 * r) / r.max(2.0)).clamp(0.0, 20.0) / g.len() as f64;
                    }
                    if let Some(b) = prior {
                        a += 0.06 * ((z - b[i][t]).abs() / (0.1 * high)).min(3.0) / g.len() as f64;
                    }
                    cost[t][j] += a;
                }
            }
        }
        let mut acc = cost[0];
        let mut back = vec![[0usize; NZ]; N];
        for t in 1..N {
            let mut next = [0.0; NZ];
            for j in 0..NZ {
                let of = |k: usize| {
                    let dz = (zs[j] - zs[k]).abs();
                    acc[k] + 0.12 * dz / 20.0 + if dz > 6.0 * step[t].max(1e-6) { 1e3 } else { 0.0 }
                };
                let k = (0..NZ).min_by(|&a, &b| of(a).total_cmp(&of(b))).unwrap();
                back[t][j] = k;
                next[j] = of(k) + cost[t][j];
            }
            acc = next;
        }
        let mut j = (0..NZ).min_by(|&a, &b| acc[a].total_cmp(&acc[b])).unwrap();
        for t in (0..N).rev() {
            g.iter().for_each(|&i| out[i][t] = zs[j]);
            j = back[t][j];
        }
    }
    out
}

pub struct Leg {
    /// "leg1_l": numbered from the front to the back; `_c` on the middle line
    pub name: String,
    /// root to tip: x, y, z, radius (metres)
    pub p: Vec<[f64; 4]>,
    /// the places along `p` where the bones meet
    pub joints: Vec<usize>,
}

pub struct Shape {
    pub legs: Vec<Leg>,
    /// the body's slices: centre and the two half widths, along the length (y, z) or upward (y, x)
    pub body: Vec<(P3, f64, f64)>,
    pub upright: bool,
    /// lowest height of an upright body that the pictures show above its arms
    pub foot: f64,
}

/// First and last filled pixel of each column (or row).
fn spans(m: &Mask, rows: bool) -> Vec<Option<(f64, f64)>> {
    let (n, k) = if rows { (m.h, m.w) } else { (m.w, m.h) };
    let at = |i: usize, j: usize| if rows { m.m[i * m.w + j] } else { m.m[j * m.w + i] };
    (0..n).map(|i| Some(((0..k).position(|j| at(i, j))? as f64, (0..k).rposition(|j| at(i, j))? as f64 + 1.0))).collect()
}

fn smooth(v: &mut [f64], times: usize) {
    for _ in 0..times {
        let a = v.to_vec();
        for i in 1..v.len().saturating_sub(1) {
            v[i] = 0.25 * a[i - 1] + 0.5 * a[i] + 0.25 * a[i + 1];
        }
    }
}

/// The body that is left of a picture's outline without the places the legs cover.
/// `from` = the leg's first point that counts.
fn split(p: &Pic, plan: &Plan, z: &[[f64; N]], c: &Cam, thick: f64, from: usize) -> Mask {
    let (w, h) = (p.m.w, p.m.h);
    let mut legs = Mask { w, h, m: vec![false; w * h] };
    for i in 0..z.len() {
        for t in from * 6..(N - 1) * 6 {
            let (a, f) = (t / 6, (t % 6) as f64 / 6.0);
            let mix = |x: f64, y: f64| x + f * (y - x);
            let q = c.uv([mix(plan.p[i][a][0], plan.p[i][a + 1][0]), mix(plan.p[i][a][1], plan.p[i][a + 1][1]), mix(z[i][a], z[i][a + 1])]);
            let r = 1.2 * mix(plan.r[i][a], plan.r[i][a + 1]) * c.k + 1.0;
            for y in (q[1] - r).max(0.0) as usize..((q[1] + r).max(0.0) as usize + 1).min(h) {
                for x in (q[0] - r).max(0.0) as usize..((q[0] + r).max(0.0) as usize + 1).min(w) {
                    if (x as f64 + 0.5 - q[0]).hypot(y as f64 + 0.5 - q[1]) <= r {
                        legs.m[y * w + x] = true;
                    }
                }
            }
        }
    }
    // the body reaches no further sideways than it does in the picture from above
    let (a, b) = plan.core.iter().map(|q| c.uv([q[0], q[1], 0.0])[0]).fold((f64::MAX, f64::MIN), |q, u| (q.0.min(u), q.1.max(u)));
    let (strict, slack) = ((a, b), 0.06 * w as f64);
    let (a, b) = (a - slack, b + slack);
    let bare = Mask { w, h, m: (0..w * h).map(|i| p.m.m[i] && !legs.m[i] && (i % w) as f64 + 1.0 >= a && (i % w) as f64 <= b).collect() };
    let r = (0.3 * thick * c.k).clamp(1.5, 2.5);
    let (pw, inside) = {
        let q = pad(&bare, r as usize + 3);
        (q.w, dist_to(&q.m.iter().map(|b| !b).collect::<Vec<_>>(), q.w, q.h))
    };
    let near = dist_to(&inside.iter().map(|&d| d > r).collect::<Vec<_>>(), pw, inside.len() / pw);
    let o = r as usize + 3;
    let open = Mask { w, h, m: (0..w * h).map(|i| bare.m[i] && near[(i / w + o) * pw + i % w + o] <= r).collect() };
    let (lab, sizes) = open.components();
    let big = sizes.iter().copied().max().unwrap_or(0);
    let mut within = vec![0usize; sizes.len()];
    for (i, &k) in lab.iter().enumerate().filter(|(_, &k)| k > 0) {
        let x = (i % w) as f64;
        within[k as usize - 1] += (x + 1.0 >= strict.0 && x <= strict.1) as usize;
    }
    let ok: Vec<bool> = sizes.iter().zip(&within).map(|(&n, &k)| n * 25 > big && k * 10 > n * 7).collect();
    Mask { w, h, m: lab.iter().map(|&k| k > 0 && ok[k as usize - 1]).collect() }
}

fn largest(m: &Mask) -> Mask {
    let (lab, sizes) = m.components();
    let big = sizes.iter().enumerate().max_by_key(|(_, &n)| n).map_or(0, |(i, _)| i + 1);
    Mask { w: m.w, h: m.h, m: lab.iter().map(|&k| k > 0 && k as usize == big).collect() }
}

/// The body's two edges for each column (or row). Where a leg hides an edge it runs straight between the places on
/// either side that show it. The flag is false beyond the last such place.
fn edges(body: &Mask, whole: &Mask, rows: bool) -> Vec<Option<(f64, f64, bool)>> {
    let s = spans(body, rows);
    let k = if rows { body.w } else { body.h };
    let more = |i: usize, j: i64| j >= 0 && (j as usize) < k && whole.m[if rows { i * whole.w + j as usize } else { j as usize * whole.w + i }];
    let seen = |e: usize| -> Vec<Option<f64>> {
        s.iter()
            .enumerate()
            .map(|(i, q)| {
                let (a, b) = (*q)?;
                let hidden = if e == 0 { more(i, a as i64 - 3) } else { more(i, b as i64 + 2) };
                (!hidden).then_some(if e == 0 { a } else { b })
            })
            .collect()
    };
    let (lo, hi) = (seen(0), seen(1));
    let (first, last) = (s.iter().position(|q| q.is_some()), s.iter().rposition(|q| q.is_some()));
    let get = |v: &[Option<f64>], i: usize| -> Option<(f64, bool)> {
        let a = (0..=i).rev().find(|&j| v[j].is_some());
        let b = (i..v.len()).find(|&j| v[j].is_some());
        match (a, b) {
            (Some(a), Some(b)) if a == b => Some((v[a]?, true)),
            (Some(a), Some(b)) => Some((v[a]? + (v[b]? - v[a]?) * (i - a) as f64 / (b - a) as f64, true)),
            (a, b) => Some((v[a.or(b)?]?, false)),
        }
    };
    (0..s.len())
        .map(|i| {
            if i < first? || i > last? {
                return None;
            }
            let own = s[i];
            let (a, b) = (get(&lo, i).or(own.map(|q| (q.0, true)))?, get(&hi, i).or(own.map(|q| (q.1, true)))?);
            Some((a.0.min(b.0 - 1.0), b.0, a.1 && b.1))
        })
        .collect()
}

/// Reads the character from its pictures and replaces them by what a level camera sees of the model.
pub fn shape(v: &mut Views, thinnest: f64) -> Result<Shape, String> {
    let top = v.top.as_ref().ok_or("--kind many-legs needs a TOP picture: only there does every leg show apart from the others")?;
    let tm = small(&top.mask);
    let (tw, th) = (tm.w as f64, tm.h as f64);
    let (core, lines) = find_legs(&tm).ok_or("fewer than three legs were found in the TOP picture: they must be spread out, with white between them (or use another --kind)")?;
    // the picture from above: right = +X, up = +Y
    let xy = |x: f64, y: f64| [x - 0.5 * tw, 0.5 * th - y];
    let mut plan = Plan { p: Vec::new(), r: Vec::new(), core: (0..core.m.len()).filter(|&i| core.m[i]).step_by(3).map(|i| xy((i % core.w) as f64 + 0.5, (i / core.w) as f64 + 0.5)).collect(), rim: (0..tm.m.len()).filter(|&i| tm.m[i]).step_by(3).map(|i| xy((i % tm.w) as f64 + 0.5, (i / tm.w) as f64 + 0.5)).collect() };
    for l in &lines {
        // where a leg leaves the body its end is as wide as the join, not as the leg
        let mut mid: Vec<f64> = l.iter().map(|q| q[2]).collect();
        mid.sort_by(f64::total_cmp);
        let widest = 1.8 * mid[mid.len() / 2];
        let mut s = vec![0.0];
        l.windows(2).for_each(|q| s.push(s[s.len() - 1] + (q[1][0] - q[0][0]).hypot(q[1][1] - q[0][1])));
        let (mut p, mut r) = ([[0.0; 2]; N], [0.0; N]);
        for t in 0..N {
            let a = s[s.len() - 1] * t as f64 / (N - 1) as f64;
            let i = s.iter().rposition(|&q| q <= a).unwrap_or(0).min(l.len() - 2);
            let f = (a - s[i]) / (s[i + 1] - s[i]).max(1e-9);
            let mix = |c: usize| l[i][c] + f * (l[i + 1][c] - l[i][c]);
            p[t] = xy(mix(0), mix(1));
            r[t] = mix(2).min(widest).max(1.0);
        }
        plan.p.push(p);
        plan.r.push(r);
    }
    let n = plan.p.len();
    let mut rs: Vec<f64> = plan.r.iter().flatten().copied().collect();
    rs.sort_by(f64::total_cmp);
    let thick = rs[rs.len() / 2];
    // pairs that mirror each other share their heights; a leg on the middle line stands alone
    let mut order: Vec<usize> = (0..n).collect();
    order.sort_by(|&a, &b| plan.tip(b)[0].total_cmp(&plan.tip(a)[0]));
    let mut groups: Vec<Vec<usize>> = Vec::new();
    while let Some(i) = order.first().copied() {
        order.remove(0);
        let t = plan.tip(i);
        let off = |j: usize| (plan.tip(j)[0] - t[0]).hypot(plan.tip(j)[1] + t[1]);
        let mate = order.iter().copied().min_by(|&a, &b| off(a).total_cmp(&off(b))).filter(|&j| off(j) < 0.12 * SIZE as f64 && t[1].abs() > 0.05 * SIZE as f64);
        order.retain(|&j| Some(j) != mate);
        groups.push([Some(i), mate].into_iter().flatten().collect());
    }
    let mut views: Vec<(f64, &Cut)> = Vec::new();
    v.front.iter().for_each(|c| views.push((0.0, c)));
    v.back.iter().for_each(|c| views.push((180.0, c)));
    views.push((90.0, &v.left));
    v.right.iter().for_each(|c| views.push((-90.0, c)));
    v.angled.iter().for_each(|(d, c)| views.push((*d, c)));
    let mut pics: Vec<Pic> = views.iter().map(|(yaw, c)| Pic::new(*yaw, &c.mask, thick, &plan)).collect();
    let high = 1.02 * pics.iter().map(|p| p.m.h as f64 / p.cam(&plan, 0.0, 0.0).k).fold(0.0, f64::max);
    let all = vec![(0..n).collect::<Vec<_>>()];
    let mut best: Option<(f64, Vec<[f64; N]>, Vec<(f64, f64)>)> = None;
    for start in [0.0, 8.0, 16.0, 24.0] {
        pics.iter_mut().for_each(|p| (p.turn, p.pitch) = (0.0, start));
        let mut z = heights(&pics, &plan, high, &all, None);
        for round in 0..3 {
            for p in pics.iter_mut() {
                let turns: Vec<f64> = if round == 0 { (-4..=4).map(|i| 7.0 * i as f64).collect() } else { (-2..=2).map(|i| p.turn + 2.0 * i as f64).collect() };
                let pitches: Vec<f64> = if round == 0 { (0..5).map(|i| 8.0 * i as f64).collect() } else { [-3.0, 0.0, 3.0].iter().map(|d| (p.pitch + d).max(0.0)).collect() };
                let mut low = (f64::MAX, 0.0, 0.0);
                for &a in &turns {
                    for &b in &pitches {
                        let c = p.misfit(&plan, &z, &p.cam(&plan, a, b)) + 0.002 * a.abs() + 0.002 * (b - start).abs();
                        if c < low.0 {
                            low = (c, a, b);
                        }
                    }
                }
                (p.turn, p.pitch) = (low.1, low.2);
            }
            let shared = heights(&pics, &plan, high, &all, None);
            z = heights(&pics, &plan, high, &groups, Some(&shared));
        }
        let cost = pics.iter().map(|p| p.misfit(&plan, &z, &p.cam(&plan, p.turn, p.pitch))).sum::<f64>() / pics.len() as f64;
        if best.as_ref().map_or(true, |b| cost < b.0) {
            best = Some((cost, z, pics.iter().map(|p| (p.turn, p.pitch)).collect()));
        }
    }
    let (cost, mut z, cams) = best.unwrap();
    pics.iter_mut().zip(&cams).for_each(|(p, c)| (p.turn, p.pitch) = *c);
    let tilt = |i: usize| (views[i].0, cams[i].0, cams[i].1);
    v.notes.push(format!("{n} legs traced in the TOP picture; their heights fit the other pictures with a misfit of {cost:.2} (0.5 is a good drawing, over 0.8 look at the legs)"));
    let off: Vec<String> = (0..views.len()).map(tilt).filter(|t| t.1.abs() > 5.0 || t.2 > 5.0).map(|t| format!("{:.0}°: turned {:.0}, from {:.0} above", t.0, t.1, t.2)).collect();
    if !off.is_empty() {
        v.notes.push(format!("pictures not taken by a level camera at the angle asked for, corrected ({})", off.join("; ")));
    }

    // The body: from above the outline without the legs, from the side the same.
    let side = pics.iter().position(|p| p.yaw == 90.0).unwrap();
    let sc = pics[side].cam(&plan, 0.0, pics[side].pitch);
    let mut parts: Vec<Mask> = pics.iter().map(|p| split(p, &plan, &z, &p.cam(&plan, if p.turn.abs() > 12.0 { 0.0 } else { p.turn }, p.pitch), thick, 0)).collect();
    let sb = &parts[side];
    // The legs start at the body's lower side: with their upper halves taken out, the body would lose its underside.
    let under = split(&pics[side], &plan, &z, &pics[side].cam(&plan, if pics[side].turn.abs() > 12.0 { 0.0 } else { pics[side].turn }, pics[side].pitch), thick, N * 2 / 5);
    let mid = {
        let (mut s, mut k) = ([0.0; 2], 0.0);
        for i in (0..core.m.len()).filter(|&i| core.m[i]) {
            let q = xy((i % core.w) as f64 + 0.5, (i / core.w) as f64 + 0.5);
            s = [s[0] + q[0], s[1] + q[1]];
            k += 1.0;
        }
        [s[0] / k, s[1] / k]
    };
    // height of a picture row, for something as deep in the picture as the body's middle and round
    let row_z = |c: &Cam, m: &Mask, y: f64| {
        let (a, b) = spans(m, true).iter().enumerate().filter(|(_, s)| s.is_some()).fold((m.h, 0), |q, (i, _)| (q.0.min(i), q.1.max(i + 1)));
        let q = |y: f64| (c.high - y) / c.k + c.base;
        let qm = 0.5 * (q(a as f64) + q(b as f64));
        (qm + (mid[0] * c.toward[0] + mid[1] * c.toward[1]) * c.sin) / c.cos + q(y) - qm
    };
    let rows = edges(sb, &pics[side].m, true);
    let cols: Vec<Option<(f64, f64, bool)>> = edges(sb, &pics[side].m, false).into_iter().zip(edges(&under, &pics[side].m, false)).map(|(a, b)| match (a, b) {
        (Some(a), Some(b)) => Some((a.0.min(b.1 - 1.0), b.1, a.2 && b.2)),
        (a, _) => a,
    }).collect();
    let us: Vec<usize> = (0..cols.len()).filter(|&i| cols[i].is_some()).collect();
    let zs: Vec<usize> = (0..rows.len()).filter(|&j| rows[j].is_some()).collect();
    if us.len() < 4 || zs.len() < 4 {
        return Err("the body could not be told from the legs in the LEFT picture".into());
    }
    let ts = spans(&core, false);
    let xs: Vec<usize> = (0..ts.len()).filter(|&i| ts[i].is_some()).collect();
    let across = spans(&core, true).iter().flatten().count() as f64;
    // the largest circle in the body from above: an upright body is no wider than that at any height
    let round = {
        let q = pad(&core, 1);
        dist_to(&q.m.iter().map(|b| !b).collect::<Vec<_>>(), q.w, q.h).into_iter().fold(0.0, f64::max)
    };
    // as tall as it is long and wide: an octopus stands on its arms, a spider or a crab lies between its legs
    let tall = zs.len() as f64 / sc.k;
    let upright = tall > 0.7 * across.max(xs.len() as f64);
    let (rows, zs) = if upright {
        // between the arms bits of its lower rim show: only its largest piece counts
        parts.iter_mut().for_each(|m| *m = largest(m));
        let rows = edges(&parts[side], &pics[side].m, true);
        let zs = (0..rows.len()).filter(|&j| rows[j].is_some()).collect();
        (rows, zs)
    } else {
        (rows, zs)
    };
    let sb = &parts[side];
    let mut body: Vec<(P3, f64, f64)> = Vec::new();
    let mut foot = 0.0;
    let last = 64;
    // close together at both ends, where the body rounds off
    let share = |i: usize| 0.5 * (1.0 - (std::f64::consts::PI * i as f64 / last as f64).cos());
    let pick = |v: &[usize], f: f64| v[((f * (v.len() - 1) as f64).round() as usize).min(v.len() - 1)];
    if upright {
        let fr = pics.iter().position(|p| p.yaw == 0.0 || p.yaw == 180.0).unwrap_or(side);
        let fc = pics[fr].cam(&plan, 0.0, pics[fr].pitch);
        let fs = edges(&parts[fr], &pics[fr].m, true);
        let flip = if pics[fr].yaw == 180.0 { -1.0 } else { 1.0 };
        let ys: Vec<usize> = (0..fs.len()).filter(|&j| fs[j].is_some()).collect();
        if ys.len() < 4 {
            return Err("the body could not be told from the arms in the FRONT picture".into());
        }
        for i in 0..=last {
            // the same share of the body's height in both pictures
            let (a, b) = (pick(&ys, share(i)), pick(&zs, share(i)));
            let ((y0, y1, _), (x0, x1, _)) = (fs[a].unwrap(), rows[b].unwrap());
            let (y0, y1) = (flip * (y0 / fc.k + fc.u0), flip * (y1 / fc.k + fc.u0));
            let (x0, x1) = (-(x0 / sc.k + sc.u0), -(x1 / sc.k + sc.u0));
            body.push(([0.5 * (x0 + x1), 0.5 * (y0 + y1), row_z(&sc, sb, b as f64 + 0.5).max(0.0)], (0.5 * (y1 - y0).abs()).min(1.08 * round), (0.5 * (x1 - x0).abs()).min(1.08 * round)));
        }
        body.reverse();
        // down to where the arms leave it
        let root = z.iter().map(|q| q[0]).sum::<f64>() / n as f64;
        let low = body[0];
        foot = low.0[2];
        if low.0[2] > root {
            body.insert(0, ([low.0[0], low.0[1], root], low.1, low.2));
        }
    } else {
        for i in 0..=last {
            // from the rear to the front; the side picture has the front at its left
            let f = share(i);
            let (a, b) = (pick(&xs, f), pick(&us, 1.0 - f));
            let ((y1, y0), (z1, z0, known)) = (ts[a].unwrap(), cols[b].unwrap());
            let (hi, lo) = (row_z(&sc, sb, z1), row_z(&sc, sb, z0).max(0.0));
            let (y0, y1) = (0.5 * th - y0, 0.5 * th - y1);
            body.push(([a as f64 + 0.5 - 0.5 * tw, 0.5 * (y0 + y1), 0.5 * (hi + lo)], 0.5 * (y1 - y0), if known { 0.5 * (hi - lo).max(1.0) } else { -0.5 * (hi - lo).max(1.0) }));
        }
        // where legs hide the body's end, it closes in height as it does in width
        for i in 0..body.len() {
            if body[i].2 < 0.0 {
                let near = (0..body.len()).filter(|&j| body[j].2 > 0.0).min_by_key(|&j| j.abs_diff(i));
                body[i].2 = near.map_or(-body[i].2, |j| body[j].2 * (body[i].1 / body[j].1.max(1.0)).min(1.3)).max(0.5) * -1.0;
            }
        }
        body.iter_mut().for_each(|b| b.2 = b.2.abs());
    }
    for c in 0..5 {
        let mut a: Vec<f64> = body.iter().map(|b| [b.0[0], b.0[1], b.0[2], b.1, b.2][c]).collect();
        smooth(&mut a, 1);
        for (b, &q) in body.iter_mut().zip(&a) {
            match c {
                3 => b.1 = q,
                4 => b.2 = q,
                _ => b.0[c] = q,
            }
        }
    }
    if (mid[1]).abs() < 0.04 * th {
        body.iter_mut().for_each(|b| b.0[1] = 0.0);
    }

    // The legs start inside the body, at a height the body has there.
    let hold = |q: P2| -> (f64, f64, P2) {
        let near = body.iter().min_by(|a, b| (a.0[0] - q[0]).hypot(a.0[1] - q[1]).total_cmp(&(b.0[0] - q[0]).hypot(b.0[1] - q[1]))).unwrap();
        if upright {
            (body[0].0[2], body[body.len() - 1].0[2], [near.0[0], near.0[1]])
        } else {
            (near.0[2] - 0.8 * near.2, near.0[2] + 0.8 * near.2, [near.0[0], near.0[1]])
        }
    };
    let mut legs: Vec<(usize, Vec<[f64; 4]>)> = Vec::new();
    for g in &groups {
        for &i in g {
            smooth(&mut z[i], 1);
            let course: Vec<[f64; 4]> = (0..N).map(|t| [plan.p[i][t][0], plan.p[i][t][1], z[i][t], plan.r[i][t]]).collect();
            if !kneed(&course) {
                smooth(&mut z[i], 12);
                smooth(&mut plan.r[i], 4);
            }
            let (lo, hi, c) = hold(plan.p[i][0]);
            let mut p: Vec<[f64; 4]> = (0..N).map(|t| [plan.p[i][t][0], plan.p[i][t][1], z[i][t], plan.r[i][t]]).collect();
            p[0][2] = p[0][2].clamp(lo.min(hi), hi);
            let d = [c[0] - p[0][0], c[1] - p[0][1]];
            let len = d[0].hypot(d[1]).max(1e-9);
            let go = (2.0 * p[0][3]).min(0.7 * len) / len;
            p.insert(0, [p[0][0] + go * d[0], p[0][1] + go * d[1], p[0][2], p[0][3]]);
            legs.push((i, p));
        }
    }

    // Metres: the highest point is the height asked for; the box's middle is x = y = 0.
    let ends = |f: &dyn Fn(&[f64; 4]) -> (f64, f64), b: &dyn Fn(&(P3, f64, f64)) -> (f64, f64)| legs.iter().flat_map(|l| l.1.iter()).map(f).chain(body.iter().map(b)).fold((f64::MAX, f64::MIN), |q, e| (q.0.min(e.0), q.1.max(e.1)));
    let up = upright;
    let bx = ends(&|q| (q[0] - q[3], q[0] + q[3]), &|b| if up { (b.0[0] - b.2, b.0[0] + b.2) } else { (b.0[0], b.0[0]) });
    let by = ends(&|q| (q[1] - q[3], q[1] + q[3]), &|b| (b.0[1] - b.1, b.0[1] + b.1));
    let bz = ends(&|q| (q[2] - q[3], q[2] + q[3]), &|b| if up { (b.0[2], b.0[2]) } else { (b.0[2] - b.2, b.0[2] + b.2) });
    let m = v.size[2] / (bz.1 - bz.0);
    let (cx, cy) = (0.5 * (bx.0 + bx.1), 0.5 * (by.0 + by.1));
    let least = thinnest * ((bx.1 - bx.0).max(by.1 - by.0).max(bz.1 - bz.0));
    let out = |q: P3| [(q[0] - cx) * m, (q[1] - cy) * m, (q[2] - bz.0) * m];
    let mut shape = Shape { legs: Vec::new(), upright, foot: (foot - bz.0) * m, body: body.iter().map(|b| (out(b.0), b.1 * m, b.2 * m)).collect() };
    let mut names = vec![String::new(); n];
    for (k, g) in groups.iter().enumerate() {
        for &i in g {
            let y = plan.tip(i)[1];
            names[i] = format!("leg{}_{}", k + 1, if g.len() == 1 && y.abs() <= 0.12 * SIZE as f64 { "c" } else if y > 0.0 { "l" } else { "r" });
        }
    }
    for (i, p) in &legs {
        let p: Vec<[f64; 4]> = p.iter().map(|q| { let o = out([q[0], q[1], q[2]]); [o[0], o[1], o[2], q[3].max(least) * m] }).collect();
        let joints = bends(&p);
        shape.legs.push(Leg { name: names[*i].clone(), p, joints });
    }
    v.size = [(bx.1 - bx.0) * m, (by.1 - by.0) * m, v.size[2]];
    let ids: Vec<usize> = legs.iter().map(|l| l.0).collect();
    let back = |q: P3| [q[0] / m + cx, q[1] / m + cy, q[2] / m + bz.0];
    level(v, &shape, &plan, &pics, &parts, &ids, &back, [tw, th]);
    Ok(shape)
}

/// Length along a leg at each point, and the distance of point i from the straight line between points a and b.
fn along(p: &[[f64; 4]]) -> Vec<f64> {
    let mut s = vec![0.0];
    p.windows(2).for_each(|q| s.push(s[s.len() - 1] + (0..3).map(|c| (q[1][c] - q[0][c]).powi(2)).sum::<f64>().sqrt()));
    s
}

fn off_line(p: &[[f64; 4]], i: usize, a: usize, b: usize) -> f64 {
    let u: Vec<f64> = (0..3).map(|c| p[b][c] - p[a][c]).collect();
    let w: Vec<f64> = (0..3).map(|c| p[i][c] - p[a][c]).collect();
    let t = (u.iter().zip(&w).map(|(x, y)| x * y).sum::<f64>() / u.iter().map(|x| x * x).sum::<f64>().max(1e-12)).clamp(0.0, 1.0);
    (0..3).map(|c| (w[c] - t * u[c]).powi(2)).sum::<f64>().sqrt()
}

/// A leg with a knee; a tentacle has none.
fn kneed(p: &[[f64; 4]]) -> bool {
    let n = p.len() - 1;
    (1..n).map(|i| off_line(p, i, 0, n)).fold(0.0, f64::max) > 0.14 * along(p)[n]
}

/// Where a leg bends: the bones meet there. A tentacle has no such place and gets five equal bones.
fn bends(p: &[[f64; 4]]) -> Vec<usize> {
    let n = p.len() - 1;
    let s = along(p);
    let off = |i: usize, a: usize, b: usize| off_line(p, i, a, b);
    let mut j = vec![0, n];
    while j.len() < 5 {
        let far = j.windows(2).flat_map(|q| (q[0] + 1..q[1]).map(move |i| (i, q[0], q[1]))).map(|(i, a, b)| (off(i, a, b), i)).max_by(|a, b| a.0.total_cmp(&b.0));
        match far {
            Some((q, i)) if q > 0.045 * s[n] => j.push(i),
            _ => break,
        }
        j.sort_unstable();
    }
    if kneed(p) && j.len() > 2 {
        return j;
    }
    (0..=5).map(|k| (0..=n).min_by(|&a, &b| (s[a] - s[n] * k as f64 / 5.0).abs().total_cmp(&(s[b] - s[n] * k as f64 / 5.0).abs())).unwrap()).collect()
}

/// Colours spread outward from `keep`, each pixel taking its nearest kept neighbour's.
fn spread(img: &Img, keep: &[bool]) -> Img {
    let mut out = Img { w: img.w, h: img.h, px: img.px.clone() };
    let mut done = keep.to_vec();
    let mut queue: std::collections::VecDeque<usize> = (0..done.len()).filter(|&i| done[i]).collect();
    while let Some(i) = queue.pop_front() {
        let (x, y) = (i % img.w, i / img.w);
        let near = [(x > 0).then(|| i - 1), (x + 1 < img.w).then(|| i + 1), (y > 0).then(|| i - img.w), (y + 1 < img.h).then(|| i + img.w)];
        for j in near.into_iter().flatten() {
            if !done[j] {
                done[j] = true;
                out.px[j] = out.px[i];
                queue.push_back(j);
            }
        }
    }
    out
}

/// The light in a picture, which moves with the camera: brightness (as a logarithm) against how far a surface turns to
/// the picture's right and away from the camera. Eyes and marks don't fit it and are left out. Gives [level, right, away].
fn light(samples: &[(P3, f64)]) -> [f64; 3] {
    let mut fit = [0.0; 4];
    if samples.len() < 60 {
        return [0.0; 3];
    }
    let mut ys: Vec<f64> = samples.iter().map(|s| s.1).collect();
    ys.sort_by(f64::total_cmp);
    fit[0] = ys[ys.len() / 2];
    // n = (right, up, toward)
    let row = |n: P3| [1.0, n[0], 1.0 - n[2], n[1]];
    for round in 0..5 {
        let near = [0.5, 0.35, 0.25, 0.2, 0.2][round];
        let mut a = [[0.0f64; 5]; 4];
        for (n, y) in samples {
            let x = row(*n);
            if (y - x.iter().zip(&fit).map(|(a, b)| a * b).sum::<f64>()).abs() < near {
                for i in 0..4 {
                    (0..4).for_each(|j| a[i][j] += x[i] * x[j]);
                    a[i][4] += x[i] * y;
                }
            }
        }
        (0..4).for_each(|i| a[i][i] += 1e-3 * samples.len() as f64);
        a[0][4] += 1e-3 * samples.len() as f64 * fit[0];
        for i in 0..4 {
            for j in 0..4 {
                if j != i {
                    let k = a[j][i] / a[i][i];
                    (i..5).for_each(|c| a[j][c] -= k * a[i][c]);
                }
            }
        }
        (0..4).for_each(|i| fit[i] = a[i][4] / a[i][i]);
    }
    [fit[0], fit[1], fit[2]]
}

/// A spot on the model's surface and the part it belongs to (0 = the body, else a leg + 1).
struct Spot {
    p: [f32; 3],
    n: [f32; 3],
    part: u16,
}

/// Rings around a course of ellipses, close enough together (`gap`) to leave no hole in a picture.
fn rings(course: &[(P3, P3, P3)], gap: f64, part: u16, out: &mut Vec<Spot>) {
    let len = |a: P3| (a[0] * a[0] + a[1] * a[1] + a[2] * a[2]).sqrt();
    for q in course.windows(2) {
        let (a, b) = (q[0], q[1]);
        let far = |x: P3, y: P3| len([x[0] - y[0], x[1] - y[1], x[2] - y[2]]);
        let steps = ((far(a.0, b.0) + far(a.1, b.1).max(far(a.2, b.2))) / gap).ceil().max(1.0) as usize;
        for s in 0..steps {
            let f = s as f64 / steps as f64;
            let mix = |x: P3, y: P3| [x[0] + f * (y[0] - x[0]), x[1] + f * (y[1] - x[1]), x[2] + f * (y[2] - x[2])];
            let (c, u, w) = (mix(a.0, b.0), mix(a.1, b.1), mix(a.2, b.2));
            let turns = (std::f64::consts::TAU * len(u).max(len(w)) / gap).ceil().max(4.0) as usize;
            for t in 0..turns {
                let (sn, cs) = (std::f64::consts::TAU * t as f64 / turns as f64).sin_cos();
                let d: P3 = std::array::from_fn(|k| cs * u[k] + sn * w[k]);
                let l = len(d).max(1e-9);
                // steeper than outward where the part widens or closes along its course
                let grow = len(std::array::from_fn(|k| cs * b.1[k] + sn * b.2[k])) - len(std::array::from_fn(|k| cs * a.1[k] + sn * a.2[k]));
                let go: P3 = std::array::from_fn(|k| b.0[k] - a.0[k]);
                let n: P3 = std::array::from_fn(|k| d[k] / l * len(go) - grow * go[k] / len(go).max(1e-9));
                // a leg's thickness changes in small steps, which would show as bands
                let n = if part > 0 { d } else { n };
                let m = len(n).max(1e-9);
                out.push(Spot { p: std::array::from_fn(|k| (c[k] + d[k]) as f32), n: std::array::from_fn(|k| (n[k] / m) as f32), part });
            }
        }
    }
}

/// Draws every picture again as a level camera at its nominal angle sees the model, each spot with the colour its own
/// place has in the original. A leg on a picture's far side takes the picture that shows it best.
#[allow(clippy::too_many_arguments)]
fn level(v: &mut Views, shape: &Shape, plan: &Plan, pics: &[Pic], bodies: &[Mask], ids: &[usize], back: &dyn Fn(P3) -> P3, top: P2) {
    let [l, w, h] = v.size;
    let px = 760.0 / l.max(w).max(h);
    let gap = 0.7 / px;
    let mut spots = Vec::new();
    let mut course: Vec<(P3, P3, P3)> = shape.body.iter().map(|b| (b.0, [0.0, b.1, 0.0], if shape.upright { [b.2, 0.0, 0.0] } else { [0.0, 0.0, b.2] })).collect();
    let none = |c: &(P3, P3, P3)| (c.0, [0.0; 3], [0.0; 3]);
    let (a, b) = (none(&course[0]), none(&course[course.len() - 1]));
    course.insert(0, a);
    course.push(b);
    rings(&course, gap, 0, &mut spots);
    for (k, leg) in shape.legs.iter().enumerate() {
        let n = leg.p.len();
        let mut c: Vec<(P3, P3, P3)> = (0..n)
            .map(|i| {
                let (a, b) = (leg.p[i.saturating_sub(1)], leg.p[(i + 1).min(n - 1)]);
                let d = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
                let m = (d[0] * d[0] + d[1] * d[1] + d[2] * d[2]).sqrt().max(1e-9);
                let flat = d[0].hypot(d[1]).max(1e-9);
                let side = [-d[1] / flat, d[0] / flat, 0.0];
                let up = [side[1] * d[2] / m, -side[0] * d[2] / m, (side[0] * d[1] - side[1] * d[0]) / m];
                let r = leg.p[i][3];
                ([leg.p[i][0], leg.p[i][1], leg.p[i][2]], side.map(|q| q * r), up.map(|q| q * r))
            })
            .collect();
        c.push(none(&c[n - 1]));
        rings(&c, gap, k as u16 + 1, &mut spots);
    }
    let cams: Vec<Cam> = pics.iter().map(|p| p.cam(plan, p.turn, p.pitch)).collect();
    // the body keeps its face where the picture has it: a picture's turn is measured on the legs only
    let still: Vec<Cam> = pics.iter().map(|p| p.cam(plan, 0.0, p.pitch)).collect();
    let boxes: Vec<[f64; 4]> = bodies
        .iter()
        .map(|m| {
            let e = |s: Vec<Option<(f64, f64)>>| (s.iter().position(|q| q.is_some()).unwrap_or(0) as f64, s.iter().rposition(|q| q.is_some()).unwrap_or(0) as f64 + 1.0);
            let ((x0, x1), (y0, y1)) = (e(spans(m, false)), e(spans(m, true)));
            [x0, x1, y0, y1]
        })
        .collect();
    // The legs say little about how far a picture looks down on the body: its own outline says it better.
    let some: Vec<P3> = spots.iter().filter(|s| s.part == 0).step_by((spots.iter().filter(|s| s.part == 0).count() / 5000).max(1)).map(|s| back([s.p[0] as f64, s.p[1] as f64, s.p[2] as f64])).collect();
    let fits: Vec<(Cam, P2)> = (0..pics.len())
        .map(|i| {
            let turn = if pics[i].turn.abs() > 12.0 { 0.0 } else { pics[i].turn };
            let (m, whole) = (&bodies[i], &pics[i].m);
            // on a coarse grid of 3 pixels
            let (gw, gh) = (m.w / 3 + 1, m.h / 3 + 1);
            let cell = |x: usize, y: usize, q: &Mask| q.m[(y * 3 + 1).min(q.h - 1) * q.w + (x * 3 + 1).min(q.w - 1)];
            let mut best = (i64::MIN, pics[i].cam(plan, turn, pics[i].pitch), [0.0; 2]);
            for step in -5..=5i32 {
                let pitch = pics[i].pitch + 3.0 * step as f64;
                if !(0.0..=40.0).contains(&pitch) {
                    continue;
                }
                let cam = pics[i].cam(plan, turn, pitch);
                let at: Vec<P2> = some.iter().map(|&p| cam.uv(p)).collect();
                for dy in -8..=8i32 {
                    for dx in -3..=3i32 {
                        let mut hit = vec![false; gw * gh];
                        let mut out = 0i64;
                        for q in &at {
                            let (x, y) = ((q[0] / 3.0).floor() as i64 + dx as i64, (q[1] / 3.0).floor() as i64 + dy as i64);
                            if x >= 0 && y >= 0 && x < gw as i64 && y < gh as i64 {
                                hit[y as usize * gw + x as usize] = true;
                            } else {
                                out += 1;
                            }
                        }
                        let mut score = -(out * 20 / at.len().max(1) as i64) - (dx.abs() + dy.abs() + step.abs()) as i64;
                        for y in 0..gh {
                            for x in 0..gw {
                                score += match (hit[y * gw + x], cell(x, y, m), cell(x, y, whole)) {
                                    (true, true, _) => 1,
                                    (true, false, false) | (false, true, _) => -2,
                                    _ => 0,
                                };
                            }
                        }
                        if score > best.0 {
                            best = (score, cam, [3.0 * dx as f64, 3.0 * dy as f64]);
                        }
                    }
                }
            }
            (best.1, best.2)
        })
        .collect();
    let cuts: Vec<&Cut> = v.front.iter().chain(v.back.iter()).chain(std::iter::once(&v.left)).chain(v.right.iter()).chain(v.angled.iter().map(|a| &a.1)).collect();
    let clean = |c: &Cut| {
        // the drawn outline is left out: it would run along the middle of a leg that is seen from another side
        let q = pad(&c.mask, 1);
        let d = dist_to(&q.m.iter().map(|b| !b).collect::<Vec<_>>(), q.w, q.h);
        let edge = 0.008 * c.mask.w.max(c.mask.h) as f64;
        let keep: Vec<bool> = (0..c.mask.m.len()).map(|i| d[(i / c.mask.w + 1) * q.w + i % c.mask.w + 1] > edge).collect();
        spread(&c.img, &keep)
    };
    let imgs: Vec<Img> = cuts.iter().map(|c| clean(c)).collect();
    let above = clean(v.top.as_ref().unwrap());
    let body_at = |i: usize, p: P3, cam: &Cam| -> P2 {
        if !shape.upright {
            let q = fits[i].0.uv(back(p));
            return [q[0] + fits[i].1[0], q[1] + fits[i].1[1]];
        }
        // a body that stands upright: its box in the model onto its box in the picture
        let (a, b) = (shape.foot, shape.body[shape.body.len() - 1].0[2]);
        let wide = shape.body.iter().map(|s| (s.1 * cam.right[1]).hypot(s.2 * cam.right[0])).fold(0.0, f64::max);
        let m = shape.body[shape.body.len() / 2].0;
        let u = (p[0] - m[0]) * cam.right[0] + (p[1] - m[1]) * cam.right[1];
        let [x0, x1, y0, y1] = boxes[i];
        [0.5 * (x0 + x1) + 0.5 * (x1 - x0) * u / wide.max(1e-9), y1 + (y0 - y1) * (p[2] - a) / (b - a).max(1e-9)]
    };
    // which part each picture shows where: a spot takes its colour only from a picture that sees it
    let place = |i: usize, s: &Spot| -> (P2, f64) {
        let p = [s.p[0] as f64, s.p[1] as f64, s.p[2] as f64];
        let cam = if s.part == 0 && pics[i].turn.abs() > 12.0 { &still[i] } else { &cams[i] };
        let b = back(p);
        let deep = (b[0] * cam.toward[0] + b[1] * cam.toward[1]) * cam.cos + b[2] * cam.sin;
        (if s.part == 0 { body_at(i, p, cam) } else { cam.uv(b) }, deep)
    };
    let shown: Vec<Vec<(f64, u16)>> = (0..pics.len())
        .map(|i| {
            let (pw, ph) = (pics[i].m.w, pics[i].m.h);
            let mut b = vec![(f64::MIN, u16::MAX); pw * ph];
            for s in &spots {
                let (q, d) = place(i, s);
                if q[0] >= 0.0 && q[1] >= 0.0 && q[0] < pw as f64 && q[1] < ph as f64 {
                    let e = &mut b[q[1] as usize * pw + q[0] as usize];
                    if d > e.0 {
                        *e = (d, s.part);
                    }
                }
            }
            b
        })
        .collect();
    let white: Vec<[u8; 3]> = cuts
        .iter()
        .map(|c| {
            let mut out: [Vec<u8>; 3] = Default::default();
            c.img.px.iter().zip(&c.mask.m).filter(|(_, &m)| !m).for_each(|(p, _)| (0..3).for_each(|k| out[k].push(p[k])));
            out.map(|mut v| { v.sort_unstable(); v.get(v.len() / 2).copied().unwrap_or(255) })
        })
        .collect();
    // the colour picture i has for a spot, if it sees it
    let raw = |i: usize, s: &Spot| -> Option<[f32; 3]> {
        let (q, d) = place(i, s);
        let (pw, ph) = (pics[i].m.w as f64, pics[i].m.h as f64);
        if q[0] < -1.0 || q[1] < -1.0 || q[0] > pw + 1.0 || q[1] > ph + 1.0 {
            return None;
        }
        let (x, y) = (q[0].clamp(0.0, pw - 1.0), q[1].clamp(0.0, ph - 1.0));
        let (top, part) = shown[i][y as usize * pics[i].m.w + x as usize];
        if part != s.part && part != u16::MAX && top > d + 2.0 {
            return None;
        }
        let img = &imgs[i];
        let c = img.sample((q[0] / pw * img.w as f64 - 0.5).clamp(0.0, img.w as f64 - 1.0) as f32, (q[1] / ph * img.h as f64 - 0.5).clamp(0.0, img.h as f64 - 1.0) as f32);
        // a gap between two legs is not a white leg
        let gap = s.part > 0 && (0..3).all(|k| (c[k] - white[i][k] as f32).abs() < 10.0);
        (!gap).then_some(c)
    };
    let raw_above = |s: &Spot| -> [f32; 3] {
        let q = back([s.p[0] as f64, s.p[1] as f64, s.p[2] as f64]);
        let q = [(q[0] / top[0] + 0.5) * above.w as f64, (0.5 - q[1] / top[1]) * above.h as f64];
        above.sample((q[0] - 0.5).clamp(0.0, above.w as f64 - 1.0) as f32, (q[1] - 0.5).clamp(0.0, above.h as f64 - 1.0) as f32)
    };
    // a spot's direction as picture i (the last one = from above) sees it: right, up, toward
    let facing = |i: usize, s: &Spot| -> P3 {
        let n = [s.n[0] as f64, s.n[1] as f64, s.n[2] as f64];
        if i == pics.len() {
            return n;
        }
        let a = pics[i].yaw.to_radians();
        [-a.sin() * n[0] + a.cos() * n[1], n[2], a.cos() * n[0] + a.sin() * n[1]]
    };
    let lights: Vec<[f64; 3]> = (0..=pics.len())
        .map(|i| {
            let every = (spots.iter().filter(|s| s.part == 0).count() / 6000).max(1);
            let samples: Vec<(P3, f64)> = spots
                .iter()
                .filter(|s| s.part == 0)
                .step_by(every)
                .filter_map(|s| {
                    let n = facing(i, s);
                    let c = if n[2] < 0.15 { None } else if i == pics.len() { Some(raw_above(s)) } else { raw(i, s) }?;
                    Some((n, (0.3 * c[0] as f64 + 0.59 * c[1] as f64 + 0.11 * c[2] as f64 + 8.0).ln()))
                })
                .collect();
            light(&samples)
        })
        .collect();
    let level = lights.iter().map(|l| l[0]).sum::<f64>() / lights.len() as f64;
    let even = |i: usize, s: &Spot, c: [f32; 3]| -> [f32; 3] {
        let (n, l) = (facing(i, s), lights[i]);
        // a side that is really darker keeps its colour
        let base = if (l[0] - level).abs() < 0.12 { l[0] - level } else { 0.0 };
        let gain = (-(base + l[1] * n[0] + l[2] * (1.0 - n[2].max(0.0)))).exp().clamp(0.65, 1.5) as f32;
        c.map(|q| (q * gain).min(255.0))
    };
    let colour = |i: usize, s: &Spot| raw(i, s).map(|c| even(i, s, c));
    let draw = |view: Option<usize>| -> Cut {
        let yaw = view.map_or(0.0, |i| pics[i].yaw).to_radians();
        let (right, up, toward) = match view {
            Some(_) => ([-yaw.sin(), yaw.cos(), 0.0], [0.0, 0.0, 1.0], [yaw.cos(), yaw.sin(), 0.0]),
            None => ([1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]),
        };
        let dot = |a: [f32; 3], b: P3| a[0] as f64 * b[0] + a[1] as f64 * b[1] + a[2] as f64 * b[2];
        let (u0, u1) = match view {
            Some(_) if (yaw.sin() * yaw.cos()).abs() > 1e-6 => spots.iter().map(|s| dot(s.p, right)).fold((f64::MAX, f64::MIN), |q, u| (q.0.min(u), q.1.max(u))),
            Some(_) => { let e = 0.5 * if yaw.cos().abs() > 0.5 { w } else { l }; (-e, e) }
            None => (-0.5 * l, 0.5 * l),
        };
        let (v0, v1) = if view.is_some() { (0.0, h) } else { (-0.5 * w, 0.5 * w) };
        let (pw, ph) = ((((u1 - u0) * px).round() as usize).max(8), (((v1 - v0) * px).round() as usize).max(8));
        let mut buf = vec![(f64::MIN, usize::MAX); pw * ph];
        for (i, s) in spots.iter().enumerate() {
            if dot(s.n, toward) < -0.25 {
                continue;
            }
            let (x, y) = ((dot(s.p, right) - u0) / (u1 - u0) * pw as f64, (v1 - dot(s.p, up)) / (v1 - v0) * ph as f64);
            if x < 0.0 || y < 0.0 || x >= pw as f64 || y >= ph as f64 {
                continue;
            }
            let b = &mut buf[y as usize * pw + x as usize];
            let d = dot(s.p, toward);
            if d > b.0 {
                *b = (d, i);
            }
        }
        // single pixels the rings missed
        let was = buf.clone();
        for y in 1..ph - 1 {
            for x in 1..pw - 1 {
                if was[y * pw + x].1 == usize::MAX {
                    let near: Vec<(f64, usize)> = [(0, 1), (1, 0), (1, 2), (2, 1), (0, 0), (2, 2), (0, 2), (2, 0)].iter().map(|(a, b)| was[(y + a - 1) * pw + x + b - 1]).filter(|q| q.1 != usize::MAX).collect();
                    if near.len() >= 5 {
                        buf[y * pw + x] = near[0];
                    }
                }
            }
        }
        let mut out = Cut { img: Img::new(pw, ph, [255; 3]), mask: Mask { w: pw, h: ph, m: buf.iter().map(|b| b.1 != usize::MAX).collect() } };
        let mut done = vec![false; pw * ph];
        for (k, b) in buf.iter().enumerate().filter(|(_, b)| b.1 != usize::MAX) {
            let s = &spots[b.1];
            let c = match view {
                None => {
                    // the face is the front picture's: drawn from above, its eyes sit elsewhere
                    let face = s.part == 0 && s.n[0] > 0.15 && (shape.upright || s.p[0] > shape.body[0].0[0] as f32 + 0.6 * (shape.body[shape.body.len() - 1].0[0] - shape.body[0].0[0]) as f32);
                    (face && pics[0].yaw == 0.0).then(|| colour(0, s)).flatten().or_else(|| Some(even(pics.len(), s, raw_above(s))))
                }
                Some(i) => {
                    if s.part == 0 {
                        colour(i, s)
                    } else if s.n[2] > 0.75 {
                        Some(even(pics.len(), s, raw_above(s)))
                    } else {
                        // the picture that shows this spot best, whichever one is drawn: so all of them agree
                        let leg = ids[s.part as usize - 1];
                        let mut o: Vec<(f64, usize)> = (0..pics.len()).map(|j| (facing(j, s)[2] * plan.seen(leg, &cams[j]), j)).filter(|q| q.0 > 0.05).collect();
                        o.sort_by(|a, b| b.0.total_cmp(&a.0));
                        o.into_iter().find_map(|(_, j)| colour(j, s))
                    }
                }
            };
            if let Some(c) = c {
                out.img.px[k] = c.map(|q| q.round().clamp(0.0, 255.0) as u8);
                done[k] = true;
            }
        }
        // what no picture sees takes the colour next to it on the same part, then any
        for same in [true, false] {
            let part = |i: usize| spots.get(buf[i].1).map(|s| s.part);
            let mut queue: std::collections::VecDeque<usize> = (0..pw * ph).filter(|&i| done[i]).collect();
            while let Some(i) = queue.pop_front() {
                let (x, y) = (i % pw, i / pw);
                for j in [(x > 0).then(|| i - 1), (x + 1 < pw).then(|| i + 1), (y > 0).then(|| i - pw), (y + 1 < ph).then(|| i + pw)].into_iter().flatten() {
                    if !done[j] && part(j).is_some() && (!same || part(j) == part(i)) {
                        done[j] = true;
                        out.img.px[j] = out.img.px[i];
                        queue.push_back(j);
                    }
                }
            }
        }
        out
    };
    let flat = draw(None);
    let mut done = (0..pics.len()).map(|i| draw(Some(i))).collect::<Vec<_>>().into_iter();
    v.front = v.front.as_ref().map(|_| done.next().unwrap());
    v.back = v.back.as_ref().map(|_| done.next().unwrap());
    v.left = done.next().unwrap();
    v.right = v.right.as_ref().map(|_| done.next().unwrap());
    v.angled.iter_mut().for_each(|a| a.1 = done.next().unwrap());
    v.top = Some(flat);
}

/// The body's bones; the legs' own are written with the legs.
pub fn skeleton(s: &Shape) -> Vec<Chain> {
    let at = |f: f64| {
        let k = if s.upright { 2 } else { 0 };
        let (a, z) = (s.body[0].0[k], s.body[s.body.len() - 1].0[k]);
        let q = a + f * (z - a);
        let b = s.body.iter().min_by(|x, y| (x.0[k] - q).abs().total_cmp(&(y.0[k] - q).abs())).unwrap();
        // the bones are solid as well: they stay well inside the body
        [b.0[0], b.0[1], b.0[2], (0.6 * b.1.min(b.2)).min(0.6 * (b.0[k] - a).abs().min((z - b.0[k]).abs())).max(1e-3)]
    };
    let chain = |name: &str, parent: Option<&str>, joints: Vec<[f64; 4]>| Chain { name: name.into(), parent: parent.map(String::from), joints };
    if s.upright {
        return vec![chain("spine", None, vec![at(0.12), at(0.3), at(0.5)]), chain("head", Some("spine_2"), vec![at(0.5), at(0.8)])];
    }
    // the legs' roots tell the chest from the abdomen behind it and the head in front of it
    let (r, f) = (s.body[0].0[0], s.body[s.body.len() - 1].0[0]);
    let roots = s.legs.iter().map(|l| (l.p[0][0] - r) / (f - r)).fold((1.0f64, 0.0f64), |q, x| (q.0.min(x), q.1.max(x)));
    let (a, b) = (roots.0.clamp(0.05, 0.6), roots.1.clamp(0.4, 0.95));
    let mut out = vec![chain("spine", None, vec![at(a), at(0.5 * (a + b)), at(b)])];
    if b < 0.85 {
        out.push(chain("head", Some("spine_2"), vec![at(b), at(0.9)]));
    }
    if a > 0.15 {
        out.push(chain("abdomen", Some("spine_1"), vec![at(a), at(0.1)]));
    }
    out
}

/// The model's script.
pub fn script(v: &Views, s: &Shape, views: &[&str], angled: &[(String, f64)], cell: f64, color: [f64; 3], source: &str) -> String {
    let f = |x: f64| {
        let t = format!("{x:.4}");
        let t = t.trim_end_matches('0').trim_end_matches('.');
        if t == "-0" || t.is_empty() { "0".to_string() } else { t.to_string() }
    };
    let [l, w, h] = v.size;
    let mut o = String::new();
    let _ = writeln!(o, "# Made by sheet3d from {source}. Metres, Z up, +X is the front, +Y the model's left.");
    let _ = writeln!(o, "# Kind: {}. The body is a loft; each leg is a chain of its own, traced in the picture from above, with its", v.kind.name());
    let _ = writeln!(o, "# heights read from the other pictures. Edit freely: move a leg's points (x, y, z, radius) or its bones below.");
    let _ = writeln!(o, "units(\"m\")\nresolution({})", f(cell));
    let _ = writeln!(o, "L = {}\nW = {}\nH = {}", f(l), f(w), f(h));
    // a straight course, each slice moved to its place: a course that wanders by less than a slice's distance to the
    // next would turn the slices at the body's ends
    let k = if s.upright { 2 } else { 0 };
    let (a, b) = (s.body[0].0[k], s.body[s.body.len() - 1].0[k]);
    let mean = |c: usize| s.body.iter().map(|q| q.0[c]).sum::<f64>() / s.body.len() as f64;
    let (y, e) = (mean(1), mean(2 - k));
    let at = |q: f64| if s.upright { format!("({}, {}, {})", f(e), f(y), f(q)) } else { format!("({}, {}, {})", f(q), f(y), f(e)) };
    // Each round end is an ellipsoid fitted to its slices: right at an end they shrink too fast for a loft to follow.
    let n = s.body.len();
    let size = |i: usize| s.body[i].1 * s.body[i].2;
    let round = |order: Vec<usize>| -> (usize, Option<String>) {
        let tip = s.body[order[0]].0[k];
        let far = |i: usize| (s.body[i].0[k] - tip).abs();
        let mut top = 0;
        while top + 1 < order.len() / 2 && size(order[top + 1]) >= size(order[top]) {
            top += 1;
        }
        let part = &order[..=top.max(2)];
        // width x height = c (2 a d - d^2) at distance d from the tip of an ellipsoid with half-length a
        let sum = |g: &dyn Fn(f64, f64) -> f64| part.iter().map(|&i| g(far(i), size(i))).sum::<f64>();
        let (m2, m3, m4, y1, y2) = (sum(&|d, _| d * d), sum(&|d, _| d * d * d), sum(&|d, _| d.powi(4)), sum(&|d, y| d * y), sum(&|d, y| d * d * y));
        let det = (m2 * m4 - m3 * m3).max(1e-30);
        let (p, q) = ((y1 * m4 - y2 * m3) / det, (y1 * m3 - y2 * m2) / det);
        let reach = far(part[part.len() - 1]).max(1e-6);
        let a = if q > 0.0 { p / (2.0 * q) } else { reach }.clamp(0.6 * reach, 1.5 * reach);
        let last = part[part.len() - 1];
        let ratio = (s.body[last].1 / s.body[last].2.max(1e-9)).sqrt();
        let area = sum(&|d, y| y * (2.0 * a * d - d * d).max(0.0)) / sum(&|d, _| (2.0 * a * d - d * d).max(0.0).powi(2)).max(1e-30) * a * a;
        let near: Vec<usize> = part.iter().copied().filter(|&i| far(i) >= 0.25 * a).collect();
        let near = if near.is_empty() { vec![last] } else { near };
        let shift = near.iter().map(|&i| s.body[i].0[2 - k]).sum::<f64>() / near.len() as f64;
        let c = tip + a * (s.body[last].0[k] - tip).signum();
        let (wide, deep) = (area.sqrt() * ratio, area.sqrt() / ratio);
        let text = if s.upright { format!("ellipsoid({}, {}, {}, at=({}, {}, {}))", f(deep), f(wide), f(a), f(shift), f(y), f(c)) } else { format!("ellipsoid({}, {}, {}, at=({}, {}, {}))", f(a), f(wide), f(deep), f(c), f(y), f(shift)) };
        // a pointed or blunt end is no ellipsoid: it keeps its slices
        let miss = (sum(&|d, y| (y - area * (2.0 * a * d - d * d).max(0.0) / (a * a)).powi(2)) / part.len() as f64).sqrt() / size(last).max(1e-12);
        if miss > 0.035 {
            let least = 0.3 * s.body[last].1.min(s.body[last].2);
            let i = order.iter().copied().find(|&i| s.body[i].1.min(s.body[i].2) >= least || far(i) > 0.05 * (s.body[n - 1].0[k] - s.body[0].0[k])).unwrap_or(order[0]);
            return (i, None);
        }
        (near[0], Some(text))
    };
    // an upright body has its arms at the lower end
    let (first, low) = if s.upright { (0, None) } else { round((0..n).collect()) };
    let (end, high) = round((0..n).rev().collect());
    let (a, b) = (s.body[first].0[k], s.body[end].0[k]);
    let mut last = -1.0;
    let mut cuts = Vec::new();
    for (i, q) in s.body[first..=end].iter().enumerate() {
        let t = (q.0[k] - a) / (b - a);
        if t < last + 0.008 && i < end - first {
            continue;
        }
        last = t;
        cuts.push(format!("({}, {}, {}, 2.1, {})", f(t), f(q.1.max(0.5 * cell)), f(q.2.max(0.5 * cell)), f(q.0[2 - k] - e)));
    }
    let _ = writeln!(o, "\nbody = blend({},", f(0.35 * s.legs.iter().map(|l| l.p[1][3]).fold(0.0, f64::max)));
    let ends: String = low.into_iter().chain(high).map(|e| format!("\n        | add({e}, k=0)")).collect();
    let _ = writeln!(o, "    loft([{}, {}],\n        [{}]{}, cap=0.15){ends},", at(a), at(b), cuts.join(", "), if s.upright { ", up=(1, 0, 0)" } else { "" });
    let bones = skeleton(s);
    for c in &bones {
        let pts: Vec<String> = c.joints.iter().map(|j| format!("({}, {}, {}, {})", f(j[0]), f(j[1]), f(j[2]), f(j[3]))).collect();
        let _ = writeln!(o, "    chain([{}], name=\"{}\"{}),", pts.join(", "), c.name, c.parent.as_ref().map_or(String::new(), |p| format!(", parent=\"{p}\"")));
    }
    // the root bone every leg hangs on: the part of the spine nearest to it
    let spine = &bones[0].joints;
    let parent = |leg: &Leg| {
        let d = |i: usize| (0..3).map(|k| (0.5 * (spine[i][k] + spine[i + 1][k]) - leg.p[0][k]).powi(2)).sum::<f64>();
        format!("spine_{}", (0..spine.len() - 1).min_by(|&a, &b| d(a).total_cmp(&d(b))).unwrap_or(0) + 1)
    };
    for leg in &s.legs {
        let pts: Vec<String> = leg.p.iter().map(|j| format!("({}, {}, {}, {})", f(j[0]), f(j[1]), f(j[2]), f(j[3]))).collect();
        let _ = writeln!(o, "    chain([{}], name=\"{}\", parent=\"{}\", bones=0),", pts.join(", "), leg.name, parent(leg));
    }
    let _ = writeln!(o, ")\n  | mesh(crumbs=0.01)");
    let _ = writeln!(o, "  | mat(\"body\", color=({}, {}, {}), roughness=0.75)", f(color[0]), f(color[1]), f(color[2]));
    let mut paint: Vec<String> = views.iter().map(|n| format!("{n}=\"{n}.png\", {n}_mask=\"{n}_mask.png\"")).collect();
    if !angled.is_empty() {
        let l: Vec<String> = angled.iter().map(|(n, d)| format!("(\"{n}.png\", \"{n}_mask.png\", {})", f(*d))).collect();
        paint.push(format!("angled=[{}]", l.join(", ")));
    }
    let thin = s.legs.iter().map(|l| l.p[l.p.len() / 2][3]).fold(f64::MAX, f64::min);
    let _ = writeln!(o, "  | paint_views(size=(L, W, H), {}, power=8, edge={}{})", paint.join(", "), f(0.3 * thin), if angled.is_empty() { "" } else { ", texture=1" });
    let (mut lift, mut walk) = (Vec::new(), Vec::new());
    for (k, leg) in s.legs.iter().enumerate() {
        let (stem, side) = leg.name.split_once('_').unwrap();
        for (i, q) in leg.joints.windows(2).enumerate() {
            let (a, b) = (leg.p[q[0]], leg.p[q[1]]);
            let par = if i == 0 { parent(leg) } else { format!("{stem}_{i}_{side}") };
            let r = leg.p[q[0]..=q[1]].iter().map(|p| p[3]).sum::<f64>() / (q[1] - q[0] + 1) as f64;
            let _ = writeln!(o, "bone(\"{stem}_{}_{side}\", ({}, {}, {}), ({}, {}, {}), parent=\"{par}\", r={})", i + 1, f(a[0]), f(a[1]), f(a[2]), f(b[0]), f(b[1]), f(b[2]), f(r));
        }
        // up: around the level line across the leg; forward: around the vertical
        let (a, b) = (leg.p[0], leg.p[leg.p.len() - 1]);
        let d = [b[0] - a[0], b[1] - a[1]];
        let m = d[0].hypot(d[1]).max(1e-9);
        let (ux, uy) = (d[1] / m, -d[0] / m);
        let on = if side == "r" { k / 2 % 2 == 0 } else { k / 2 % 2 == 1 };
        let turn = if side == "r" { 1.0 } else { -1.0 } * if on { 12.0 } else { -8.0 };
        let up = if on { 14.0 } else { 0.0 };
        walk.push(format!("{stem}_1_{side}=({}, {}, {})", f(up * ux), f(up * uy), f(if side == "c" { 0.0 } else { turn })));
        lift.push(format!("{stem}_2_{side}=({}, {}, 0)", f(20.0 * ux), f(20.0 * uy)));
    }
    let _ = writeln!(o, "\npose(\"walk\", {})", walk.join(", "));
    let _ = writeln!(o, "pose(\"legs_up\", {})", lift.join(", "));
    o
}
