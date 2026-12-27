//! Automatic skeleton from the side and front silhouettes.
//! Bones are thin chains placed inside the body; Sculpta skins the body to them.

use crate::img::Mask;
use crate::prep::{Kind, Views};

/// A hand's length, from the wrist to the fingertips, as a share of the figure's height.
pub const HAND: f64 = 0.11;

pub struct Chain {
    pub name: String,
    pub parent: Option<String>,
    /// (x, y, z, radius)
    pub joints: Vec<[f64; 4]>,
}

/// Side mask (left-view convention) sampled in model coordinates.
struct Side<'a> {
    m: &'a Mask,
    l: f64,
    h: f64,
}

impl<'a> Side<'a> {
    fn at(&self, x: f64, z: f64) -> bool {
        let u = (0.5 - x / self.l) * self.m.w as f64;
        let v = (1.0 - z / self.h) * self.m.h as f64;
        self.m.at(u.floor() as i64, v.floor() as i64)
    }
    fn xs(&self) -> Vec<f64> {
        (0..self.m.w).map(|i| self.l * (0.5 - (i as f64 + 0.5) / self.m.w as f64)).collect()
    }
    fn zs(&self) -> Vec<f64> {
        (0..self.m.h).map(|j| self.h * (1.0 - (j as f64 + 0.5) / self.m.h as f64)).collect()
    }
    /// Lowest and highest filled z in the column at x.
    fn span(&self, x: f64) -> Option<(f64, f64)> {
        let zs: Vec<f64> = self.zs().into_iter().filter(|&z| self.at(x, z)).collect();
        if zs.is_empty() {
            None
        } else {
            Some((zs.iter().cloned().fold(f64::MAX, f64::min), zs.iter().cloned().fold(f64::MIN, f64::max)))
        }
    }
    /// Middle of the filled run containing (or nearest to) z in the column at x.
    fn mid_near(&self, x: f64, z: f64) -> f64 {
        let zs = self.zs();
        let filled: Vec<f64> = zs.iter().cloned().filter(|&q| self.at(x, q)).collect();
        if filled.is_empty() {
            return z;
        }
        let start = filled.iter().cloned().min_by(|a, b| (a - z).abs().partial_cmp(&(b - z).abs()).unwrap()).unwrap();
        let step = self.h / self.m.h as f64 * 1.5;
        let (mut lo, mut hi) = (start, start);
        while self.at(x, lo - step) {
            lo -= step;
        }
        while self.at(x, hi + step) {
            hi += step;
        }
        0.5 * (lo + hi)
    }
}

/// Filled intervals of a row of samples: (start, end) pairs of coordinates.
fn runs(coords: &[f64], filled: &[bool]) -> Vec<(f64, f64)> {
    let mut out = Vec::new();
    let mut start: Option<usize> = None;
    for i in 0..=filled.len() {
        let f = i < filled.len() && filled[i];
        match (f, start) {
            (true, None) => start = Some(i),
            (false, Some(s)) => {
                out.push((coords[s], coords[i - 1]));
                start = None;
            }
            _ => {}
        }
    }
    out
}

/// Feet or legs in a band near the ground of the front view: returns |y| of the outer pair.
fn front_leg_y(front: Option<&Mask>, w: f64, h: f64, z: f64) -> Option<(f64, f64)> {
    let m = front?;
    let v = ((1.0 - z / h) * m.h as f64) as i64;
    let ys: Vec<f64> = (0..m.w).map(|i| w * ((i as f64 + 0.5) / m.w as f64 - 0.5)).collect();
    let mut filled = vec![false; m.w];
    for dv in -2..=2 {
        for i in 0..m.w {
            if m.at(i as i64, v + dv) {
                filled[i] = true;
            }
        }
    }
    let rs = runs(&ys, &filled);
    let mut r: Vec<(f64, f64)> = rs.into_iter().filter(|(a, b)| b - a > w.min(h) * 0.02).collect();
    if r.len() < 2 {
        return None;
    }
    r.sort_by(|a, b| a.0.partial_cmp(&b.0).unwrap());
    let (a, b) = (r[0], r[r.len() - 1]);
    let ya = 0.5 * (a.0 + a.1);
    let yb = 0.5 * (b.0 + b.1);
    Some((0.5 * (yb - ya), 0.5 * ((a.1 - a.0) + (b.1 - b.0)) * 0.5))
}

/// The middle of the arm across one row of the front outline: the run at height `z` that holds `y` (or the nearest one
/// within `reach` of it), as long as that run stands apart from the body (it does not hold the centre line). A straight
/// line from the shoulder to the fingertips runs along the lower edge of an arm in an A pose, since the hand hangs down;
/// the bones and the arm's round sections need the middle (found on the sample person, 22 Dec: the elbow sat on the
/// outline, and the rows where the line left the arm got no round section and were cut thin by the angled pictures).
pub fn arm_mid(m: &Mask, w: f64, h: f64, y: f64, z: f64, reach: f64) -> Option<f64> {
    if !(0.0..h).contains(&z) {
        return None;
    }
    let j = (((1.0 - z / h) * m.h as f64).floor() as usize).min(m.h - 1);
    let fy = |i: usize| w * ((i as f64 + 0.5) / m.w as f64 - 0.5);
    let mut best: Option<(f64, f64)> = None;
    let mut start: Option<usize> = None;
    for i in 0..=m.w {
        let on = i < m.w && m.m[j * m.w + i];
        match (on, start) {
            (true, None) => start = Some(i),
            (false, Some(a)) => {
                let (lo, hi) = (fy(a), fy(i - 1));
                start = None;
                if lo <= 0.0 && hi >= 0.0 {
                    continue;
                }
                let gap = if y < lo { lo - y } else if y > hi { y - hi } else { 0.0 };
                if gap <= reach && best.map_or(true, |b| gap < b.0) {
                    best = Some((gap, 0.5 * (lo + hi)));
                }
            }
            _ => {}
        }
    }
    best.map(|b| b.1)
}

fn lerp(a: [f64; 3], b: [f64; 3], t: f64) -> [f64; 3] {
    [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t]
}

fn j(p: [f64; 3], r: f64) -> [f64; 4] {
    [p[0], p[1], p[2], r]
}

pub fn build(v: &Views, notes: &mut Vec<String>) -> Vec<Chain> {
    let mut c = match v.kind {
        Kind::Quadruped => quadruped(v, notes),
        Kind::Legless => crate::legless::skeleton(v, notes),
        // its bones come with its shape (legs.rs)
        Kind::ManyLegs => Vec::new(),
        Kind::Biped => biped(v, notes),
        Kind::Prop => Vec::new(),
    };
    fit_inside(v, &mut c, notes);
    // a bird's legs are often thinner than the grid's cells, and the hull loses them: their bones keep them whole
    for q in c.iter_mut().filter(|c| v.wing_root.is_some() && c.name.starts_with("leg_")).flat_map(|c| c.joints.iter_mut()) {
        q[3] = q[3].max(0.0065 * v.size[0].max(v.size[2]));
    }
    c
}

