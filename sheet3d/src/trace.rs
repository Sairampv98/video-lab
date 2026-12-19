//! Trace a mask outline into polygons (outer loops with their holes), simplified.

use crate::img::Mask;

pub type Poly = Vec<(f64, f64)>;

pub struct Shape {
    pub outer: Poly,
    pub holes: Vec<Poly>,
}

/// Boundary loops along pixel edges (in pixel units, y down). Outer loops run one way, holes the other.
fn loops(m: &Mask) -> Vec<Vec<(i64, i64)>> {
    use std::collections::HashMap;
    // Directed edges with the filled pixel on the left (in y-down coordinates: clockwise around filled).
    let mut next: HashMap<(i64, i64), Vec<(i64, i64)>> = HashMap::new();
    let mut add = |a: (i64, i64), b: (i64, i64)| next.entry(a).or_default().push(b);
    for y in 0..m.h as i64 {
        for x in 0..m.w as i64 {
            if !m.at(x, y) {
                continue;
            }
            if !m.at(x, y - 1) {
                add((x, y), (x + 1, y));
            }
            if !m.at(x + 1, y) {
                add((x + 1, y), (x + 1, y + 1));
            }
            if !m.at(x, y + 1) {
                add((x + 1, y + 1), (x, y + 1));
            }
            if !m.at(x - 1, y) {
                add((x, y + 1), (x, y));
            }
        }
    }
    let mut out = Vec::new();
    loop {
        // Start at the top-most, then left-most point left: always a real corner of the outline,
        // and the same one on every run (a start part way along a straight edge leaves an extra
        // point there, which can make the engine's cuts approximate)
        let start = match next.iter().filter(|(_, v)| !v.is_empty()).map(|(k, _)| *k).min_by_key(|k| (k.1, k.0)) {
            Some(k) => k,
            None => break,
        };
        let mut lp = vec![start];
        let mut cur = start;
        let mut prev_dir = (1i64, 0i64);
        loop {
            let cands = next.get_mut(&cur).unwrap();
            // At a pinch point prefer turning right (keeps loops simple).
            let pick = if cands.len() > 1 {
                let right = (-prev_dir.1, prev_dir.0);
                cands.iter().position(|&c| (c.0 - cur.0, c.1 - cur.1) == right).unwrap_or(0)
            } else {
                0
            };
            let nb = cands.swap_remove(pick);
            prev_dir = (nb.0 - cur.0, nb.1 - cur.1);
            if nb == start {
                break;
            }
            lp.push(nb);
            cur = nb;
        }
        out.push(lp);
    }
    out
}

fn area(p: &[(f64, f64)]) -> f64 {
    let mut a = 0.0;
    for i in 0..p.len() {
        let (x0, y0) = p[i];
        let (x1, y1) = p[(i + 1) % p.len()];
        a += x0 * y1 - x1 * y0;
    }
    0.5 * a
}

fn inside(pt: (f64, f64), poly: &[(f64, f64)]) -> bool {
    let mut c = false;
    let n = poly.len();
    for i in 0..n {
        let (xi, yi) = poly[i];
        let (xj, yj) = poly[(i + n - 1) % n];
        if (yi > pt.1) != (yj > pt.1) && pt.0 < (xj - xi) * (pt.1 - yi) / (yj - yi) + xi {
            c = !c;
        }
    }
    c
}

/// Douglas-Peucker on a closed loop.
fn simplify(p: &[(f64, f64)], tol: f64) -> Poly {
    if p.len() < 8 {
        return p.to_vec();
    }
    fn dp(p: &[(f64, f64)], tol: f64, keep: &mut Vec<bool>, a: usize, b: usize) {
        if b <= a + 1 {
            return;
        }
        let (ax, ay) = p[a];
        let (bx, by) = p[b];
        let (dx, dy) = (bx - ax, by - ay);
        let len = (dx * dx + dy * dy).sqrt().max(1e-12);
        let (mut best, mut bi) = (0.0, a);
        for i in a + 1..b {
            let d = ((p[i].0 - ax) * dy - (p[i].1 - ay) * dx).abs() / len;
            if d > best {
                best = d;
                bi = i;
            }
        }
        if best > tol {
            keep[bi] = true;
            dp(p, tol, keep, a, bi);
            dp(p, tol, keep, bi, b);
        }
    }
    // Split at the point farthest from the first one.
    let far = (0..p.len())
        .max_by(|&i, &j| {
            let d = |k: usize| (p[k].0 - p[0].0).powi(2) + (p[k].1 - p[0].1).powi(2);
            d(i).partial_cmp(&d(j)).unwrap()
        })
        .unwrap();
    let mut q = p.to_vec();
    q.push(p[0]);
    let mut keep = vec![false; q.len()];
    keep[0] = true;
    keep[far] = true;
    dp(&q, tol, &mut keep, 0, far);
    dp(&q, tol, &mut keep, far, q.len() - 1);
    (0..p.len()).filter(|&i| keep[i]).map(|i| p[i]).collect()
}

/// Trace the mask. `map` turns pixel coordinates (x right, y down, in pixels) into model coordinates.
/// `tol` is the simplification tolerance in pixels. Loops smaller than `min_area` pixels are dropped.
pub fn trace(m: &Mask, tol: f64, min_area: f64, map: &dyn Fn(f64, f64) -> (f64, f64)) -> Vec<Shape> {
    let mut outers: Vec<(Poly, f64)> = Vec::new();
    let mut holes: Vec<Poly> = Vec::new();
    for lp in loops(m) {
        let pts: Vec<(f64, f64)> = lp.iter().map(|&(x, y)| (x as f64, y as f64)).collect();
        let a = area(&pts);
        if a.abs() < min_area {
            continue;
        }
        // Corners -> midpoints of the pixel edges, twice: turns 1-pixel stairs into straight
        // diagonals before simplifying, so slopes come out as one face, not a staircase.
        let mut sm = pts.clone();
        for _ in 0..2 {
            let n = sm.len();
            sm = (0..n).map(|i| {
                let (a, b) = (sm[i], sm[(i + 1) % n]);
                (0.5 * (a.0 + b.0), 0.5 * (a.1 + b.1))
            }).collect();
        }
        let s = simplify(&sm, tol);
        if s.len() < 3 {
            continue;
        }
        // With y down and filled pixels on the right of travel... outer loops come out with positive area here.
        if a > 0.0 {
            outers.push((s, a));
        } else {
            holes.push(s);
        }
    }
    let mut shapes: Vec<(Poly, Vec<Poly>, f64)> = outers.into_iter().map(|(p, a)| (p, Vec::new(), a)).collect();
    for hpoly in holes {
        let probe = hpoly[0];
        // smallest outer that contains the hole
        let mut best: Option<usize> = None;
        for (i, s) in shapes.iter().enumerate() {
            if inside((probe.0 + 0.25, probe.1 + 0.25), &s.0) || inside(probe, &s.0) {
                if best.map_or(true, |b| shapes[b].2 > s.2) {
                    best = Some(i);
                }
            }
        }
        if let Some(b) = best {
            shapes[b].1.push(hpoly);
        }
    }
    shapes
        .into_iter()
        .map(|(o, hs, _)| {
            let fix = |p: &Poly, want_ccw: bool| {
                let mut q: Poly = p.iter().map(|&(x, y)| map(x, y)).collect();
                if (area(&q) > 0.0) != want_ccw {
                    q.reverse();
                }
                q
            };
            Shape { outer: fix(&o, true), holes: hs.iter().map(|h| fix(h, false)).collect() }
        })
        .collect()
}
