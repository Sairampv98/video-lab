//! A tail on a two-legged character (a dinosaur, a kaiju; CC0 test models, 22 Dec).
//!
//! Three things went wrong with one. Nothing shows a tail's width: from the front and the back it is hidden by the hips
//! or hangs between the legs, so without a top picture the hull made it as wide as the hips, or put a copy behind each
//! leg. The hips were put at the middle of the body and the tail together, so the thigh bones stuck out behind the
//! legs. And it had no bones.
//!
//! The tail is what the side picture shows behind the legs. It is taken to be as wide as it is tall, no wider than the
//! pictures.

use crate::img::Mask;
use crate::prep::{Kind, Views};
use crate::skel::Chain;

pub struct Tail {
    /// where the body ends and the tail starts, along x (the front is +x)
    pub root: f64,
    /// (x, middle z, thickness) from the root to the tip
    pub line: Vec<(f64, f64, f64)>,
}

/// Runs of filled pixels in column u, from the top: (first, one past the last).
fn runs(m: &Mask, u: usize) -> Vec<(usize, usize)> {
    let (mut out, mut start) = (Vec::new(), None);
    for j in 0..=m.h {
        match (j < m.h && m.m[j * m.w + u], start) {
            (true, None) => start = Some(j),
            (false, Some(s)) => {
                out.push((s, j));
                start = None;
            }
            _ => {}
        }
    }
    out
}

pub fn find(v: &Views) -> Option<Tail> {
    if v.kind != Kind::Biped {
        return None;
    }
    let [l, _, h] = v.size;
    let m = &v.left.mask;
    // the side picture's first column is the front of the character
    let x_of = |u: usize| l * (0.5 - (u as f64 + 0.5) / m.w as f64);
    let row = |z: f64| (((1.0 - z / h) * m.h as f64) as usize).min(m.h - 1);
    // the foot, and the leg above it: from the ground up, the run of each row that goes on from the one below
    let first = (row(0.04 * h)..m.h).flat_map(|j| (0..m.w).filter(move |&u| m.m[j * m.w + u])).fold(None, |e: Option<(usize, usize)>, u| Some(e.map_or((u, u), |(a, b)| (a.min(u), b.max(u)))))?;
    let foot = first.1 - first.0 + 1;
    let (mut a, mut b) = first;
    let mut back = b;
    for j in (row(0.45 * h)..row(0.04 * h)).rev() {
        let on = |u: usize| m.m[j * m.w + u];
        let Some(c) = (a..=b).filter(|&u| on(u)).min_by_key(|&u| (2 * u).abs_diff(a + b)) else { break };
        let (mut p, mut q) = (c, c);
        while p > 0 && on(p - 1) {
            p -= 1;
        }
        while q + 1 < m.w && on(q + 1) {
            q += 1;
        }
        // where the row suddenly grows, the body or the tail begins
        if q - p + 1 > (2 * foot).max(m.w / 8) {
            break;
        }
        (a, b) = (p, q);
        back = back.max(b);
    }
    let last = (0..m.w).rev().find(|&u| !runs(m, u).is_empty())?;
    // a tail reaches well behind the legs; a bun, a cape or a rucksack does not
    if l * (last as f64 - back as f64) / (m.w as f64) < 0.3 * h {
        return None;
    }
    let mut line = Vec::new();
    for u in back + 1..=last {
        let Some(r) = runs(m, u).into_iter().max_by_key(|r| r.1 - r.0) else { continue };
        let z = |j: f64| h * (1.0 - j / m.h as f64);
        line.push((x_of(u), z(0.5 * (r.0 + r.1) as f64), h * (r.1 - r.0) as f64 / m.h as f64));
    }
    // and it is thin: at its middle less than a third of the height, and thinner there than at its root
    let mid = line.get(line.len() / 2)?.2;
    (mid < 0.33 * h && mid <= line.first()?.2 * 1.1).then(|| Tail { root: x_of(back), line })
}