/// Distance in pixels from (u, v) to the nearest empty pixel, searched up to `max` pixels
/// (0 when (u, v) itself is empty).
fn inside_px(m: &Mask, u: f64, v: f64, max: i64) -> f64 {
    let (cu, cv) = (u.floor() as i64, v.floor() as i64);
    if !m.at(cu, cv) {
        return 0.0;
    }
    let mut best = max as f64;
    for dv in -max..=max {
        for du in -max..=max {
            let d = ((du * du + dv * dv) as f64).sqrt();
            if d < best && !m.at(cu + du, cv + dv) {
                best = d;
            }
        }
    }
    best
}

/// Bones are blended into the body so the skin has something to follow, so a bone that pokes
/// out of the silhouettes adds a rod to the model. Shrink each joint's radius to fit inside the
/// front and side outlines (a joint outside an outline keeps only a hairline radius).
fn fit_inside(v: &Views, chains: &mut [Chain], notes: &mut Vec<String>) {
    let [l, w, h] = v.size;
    let side = &v.left.mask;
    let front = v.front.as_ref().or(v.back.as_ref()).map(|c| &c.mask);
    let mut shrunk = 0;
    for c in chains.iter_mut() {
        for q in c.joints.iter_mut() {
            let r = q[3];
            let mut room = f64::MAX;
            let px = h / side.h as f64;
            let max = (r / px).ceil() as i64 + 2;
            let us = (0.5 - q[0] / l) * side.w as f64;
            let vs = (1.0 - q[2] / h) * side.h as f64;
            room = room.min(inside_px(side, us, vs, max) * px);
            if let Some(f) = front {
                let px = h / f.h as f64;
                let max = (r / px).ceil() as i64 + 2;
                let uf = (q[1] / w + 0.5) * f.w as f64;
                let vf = (1.0 - q[2] / h) * f.h as f64;
                room = room.min(inside_px(f, uf, vf, max) * px);
            }
            let nr = r.min(0.8 * room).max(0.001 * h);
            if nr < r * 0.99 {
                shrunk += 1;
            }
            q[3] = nr;
        }
        // The foot bone runs from the ankle down to the toe in a straight line, but the top of a foot is hollow: with
        // both ends inside, its middle can still come through. So it is as thin as the foot is there, side view.
        if v.kind == Kind::Biped && c.name.starts_with("leg_") && c.joints.len() >= 2 {
            let n = c.joints.len();
            let (a, b) = (c.joints[n - 2], c.joints[n - 1]);
            let px = h / side.h as f64;
            for k in 1..8 {
                let s = k as f64 / 8.0;
                let at = |i: usize| a[i] + (b[i] - a[i]) * s;
                let max = (at(3) / px).ceil() as i64 + 2;
                let room = inside_px(side, (0.5 - at(0) / l) * side.w as f64, (1.0 - at(2) / h) * side.h as f64, max) * px;
                let fits = (0.8 * room).max(0.001 * h) / at(3);
                if fits < 1.0 {
                    c.joints[n - 2][3] = c.joints[n - 2][3].min(a[3] * fits);
                    c.joints[n - 1][3] = c.joints[n - 1][3].min(b[3] * fits);
                }
            }
        }
    }
    if shrunk > 0 {
        notes.push(format!("{shrunk} bone joints were thinned to stay inside the outlines"));
    }
}

fn mirror(chains: &mut Vec<Chain>) {
    let extra: Vec<Chain> = chains
        .iter()
        .filter(|c| c.name.ends_with("_l"))
        .map(|c| Chain {
            name: format!("{}_r", &c.name[..c.name.len() - 2]),
            parent: c.parent.clone().map(|p| if p.ends_with("_l") { format!("{}_r", &p[..p.len() - 2]) } else { p }),
            joints: c.joints.iter().map(|q| [q[0], -q[1], q[2], q[3]]).collect(),
        })
        .collect();
    chains.extend(extra);
}

/// The joints of an animal's leg as (forward, height): hip, knee, hock and paw behind; shoulder, elbow, wrist and paw in
/// front. `x0` is the middle of the paw on the ground, `gap` the way from the hind to the front paw, `back` the height of
/// the back. The heights are shares of the back's, and the outline says how far forward each joint is. Measured on the
/// dog, the fox and the horse of Mesh2Motion, whose skeletons were made by hand (docs/CONCEPT_ART_TAXONOMY.md).
fn animal_leg(s: &Side, cx: &[f64], x0: f64, gap: f64, back: f64, hind: bool) -> [[f64; 2]; 4] {
    // the leg's outline (height, rear edge, front edge) from the ground up to where it joins the body
    let mut rows: Vec<(f64, f64, f64)> = Vec::new();
    let mut x = x0;
    for k in 2..100 {
        let z = 0.01 * k as f64 * back;
        let row: Vec<bool> = cx.iter().map(|&q| s.at(q, z)).collect();
        let off = |r: &(f64, f64)| (r.0 - x).max(x - r.1).max(0.0);
        let Some(r) = runs(cx, &row).into_iter().min_by(|a, b| off(a).total_cmp(&off(b))) else { break };
        if r.1 - r.0 > 0.5 * gap {
            break;
        }
        x = 0.5 * (r.0 + r.1);
        rows.push((z, r.0, r.1));
    }
    let hip = 0.74 * back;
    let near = |z: f64| rows.iter().min_by(|a, b| (a.0 - z).abs().total_cmp(&(b.0 - z).abs())).copied().unwrap_or((z, x0 - 0.05 * back, x0 + 0.05 * back));
    let thin = rows.iter().filter(|r| r.0 > 0.1 * back && r.0 < 0.4 * back).map(|r| r.2 - r.1).fold(f64::MAX, f64::min);
    let thin = if thin == f64::MAX { near(0.1 * back).2 - near(0.1 * back).1 } else { thin };
    // the toes reach forward, so low on the leg the bone is measured from the rear edge
    let low = |z: f64| near(z).1 + 0.5 * thin;
    let joined = near(hip);
    let across = |z: f64, share: f64| {
        let r = near(z.min(joined.0));
        r.1 + share * (r.2 - r.1)
    };
    let held = |x: f64, from: f64, to: f64| x.clamp(x0 + from * hip, x0 + to * hip);
    if !hind {
        let (elbow, wrist, paw) = (0.36 * back, 0.15 * back, 0.05 * back);
        let e = held(across(elbow, 0.5), -0.2, 0.15);
        return [[held(across(hip, 0.8), -0.1, 0.25).max(e + 0.02 * back), 0.64 * back], [e, elbow], [held(low(wrist), -0.15, 0.15), wrist], [held(low(paw), -0.1, 0.1), paw]];
    }
    // the hock is the corner in the leg's rear edge: the point farthest behind a line from the heel to the thigh
    let (heel, thigh) = (near(0.08 * back), joined);
    let behind = |r: &(f64, f64, f64)| heel.1 + (thigh.1 - heel.1) * (r.0 - heel.0) / (thigh.0 - heel.0).max(1e-9) - r.1;
    let corner = rows.iter().filter(|r| r.0 > 0.18 * back && r.0 < 0.45 * back).max_by(|a, b| behind(a).total_cmp(&behind(b)));
    let hock = corner.filter(|r| behind(r) > 0.015 * back).map_or(0.29 * back, |r| r.0);
    let (knee, paw) = (hock + 0.55 * (hip - hock), 0.31 * hock);
    let r = near(hock);
    [
        [held(across(hip, 0.35), 0.0, 0.2), hip],
        [held(across(knee, 0.62), 0.08, 0.28), knee],
        [held((0.5 * (r.1 + r.2)).min(r.1 + thin), -0.2, 0.08), hock],
        [held(low(paw), -0.1, 0.1), paw],
    ]
}

