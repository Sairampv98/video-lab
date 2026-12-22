//! A top outline for four-legged characters that have no top picture (CC0 test models, 22 Dec).
//!
//! A four-legged body runs along X. The front picture gives the width at each height, but only for the part nearest
//! the camera (the head, the chest): the hull took that width along the whole length, so a big-headed cat came out a
//! box as wide as its head with a tail like a plank. Here each slice along the body takes the width that the picture
//! nearest to it shows: the front picture for the head and chest, the back picture for the rump and tail, and, for a
//! slice that neither sees (it is too far behind what each camera sees first), no more than its own height (round
//! slices), and never more than the pictures show. The result is a top outline for the hull, written as
//! `top_hull_mask.png`.

use crate::img::Mask;
use crate::prep::{Kind, Views};

/// For each row of a straight view's mask: the outer extent (y0, y1) in model units, or None where it is empty.
fn extents(m: &Mask, w: f64, mirrored: bool) -> Vec<Option<(f64, f64)>> {
    (0..m.h)
        .map(|j| {
            let row = &m.m[j * m.w..(j + 1) * m.w];
            let a = row.iter().position(|&b| b)?;
            let b = row.iter().rposition(|&b| b)?;
            let (y0, y1) = (w * (a as f64 / m.w as f64 - 0.5), w * ((b + 1) as f64 / m.w as f64 - 0.5));
            Some(if mirrored { (-y1, -y0) } else { (y0, y1) })
        })
        .collect()
}

/// The top outline of a four-legged character without a top picture; None for other characters, or when the
/// pictures needed (the side and the front or the back) are missing.
pub fn top_outline(v: &Views) -> Option<Mask> {
    if v.kind != Kind::Quadruped || v.top.is_some() {
        return None;
    }
    let [l, w, h] = v.size;
    let side = &v.left.mask;
    let front = v.front.as_ref().map(|c| extents(&c.mask, w, false));
    // the back picture is seen from behind: its left edge is the model's left (+y)
    let back = v.back.as_ref().map(|c| extents(&c.mask, w, true));
    if front.is_none() && back.is_none() {
        return None;
    }
    let row_of = |rows: usize, z: f64| (((1.0 - z / h) * rows as f64).floor().max(0.0) as usize).min(rows - 1);
    let x_of = |u: usize| l * (0.5 - (u as f64 + 0.5) / side.w as f64);
    // the side picture's first and last column in each row: the nearest point to the front and to the back cameras
    let ends: Vec<Option<(f64, f64)>> = (0..side.h)
        .map(|j| {
            let row = &side.m[j * side.w..(j + 1) * side.w];
            Some((x_of(row.iter().position(|&b| b)?), x_of(row.iter().rposition(|&b| b)?)))
        })
        .collect();
    let lookup = |e: &Option<Vec<Option<(f64, f64)>>>, z: f64, rows: usize| -> Option<(f64, f64)> {
        let e = e.as_ref()?;
        e[row_of(rows, z)]
    };
    let fh = v.front.as_ref().map_or(1, |c| c.mask.h);
    let bh = v.back.as_ref().map_or(1, |c| c.mask.h);
    // the top outline: as many columns as the side picture, rows to keep its pixels square
    let (tw, th) = (side.w, ((w / l) * side.w as f64).round().max(8.0) as usize);
    let mut spans: Vec<Option<(f64, f64)>> = vec![None; tw];
    for u in 0..tw {
        let x = x_of(u);
        // the slice's runs from top to bottom; its thickness is the longest run (a leg column runs to the ground,
        // which only leaves the pictures' own width there)
        let mut runs = Vec::new();
        let mut start = None;
        for j in 0..=side.h {
            let on = j < side.h && side.m[j * side.w + u];
            match (on, start) {
                (true, None) => start = Some(j),
                (false, Some(s)) => {
                    runs.push((s, j));
                    start = None;
                }
                _ => {}
            }
        }
        let Some(&(r0, r1)) = runs.iter().max_by_key(|(a, b)| b - a) else { continue };
        let thick = h * (r1 - r0) as f64 / side.h as f64;
        let mut lo = f64::MAX;
        let mut hi = f64::MIN;
        for (a, b) in &runs {
            for j in *a..*b {
                let z = h * (1.0 - (j as f64 + 0.5) / side.h as f64);
                let Some((xf, xb)) = ends[j] else { continue };
                let fe = lookup(&front, z, fh);
                let be = lookup(&back, z, bh);
                // seen first by a camera: within about one width of the nearest point to it
                let seen = |e: Option<(f64, f64)>, d: f64| e.filter(|(y0, y1)| d <= 1.2 * (y1 - y0));
                // even what a camera sees first is no wider than 1.6 times its own height: a muzzle in front of the
                // face shows the face's width behind it
                let cap = |e: (f64, f64), k: f64| {
                    let (c, half) = (0.5 * (e.0 + e.1), (0.5 * (e.1 - e.0)).min(0.5 * k * thick));
                    (c - half, c + half)
                };
                let span = match (seen(fe, xf - x), seen(be, x - xb)) {
                    (Some(e), None) | (None, Some(e)) => cap(e, 1.6),
                    (Some(a), Some(b)) => cap((a.0.max(b.0), a.1.min(b.1)), 1.6),
                    (None, None) => {
                        // neither camera sees this slice: no wider than the pictures and no wider than it is tall
                        let mut e = match (fe, be) {
                            (Some(a), Some(b)) => (a.0.max(b.0), a.1.min(b.1)),
                            (Some(a), None) | (None, Some(a)) => a,
                            (None, None) => continue,
                        };
                        let (c, half) = (0.5 * (e.0 + e.1), (0.5 * (e.1 - e.0)).min(0.5 * thick));
                        e = (c - half, c + half);
                        e
                    }
                };
                if span.1 > span.0 {
                    lo = lo.min(span.0);
                    hi = hi.max(span.1);
                }
            }
        }
        if hi > lo {
            spans[u] = Some((lo, hi));
        }
    }
    // a median over five columns, so single columns don't make notches
    let smooth: Vec<Option<(f64, f64)>> = (0..tw)
        .map(|u| {
            spans[u]?;
            let near: Vec<(f64, f64)> = spans[u.saturating_sub(2)..(u + 3).min(tw)].iter().flatten().cloned().collect();
            let mut a: Vec<f64> = near.iter().map(|s| s.0).collect();
            let mut b: Vec<f64> = near.iter().map(|s| s.1).collect();
            a.sort_by(|x, y| x.total_cmp(y));
            b.sort_by(|x, y| x.total_cmp(y));
            Some((a[a.len() / 2], b[b.len() / 2]))
        })
        .collect();
    // the engine's top view: picture right = +x (the front), picture up = +y (the model's left)
    let mut m = Mask { w: tw, h: th, m: vec![false; tw * th] };
    for u in 0..tw {
        let Some((y0, y1)) = smooth[u] else { continue };
        // the side picture's column u is x = l * (0.5 - (u + 0.5) / w): the front is at u = 0, so the top
        // picture's column is mirrored
        let col = tw - 1 - u;
        for r in 0..th {
            let y = w * (0.5 - (r as f64 + 0.5) / th as f64);
            if y >= y0 && y <= y1 {
                m.m[r * tw + col] = true;
            }
        }
    }
    Some(m)
}
