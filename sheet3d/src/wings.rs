//! Wings held out to the sides (birds, dragons; CC0 test models, 22 Dec).
//!
//! A wing is a thin sheet: wide from above, a thin line from the front, and hidden against the body from the side. The
//! body's hull lost it twice: the round barrel that shapes a body along X cut it off, and what was left was thinner
//! than one cell of the grid. So the wings are a hull of their own, from the outline above and the outline in front,
//! never thinner than the grid can hold, and the body's hull uses a front outline without them. Without a top picture
//! nothing shows a wing's shape, so nothing is found.

use crate::img::Mask;
use crate::prep::{Kind, Views};
use crate::skel::Chain;

pub struct Wings {
    /// where the wings start: half the body's width (model units)
    pub root: f64,
    /// the front outline without the wings, for the body's hull
    pub body_front: Mask,
    /// the wings alone, from the front and from above
    pub front: Mask,
    pub top: Mask,
    /// bones, from the body out to each wing's tip
    pub chains: Vec<Chain>,
    /// tilted wings: the side outline shapes them too (a flat wing is too thin in it)
    pub tilted: bool,
}

fn median(mut a: Vec<f64>) -> Option<f64> {
    a.sort_by(|x, y| x.total_cmp(y));
    a.get(a.len() / 2).copied()
}

/// First and last filled index of a line of pixels, and how many are filled.
fn ends(it: impl Iterator<Item = bool>) -> Option<(usize, usize, usize)> {
    let (mut a, mut b, mut n) = (None, 0, 0);
    for (i, on) in it.enumerate() {
        if on {
            a.get_or_insert(i);
            b = i;
            n += 1;
        }
    }
    a.map(|a| (a, b + 1, n))
}

/// Half the body's width if the character has wings held out, seen in the front and top pictures. Arms held out are as
/// thick as they are wide from above; a wing is several times wider. A four-legged character has no arms, so there a
/// wing may also be tilted up (as thick from the front as it is wide from above), if it is clear of the ground.
pub fn root(v: &Views) -> Option<f64> {
    measure(v).map(|m| m.0)
}

/// (half the body's width, whether the wings are tilted)
fn measure(v: &Views) -> Option<(f64, bool)> {
    if v.kind == Kind::Prop {
        return None;
    }
    let [l, w, h] = v.size;
    let (f, t) = (&v.front.as_ref()?.mask, &v.top.as_ref()?.mask);
    let y_f = |u: usize| w * ((u as f64 + 0.5) / f.w as f64 - 0.5);
    let y_t = |r: usize| w * (0.5 - (r as f64 + 0.5) / t.h as f64);
    let thick: Vec<f64> = (0..f.w).map(|u| (0..f.h).filter(|&j| f.m[j * f.w + u]).count() as f64 * h / f.h as f64).collect();
    let typical = median((0..f.w).filter(|&u| y_f(u).abs() > 0.25 * w && y_f(u).abs() < 0.475 * w).map(|u| thick[u]).collect())?;
    let root = (0..f.w).filter(|&u| thick[u] > (2.5 * typical).max(0.2 * h)).map(|u| y_f(u).abs()).fold(0.0, f64::max);
    if root <= 0.0 || root > 0.3 * w {
        return None;
    }
    let (mut ratio, mut chord, mut fill) = (Vec::new(), Vec::new(), Vec::new());
    for r in 0..t.h {
        let y = y_t(r);
        if y.abs() <= root || y.abs() > 0.475 * w {
            continue;
        }
        let Some((a, b, n)) = ends((0..t.w).map(|u| t.m[r * t.w + u])) else { continue };
        let c = (b - a) as f64 * l / t.w as f64;
        let u = (((y / w + 0.5) * f.w as f64) as usize).min(f.w - 1);
        ratio.push(c / thick[u].max(h / f.h as f64));
        chord.push(c);
        fill.push(n as f64 / (b - a) as f64);
    }
    // legs of a spider spread out like wings do, but leave gaps between them
    // a fish's side fins are shorter along the body than wings
    let least = if v.kind == Kind::Legless { 0.03 } else { 0.1 };
    if median(chord)? <= least * l || median(fill)? <= 0.7 {
        return None;
    }
    let ratio = median(ratio)?;
    let low = (0..f.w).filter(|&u| y_f(u).abs() > root + 0.05 * w).filter_map(|u| ends((0..f.h).map(|j| f.m[j * f.w + u]))).map(|e| h * (1.0 - e.1 as f64 / f.h as f64)).fold(f64::MAX, f64::min);
    let tilted = ratio <= 2.5;
    // a body without legs has no arms either: whatever stands out to the sides is a fin
    (!tilted || v.kind == Kind::Legless || (v.kind == Kind::Quadruped && ratio > 0.5 && low > 0.2 * h)).then_some((root, tilted))
}