fn quadruped(v: &Views, notes: &mut Vec<String>) -> Vec<Chain> {
    let [l, w, h] = v.size;
    let s = Side { m: &v.left.mask, l, h };
    let xs = s.xs();
    // Legs: filled runs in a band just above the ground.
    let mut filled = vec![false; xs.len()];
    for z in [0.04 * h, 0.07 * h, 0.1 * h] {
        for (i, &x) in xs.iter().enumerate() {
            if s.at(x, z) {
                filled[i] = true;
            }
        }
    }
    // xs runs from +X (front) to -X; runs() wants ascending order.
    let mut asc: Vec<(f64, bool)> = xs.iter().cloned().zip(filled.iter().cloned()).collect();
    asc.reverse();
    let (cx, cf): (Vec<f64>, Vec<bool>) = asc.into_iter().unzip();
    let mut legs: Vec<(f64, f64)> = runs(&cx, &cf).into_iter().filter(|(a, b)| b - a > 0.01 * l).collect();
    // Merge runs closer than 4% of the length (near and far legs side by side).
    legs.sort_by(|a, b| a.0.partial_cmp(&b.0).unwrap());
    let mut merged: Vec<(f64, f64)> = Vec::new();
    for r in legs {
        if let Some(last) = merged.last_mut() {
            if r.0 - last.1 < 0.04 * l {
                last.1 = r.1;
                continue;
            }
        }
        merged.push(r);
    }
    // a bird stands on one pair of legs
    let bird = v.wing_root.is_some() && merged.len() == 1;
    let (xh, xf, legw) = if bird {
        let c = 0.5 * (merged[0].0 + merged[0].1);
        (c, (c + 0.25 * l).min(0.3 * l), 0.25 * (merged[0].1 - merged[0].0))
    } else if merged.len() >= 2 {
        let hind = merged[0];
        let fore = merged[merged.len() - 1];
        let lw = 0.5 * ((hind.1 - hind.0) + (fore.1 - fore.0)) * 0.5;
        (0.5 * (hind.0 + hind.1), 0.5 * (fore.0 + fore.1), lw)
    } else {
        notes.push("could not find separate front and back legs in the side view; legs were placed at 30% from each end".into());
        (-0.2 * l, 0.2 * l, 0.03 * l)
    };
    // Body between the legs.
    let mut bel = Vec::new();
    let mut top = Vec::new();
    for k in 1..8 {
        let x = xh + (xf - xh) * k as f64 / 8.0;
        if let Some((lo, hi)) = s.span(x) {
            bel.push(lo);
            top.push(hi);
        }
    }
    bel.sort_by(|a, b| a.partial_cmp(b).unwrap());
    top.sort_by(|a, b| a.partial_cmp(b).unwrap());
    if bird {
        // the toes reach under the body, so its underside is looked for higher up
        bel = xs.iter().filter(|x| x.abs() < 0.25 * l).filter_map(|&x| s.span(x)).map(|p| p.0).filter(|&z| z > 0.15 * h).collect();
        bel.sort_by(|a, b| a.total_cmp(b));
    }
    let belly = bel.get(bel.len() / 2).cloned().unwrap_or(0.4 * h);
    let back = top.get(top.len() / 2).cloned().unwrap_or(0.7 * h);
    let thick = (back - belly).max(0.05 * h);
    let spine_z = belly + 0.55 * thick;
    let r_body = 0.12 * thick;
    let r_leg = (0.35 * legw).min(0.25 * thick).max(0.004 * h);
    let (yf, yh) = {
        let f = front_leg_y(v.front.as_ref().map(|c| &c.mask), w, h, 0.06 * h);
        let b = front_leg_y(v.back.as_ref().map(|c| &c.mask), w, h, 0.06 * h);
        let f = f.map(|p| p.0);
        let b = b.map(|p| p.0);
        match (f, b) {
            (Some(a), Some(b)) => (a, b),
            (Some(a), None) => (a, a),
            (None, Some(b)) => (b, b),
            _ => {
                notes.push("left and right legs not separated in the front view; leg spacing guessed".into());
                let half = v.wing_root.unwrap_or(0.5 * w);
                (0.5 * half, 0.5 * half)
            }
        }
    };
    let yf = yf.min(0.45 * w);
    let yh = yh.min(0.45 * w);
    // Head: the front-most filled point above the belly.
    let mut tip = [xf, 0.0, back];
    'scan: for &x in xs.iter() {
        for z in s.zs() {
            if z > belly && s.at(x, z) {
                tip = [x, 0.0, s.mid_near(x, z)];
                break 'scan;
            }
        }
    }
    // Head centre: middle of the mass above the back line in front of the shoulder.
    let (mut sx, mut sz, mut n) = (0.0, 0.0, 0.0);
    for &x in xs.iter().filter(|&&x| x > xf - 0.05 * l) {
        for z in s.zs() {
            if z > spine_z + 0.3 * thick && s.at(x, z) {
                sx += x;
                sz += z;
                n += 1.0;
            }
        }
    }
    let head_c = if n > 0.0 { [sx / n, 0.0, sz / n] } else { [tip[0] - 0.1 * l, 0.0, back] };
    let head_c = [head_c[0], 0.0, s.mid_near(head_c[0], head_c[2])];
    // Tail: the rear-most filled point above half the belly height.
    let mut tail = [xh - 0.1 * l, 0.0, spine_z];
    'tail: for &x in xs.iter().rev() {
        for z in s.zs() {
            if z > 0.5 * belly && s.at(x, z) {
                tail = [x, 0.0, s.mid_near(x, z)];
                break 'tail;
            }
        }
    }
    // the column over a leg reaches down to the ground: only its part above the belly is body
    let body = |x: f64| s.span(x).map_or(spine_z, |(_, hi)| if hi > belly { belly + 0.55 * (hi.min(back + 0.2 * thick) - belly) } else { spine_z });
    // a deep body (a panda) hangs low between its legs: no hip above the line of the spine
    let tall = back.min(spine_z / 0.74);
    let hind = animal_leg(&s, &cx, xh, xf - xh, tall, true);
    // the root of the body is over the hip joints, the tail starts behind them
    let rump = [xh, 0.0, body(xh)];
    let hip = if bird { rump } else { [hind[0][0], 0.0, body(hind[0][0])] };
    let shoulder = [xf, 0.0, body(xf)];
    let mid = lerp(hip, shoulder, 0.5);
    let mid = [mid[0], 0.0, s.mid_near(mid[0], mid[2])];
    let neck_base = lerp(shoulder, head_c, 0.15);
    let neck_mid = lerp(shoulder, head_c, 0.55);
    let mut c = vec![
        Chain { name: "spine".into(), parent: None, joints: vec![j(hip, r_body), j(mid, r_body), j(shoulder, r_body)] },
        Chain { name: "neck".into(), parent: Some("spine_2".into()), joints: vec![j(neck_base, r_body * 0.8), j(neck_mid, r_body * 0.7), j(head_c, r_body * 0.6)] },
        Chain { name: "head".into(), parent: Some("neck_2".into()), joints: vec![j(head_c, r_body * 0.6), j(lerp(head_c, tip, 0.8), r_body * 0.4)] },
    ];
    if (rump[0] - tail[0]) > 0.05 * l {
        let t1 = lerp(rump, tail, 0.33);
        let t2 = lerp(rump, tail, 0.66);
        // over a leg the column is body and leg in one: the tail does not dip into the thigh
        let along = |t: [f64; 3]| [t[0], 0.0, if s.at(t[0], 0.04 * h) && s.at(t[0], belly) { body(t[0]) } else { s.mid_near(t[0], t[2]) }];
        let (t1, t2) = (along(t1), along(t2));
        let tt = lerp(t2, tail, 0.85);
        c.push(Chain { name: "tail".into(), parent: Some("spine_1".into()), joints: vec![j(rump, r_body * 0.7), j(t1, r_body * 0.5), j(t2, r_body * 0.4), j(tt, r_body * 0.3)] });
    }
    if bird {
        // its one pair of legs, thin and bent: the joints follow the leg in the side picture
        let mut x = xh;
        let mut joints = vec![j([xh, 0.6 * yh, spine_z], r_leg)];
        for z in [0.95 * belly, 0.6 * belly, 0.15 * belly, 0.03 * h] {
            let row: Vec<bool> = cx.iter().map(|&q| s.at(q, z)).collect();
            if let Some(r) = runs(&cx, &row).into_iter().min_by(|a, b| (0.5 * (a.0 + a.1) - x).abs().total_cmp(&(0.5 * (b.0 + b.1) - x).abs())) {
                x = 0.5 * (r.0 + r.1);
            }
            joints.push(j([x, yh, z], r_leg));
        }
        c.push(Chain { name: "leg_l".into(), parent: Some("spine_1".into()), joints });
    }
    for (name, x, y, par) in [("fleg_l", xf, yf, "spine_2"), ("hleg_l", xh, yh, "spine_1")].into_iter().filter(|_| !bird) {
        let p = if name == "hleg_l" { hind } else { animal_leg(&s, &cx, x, xf - xh, tall, false) };
        let r = [1.2, 1.0, 0.9, 0.8];
        let mut joints: Vec<[f64; 4]> = (0..4).map(|i| j([p[i][0], y * if i == 0 { 0.9 } else { 1.0 }, p[i][1]], r_leg * r[i])).collect();
        // the leg ends in the middle of the paw: quad.rs reads from there where the legs stand
        joints.push(j([x, y, (0.03 * h).min(0.5 * p[3][1])], r_leg * 0.8));
        c.push(Chain { name: name.into(), parent: Some(par.into()), joints });
    }
    mirror(&mut c);
    notes.push(format!(
        "skeleton (quadruped): front legs at x={xf:.3}, back legs at x={xh:.3}, belly z={belly:.3}, back z={back:.3}, leg spacing y=±{yf:.3}/±{yh:.3}"
    ));
    c
}

