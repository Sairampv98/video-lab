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
use crate::skel::Chain;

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

/// Exponent of the body's sections: 2 is an ellipse, a little more fills the shoulders and the hips.
const SECTION: f64 = 2.3;
/// Sections along the body: enough to follow a back, too few to follow a picture's pixel steps.
const STATIONS: usize = 15;

/// The body of a four-legged character as a round barrel, in the engine's language: the shape the hull is kept
/// inside. Returns the text of the shape and the rounding of the cut, or None when the body can't be measured.
///
/// The hull of a body along X is the front outline pulled along its whole length, so its sections are boxes and every
/// kink of that outline is a line from the chest to the rump. The barrel is a loft along the body instead: as tall as
/// the side picture shows, and as wide as the widest section that fits inside the front and back outlines at every
/// height. A big head in front of the chest makes the outline wider, never narrower, so it no longer widens the body.
/// The barrel only shapes the body: the legs (up to the middle of the body), the neck, the head and the tail are let
/// through as the hull makes them.
/// `wingless` is the front outline without the wings, for a character that has them.
pub fn barrel(v: &Views, chains: &[Chain], wingless: Option<&Mask>) -> Option<(String, f64)> {
    if v.kind != Kind::Quadruped {
        return None;
    }
    let [l, w, h] = v.size;
    let side = &v.left.mask;
    let mut fronts = Vec::new();
    if let Some(m) = wingless {
        fronts.push(extents(m, w, false));
    } else {
        if let Some(c) = &v.front {
            fronts.push(extents(&c.mask, w, false));
        }
        if let Some(c) = &v.back {
            fronts.push(extents(&c.mask, w, true));
        }
    }
    if fronts.is_empty() {
        return None;
    }
    let foot = |name: &str| chains.iter().find(|c| c.name == name).and_then(|c| c.joints.last()).map(|j| j[0]);
    let (xh, xf) = (foot("hleg_l")?, foot("fleg_l")?);
    if xf - xh < 0.1 * l {
        return None;
    }
    let median = |mut a: Vec<f64>| -> Option<f64> {
        a.sort_by(|x, y| x.total_cmp(y));
        a.get(a.len() / 2).copied()
    };
    let x_of = |u: usize| l * (0.5 - (u as f64 + 0.5) / side.w as f64);
    let z_of = |j: usize| h * (1.0 - j as f64 / side.h as f64);
    // the filled runs of a column of the side picture, as (top, bottom) heights
    let column = |u: usize| -> Vec<(f64, f64)> {
        let mut out = Vec::new();
        let mut start = None;
        for j in 0..=side.h {
            let on = j < side.h && side.m[j * side.w + u];
            match (on, start) {
                (true, None) => start = Some(j),
                (false, Some(s)) => {
                    out.push((z_of(s), z_of(j)));
                    start = None;
                }
                _ => {}
            }
        }
        out
    };
    // the body's back and belly, from the middle half of the way between the legs
    let mid: Vec<(f64, f64)> = (0..side.w)
        .filter(|&u| x_of(u) > xh + 0.25 * (xf - xh) && x_of(u) < xh + 0.75 * (xf - xh))
        .filter_map(|u| column(u).into_iter().max_by(|a, b| (a.0 - a.1).total_cmp(&(b.0 - b.1))))
        .collect();
    let back = median(mid.iter().map(|r| r.0).collect())?;
    let belly = median(mid.iter().map(|r| r.1).collect())?;
    let thick = back - belly;
    if thick < 0.03 * h {
        return None;
    }
    let mid_z = 0.5 * (back + belly);
    // from the middle toward each end, as long as the column through the body is nearly as tall as the body
    let body_run = |u: usize| {
        column(u)
            .into_iter()
            .find(|r| r.1 <= mid_z + 0.25 * thick && r.0 >= mid_z - 0.25 * thick)
            .filter(|r| r.0 - r.1.max(belly - 0.1 * thick) >= 0.45 * thick)
    };
    struct Col {
        x: f64,
        top: f64,
        bottom: f64,
        leg: bool,
        neck: bool,
    }
    let col = |u: usize, r: (f64, f64)| {
        let leg = r.1 < belly - 0.25 * thick;
        Col { x: x_of(u), top: r.0.min(back + 0.12 * thick), bottom: if leg { belly } else { r.1 }, leg, neck: r.0 > back + 0.12 * thick }
    };
    let u0 = (((0.5 - 0.5 * (xh + xf) / l) * side.w as f64) as usize).min(side.w - 1);
    let mut cols: Vec<Col> = (u0..side.w).map_while(|u| body_run(u).map(|r| col(u, r))).collect();
    cols.reverse(); // x now rises from the rump
    cols.extend((0..u0).rev().map_while(|u| body_run(u).map(|r| col(u, r))));
    let (x0, x1) = (cols.first()?.x, cols.last()?.x);
    if x1 - x0 < 0.5 * (xf - xh) {
        return None;
    }
    let rows_of = |e: &[Option<(f64, f64)>], z: f64| e[(((1.0 - z / h) * e.len() as f64).max(0.0) as usize).min(e.len() - 1)];
    let mut centres = Vec::new();
    for e in &fronts {
        centres.extend((0..=20).filter_map(|i| rows_of(e, belly + thick * i as f64 / 20.0)).map(|(a, b)| 0.5 * (a + b)));
    }
    let yc = median(centres)?;
    // the half width that every front and back picture allows at a height
    let half = |z: f64| fronts.iter().filter_map(|e| rows_of(e, z)).map(|(a, b)| (b - yc).min(yc - a)).fold(f64::MAX, f64::min);
    // a real picture from above limits the width too: its columns run from the rump to the front
    let above = |x: f64| -> f64 {
        let Some(m) = v.top.as_ref().filter(|_| v.top_shape_ok).map(|c| &c.mask) else { return f64::MAX };
        let u = (((x / l + 0.5) * m.w as f64).max(0.0) as usize).min(m.w - 1);
        let on = (0..m.h).filter(|&r| m.m[r * m.w + u]).count();
        if on == 0 { f64::MAX } else { 0.5 * w * on as f64 / m.h as f64 }
    };
    let step = (x1 - x0) / (STATIONS - 1) as f64;
    let mut table: Vec<[f64; 3]> = Vec::new(); // middle height, half height, half width
    for i in 0..STATIONS {
        let x = x0 + step * i as f64;
        let near: Vec<&Col> = cols.iter().filter(|c| (c.x - x).abs() <= step).collect();
        let n = near.len().max(1) as f64;
        let (top, bottom) = (near.iter().map(|c| c.top).sum::<f64>() / n, near.iter().map(|c| c.bottom).sum::<f64>() / n);
        let (c, hh) = (0.5 * (top + bottom), 0.5 * (top - bottom));
        // the widest section that fits: the second smallest of 37 heights, so one stray row doesn't pinch the body
        let mut fits: Vec<f64> = (0..37)
            .map(|k| -0.9 + 0.05 * k as f64)
            .map(|t| half(c + t * hh) / (1.0 - t.abs().powf(SECTION)).powf(1.0 / SECTION))
            .collect();
        fits.sort_by(|a, b| a.total_cmp(b));
        let hw = fits[1].min(above(x));
        if !(hh > 0.0 && hw > 0.0 && hw < w) {
            return None;
        }
        table.push([c, hh, hw]);
    }
    // each station with its neighbours, 1:2:1, so the sections don't make rings
    let smooth: Vec<[f64; 3]> = (0..STATIONS)
        .map(|i| {
            let (a, b, c) = (table[i.saturating_sub(1)], table[i], table[(i + 1).min(STATIONS - 1)]);
            [0, 1, 2].map(|k| 0.25 * a[k] + 0.5 * b[k] + 0.25 * c[k])
        })
        .collect();
    let pts: Vec<(f64, f64)> = (0..STATIONS).map(|i| (x0 + step * i as f64, smooth[i][0])).collect();
    let mut along = vec![0.0];
    for p in pts.windows(2) {
        along.push(along[along.len() - 1] + (p[1].0 - p[0].0).hypot(p[1].1 - p[0].1));
    }
    let total = along[STATIONS - 1];
    let path: Vec<String> = pts.iter().map(|(x, z)| format!("({x:.4}, {yc:.4}, {z:.4})")).collect();
    // a touch taller than the side outline, which trims it, and a touch narrower than the front one, which must not
    let secs: Vec<String> =
        smooth.iter().zip(&along).map(|(s, t)| format!("({:.4}, {:.4}, {:.4}, {SECTION})", t / total, 0.985 * s[2], 1.03 * s[1])).collect();
    // what the hull keeps besides the barrel, as boxes: (x from, x to, z from, z to, corner radius)
    let mut lets = vec![(-l, x0, -h, 2.0 * h, 0.0), (x1, l, -h, 2.0 * h, 0.0), (-l, l, -h, belly - 0.02 * thick, 0.0)];
    let split = 0.5 * (xh + xf);
    for fore in [false, true] {
        let legs: Vec<f64> = cols.iter().filter(|c| c.leg && (c.x > split) == fore).map(|c| c.x).collect();
        if let (Some(&a), Some(&b)) = (legs.first(), legs.last()) {
            let i = ((0.5 * (a + b) - x0) / step).round().clamp(0.0, (STATIONS - 1) as f64) as usize;
            if b - a > 0.02 * l {
                lets.push((a, b, -h, smooth[i][0] - 0.05 * thick, 0.12 * thick.min(b - a)));
            }
        }
    }
    if let Some(c) = cols.iter().find(|c| c.neck && c.x > split) {
        let i = ((c.x - x0) / step).round().clamp(0.0, (STATIONS - 1) as f64) as usize;
        lets.push((c.x, l, smooth[i][0] + 0.3 * thick, 2.0 * h, 0.0));
    }
    let boxes: Vec<String> = lets
        .iter()
        .map(|(a, b, c, d, r)| {
            format!("    box(({:.4}, {:.4}, {:.4}), r={r:.4}, at=({:.4}, 0, {:.4})),\n", b - a, 2.0 * w, d - c, 0.5 * (a + b), 0.5 * (c + d))
        })
        .collect();
    let text = format!("loft([{}],\n    [{}], cap=0.5)\n  | add([\n{}  ], k={:.4})", path.join(", "), secs.join(", "), boxes.concat(), 0.25 * thick);
    Some((text, 0.06 * thick))
}