/// The outline from above for a character with a tail and no top picture: free over the body, which the front and side
/// pictures shape, and as wide as the tail is tall behind it.
pub fn top_outline(v: &Views, t: &Tail) -> Mask {
    let [l, w, _] = v.size;
    let tw = v.left.mask.w;
    let th = ((w / l) * tw as f64).round().max(8.0) as usize;
    let mut m = Mask { w: tw, h: th, m: vec![false; tw * th] };
    for c in 0..tw {
        // picture right = +x (the front)
        let x = l * ((c as f64 + 0.5) / tw as f64 - 0.5);
        let half = if x >= t.root {
            w
        } else {
            t.line.iter().min_by(|a, b| (a.0 - x).abs().total_cmp(&(b.0 - x).abs())).map_or(w, |p| 0.5 * p.2)
        };
        for r in 0..th {
            let y = w * (0.5 - (r as f64 + 0.5) / th as f64);
            m.m[r * tw + c] = y.abs() <= half;
        }
    }
    m
}

/// Boxes that cut away the ghost of each arm. The front picture shows an arm held out to the side, but not how far
/// forward it is, and a character with a tail has a body so long that the hull carries the arm's outline back over the
/// hips as a ledge. What is beside the body at the arm's height, and is not near the arm, goes.
pub fn arm_ghosts(v: &Views, chains: &[Chain]) -> Vec<String> {
    let mut out = Vec::new();
    let Some(front) = v.front.as_ref().map(|c| &c.mask) else { return out };
    if !chains.iter().any(|c| c.name == "tail") || v.kind != Kind::Biped {
        return out;
    }
    let [l, w, h] = v.size;
    let Some(arm) = chains.iter().find(|c| c.name == "arm_l") else { return out };
    let (a, b) = (arm.joints[0], arm.joints[arm.joints.len() - 1]);
    if b[1] - a[1] < 0.05 * w {
        return out;
    }
    // the arm's thickness in the front picture, column by column; where it joins the body or a hip it is much thicker
    let mut cols: Vec<(f64, f64, f64)> = Vec::new();
    for k in 0..40 {
        let t = k as f64 / 39.0;
        let (y, z) = (a[1] + t * (b[1] - a[1]), a[2] + t * (b[2] - a[2]));
        // the picture is mirrored for the character's left arm; both arms are taken to be alike
        let u = (((y / w + 0.5) * front.w as f64) as usize).min(front.w - 1);
        let top = |j: usize| h * (1.0 - j as f64 / front.h as f64);
        if let Some(r) = runs(front, u).into_iter().find(|r| top(r.0) + 0.02 * h >= z && top(r.1) - 0.02 * h <= z) {
            cols.push((y, top(r.1), top(r.0)));
        }
    }
    let mut thick: Vec<f64> = cols.iter().map(|c| c.2 - c.1).collect();
    if thick.len() < 8 {
        return out;
    }
    thick.sort_by(f64::total_cmp);
    let med = thick[thick.len() / 2];
    cols.retain(|c| c.2 - c.1 < 2.0 * med);
    let (y0, lo, hi) = cols.iter().fold((f64::MAX, f64::MAX, f64::MIN), |e, c| (e.0.min(c.0), e.1.min(c.1), e.2.max(c.2)));
    let (m, d) = (0.01 * h, 0.75 * med);
    let (x0, x1) = (a[0].min(b[0]) - d, a[0].max(b[0]) + d);
    let g = |x: f64| format!("{:.4}", x);
    for (p, q) in [(-0.55 * l, x0), (x1, 0.55 * l)] {
        for side in [1.0, -1.0] {
            let (ya, yb) = (y0, 0.55 * w);
            out.push(format!("box(({}, {}, {}), at=({}, {}, {}))", g(q - p), g(yb - ya), g(hi - lo + 2.0 * m), g(0.5 * (p + q)), g(side * 0.5 * (ya + yb)), g(0.5 * (lo + hi))));
        }
    }
    out
}

/// A short round tail (a hare's or a rabbit's puff, a bob) on a two-legged character.
///
/// From the front and the back it is inside the body's outline, so the hull made it as wide as the hips: a shelf across
/// the back with the puff painted on it. The side picture shows it as a lump on the back below the waist, where the
/// back edge steps out and, lower down, steps back in. It is taken out of the side outline the hull uses and added back as a ball
/// as tall as the lump, reaching as far back. In the hare's back picture the puff, drawn lighter, is 6.3 cm wide and
/// 7.2 cm tall, so as wide as it is tall is near enough. The ball is joined to the body without blending: a smooth join
/// grew spikes along the seam, because the hull's field is not a true distance outside its surface.
#[derive(Clone, Debug)]
pub struct Puff {
    /// the lump's rows in the side mask, top to bottom, and the body's back edge (a column) at each end
    rows: (usize, usize),
    edge: (f64, f64),
    /// the ball: centre (x, z) and radius
    pub x: f64,
    pub z: f64,
    pub r: f64,
    /// how far it stands behind the body's line
    pub out: f64,
}