/// Where the legs part in the front outline: the lowest filled point on the centre line above the feet, and whether a thin
/// run there that stands apart from both legs (a tail, a hanging sash or strap) was passed over.
pub fn parting(f: &Mask, w: f64, h: f64) -> (f64, bool) {
    let fy = |i: usize| w * ((i as f64 + 0.5) / f.w as f64 - 0.5);
    let fz = |j: usize| h * (1.0 - (j as f64 + 0.5) / f.h as f64);
    let fat = |z: f64| f.at((0.5 * f.w as f64).floor() as i64, ((1.0 - z / h) * f.h as f64).floor() as i64);
    let mut skipped_thin = false;
    for jj in (0..f.h).rev() {
        let z = fz(jj);
        if z > 0.15 * h && fat(z) {
            let c = f.w / 2;
            let (mut a, mut b) = (c, c);
            while a > 0 && f.m[jj * f.w + a - 1] {
                a -= 1;
            }
            while b + 1 < f.w && f.m[jj * f.w + b + 1] {
                b += 1;
            }
            let wd = fy(b) - fy(a);
            if z < 0.42 * h && wd < 0.05 * h && a > 0 && b + 1 < f.w {
                skipped_thin = true;
                continue;
            }
            return (z, skipped_thin);
        }
    }
    (0.47 * h, skipped_thin)
}

/// Where a standing figure's trunk begins and ends, as shares of its height: where the legs part in the outline, and just
/// under the head. The body is shaped between them. The hip and neck joints are no guide: a coat's skirt belongs to the
/// trunk, and the neck bends from between the shoulders.
pub fn trunk(v: &Views, chains: &[Chain]) -> Option<(f64, f64)> {
    let [_, w, h] = v.size;
    let legs = parting(&v.front.as_ref().or(v.back.as_ref())?.mask, w, h).0 / h;
    let head = chains.iter().find(|c| c.name == "head")?.joints.first()?[2] / h;
    Some((if legs < 0.2 { 0.47 } else { legs }, head - 0.02))
}