/// The wings' outlines and bones; `cell` is the size of the model grid's cells.
pub fn find(v: &Views, cell: f64) -> Option<Wings> {
    let (root, tilted) = measure(v)?;
    let [l, w, h] = v.size;
    let (f, t) = (&v.front.as_ref()?.mask, &v.top.as_ref()?.mask);
    let y_f = |u: usize| w * ((u as f64 + 0.5) / f.w as f64 - 0.5);
    let y_t = |r: usize| w * (0.5 - (r as f64 + 0.5) / t.h as f64);
    let px = h / f.h as f64;
    let least = (2.4 * cell / px).max(4.0);
    let mut body_front = Mask { w: f.w, h: f.h, m: f.m.clone() };
    let mut front = Mask { w: f.w, h: f.h, m: vec![false; f.m.len()] };
    let mut top = Mask { w: t.w, h: t.h, m: vec![false; t.m.len()] };
    let mut chains = Vec::new();
    // a fish's side fins often hang down, and start further in than the body's widest point
    let fish = v.kind == Kind::Legless;
    for (sign, side) in [(1.0, "l"), (-1.0, "r")] {
        // each column of the front outline, from the root outward: its middle and its thickness, at least the grid's
        let mut us: Vec<usize> = (0..f.w).filter(|&u| y_f(u) * sign > root).collect();
        us.sort_by(|&a, &b| y_f(a).abs().total_cmp(&y_f(b).abs()));
        let mut spans: Vec<(usize, f64, f64)> = Vec::new();
        let mut cut: Vec<(usize, usize, usize)> = Vec::new();
        for &u in us.iter().filter(|_| !fish) {
            // the topmost run of the column is the wing; a hip or a foot below it stays with the body
            let Some(a) = (0..f.h).find(|&j| f.m[j * f.w + u]) else { continue };
            let b = (a..f.h).find(|&j| !f.m[j * f.w + u]).unwrap_or(f.h);
            if h * (1.0 - a as f64 / f.h as f64) < 0.3 * h {
                continue;
            }
            spans.push((u, 0.5 * (a + b) as f64, 0.5 * ((b - a) as f64).max(least)));
            cut.push((u, a, b));
        }
        if fish {
            // from the tip inward, always the run that goes on from the one before: a bulge of the body's side can lie
            // above the fin in the same column
            let mut last: Option<(usize, usize)> = None;
            for &u in us.iter().rev() {
                let mut best: Option<(usize, usize)> = None;
                let mut j = 0;
                while j < f.h {
                    if !f.m[j * f.w + u] {
                        j += 1;
                        continue;
                    }
                    let a = j;
                    while j < f.h && f.m[j * f.w + u] {
                        j += 1;
                    }
                    let near = last.is_none_or(|(p, q)| a <= q + 2 && j + 2 >= p);
                    if near && best.is_none_or(|(p, q)| j - a > q - p) {
                        best = Some((a, j));
                    }
                }
                match best {
                    Some((a, b)) => {
                        spans.push((u, 0.5 * (a + b) as f64, 0.5 * ((b - a) as f64).max(least)));
                        cut.push((u, a, b));
                        last = best;
                    }
                    None if last.is_some() => break,
                    None => {}
                }
            }
            spans.reverse();
            cut.reverse();
            // the first columns can still be the body's side: they are much thicker than the fin
            let typical = median(spans.iter().map(|q| q.2).collect())?;
            let body = spans.iter().take_while(|q| q.2 > 1.6 * typical).count();
            spans.drain(..body);
            cut.drain(..body);
        }
        // Near the root the topmost run can be a wide head instead of the wing (a chubby dragon's cheeks: the wing's root
        // was put beside the head, and the wing touched the body nowhere). From the tip inward the wing's run goes on
        // from column to column; what lies inside the first jump is not the wing.
        let jump = (1..cut.len()).rev().find(|&i| cut[i - 1].1 > cut[i].2 || cut[i].1 > cut[i - 1].2).unwrap_or(0);
        spans.drain(..jump);
        cut.drain(..jump);
        let hidden = jump > 0;
        for (u, a, b) in cut {
            (a..b).for_each(|j| body_front.m[j * f.w + u] = false);
        }
        let mut rs: Vec<usize> = (0..t.h).filter(|&r| y_t(r) * sign > root && ends((0..t.w).map(|u| t.m[r * t.w + u])).is_some()).collect();
        rs.sort_by(|&a, &b| y_t(a).abs().total_cmp(&y_t(b).abs()));
        let (&(_, m0, n0), &r0) = (spans.first()?, rs.first()?);
        // the wing goes on into the body with the shape it has at its root; a fish's fin with its slope there too
        let (y0, slope) = if fish {
            // a line through the inner two thirds of the fin; its first columns still curve into the body
            let part = &spans[spans.len() / 10..(2 * spans.len() / 3).max(spans.len() / 10 + 1)];
            let n = part.len() as f64;
            let (cy, cm) = (part.iter().map(|q| y_f(q.0).abs()).sum::<f64>() / n, part.iter().map(|q| q.1).sum::<f64>() / n);
            let (a, b) = part.iter().fold((0.0, 0.0), |s, q| (s.0 + (y_f(q.0).abs() - cy) * (q.1 - cm), s.1 + (y_f(q.0).abs() - cy).powi(2)));
            (y_f(spans[0].0).abs(), if b > 0.0 { a / b } else { 0.0 })
        } else {
            (if hidden { y_f(spans[0].0).abs() } else { root }, 0.0)
        };
        spans.extend((0..f.w).filter(|&u| y_f(u) * sign <= y0 && y_f(u) * sign > 0.5 * root && !spans.iter().any(|q| q.0 == u)).map(|u| (u, m0 - slope * (y0 - y_f(u).abs()), n0)).collect::<Vec<_>>());
        for &(u, m, n) in &spans {
            for j in (m - n).round().max(0.0) as usize..((m + n).round() as usize).min(f.h) {
                front.m[j * f.w + u] = true;
            }
        }
        // of a fish only the longest piece of the row: the head can be as wide as the fin's root. Where the head hides the
        // root, from the tip inward the piece that goes on from the row before: a wide head is the longest piece there.
        let mut keep: Vec<(usize, usize)> = vec![(0, t.w); t.h];
        if fish || hidden {
            let mut last: Option<(usize, usize)> = None;
            for &r in rs.iter().rev() {
                let mut pieces = Vec::new();
                let mut s = 0;
                for u in 0..=t.w {
                    if u == t.w || !t.m[r * t.w + u] {
                        if u > s {
                            pieces.push((s, u));
                        }
                        s = u + 1;
                    }
                }
                let shared = |q: &(usize, usize)| match last {
                    Some((a, b)) if !fish => q.1.min(b).saturating_sub(q.0.max(a)),
                    _ => q.1 - q.0,
                };
                // the first of equals, as before
                let mut best = (0, 0);
                for q in pieces {
                    if best == (0, 0) || shared(&q) > shared(&best) {
                        best = q;
                    }
                }
                keep[r] = best;
                last = Some(best);
            }
        }
        for r in 0..t.h {
            let y = y_t(r) * sign;
            let from = if y > root { r } else if y > 0.5 * root { r0 } else { continue };
            let (a, b) = keep[from];
            for u in a..b {
                top.m[r * t.w + u] = t.m[from * t.w + u];
            }
        }
        // bones along the middle of the sheet. They follow its curve and stay thin: a thick or straight one sticks out of
        // the wing (the CC0 dragon's front outline fell from 88% to 74%)
        let joint = |k: f64| -> [f64; 4] {
            let r = rs[((rs.len() - 1) as f64 * k) as usize];
            let y = y_t(r);
            let (a, b, _) = ends((0..t.w).map(|u| top.m[r * t.w + u])).unwrap_or((0, t.w, 0));
            let x = l * (0.5 * (a + b) as f64 / t.w as f64 - 0.5);
            let &(_, m, n) = spans.iter().min_by(|p, q| (y_f(p.0) - y).abs().total_cmp(&(y_f(q.0) - y).abs())).unwrap();
            [x, y, h * (1.0 - m / f.h as f64), (0.1 * n * px).min(0.1 * cell).max(0.0005 * h)]
        };
        chains.push(Chain { name: format!("wing_{side}"), parent: Some("spine_2".into()), joints: [0.0, 0.25, 0.5, 0.75, 0.95].map(joint).to_vec() });
    }
    // where the wings join, the outline is as wide as the cut: there the body takes the width it has above and below
    let half = |m: &Mask, j: usize| (0..m.w).filter(|&u| m.m[j * m.w + u]).map(|u| y_f(u).abs()).fold(0.0, f64::max);
    let joined: Vec<bool> = (0..f.h).map(|j| (0..f.w).any(|u| front.m[j * f.w + u] && f.m[j * f.w + u] && y_f(u).abs() > root)).collect();
    if let (Some(a), Some(b)) = (joined.iter().position(|&x| x), joined.iter().rposition(|&x| x)) {
        let above = if a > 0 { half(&body_front, a - 1) } else { 0.0 };
        let below = if b + 1 < f.h { half(&body_front, b + 1) } else { 0.0 };
        let (above, below) = (if above > 0.0 { above } else { 0.5 * root }, if below > 0.0 { below } else { root });
        for j in a..=b {
            let k = (j - a + 1) as f64 / (b - a + 2) as f64;
            let most = above + (below - above) * k;
            (0..f.w).filter(|&u| y_f(u).abs() > most).for_each(|u| body_front.m[j * f.w + u] = false);
        }
    }
    Some(Wings { root, body_front, front, top, chains, tilted })
}