pub fn find_puff(v: &Views) -> Option<Puff> {
    if v.kind != Kind::Biped || find(v).is_some() {
        return None;
    }
    let [l, _, h] = v.size;
    let m = &v.left.mask;
    let row = |z: f64| (((1.0 - z / h) * m.h as f64) as usize).min(m.h - 1);
    let z_of = |j: f64| h * (1.0 - (j + 0.5) / m.h as f64);
    let x_of = |u: f64| l * (0.5 - (u + 0.5) / m.w as f64);
    // the back edge of each row (the side picture's first column is the front)
    let edge = |j: usize| (0..m.w).rev().find(|&u| m.m[j * m.w + u]).map_or(0.0, |u| u as f64);
    let (top, bottom) = (row(0.6 * h), row(0.15 * h));
    let step = 0.015 * m.h as f64;
    // the lump starts where the back edge steps out by more than 1.5% of the height within three rows, and ends where
    // it steps back in as far: the notch above and below it
    let out_at = (top + 3..=bottom).find(|&j| edge(j) - edge(j - 3) > step)?;
    let a = (out_at - 3..=out_at).rev().find(|&j| j > 0 && edge(j) - edge(j - 1) > 0.5 * step).unwrap_or(out_at);
    let tall_max = (0.16 * m.h as f64) as usize;
    let in_at = (a + 1..=(a + tall_max).min(bottom)).find(|&j| edge(j - 1) - edge((j + 2).min(m.h - 1)) > step)?;
    let b = (in_at..=(in_at + 3).min(m.h - 1)).find(|&j| edge(j) - edge(j + 1) > 0.5 * step).unwrap_or(in_at);
    let (first, last) = (a, b);
    let tall = (last - first) as f64 / m.h as f64;
    if !(0.03..=0.16).contains(&tall) {
        return None;
    }
    // the body's line under the lump runs from the back edge just above it to the one just below
    let edges = (edge(first - 1), edge((last + 1).min(m.h - 1)));
    let line = |k: usize| edges.0 + (edges.1 - edges.0) * (k - first) as f64 / (last - first).max(1) as f64;
    let mut back = (0.0f64, first);
    for k in first..=last {
        if edge(k) - line(k) > back.0 {
            back = (edge(k) - line(k), k);
        }
    }
    let r = 0.5 * h * tall;
    // and it is a lump: it stands out about as far as it is tall, not a hanging tail that only touches the body
    let out = l * back.0 / m.w as f64;
    if !(0.25..=1.0).contains(&(out / (2.0 * r))) {
        return None;
    }
    Some(Puff { rows: (first, last), edge: edges, x: x_of(edge(back.1)) + r, z: z_of(0.5 * (first + last) as f64), r, out })
}

/// The side outline without the lump: behind the body's line between the notches, nothing.
pub fn without_puff(m: &mut Mask, p: &Puff) {
    let (a, b) = p.rows;
    for j in a..=b.min(m.h - 1) {
        let edge = p.edge.0 + (p.edge.1 - p.edge.0) * (j - a) as f64 / (b - a).max(1) as f64;
        for u in (edge.ceil() as usize).min(m.w)..m.w {
            m.m[j * m.w + u] = false;
        }
    }
}

pub fn puff_strokes(p: &Puff, f: &dyn Fn(f64) -> String) -> String {
    format!(
        "  # a round tail, taken out of the side outline (left_hull_mask.png) and added back as a ball as wide as it is tall; to undo, delete this line and use left=\"left_mask.png\"\n  | add(ellipsoid({}, {}, {}, at=({}, 0, {})), k={})\n",
        f(p.r),
        f(p.r),
        f(p.r),
        f(p.x),
        f(p.z),
        0
    )
}