fn biped(v: &Views, notes: &mut Vec<String>) -> Vec<Chain> {
    let [l, w, h] = v.size;
    let tail = crate::tail::find(v);
    // a tail that hangs behind the legs: without it, or the hips and knees land between the legs and the tail
    let hanging = crate::tail::find_hanging(v);
    let bare = hanging.as_ref().map(|t| {
        let mut m = v.left.mask.clone();
        crate::tail::without_hanging(&mut m, t, true);
        m
    });
    let s = Side { m: bare.as_ref().unwrap_or(&v.left.mask), l, h };
    let Some(front) = v.front.as_ref().or(v.back.as_ref()) else {
        notes.push("no front view, so no skeleton was made".into());
        return Vec::new();
    };
    // Cloud batch 42: one arm out and the other at the body (a hand in a pocket, a hand at the head) puts the body to one
    // side of the picture's middle, where the skeleton is built. The front outline is moved so that the body's middle
    // (between the legs' outer edges at knee height) is the picture's middle, and turned round when the arm that reaches
    // farther out is on the right, so that it is the left arm the skeleton measures; the joints are moved back at the end.
    let moved = recentre(&front.mask, w, h);
    if let Some((_, _, off, flip)) = &moved {
        notes.push(format!(
            "the body stands {:.3} m to the {} of the front picture's middle (one arm out, the other not), so the skeleton was built around the body's middle{}",
            off.abs(),
            if *off > 0.0 { "right" } else { "left" },
            if *flip { ", with the outline turned round so the arm that reaches farther out is measured" } else { "" }
        ));
    }
    let w = moved.as_ref().map_or(w, |m| m.1);
    let f = moved.as_ref().map_or(&front.mask, |m| &m.0);
    let fy = |i: usize| w * ((i as f64 + 0.5) / f.w as f64 - 0.5);
    let fz = |j: usize| h * (1.0 - (j as f64 + 0.5) / f.h as f64);
    let fat = |y: f64, z: f64| {
        let u = (y / w + 0.5) * f.w as f64;
        let v = (1.0 - z / h) * f.h as f64;
        f.at(u.floor() as i64, v.floor() as i64)
    };
    // Centre run width at a height.
    let center_run = |z: f64| -> (f64, f64) {
        let row = ((1.0 - z / h) * f.h as f64).floor().clamp(0.0, f.h as f64 - 1.0) as usize;
        let c = f.w / 2;
        if !f.m[row * f.w + c] {
            return (0.0, 0.0);
        }
        let (mut a, mut b) = (c, c);
        while a > 0 && f.m[row * f.w + a - 1] {
            a -= 1;
        }
        while b + 1 < f.w && f.m[row * f.w + b + 1] {
            b += 1;
        }
        (fy(a), fy(b))
    };
    let feet = front_leg_y(Some(f), w, h, 0.05 * h);
    let (yfoot, r_leg) = match feet {
        Some((y, hw)) => (y, (0.45 * hw).max(0.006 * h)),
        None => {
            notes.push("feet not separated in the front view; leg spacing guessed".into());
            (0.12 * w, 0.02 * h)
        }
    };
    let (mut crotch, skipped_thin) = parting(f, w, h);
    if skipped_thin {
        notes.push(format!("a thin part hanging between the legs (a tail or sash) was left out when finding the crotch (z={crotch:.3})"));
    }
    if crotch < 0.2 * h {         // short legs (a hare, a chibi) part at 20-30%; a long robe only near the feet
        notes.push(format!("the legs only part near the feet in the front view (long clothes?), so the hips were put at 47% of the height instead of z={crotch:.3}"));
        crotch = 0.47 * h;
    }
    let top_z = (0..f.h).find(|&jj| (0..f.w).any(|i| f.m[jj * f.w + i])).map(fz).unwrap_or(h);
    // Neck: going down from the top, the narrowest centre run after the head and before the
    // shoulders, which widen it sharply. A hat's crown or brim above the head doesn't count, as
    // only a run clearly narrower than the widest one above it can be the neck.
    let mut neck = (0.85 * h, f64::MAX, false);
    let mut maxw: f64 = 0.0;
    let mut z = top_z - 0.02 * h;
    while z > (top_z - 0.4 * h).max(0.45 * h) {
        let (a, b) = center_run(z);
        let wd = b - a;
        if wd > 0.0 {
            if neck.2 && wd > 1.4 * neck.1 {
                break;
            }
            if wd < neck.1 && wd < 0.9 * maxw {
                neck = (z, wd, true);
            }
            maxw = maxw.max(wd);
        }
        z -= h / f.h as f64;
    }
    let mut neck_z = neck.0;
    // Does the outline get wider below `from` and then narrow again, above the armpit? Then `from` is in the head and
    // the real neck is further down. Below a real neck it only gets wider: thick sleeves meet the body far below the
    // shoulder, and that alone doesn't make the neck wrong.
    let narrows_again = |from: f64, to: f64| -> bool {
        let mut widest: f64 = 0.0;
        let mut z = from;
        while z > to {
            let row = ((1.0 - z / h) * f.h as f64).floor().clamp(0.0, f.h as f64 - 1.0) as usize;
            let line = &f.m[row * f.w..(row + 1) * f.w];
            // an arm parts from the body here, on one side or on both: that is the armpit
            if (0..f.w).filter(|&i| line[i] && (i == 0 || !line[i - 1])).count() >= 2 {
                break;
            }
            let (a, b) = center_run(z);
            if b - a > 0.0 && b - a < 0.9 * widest {
                return true;
            }
            widest = widest.max(b - a);
            z -= h / f.h as f64;
        }
        false
    };
    // Shoulders from the arm: in an A or T pose, follow the arm in from the hand until it meets
    // the body (its run grows several times thicker). The arm's middle there is the shoulder
    // height. This works where the neck can't be seen (a mane, a high collar, long hair).
    if let Some((tz, ty)) = trace_shoulder(f, w, h) {
        let from_neck = neck_z - 0.07 * h;
        // only when the neck can't be right: shoulders outside 70-88% of the height
        let implausible = from_neck < 0.70 * h || from_neck > 0.88 * h;
        if implausible && tz > 0.55 * h && tz < 0.92 * h && (tz - from_neck).abs() > 0.04 * h {
            notes.push(format!("shoulders placed where the arm meets the body (z={tz:.3}, y=±{ty:.3}) instead of below the narrowest point under the head (z={from_neck:.3})"));
            neck_z = (tz + 0.07 * h).min(top_z - 0.08 * h);
        } else if tz > 0.45 * h && tz < 0.92 * h && from_neck - tz > 0.06 * h && narrows_again(neck_z, tz) {
            // the narrowest point was found up in the head: a narrow crown between long ears, or a
            // head wider at the cheeks than at the top, stops the search before the real neck
            notes.push(format!("neck put just above where the arm meets the body (z={tz:.3}): the narrowest point found under the top (z={neck_z:.3}) is too high above the shoulders, so it is in the head (long ears, wide cheeks)"));
            neck_z = (tz + 0.07 * h).min(top_z - 0.08 * h);
        }
    }
    // Torso half-width at the waist.
    let (wa, wb) = center_run(crotch + 0.35 * (neck_z - crotch));
    let waist = 0.5 * (wb - wa).max(0.05 * w);
    let mut sh_z = neck_z - 0.07 * h;
    // a person's proportions: a small head
    let grown = neck_z > 0.85 * top_z;
    // Better, when the arms stand clear of the body: the armpit is the first row below the neck
    // where an arm parts from the body (three or more runs); the shoulder joint sits a little
    // under half way from the armpit up to the neck.
    {
        let mut armpit = None;
        let mut z = neck_z - 0.02 * h;
        while z > neck_z - 0.35 * h && z > 0.3 * h {
            let row = ((1.0 - z / h) * f.h as f64).floor().clamp(0.0, f.h as f64 - 1.0) as usize;
            let mut n = 0;
            let mut inside = false;
            for i in 0..f.w {
                let v = f.m[row * f.w + i];
                if v && !inside {
                    n += 1;
                }
                inside = v;
            }
            if n >= 3 {
                armpit = Some(z);
                break;
            }
            z -= h / f.h as f64;
        }
        if let Some(az) = armpit {
            if neck_z - az > 0.08 * h && neck_z - az < 0.3 * h {
                sh_z = az + 0.45 * (neck_z - az);
            }
        }
    }
    // Shoulder joint: inside the torso just below the neck (arms hanging at the sides widen
    // the waist run, so it alone can put the shoulders outside the body).
    let (sa, sb) = center_run(sh_z);
    let mut sh_y = (waist * 1.25).min(0.4 * w).min((0.5 * (sb - sa) * 0.8).max(0.05 * w));
    // Hips wider than the chest (a dinosaur) put it out on the arm, and the arm's root stayed as deep as the body: a
    // fin behind each shoulder. It is never further out than where the arm meets the body.
    if let Some((_, ty)) = trace_shoulder(f, w, h).filter(|_| tail.is_some()) {
        if sh_y > 1.1 * ty && ty > 0.04 * w {
            notes.push(format!("shoulders moved in to where the arm meets the body (y=±{ty:.3} instead of ±{sh_y:.3})"));
            sh_y = ty;
        }
    }
    // In a grown figure the shoulder joint is 0.63 of the way from the middle to the outline of the upper arm (0.58 to 0.67 on
    // the five CC0 people): taken from the waist, or as 0.8 of the body, it was 1 to 4 cm too far out.
    if grown && sb > 0.0 {
        sh_y = sh_y.min(0.63 * 0.5 * (sb - sa));
    }
    // Hands: the outermost filled point on the left (+Y) side.
    let mut hand = [0.0, sh_y + 0.2 * w, sh_z - 0.3 * h];
    'hand: for i in (0..f.w).rev() {
        for jj in 0..f.h {
            if f.m[jj * f.w + i] && fz(jj) > 0.25 * h {
                // centre of that column's filled run near this height
                let mut k = jj;
                while k + 1 < f.h && f.m[(k + 1) * f.w + i] {
                    k += 1;
                }
                hand = [0.0, fy(i) - 0.02 * w, 0.5 * (fz(jj) + fz(k))];
                break 'hand;
            }
        }
    }
    // the same on the right (-Y) side: are the two arms held alike?
    let mut hand_r = [0.0, -hand[1], hand[2]];
    'hand_r: for i in 0..f.w {
        for jj in 0..f.h {
            if f.m[jj * f.w + i] && fz(jj) > 0.25 * h {
                let mut k = jj;
                while k + 1 < f.h && f.m[(k + 1) * f.w + i] {
                    k += 1;
                }
                hand_r = [0.0, fy(i) + 0.02 * w, 0.5 * (fz(jj) + fz(k))];
                break 'hand_r;
            }
        }
    }
    if hand[1] < sh_y + 0.05 * w {
        notes.push("arms are not clear of the body in the front view (use a T or A pose); arm bones may sit inside the torso".into());
    }
    // Depth (x) from the side view at each height.
    // a tail is not part of the body: with it, the hips and the thigh bones land behind the legs
    let body_from = tail.as_ref().map_or(f64::MIN, |t| t.root);
    let xc = |z: f64| -> f64 {
        let xs: Vec<f64> = s.xs().into_iter().filter(|&x| x >= body_from).collect();
        let f: Vec<f64> = xs.iter().cloned().filter(|&x| s.at(x, z)).collect();
        if f.is_empty() {
            0.0
        } else {
            0.5 * (f.iter().cloned().fold(f64::MAX, f64::min) + f.iter().cloned().fold(f64::MIN, f64::max))
        }
    };
    let toe_x = {
        let xs = s.xs();
        xs.iter().cloned().find(|&x| s.at(x, 0.02 * h)).unwrap_or(0.05 * l)
    };
    // The hip joint is higher than the place where the legs part. In a figure with a person's proportions (a small head) it lies
    // at 0.66 of the shoulders' height: so on all five CC0 people with a skeleton made by hand, and a coat's hem or a skirt,
    // which the outline shows as the place where the legs part, can't pull it down. Cartoons have legs of any length:
    // there the outline decides.
    let hip_z = if grown { 0.66 * sh_z } else { crotch + 0.055 * h };
    if grown && hip_z - crotch > 0.12 * h {
        notes.push(format!("the legs part at z={crotch:.3}, too low for these shoulders (a coat or a skirt?), so the hips were put at z={hip_z:.3}"));
    }
    let crotch = if grown { hip_z - 0.055 * h } else { crotch };
    let pelvis = [xc(hip_z - 0.01 * h), 0.0, hip_z - 0.01 * h];
    let chest = [xc(0.5 * (crotch + neck_z) + 0.05 * h), 0.0, 0.5 * (crotch + neck_z) + 0.05 * h];
    // the neck bends from between the shoulders, not from under the chin (there it was 5 to 14 cm too high on the five people)
    let neckb_z = if grown { (sh_z + 0.015 * h).min(neck_z - 0.02 * h) } else { neck_z - 0.02 * h };
    let neckb = [xc(neckb_z), 0.0, neckb_z];
    // the head bone starts at the top of the neck (about the chin), so the whole face moves with the head;
    // it used to start half way up the head, which left the face on the neck bone (found on the lion, Dec 20)
    let head_b = [xc(neck_z), 0.0, neck_z];
    // the head bone ends at the top of the head on the centre line: between two long ears the
    // silhouette is empty, and a bone up to the ear tips would stick out of the head (a hare, Dec 21)
    let head_top = {
        let mut z = top_z;
        while z > neck_z + 0.05 * h && !fat(0.0, z) {
            z -= h / f.h as f64;
        }
        z
    };
    let head_t = [head_b[0], 0.0, (top_z - 0.02 * h).min(head_top - 0.01 * h).max(neck_z + 0.04 * h)];
    let r_body = 0.25 * waist;
    let mut c = vec![
        Chain { name: "spine".into(), parent: None, joints: vec![j(pelvis, r_body), j(chest, r_body), j(neckb, r_body * 0.6)] },
        Chain { name: "neck".into(), parent: Some("spine_2".into()), joints: vec![j(neckb, r_body * 0.5), j(head_b, r_body * 0.5)] },
        Chain { name: "head".into(), parent: Some("neck".into()), joints: vec![j(head_b, r_body * 0.5), j(head_t, r_body * 0.4)] },
    ];
    let mut sh = [xc(sh_z), sh_y, sh_z];
    let mut hand_p = [xc(hand[2]).min(sh[0] + 0.1 * l), hand[1], hand[2]];
    // A top picture shows how far forward the arms are; the side picture has them in front of the body. Used only when
    // the middle of the body is clearly the wrong place (a long body that leans forward).
    if let Some(t) = v.top.as_ref().filter(|_| tail.is_some()).map(|c| &c.mask) {
        let arm_x = |y: f64| -> Option<f64> {
            let r = ((0.5 - y / w) * t.h as f64).clamp(0.0, t.h as f64 - 1.0) as usize;
            let (mut best, mut start): (Option<f64>, Option<usize>) = (None, None);
            for c in 0..=t.w {
                match (c < t.w && t.m[r * t.w + c], start) {
                    (true, None) => start = Some(c),
                    (false, Some(a)) => {
                        let x = l * (0.5 * (a + c) as f64 / t.w as f64 - 0.5);
                        if best.map_or(true, |b| (x - neckb[0]).abs() < (b - neckb[0]).abs()) {
                            best = Some(x);
                        }
                        start = None;
                    }
                    _ => {}
                }
            }
            best
        };
        if let (Some(a), Some(b)) = (arm_x(0.5 * (sh_y + hand[1])), arm_x(sh_y + 0.9 * (hand[1] - sh_y))) {
            if (a - sh[0]).abs() > 0.05 * h {
                notes.push(format!("arms moved to where the top picture shows them (x={a:.3} instead of {:.3})", sh[0]));
                sh[0] = a;
                hand_p[0] = b;
            }
        }
    }
    // half way to the wrist, not to the fingertips
    let reach = ((hand_p[0] - sh[0]).powi(2) + (hand_p[1] - sh[1]).powi(2) + (hand_p[2] - sh[2]).powi(2)).sqrt();
    let elbow = lerp(sh, hand_p, 0.5 * (1.0 - (HAND * h / reach.max(1e-9)).min(0.5)));
    let r_arm = (0.3 * r_body).max(0.004 * h);
    // Cloud batch 40 measured crossed arms: no arm stands free in the front outline, so the outermost point above the knees
    // is an elbow, and the template hand put there stuck out of the body as a grey fin. With no free arm on either side
    // the arms stay part of the trunk's shape, which follows all the outlines, and get no bones (cloud batch 41).
    let (free_l, free_r) = free_arms(f, w, h, neck_z - 0.02 * h, parting(f, w, h).0.max(0.3 * h) + 0.02 * h);
    // the right arm is the left one mirrored only when it is held alike (cloud batch 42)
    let alike = free_l && free_r && (hand[1] + hand_r[1]).abs() < 0.05 * w && (hand[2] - hand_r[2]).abs() < 0.05 * h;
    if free_l || free_r {
        c.push(Chain { name: "clavicle_l".into(), parent: Some("spine_2".into()), joints: vec![j([neckb[0], 0.02 * w, sh_z], r_arm), j(sh, r_arm)] });
        c.push(Chain { name: "arm_l".into(), parent: Some("clavicle_l".into()), joints: vec![j(sh, r_arm), j(elbow, r_arm), j(hand_p, r_arm * 0.8)] });
    } else {
        notes.push("no arm stands free of the body in the front view (crossed arms?), so the arms are kept as part of the trunk's shape, with no arm bones and no hands".into());
    }
    // hip joints are as far apart in all five people, 0.054 of the height from the middle, however the feet stand
    let hip = [pelvis[0], if grown { (0.054 * h).min(waist * 0.8) } else { yfoot.min(waist * 0.8) }, hip_z];
    // The ankle stands over the back of the foot, not over its middle: a quarter from the heel, where the shoe is still short
    // (a coat or a robe down to the ground is wider than any foot, and there the middle is the better guess).
    let mut ankle = [xc(0.06 * h), yfoot, 0.06 * h];
    if tail.is_none() {
        let xs: Vec<f64> = s.xs().into_iter().filter(|&x| s.at(x, 0.06 * h)).collect();
        let (a, b) = (xs.iter().cloned().fold(f64::MAX, f64::min), xs.iter().cloned().fold(f64::MIN, f64::max));
        if b > a && b - a < 0.09 * h {
            ankle[0] = a + 0.25 * (b - a);
        }
    }
    let knee_z = 0.5 * (hip_z + 0.06 * h);
    // across, the middle of the leg at that height, where the picture shows the legs apart
    let between = 0.5 * (hip[1] + yfoot);
    let knee_y = front_leg_y(Some(f), w, h, knee_z).map(|p| p.0).filter(|y| grown && (y - between).abs() < 0.025 * h).unwrap_or(between);
    let knee = [xc(knee_z), knee_y, knee_z];
    // The foot bone ends at the ball of the foot, not at the tip of the shoe: the tip is rounded, and the 45 degree
    // pictures can make it shorter than the side outline, so a bone up to there stuck out in front as a stub or a knob.
    // Its height is the middle of the shoe there, not a fixed part of the figure's height: a flat shoe is lower than
    // that, and the bone stood out of its top like a spike. A robe down to the ground fills the column, hence the limit.
    // Across, it is the middle of the foot, which is not below the ankle when the feet are turned out.
    let ball_x = ankle[0] + 0.7 * (toe_x - ankle[0]);
    let ball_z = s.mid_near(ball_x, 0.02 * h).min(0.03 * h);
    let toe = [ball_x, front_leg_y(Some(f), w, h, ball_z).map_or(yfoot, |p| p.0), ball_z];
    c.push(Chain { name: "leg_l".into(), parent: Some("spine_1".into()), joints: vec![j(hip, r_leg), j(knee, r_leg), j(ankle, r_leg * 0.8), j(toe, r_leg * 0.6)] });
    // The toes: a bone from the ball of the foot to the tip, without flesh of its own (that stuck out as a stub, see above).
    // An animal on its toes has none.
    if tail.is_none() && toe_x - ball_x > 0.012 * h {
        let tip = [toe_x - 0.004 * h, toe[1] + (toe[1] - yfoot) * 0.3 / 0.7, ball_z];
        c.push(Chain { name: "toe_l".into(), parent: Some("leg_3_l".into()), joints: vec![j(toe, r_leg * 0.6), j(tip, r_leg * 0.6)] });
    }
    // Cloud batch 48: say plainly when the pose is one this build cannot be trusted with, and what to do about it
    let mut odd: Vec<&str> = Vec::new();
    if !free_l && !free_r {
        odd.push("no arm stands clear of the body, as with crossed arms");
    } else if !alike {
        odd.push("one arm is raised or held against the body, as with a hand at the head or in a pocket");
    }
    if legs_in_step(s.m) {
        odd.push("the legs stand in a step in the side picture");
    }
    if !odd.is_empty() {
        let parts = match (odd.len(), odd[0].starts_with("the legs")) {
            (1, true) => "legs and feet",
            (1, false) => "arms and hands",
            _ => "arms, hands, legs and feet",
        };
        notes.push(format!(
            "WARNING: this pose cannot be built well because {}, so the {parts} of this model cannot be trusted; for a good model, give a sheet in the A pose: standing straight, feet a little apart, arms 45 degrees down and clear of the body",
            odd.join(" and ")
        ));
    }
    mirror(&mut c);
    if (free_l || free_r) && !alike {
        c.retain(|c| c.name != "arm_r" && c.name != "clavicle_r");
        let side = if moved.as_ref().map_or(false, |m| m.3) { "left" } else { "right" };
        notes.push(format!("the {side} arm is not held like the other one (raised, or at the body), so it is kept as part of the trunk's shape, with no bones and no hand; the other arm keeps its bones"));
    }
    if let Some((_, _, off, flip)) = &moved {
        let swap = |n: &str| match n.strip_suffix("_l") {
            Some(b) => format!("{b}_r"),
            None => n.strip_suffix("_r").map_or(n.to_string(), |b| format!("{b}_l")),
        };
        for ch in c.iter_mut() {
            for q in ch.joints.iter_mut() {
                if *flip {
                    q[1] = -q[1];
                }
                q[1] += off;
            }
            if *flip {
                ch.name = swap(&ch.name);
                ch.parent = ch.parent.as_deref().map(swap);
            }
        }
    }
    if let Some(t) = &tail {
        // Four bones along the tail's middle, thin enough to stay inside it. Towards the tip they fill most of it: the
        // hull loses what is thinner than its grid, and a thin bone would stick out there like a needle.
        let n = t.line.len() - 1;
        let mut joints = vec![j(pelvis, r_body * 0.5)];
        joints.extend([(0.1, 0.15), (0.35, 0.15), (0.65, 0.3), (0.96, 0.45)].map(|(k, fill)| {
            let (x, z, d) = t.line[(k * n as f64) as usize];
            j([x, 0.0, z], (fill * d).min(r_body * 0.5))
        }));
        c.push(Chain { name: "tail".into(), parent: Some("spine_1".into()), joints });
        notes.push(format!("a tail found behind the legs, {:.2} m long: four bones", t.line[0].0 - t.line[n].0));
    }
    if let Some(t) = &hanging {
        // four bones down its middle, from the waist to near the tip
        let n = t.line.len() - 1;
        let z = |k: f64| t.line[0].1 + (t.line[n].1 - t.line[0].1) * k;
        let joints = [(0.0, 0.3), (0.25, 0.3), (0.5, 0.3), (0.75, 0.3), (0.96, 0.3)].map(|(k, fill)| {
            let p = t.line.iter().min_by(|a, b| (a.1 - z(k)).abs().total_cmp(&(b.1 - z(k)).abs())).unwrap();
            j([p.0, t.y, p.1], fill * p.2)
        });
        c.push(Chain { name: "tail".into(), parent: Some("spine_1".into()), joints: joints.to_vec() });
        notes.push(format!("the hanging tail is {:.2} m long: four bones", t.line[0].1 - t.line[n].1));
    }
    let hands = if c.iter().any(|c| c.name == "arm_l") { format!("hands at y=±{:.3} z={:.3}", hand_p[1], hand_p[2]) } else { "no arm bones".into() };
    notes.push(format!("skeleton (biped): hips z={hip_z:.3}, knees z={knee_z:.3}, neck z={neck_z:.3}, shoulders z={sh_z:.3} y=±{sh_y:.3}, {hands}, feet y=±{yfoot:.3}"));
    c
}

