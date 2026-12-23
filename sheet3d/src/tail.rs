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
