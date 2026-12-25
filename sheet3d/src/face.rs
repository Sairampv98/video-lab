//! Face template for standing figures (row 15b-2 of DECISIONS).
//!
//! The outlines can't see a shape that faces the camera. The side picture shows the nose's profile, but the hull
//! takes every row of the side outline across the whole width of the face, so the nose comes out as wide as the
//! face: a flat face pushed forward. Here the nose is found in the side outline, taken out of it (the hull then makes
//! a smooth face) and added back narrow, as two tapered capsules (the bridge, then the underside), sized from the
//! nose's own length the way a human nose is. A muzzle (an animal's snout) is not a nose and is left alone.

use crate::img::Mask;
use crate::prep::{Kind, Views};

/// A nose found in the side outline, in model units (metres, X front, Z up).
#[derive(Clone, Debug)]
pub struct Nose {
    /// the root (between the eyes) and the bottom (above the lip): where the profile stops falling steeply
    pub z_root: f64,
    pub z_bottom: f64,
    /// the tip: the most forward point
    pub z_tip: f64,
    pub x_tip: f64,
    /// the face's front at the root and at the bottom (the line between them is the face without the nose)
    pub x_root: f64,
    pub x_bottom: f64,
    /// the side mask's rows that the nose spans, top to bottom
    rows: (usize, usize),
}

impl Nose {
    pub fn length(&self) -> f64 {
        self.z_root - self.z_bottom
    }
    /// how far the tip stands out of the face
    pub fn height(&self) -> f64 {
        self.x_tip - self.base(self.z_tip)
    }
    fn base(&self, z: f64) -> f64 {
        self.x_bottom + (self.x_root - self.x_bottom) * (z - self.z_bottom) / (self.z_root - self.z_bottom)
    }
}

/// The front of the side outline in each row (the first filled column), as x.
fn front_x(m: &Mask, l: f64, j: usize) -> Option<f64> {
    let row = &m.m[j * m.w..(j + 1) * m.w];
    let u = row.iter().position(|&b| b)?;
    Some(l * (0.5 - (u as f64 + 0.5) / m.w as f64))
}