/// The front outline moved so that the body's middle is the picture's middle, when it is clearly not (cloud batch 42):
/// the middle between the legs' outer edges at 20 to 30 % of the height. Gives the moved outline, its width in metres,
/// where the body's middle is in the model (y) and whether the outline was turned round (the arm that reaches farther out
/// was on the right). None for a figure that stands in the middle.
fn recentre(f: &Mask, w: f64, h: f64) -> Option<(Mask, f64, f64, bool)> {
    let _ = h;
    let mut mids: Vec<f64> = (((0.70 * f.h as f64) as usize)..((0.80 * f.h as f64) as usize).min(f.h))
        .filter_map(|jj| {
            let row = &f.m[jj * f.w..(jj + 1) * f.w];
            let a = row.iter().position(|&x| x)?;
            let b = row.iter().rposition(|&x| x)?;
            Some(0.5 * (a + b) as f64)
        })
        .collect();
    if mids.is_empty() {
        return None;
    }
    mids.sort_by(f64::total_cmp);
    let k = (mids[mids.len() / 2] - 0.5 * (f.w as f64 - 1.0)).round() as i64;
    if (k.unsigned_abs() as f64) < 0.03 * f.w as f64 {
        return None;
    }
    let pad = k.unsigned_abs() as usize;
    let nw = f.w + 2 * pad;
    let mut m = vec![false; nw * f.h];
    for jj in 0..f.h {
        for i in 0..f.w {
            if f.m[jj * f.w + i] {
                m[jj * nw + (i as i64 + pad as i64 - k) as usize] = true;
            }
        }
    }
    // body at the -Y side (k < 0): the outline reaches farther out on +Y, the picture's right, and needs no turn
    let flip = k > 0;
    if flip {
        for jj in 0..f.h {
            m[jj * nw..(jj + 1) * nw].reverse();
        }
    }
    Some((Mask { w: nw, h: f.h, m }, w * nw as f64 / f.w as f64, w * k as f64 / f.w as f64, flip))
}