/// The side outline for the body's hull, without the wing tip that stands clear above the back: the body's hull made a
/// loose piece of it on the middle line, which stayed where it was when the wings moved. None when there is no such tip.
pub fn side_body(side: &Mask, g: &Wings, l: f64) -> Option<Mask> {
    let root = g.chains.first()?.joints.first()?[0];
    // the wings' heights in the front outline, as rows of the side outline
    let row = |j: usize| j * side.h / g.front.h;
    let filled = |j: &usize| (0..g.front.w).any(|u| g.front.m[j * g.front.w + u]);
    let (a, b) = (row((0..g.front.h).find(filled)?), row((0..g.front.h).rfind(filled)? + 1));
    let mut out = Mask { w: side.w, h: side.h, m: side.m.clone() };
    let mut any = false;
    for u in (0..side.w).filter(|&u| l * (0.5 - (u as f64 + 0.5) / side.w as f64) < root) {
        let mut runs: Vec<(usize, usize)> = Vec::new();
        for j in 0..side.h {
            if side.m[j * side.w + u] {
                match runs.last_mut() {
                    Some(r) if r.1 == j => r.1 = j + 1,
                    _ => runs.push((j, j + 1)),
                }
            }
        }
        let Some(&(top, _)) = runs.iter().max_by_key(|r| r.1 - r.0) else { continue };
        for &(p, q) in runs.iter().filter(|r| r.1 <= top && r.0 < b && r.1 > a) {
            (p..q).for_each(|j| out.m[j * side.w + u] = false);
            any = true;
        }
    }
    any.then_some(out)
}