/// Find the nose in the side outline of a standing figure's head. `head_base` is the z of the head bone's lower end
/// (about the chin). None when there is no clear nose: a muzzle, a beak, a flat profile, or a face turned away.
pub fn find_nose(v: &Views, head_base: f64) -> Option<Nose> {
    if v.kind != Kind::Biped {
        return None;
    }
    let [l, _, h] = v.size;
    let m = &v.left.mask;
    let z_of = |j: usize| h * (1.0 - (j as f64 + 0.5) / m.h as f64);
    let j_of = |z: f64| (((1.0 - z / h) * m.h as f64).floor().max(0.0) as usize).min(m.h - 1);
    // the head from its base up; the nose is in its lower two thirds
    let head = h - head_base;
    if head <= 0.0 {
        return None;
    }
    let (j0, j1) = (j_of(head_base + 0.66 * head), j_of(head_base));
    let rows: Vec<usize> = (j0..=j1).collect();
    let p: Vec<f64> = rows.iter().map(|&j| front_x(m, l, j).unwrap_or(f64::MIN)).collect();
    if p.len() < 8 || p.iter().any(|&x| x == f64::MIN) {
        return None;
    }
    let k0 = (0..p.len()).max_by(|&a, &b| p[a].total_cmp(&p[b]))?;
    // the tip can be a flat run of rows (within a pixel and a half of the most forward): its middle is the tip, and
    // the walks start from its ends
    let px = l / m.w as f64;
    let (mut ta, mut tb) = (k0, k0);
    while ta > 0 && p[ta - 1] >= p[k0] - 1.5 * px {
        ta -= 1;
    }
    while tb + 1 < p.len() && p[tb + 1] >= p[k0] - 1.5 * px {
        tb += 1;
    }
    let k = (ta + tb) / 2;
    let dz = h / m.h as f64;
    // walk away from the tip while the profile still falls back steeply (more than 0.3 per unit along); the soft
    // pixel steps of the outline are bridged by measuring over three rows. Under the tip it also ends where the profile falls
    // much more gently than right under the tip: a receding chin goes on falling back from the lip, and was taken for nose
    let walk = |step: i64| -> usize {
        let (win, mut i) = (3i64, if step < 0 { ta } else { tb } as i64);
        let mut steepest = 0.0f64;
        while i + step * win >= 0 && ((i + step * win) as usize) < p.len() {
            let slope = (p[i as usize] - p[(i + step * win) as usize]) / (win as f64 * dz);
            steepest = steepest.max(slope);
            if slope < 0.3 || (step > 0 && slope < 0.4 * steepest) {
                break;
            }
            i += step;
        }
        i as usize
    };
    let (kr, ks) = (walk(-1), walk(1));
    let nose = Nose {
        z_root: z_of(rows[kr]),
        z_bottom: z_of(rows[ks]),
        z_tip: z_of(rows[k]),
        x_tip: p[k0],
        x_root: p[kr],
        x_bottom: p[ks],
        rows: (rows[kr], rows[ks]),
    };
    let (len, ht) = (nose.length(), nose.height());
    // A human nose: about a quarter to a half of the head bone's length long, standing out by a fifth to a half of
    // its length, with the tip between its ends. A snout is longer and stands out further; a flat face has none.
    let depth = {
        let j = rows[k];
        let row = &m.m[j * m.w..(j + 1) * m.w];
        let a = row.iter().position(|&b| b)?;
        let b = row.iter().rposition(|&b| b)?;
        l * (b - a + 1) as f64 / m.w as f64
    };
    let ok = len > 0.12 * head
        && len < 0.5 * head
        && ht > 0.15 * len
        && ht < 0.6 * len
        && ht < 0.2 * depth
        && kr + 2 < k
        && k + 1 < ks
        && tb - ta < (ks - kr) / 2;
    if !ok {
        return None;
    }
    Some(nose)
}

/// The side outline without the nose: in the rows the nose spans, the front edge is pulled back to the straight line
/// from its root to its bottom.
pub fn without_nose(v: &Views, n: &Nose) -> Mask {
    let [l, _, h] = v.size;
    let mut m = v.left.mask.clone();
    for j in n.rows.0..=n.rows.1.min(m.h - 1) {
        let z = h * (1.0 - (j as f64 + 0.5) / m.h as f64);
        // the column where the face line is: x = l * (0.5 - (u + 0.5) / w)
        let u = ((0.5 - n.base(z) / l) * m.w as f64 - 0.5).round().max(0.0) as usize;
        for i in 0..u.min(m.w) {
            m.m[j * m.w + i] = false;
        }
    }
    m
}

/// The strokes that add the nose back, for the Sculpta script: two tapered capsules, the bridge from the root to the
/// tip and the underside from the tip to the bottom, each touching the profile in front and sunk a little under the
/// face where it meets it (so no thin slivers form). The widths follow the nose's length (human proportions).
pub fn nose_strokes(n: &Nose, f: &dyn Fn(f64) -> String) -> String {
    let ln = n.length();
    let (r0, r1, r2) = (0.135 * ln, 0.24 * ln, 0.21 * ln); // bridge, tip, underside
    let sink = 0.04 * ln;
    let p = |x: f64, z: f64| format!("({}, 0, {})", f(x), f(z));
    let a = p(n.x_root - r0 - sink, n.z_root + 0.3 * r0);
    let b = p(n.x_tip - r1, n.z_tip);
    let c = p(n.x_bottom - r2 - sink, n.z_bottom);
    format!(
        "  # face template: the nose, taken out of the side outline (left_hull_mask.png) and added back narrow; to undo, delete this line and use left=\"left_mask.png\"\n  | add(blend({}, capsule({a}, {b}, {}, {}), capsule({b}, {c}, {}, {})), k={})\n",
        f(0.25 * r1),
        f(r0),
        f(r1),
        f(r1),
        f(r2),
        f(0.5 * r0)
    )
}