/// Do the legs stand in a step in the side picture (cloud batch 48): two pieces apart, front and back, in most rows of the
/// shins (10 to 25 % of the height). A person standing straight shows one.
fn legs_in_step(m: &Mask) -> bool {
    let (a, b) = ((0.75 * m.h as f64) as usize, ((0.90 * m.h as f64) as usize).min(m.h));
    let gap = ((0.02 * m.w as f64).ceil() as usize).max(2);
    let two = (a..b)
        .filter(|&jj| {
            let row = &m.m[jj * m.w..(jj + 1) * m.w];
            let (mut pieces, mut empty, mut seen) = (0, 0usize, false);
            for &x in row {
                if x {
                    if !seen || empty >= gap {
                        pieces += 1;
                    }
                    seen = true;
                    empty = 0;
                } else {
                    empty += 1;
                }
            }
            pieces >= 2
        })
        .count();
    b > a && two * 10 >= (b - a) * 6
}

/// Does an arm stand free of the body on the left (+Y, the picture's right) and on the right side of the front outline: a
/// piece of a row between `top` and `bottom` (heights) that lies wholly beside the trunk, for at least 2 % of the height.
fn free_arms(f: &Mask, w: f64, h: f64, top: f64, bottom: f64) -> (bool, bool) {
    let _ = w;
    let (mut l, mut r) = (0usize, 0usize);
    let c = f.w / 2;
    let (ja, jb) = (((1.0 - top / h) * f.h as f64).max(0.0) as usize, (((1.0 - bottom / h) * f.h as f64) as usize).min(f.h));
    for jj in ja..jb {
        let row = &f.m[jj * f.w..(jj + 1) * f.w];
        if !row[c] {
            continue;
        }
        let (mut a, mut b) = (c, c);
        while a > 0 && row[a - 1] {
            a -= 1;
        }
        while b + 1 < f.w && row[b + 1] {
            b += 1;
        }
        if row[b + 1..].iter().any(|&x| x) {
            l += 1;
        }
        if row[..a].iter().any(|&x| x) {
            r += 1;
        }
    }
    let need = (0.02 * f.h as f64).ceil() as usize;
    (l >= need, r >= need)
}

/// Follows the left arm (+Y, the picture's right) in from its outermost point and returns
/// (height, y) of the arm's middle where it meets the body, or None if no arm stands apart.
fn trace_shoulder(f: &Mask, w: f64, h: f64) -> Option<(f64, f64)> {
    let fy = |i: usize| w * ((i as f64 + 0.5) / f.w as f64 - 0.5);
    let fz = |j: usize| h * (1.0 - (j as f64 + 0.5) / f.h as f64);
    let at = |i: usize, j: usize| f.m[j * f.w + i];
    // outermost filled column, above the bottom quarter
    let jmax = ((0.75 * f.h as f64) as usize).min(f.h);
    let mut start = None;
    for i in (f.w / 2..f.w).rev() {
        if let Some(j) = (0..jmax).find(|&j| at(i, j)) {
            start = Some((i, j));
            break;
        }
    }
    let (i0, j0) = start?;
    let run = |i: usize, j: usize| -> (usize, usize) {
        let (mut a, mut b) = (j, j);
        while a > 0 && at(i, a - 1) {
            a -= 1;
        }
        while b + 1 < f.h && at(i, b + 1) {
            b += 1;
        }
        (a, b)
    };
    let mut c = j0;
    let mut thick: Vec<usize> = Vec::new();
    let mut i = i0;
    let stop = f.w / 2 + f.w / 50;
    while i > stop {
        // the filled pixel nearest the arm's middle in this column
        let reach = thick.last().copied().unwrap_or(8).max(4);
        let mut best = None;
        for d in 0..=reach {
            if c >= d && at(i, c - d) {
                best = Some(c - d);
                break;
            }
            if c + d < f.h && at(i, c + d) {
                best = Some(c + d);
                break;
            }
        }
        let Some(jj) = best else { return None };
        let (a, b) = run(i, jj);
        let t = b - a + 1;
        let n = thick.len();
        if n >= 12 {
            let mut v: Vec<usize> = thick[n.saturating_sub(40)..].to_vec();
            v.sort();
            let med = v[v.len() / 2];
            if t > 3 * med && t > f.h / 25 {
                // the shoulder: the arm's middle a few columns before the body
                let back = (i + 3).min(i0);
                let (a2, b2) = run(back, c.min(f.h - 1)).clone();
                let mid = if at(back, c) { (a2 + b2) / 2 } else { c };
                return Some((fz(mid), fy(i)));
            }
        }
        thick.push(t);
        c = (a + b) / 2;
        i -= 1;
    }
    None
}
