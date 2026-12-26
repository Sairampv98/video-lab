//! Turn labelled cut-outs into views in one frame: +X front, +Y the model's left, Z up.
//!
//! View conventions (what lies to the right of / above the picture):
//!   front: right = +Y, up = +Z          back:   right = -Y, up = +Z
//!   left:  right = -X, up = +Z          right:  right = +X, up = +Z
//!   top:   right = +X, up = +Y          bottom: right = +X, up = -Y

use crate::img::{Img, Mask};
use crate::sheet::Cut;

#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Kind {
    Prop,
    Quadruped,
    /// no legs: fish, snakes
    Legless,
    /// more than four legs, or arms spread on the ground: spiders, crabs, insects, octopuses (legs.rs)
    ManyLegs,
    Biped,
}

impl Kind {
    pub fn name(&self) -> &'static str {
        match self {
            Kind::Prop => "prop",
            Kind::Quadruped => "quadruped",
            Kind::Legless => "legless",
            Kind::ManyLegs => "many-legs",
            Kind::Biped => "biped",
        }
    }
}

pub struct Views {
    pub kind: Kind,
    pub front: Option<Cut>,
    pub back: Option<Cut>,
    pub left: Cut,
    pub right: Option<Cut>,
    pub top: Option<Cut>,
    pub bottom: Option<Cut>,
    /// Pictures taken at an angle around the vertical (degrees: 0 front, 90 the model's left)
    pub angled: Vec<(f64, Cut)>,
    /// Model box: length (X), width (Y), height (Z).
    pub size: [f64; 3],
    pub notes: Vec<String>,
    /// false when the top view's proportions disagree with the side and front views (a different
    /// pose or a perspective camera); then it only gives colour, not shape
    pub top_shape_ok: bool,
    /// half the body's width when the character holds wings out to its sides (wings.rs)
    pub wing_root: Option<f64>,
}

fn flip(c: &Cut) -> Cut {
    Cut { img: c.img.flip_x(), mask: c.mask.flip_x() }
}

fn rot(c: &Cut, k: u32) -> Cut {
    Cut { img: c.img.rot90(k), mask: c.mask.rot90(k) }
}

/// Share of mask pixels in a region given in fractions of the picture.
fn mass(m: &Mask, x0: f32, x1: f32, y0: f32, y1: f32) -> f32 {
    let (ax, bx) = ((x0 * m.w as f32) as usize, (x1 * m.w as f32) as usize);
    let (ay, by) = ((y0 * m.h as f32) as usize, (y1 * m.h as f32) as usize);
    let mut n = 0;
    for y in ay..by.min(m.h) {
        for x in ax..bx.min(m.w) {
            if m.m[y * m.w + x] {
                n += 1;
            }
        }
    }
    n as f32
}

fn row_centroid(m: &Mask, y0: f32, y1: f32) -> Option<f32> {
    let (ay, by) = ((y0 * m.h as f32) as usize, ((y1 * m.h as f32) as usize).max((y0 * m.h as f32) as usize + 1));
    let (mut s, mut n) = (0.0, 0.0);
    for y in ay..by.min(m.h) {
        for x in 0..m.w {
            if m.m[y * m.w + x] {
                s += x as f32;
                n += 1.0;
            }
        }
    }
    if n > 0.0 {
        Some(s / n / m.w as f32)
    } else {
        None
    }
}

/// Which way the feet point in a side picture of a two-legged character, from each lower leg on its own: toes stick out
/// farther in front of the ankle than the heel does behind it, whether the foot is flat, on its toes (a foot set back) or on
/// its heel (a foot stepping forward). Positive: toward the picture's left; in heights of the picture. None when no foot
/// stands out clearly. The lower legs are the separate pieces of the outline below 70 % of its height, so a step, where the
/// legs part, gives two feet and a standing person one.
fn foot_lead(m: &Mask) -> Option<f32> {
    let y_top = m.h * 70 / 100;
    let mut seen = vec![false; m.w * m.h];
    let (mut lead, mut weight) = (0.0f32, 0.0f32);
    for y0 in y_top..m.h {
        for x0 in 0..m.w {
            let i0 = y0 * m.w + x0;
            if !m.m[i0] || seen[i0] {
                continue;
            }
            // one piece: flood fill, below y_top only
            let mut stack = vec![(x0, y0)];
            seen[i0] = true;
            let mut px: Vec<(usize, usize)> = Vec::new();
            while let Some((x, y)) = stack.pop() {
                px.push((x, y));
                let mut near = |nx: usize, ny: usize, st: &mut Vec<(usize, usize)>| {
                    let j = ny * m.w + nx;
                    if ny >= y_top && m.m[j] && !seen[j] {
                        seen[j] = true;
                        st.push((nx, ny));
                    }
                };
                if x > 0 { near(x - 1, y, &mut stack) }
                if x + 1 < m.w { near(x + 1, y, &mut stack) }
                if y > 0 { near(x, y - 1, &mut stack) }
                if y + 1 < m.h { near(x, y + 1, &mut stack) }
            }
            let (ya, yb) = (px.iter().map(|p| p.1).min().unwrap(), px.iter().map(|p| p.1).max().unwrap());
            let span = yb + 1 - ya;
            if span < m.h / 20 || px.len() < 20 {
                continue;                               // a speck, not a leg
            }
            // the foot: its lowest eighth; the ankle: the band just above it
            let foot_top = yb + 1 - (span / 8).max(2);
            let ankle = (foot_top.saturating_sub((span / 10).max(2)), foot_top);
            let ext = |lo: usize, hi: usize| -> Option<(usize, usize)> {
                let xs: Vec<usize> = px.iter().filter(|p| p.1 >= lo && p.1 < hi).map(|p| p.0).collect();
                Some((*xs.iter().min()?, *xs.iter().max()?))
            };
            let (Some((fl, fr)), Some((al, ar))) = (ext(foot_top, yb + 1), ext(ankle.0, ankle.1)) else { continue };
            let left = al as f32 - fl as f32;           // how far the foot reaches out left of its ankle
            let right = fr as f32 - ar as f32;
            lead += (left - right) * px.len() as f32;
            weight += px.len() as f32;
        }
    }
    if weight <= 0.0 {
        return None;
    }
    let v = lead / weight / m.h as f32;
    if v.abs() < 0.008 { None } else { Some(v) }    // under about 1.5 cm on a person: no clear sign
}

/// True when the model's front is at the left of this side picture.
fn front_is_left(m: &Mask, kind: Kind) -> bool {
    match kind {
        // a spider's heavy end is its rear and an octopus has none, so the picture's label counts
        Kind::Prop | Kind::ManyLegs => true,
        // The head (and ears) sit higher than the tail.
        Kind::Quadruped => mass(m, 0.0, 0.5, 0.0, 0.35) >= mass(m, 0.5, 1.0, 0.0, 0.35),
        // The body is heavier toward the head than toward the tail (a tail fin can stand higher than the head).
        Kind::Legless => mass(m, 0.0, 0.5, 0.0, 1.0) >= mass(m, 0.5, 1.0, 0.0, 1.0),
        // Toes point forward of each ankle (cloud batch 39: of the shins, as before, only when no foot shows it, because a
        // foot set back puts the toes behind the shins).
        Kind::Biped => match foot_lead(m) {
            Some(v) => v > 0.0,
            None => match (row_centroid(m, 0.95, 1.0), row_centroid(m, 0.72, 0.85)) {
                (Some(toe), Some(shin)) => toe <= shin,
                _ => true,
            },
        },
    }
}

/// Column profile along X: occupancy and mean colour, `n` samples, +X at the right.
fn profile(c: &Cut, n: usize) -> Vec<(f32, Option<[f32; 3]>)> {
    let mut out = Vec::with_capacity(n);
    for i in 0..n {
        let x0 = i * c.mask.w / n;
        let x1 = ((i + 1) * c.mask.w / n).max(x0 + 1);
        let (mut cnt, mut s) = (0.0f32, [0.0f32; 3]);
        for x in x0..x1.min(c.mask.w) {
            for y in 0..c.mask.h {
                if c.mask.m[y * c.mask.w + x] {
                    cnt += 1.0;
                    let p = c.img.px[y * c.img.w + x];
                    for k in 0..3 {
                        s[k] += p[k] as f32;
                    }
                }
            }
        }
        let occ = cnt / ((x1 - x0) * c.mask.h) as f32;
        let col = if cnt > 0.0 { Some([s[0] / cnt, s[1] / cnt, s[2] / cnt]) } else { None };
        out.push((occ, col));
    }
    out
}

fn profile_cost(a: &[(f32, Option<[f32; 3]>)], b: &[(f32, Option<[f32; 3]>)]) -> f32 {
    let ma = a.iter().map(|p| p.0).fold(1e-6, f32::max);
    let mb = b.iter().map(|p| p.0).fold(1e-6, f32::max);
    let mut cost = 0.0;
    for (p, q) in a.iter().zip(b) {
        match (p.1, q.1) {
            (Some(c1), Some(c2)) => {
                let d = ((c1[0] - c2[0]).powi(2) + (c1[1] - c2[1]).powi(2) + (c1[2] - c2[2]).powi(2)).sqrt();
                cost += d / 120.0 + 0.5 * (p.0 / ma - q.0 / mb).abs();
            }
            (None, None) => {}
            _ => cost += 1.0,
        }
    }
    cost / a.len() as f32
}

/// Turn a top or bottom picture so +X points right, matching the side view (front to the right).
fn orient_plan(c: &Cut, side_front_right: &Cut, lw: f64, kind: Kind, label: &str, notes: &mut Vec<String>) -> Cut {
    let target = profile(side_front_right, 48);
    let mut best = (f32::MAX, 0u32);
    let mut costs = Vec::new();
    for k in 0..4 {
        let r = rot(c, k);
        let aspect = (r.mask.w as f64 / r.mask.h as f64).max(1e-3);
        let pen = ((aspect / lw).ln().abs() as f32) * 0.6;
        let cost = profile_cost(&profile(&r, 48), &target) + pen;
        costs.push(cost);
        if cost < best.0 {
            best = (cost, k);
        }
    }
    if kind == Kind::Prop {
        // Props are often symmetric; only turn when the long axes disagree.
        let a0 = c.mask.w as f64 / c.mask.h as f64;
        if (a0 >= 1.0) == (lw >= 1.0) || (lw - 1.0).abs() < 0.15 {
            best.1 = if costs[2] + 0.02 < costs[0] { 2 } else { 0 };
        }
    }
    if kind != Kind::Prop && label == "top" && (best.1 == 3 || (kind == Kind::ManyLegs && best.1 != 1)) {
        // The prompts put the head at the TOP edge. Which end is the head can't be told from the outlines: a round body
        // and a thin neck look much like a round head and a thin tail, and a deer and a dragon came out back to front.
        best.1 = 1;
        notes.push("the top view's head is taken to be at the picture's top edge, as the prompts ask".into());
    }
    if best.1 != 0 {
        notes.push(format!("{label} view turned {} degrees to line up with the side view", best.1 * 90));
    }
    rot(c, best.1)
}

pub struct Inputs {
    pub front: Option<Cut>,
    pub back: Option<Cut>,
    pub left: Option<Cut>,
    pub right: Option<Cut>,
    pub top: Option<Cut>,
    pub bottom: Option<Cut>,
    pub angled: Vec<(f64, Cut)>,
}

/// Opens the space between the legs again. Cutting a picture out fills every hole the outline surrounds, and where the
/// feet touch, or a shadow on the ground joins them, that space is one: the model got a solid slab between its legs, in
/// the background's white. Opened are patches in exactly the background's colour in the lower half of a character
/// (higher up, eyes and teeth can be that white). None = nothing to open, or so much that it must be a white character.
fn open_gaps(img: &Img, mask: &Mask, apart: Option<&[bool]>) -> Option<Mask> {
    let (w, h) = (mask.w, mask.h);
    let bg = paper(img, mask)?;
    let area = mask.m.iter().filter(|&&b| b).count() as f64;
    let off = |i: usize| crate::img::cdist(img.px[i], bg);
    let bare = Mask { w, h, m: (0..w * h).map(|i| mask.m[i] && i / w >= h / 2 && off(i) < NEAR).collect() };
    let (lab, sizes) = bare.components();
    let (mut sum, mut bbox) = (vec![0.0f64; sizes.len()], vec![(w, 0usize, h, 0usize); sizes.len()]);
    for (i, k) in lab.iter().enumerate().filter(|(_, &k)| k > 0).map(|(i, &k)| (i, k as usize - 1)) {
        sum[k] += off(i) as f64;
        let b = &mut bbox[k];
        *b = (b.0.min(i % w), b.1.max(i % w + 1), b.2.min(i / w), b.3.max(i / w + 1));
    }
    // a slit where the front or the back picture sees between the legs too: a JPEG softens its edges so much that a
    // narrow one hardly looks flat
    let slit = |b: (usize, usize, usize, usize)| {
        let (wide, tall) = (b.1 - b.0, b.3 - b.2);
        let seen = |a: &[bool]| (b.2..b.3).filter(|y| a[y * a.len() / h]).count();
        2 * tall >= 3 * wide && apart.is_some_and(|a| 10 * seen(a) >= 6 * tall)
    };
    let gap: Vec<bool> = (0..sizes.len()).map(|k| {
        let n = sizes[k] as f64;
        // the background is flat; white cloth or fur has shading
        n >= (0.002 * area).max(20.0) && sum[k] / n < 2.5 || n >= 20.0 && slit(bbox[k])
    }).collect();
    let open: usize = sizes.iter().zip(&gap).filter(|(_, &g)| g).map(|(&n, _)| n).sum();
    if open == 0 || open as f64 > 0.15 * area {
        return None;
    }
    // two pixels more: the edge of a gap is a mix of the background and the leg
    let gap = Mask { w, h, m: lab.iter().map(|&k| k > 0 && gap[k as usize - 1]).collect() }.dilate(2);
    Some(Mask { w, h, m: (0..w * h).map(|i| mask.m[i] && !gap.m[i]).collect() })
}

/// How far from the background's colour a pixel may be and still be background.
const NEAR: f32 = 8.0;

/// The background's colour, from the pixels well outside the outline.
fn paper(img: &Img, mask: &Mask) -> Option<[u8; 3]> {
    let away = mask.dilate(3);
    let mut out: [Vec<u8>; 3] = Default::default();
    for (i, p) in img.px.iter().enumerate() {
        if !away.m[i] {
            (0..3).for_each(|c| out[c].push(p[c]));
        }
    }
    if out[0].len() < 50 {
        return None;
    }
    Some(out.map(|mut v| {
        v.sort_unstable();
        v[v.len() / 2]
    }))
}

/// Whether a straight picture (front or back) sees between the legs, in 200 steps from the top to the bottom. A height
/// where the body itself has the background's colour counts as closed: there a white patch may be cloth.
fn legs_apart(img: &Img, mask: &Mask) -> Option<[bool; 200]> {
    let (w, h) = (mask.w, mask.h);
    let bg = paper(img, mask)?;
    let mut rows = [false; 200];
    for (k, r) in rows.iter_mut().enumerate().skip(100) {
        let y = (2 * k + 1) * h / 400;
        let row = &mask.m[y * w..(y + 1) * w];
        let body = row.iter().filter(|&&b| b).count();
        let white = (0..w).filter(|&x| row[x] && crate::img::cdist(img.px[y * w + x], bg) < NEAR).count();
        let middle = (w * 38 / 100..w * 62 / 100).find(|&x| !row[x]);
        *r = 20 * white < body && middle.is_some_and(|x| row[..x].contains(&true) && row[x..].contains(&true));
    }
    Some(rows)
}

pub fn prepare(mut inp: Inputs, kind_hint: Option<Kind>, character: bool, height: f64, keep_gaps: bool) -> Result<Views, String> {
    let mut opened = Vec::new();
    if character {
        let mut apart = [false; 200];
        let straight = [("front", inp.front.as_mut()), ("back", inp.back.as_mut()), ("left", inp.left.as_mut()), ("right", inp.right.as_mut())];
        for (n, c) in straight.into_iter().filter_map(|(n, c)| c.map(|c| (n, c))) {
            if let Some(m) = open_gaps(&c.img, &c.mask, None) {
                c.mask = m;
                opened.push(n.to_string());
            }
            if let Some(r) = if n == "front" || n == "back" { legs_apart(&c.img, &c.mask) } else { None } {
                (0..200).for_each(|k| apart[k] |= r[k]);
            }
        }
        for (d, c) in inp.angled.iter_mut() {
            if let Some(m) = open_gaps(&c.img, &c.mask, Some(&apart)) {
                c.mask = m;
                opened.push(format!("{d}°"));
            }
        }
    }
    let mut notes = Vec::new();
    if !opened.is_empty() {
        notes.push(format!("the space between the legs was opened in: {}", opened.join(", ")));
    }
    if !character && !keep_gaps {
        // Asked for (--close-gaps): see-through parts (glass) open on one side, which the
        // background leaks into, are closed along both axes. Holes the prop encloses are always
        // filled when the picture is cut out. Off by default: it also fills real gaps open to the
        // outside, such as the space under a table or inside a lamp shade.
        for c in [&mut inp.front, &mut inp.back, &mut inp.left, &mut inp.right, &mut inp.top, &mut inp.bottom].into_iter().flatten() {
            c.mask = c.mask.fill_spans();
        }
    }
    // Side view: prefer the left one; a right one is mirrored to match.
    let (side, mut right) = match (inp.left.take(), inp.right.take()) {
        (Some(l), r) => (l, r),
        (None, Some(r)) => (flip(&r), Some(r)),
        (None, None) => return Err("no side view: label one panel left or right".into()),
    };
    let kind = match (character, kind_hint) {
        (false, _) => Kind::Prop,
        (true, Some(k)) => k,
        (true, None) => {
            // Four legs: ground contacts spread over much of the length in the side view.
            let m = &side.mask;
            // Ground contacts: a four-legged side view has separate front and back feet with a
            // clear gap between them; a person's feet overlap or sit close together.
            let (y0, y1) = (m.h * 92 / 100, (m.h * 97 / 100).max(m.h * 92 / 100 + 1));
            let col: Vec<bool> = (0..m.w).map(|x| (y0..y1).any(|y| m.m[y * m.w + x])).collect();
            let (first, last) = (col.iter().position(|&b| b), col.iter().rposition(|&b| b));
            let mut gap = 0usize;
            if let (Some(f), Some(l)) = (first, last) {
                let mut run = 0usize;
                for &c in &col[f..=l] {
                    if c { run = 0 } else { run += 1; gap = gap.max(run) }
                }
            }
            let spread = gap as f32 / m.w as f32;
            let a = m.w as f32 / m.h as f32;
            if a < 0.6 {
                Kind::Biped
            } else if spread > 0.15 || a > 1.6 {
                Kind::Quadruped
            } else {
                Kind::Biped
            }
        }
    };
    let turned = !front_is_left(&side.mask, kind);
    let side = if !turned {
        side
    } else {
        notes.push("side view showed the front on the right, so it was mirrored".into());
        flip(&side)
    };
    if let Some(r) = right.take() {
        // A true right view is the left view mirrored.
        let mirrored = side.mask.iou(&r.mask.flip_x());
        let same = side.mask.iou(&r.mask);
        let wide = (r.mask.w as f64 / r.mask.h as f64) / (side.mask.w as f64 / side.mask.h as f64);
        if turned && same > mirrored + 0.03 && wide <= 1.3 && wide >= 1.0 / 1.3 {
            // cloud batch 39: LEFT was turned the wrong way and RIGHT faces the way LEFT now does: the two labels were
            // swapped, so RIGHT, mirrored, is the true right view
            notes.push(format!("LEFT and RIGHT were swapped on the sheet (match {same:.2} vs {mirrored:.2} mirrored), so both were mirrored"));
            right = Some(flip(&r));
        } else if same > mirrored + 0.03 {
            notes.push(format!(
                "the RIGHT panel faces the same way as LEFT (match {same:.2} vs {mirrored:.2} mirrored), so it is a copy and was left out"
            ));
        } else if wide > 1.3 || wide < 1.0 / 1.3 {
            // of eleven sets the honest pairs differ by at most 1.12, and one turned by some 45 degrees by 2.7
            notes.push(format!(
                "the RIGHT picture is not the LEFT one from the other side (as tall, but {wide:.2} times as wide): one of them is turned, so RIGHT was left out"
            ));
        } else {
            right = Some(r);
        }
    }
    let h = height;
    let l = h * side.mask.w as f64 / side.mask.h as f64;
    let w = match (&inp.front, &inp.back, &inp.top) {
        (Some(f), _, _) => h * f.mask.w as f64 / f.mask.h as f64,
        (None, Some(b), _) => h * b.mask.w as f64 / b.mask.h as f64,
        (None, None, Some(t)) => l * t.mask.w.min(t.mask.h) as f64 / t.mask.w.max(t.mask.h) as f64,
        _ => {
            notes.push("no front, back or top view: width guessed as 40% of height".into());
            0.4 * h
        }
    };
    let side_fr = flip(&side);
    let mut top = inp.top.as_ref().map(|t| orient_plan(t, &side_fr, l / w, kind, "top", &mut notes));
    let bottom = inp.bottom.as_ref().map(|t| orient_plan(t, &side_fr, l / w, kind, "bottom", &mut notes));
    let top_shape_ok = true;
    if let Some(t) = &top {
        let lw = t.mask.w as f64 / t.mask.h as f64;
        let want = l / w;
        if (lw / want).ln().abs() > 0.2 {
            // Kept for the shape anyway: a stretched top view still beats a box-shaped plan.
            notes.push(format!(
                "top view proportions (length/width {lw:.2}) differ from side and front ({want:.2}); it was stretched to fit (a different pose or a perspective camera on the sheet)"
            ));
        }
        // A character's top view that far off (more than 1.6 times) is a perspective shot from
        // close above: stretched to fit, it would cut the head and shoulders into spikes. The
        // front, side and angled pictures shape the body better without it. On two legs even a small
        // misfit does harm (1.3 times flattened the nose and cut ridges down the chest), and the
        // top view adds little: any that doesn't fit is left out.
        let limit = if kind == Kind::Biped { 0.2 } else { 1.6f64.ln() };
        if character && kind != Kind::ManyLegs && (lw / want).ln().abs() > limit && (inp.front.is_some() || inp.back.is_some()) {
            notes.push("so the top view was left out of the shape: it looks taken from close above with a perspective camera (ask for a straight-down view from far away, arms in the same pose)".into());
            top = None;
        }
    }
    if inp.front.is_none() && inp.back.is_some() {
        notes.push("no front view: the back view was used for the width".into());
    }
    let angled = if character {
        std::mem::take(&mut inp.angled)
    } else {
        if !inp.angled.is_empty() {
            notes.push("pictures taken at an angle are only used for characters; left out".into());
        }
        Vec::new()
    };
    Ok(Views { kind, front: inp.front, back: inp.back, left: side, right, top, bottom, angled, size: [l, w, h], notes, top_shape_ok, wing_root: None })
}

/// Write the view pictures a build needs: `<name>.png` (colour, bled past the edge) and `<name>_mask.png`.
struct Pair<'a> {
    img: &'a Img,
    mask: &'a Mask,
}

pub fn write_views(v: &Views, dir: &std::path::Path, min_px: usize) -> Result<Vec<&'static str>, String> {
    let mut names = Vec::new();
    let list: [(&'static str, Option<&Cut>); 6] = [
        ("front", v.front.as_ref()),
        ("back", v.back.as_ref()),
        ("left", Some(&v.left)),
        ("right", v.right.as_ref()),
        ("top", v.top.as_ref()),
        ("bottom", v.bottom.as_ref()),
    ];
    // No right view: the model is taken as symmetric, so the right side is painted from the
    // left picture, mirrored. Without it the right side would get smeared colours.
    let mirrored = if v.right.is_none() { Some((v.left.img.flip_x(), v.left.mask.flip_x())) } else { None };
    for (name, cut) in list {
        let (img, mask) = match (cut, name, &mirrored) {
            (Some(c), _, _) => (&c.img, &c.mask),
            (None, "right", Some((i, m))) => (i, m),
            _ => continue,
        };
        let c = Pair { img, mask };
        let s = ((min_px as f32 / c.mask.w.max(c.mask.h) as f32).ceil() as usize).max(1);
        let (w, h) = (c.mask.w * s, c.mask.h * s);
        let col = crate::img::paint(&c.img, &c.mask, 12).resize(w, h);
        let m = crate::img::soft_mask(&c.mask, w, h);
        col.save(dir.join(format!("{name}.png")).to_str().unwrap())?;
        m.save(dir.join(format!("{name}_mask.png")).to_str().unwrap())?;
        names.push(name);
    }
    Ok(names)
}

/// Let the front, back and side pictures run over into the built wrist's colour (see script::WristFade): all of it at the
/// wrist, nothing of it at the place further up. Only on the arm itself, in the pictures `write_views` wrote.
pub fn fade_wrists(v: &Views, dir: &std::path::Path, fades: &[crate::script::WristFade]) -> Result<(), String> {
    let height = v.size[2];
    // which way a picture runs: along x or y, and the side of the body it sees (0: both arms)
    for (name, axis, sign, sees) in [("front", 1, 1.0, 0.0), ("back", 1, -1.0, 0.0), ("left", 0, -1.0, 1.0), ("right", 0, 1.0, -1.0)] {
        let fades: Vec<_> = fades.iter().filter(|f| sees == 0.0 || f.wrist[1] * sees > 0.0).collect();
        let file = dir.join(format!("{name}.png"));
        if fades.is_empty() || !file.exists() {
            continue;
        }
        let (mut img, _) = Img::load(file.to_str().unwrap())?;
        for i in 0..img.px.len() {
            let u = sign * (((i % img.w) as f64 + 0.5) / img.w as f64 - 0.5) * v.size[axis];
            let z = (1.0 - ((i / img.w) as f64 + 0.5) / img.h as f64) * height;
            for fade in &fades {
                let d = [fade.up[axis] - fade.wrist[axis], fade.up[2] - fade.wrist[2]];
                let len = d[0].hypot(d[1]).max(1e-9);
                let q = [u - fade.wrist[axis], z - fade.wrist[2]];
                let along = (q[0] * d[0] + q[1] * d[1]) / len;
                let off = (q[0] * d[1] - q[1] * d[0]).abs() / len;
                // from the side the body lies behind the arm
                let wide = if axis == 1 { 2.0 } else { 1.2 } * fade.r;
                if along > len || along < -len || off > wide {
                    continue;
                }
                // whole for the first part: there the hand's round edge lies on the arm, and the outer side of a slanting arm
                // is painted with a place a little further up
                let t = ((along / len - 0.45) / 0.55).clamp(0.0, 1.0);
                let k = 1.0 - t * t * (3.0 - 2.0 * t);
                for c in 0..3 {
                    img.px[i][c] = (img.px[i][c] as f64 * (1.0 - k) + 255.0 * fade.colour[c] * k).round() as u8;
                }
            }
        }
        img.save(file.to_str().unwrap())?;
    }
    Ok(())
}

/// Write the pictures taken at an angle as `angle<i>.png` and `angle<i>_mask.png`; returns the
/// names (without .png) and angles.
pub fn write_angled(v: &Views, dir: &std::path::Path, min_px: usize, shifts: &[i64]) -> Result<Vec<(String, f64)>, String> {
    let mut out = Vec::new();
    for (i, (deg, c0)) in v.angled.iter().enumerate() {
        let name = format!("angle{}", i + 1);
        // move the picture by its shift (see angled_agreement): white added on one side moves its centre
        let shifted;
        let c = match shifts.get(i).copied().unwrap_or(0) {
            0 => c0,
            sh => {
                shifted = pad_x(c0, sh);
                &shifted
            }
        };
        let s = ((min_px as f32 / c.mask.w.max(c.mask.h) as f32).ceil() as usize).max(1);
        let (w, h) = (c.mask.w * s, c.mask.h * s);
        crate::img::paint(&c.img, &c.mask, 12).resize(w, h).save(dir.join(format!("{name}.png")).to_str().unwrap())?;
        crate::img::soft_mask(&c.mask, w, h).save(dir.join(format!("{name}_mask.png")).to_str().unwrap())?;
        out.push((name, *deg));
    }
    Ok(out)
}

/// A picture of every view the build used, side by side, for checking.
pub fn contact(v: &Views) -> Img {
    let cuts: Vec<(&str, &Cut)> = [
        ("front", v.front.as_ref()),
        ("back", v.back.as_ref()),
        ("left", Some(&v.left)),
        ("right", v.right.as_ref()),
        ("top", v.top.as_ref()),
        ("bottom", v.bottom.as_ref()),
    ]
    .into_iter()
    .filter_map(|(n, c)| c.map(|c| (n, c)))
    .chain(v.angled.iter().map(|(_, c)| ("angle", c)))
    .collect();
    let th = 160;
    let tiles: Vec<Img> = cuts
        .iter()
        .map(|(_, c)| {
            let w = (c.img.w * th / c.img.h).max(1);
            let mut t = c.img.resize(w, th);
            let m = Mask::from_img(&c.mask.to_img().resize(w, th));
            for i in 0..t.px.len() {
                if !m.m[i] {
                    let p = t.px[i];
                    t.px[i] = [p[0] / 3 + 150, p[1] / 3 + 150, p[2] / 3 + 170];
                }
            }
            t
        })
        .collect();
    let total: usize = tiles.iter().map(|t| t.w + 8).sum();
    let mut out = Img::new(total.max(1), th, [255; 3]);
    let mut x = 0;
    for t in &tiles {
        out.blit(t, x, 0);
        x += t.w + 8;
    }
    out
}

/// Filled spans of one mask row, as (first, last + 1) pixel columns.
fn row_spans(m: &Mask, row: i64) -> Vec<(usize, usize)> {
    let mut out = Vec::new();
    if row < 0 || row as usize >= m.h {
        return out;
    }
    let r = row as usize * m.w;
    let mut start = None;
    for x in 0..=m.w {
        let on = x < m.w && m.m[r + x];
        match (on, start) {
            (true, None) => start = Some(x),
            (false, Some(s)) => {
                out.push((s, x));
                start = None;
            }
            _ => {}
        }
    }
    out
}

/// Row by row, the outline the straight front and side pictures' hull has from `deg` degrees round (in model units
/// along the picture's right axis), and its whole extent (lo, hi). See `angled_agreement`.
fn predicted_rows(v: &Views, fr: &Cut, mirrored: bool, deg: f64, a: &Mask) -> (Vec<Vec<(f64, f64)>>, f64, f64) {
    let [l, w, h] = v.size;
    let (sn, cs) = deg.to_radians().sin_cos();
    // predicted rows first
    let mut rows: Vec<Vec<(f64, f64)>> = Vec::with_capacity(a.h);
    let (mut lo, mut hi) = (f64::MAX, f64::MIN);
    for j in 0..a.h {
        let z = h * (1.0 - (j as f64 + 0.5) / a.h as f64);
        let rl = ((1.0 - z / h) * v.left.mask.h as f64).floor() as i64;
        let rf = ((1.0 - z / h) * fr.mask.h as f64).floor() as i64;
        let xs: Vec<(f64, f64)> = row_spans(&v.left.mask, rl)
            .iter()
            .map(|&(a0, a1)| (l * (0.5 - a1 as f64 / v.left.mask.w as f64), l * (0.5 - a0 as f64 / v.left.mask.w as f64)))
            .collect();
        let ys: Vec<(f64, f64)> = row_spans(&fr.mask, rf)
            .iter()
            .map(|&(b0, b1)| {
                let (y0, y1) = (w * (b0 as f64 / fr.mask.w as f64 - 0.5), w * (b1 as f64 / fr.mask.w as f64 - 0.5));
                if mirrored { (-y1, -y0) } else { (y0, y1) }
            })
            .collect();
        let mut spans = Vec::new();
        for &(x0, x1) in &xs {
            // s = -x sin + y cos: the x span's part, then the y span's part
            let (p0, p1) = ((-x1 * sn).min(-x0 * sn), (-x1 * sn).max(-x0 * sn));
            for &(y0, y1) in &ys {
                let (q0, q1) = ((y0 * cs).min(y1 * cs), (y0 * cs).max(y1 * cs));
                spans.push((p0 + q0, p1 + q1));
                lo = lo.min(p0 + q0);
                hi = hi.max(p1 + q1);
            }
        }
        rows.push(spans);
    }
    (rows, lo, hi)
}

/// Where a picture taken at an angle (degrees round the vertical: 0 front, 90 the model's left) sits against the
/// straight front and side pictures, and how well it agrees with them. Row by row the straight pictures' hull has the
/// front span times the side span as its cross-section, so its outline from the angle is the sum of the two spans
/// turned by the angle, centred on the model. The picture is cut to its subject, and its centre is not the model's
/// centre (from 45 degrees one arm reaches further out than the other): placed by its centre, the CC0 sample's 45s sat
/// 5 cm off and carved the back of the head into a point. Returns (the share of the picture's outline inside the
/// predicted one at the best sideways shift, that shift in the picture's pixels, + to the right). (1.0, 0) when there
/// is no front or back picture to compare with.
pub fn angled_agreement(v: &Views, deg: f64, c: &Cut) -> (f64, i64) {
    let h = v.size[2];
    let (fr, mirrored) = match (&v.front, &v.back) {
        (Some(f), _) => (f, false),
        (None, Some(b)) => (b, true),
        _ => return (1.0, 0),
    };
    let a = &c.mask;
    let px = h / a.h as f64;
    let (rows, lo, hi) = predicted_rows(v, fr, mirrored, deg, a);
    if lo > hi || !a.m.iter().any(|&b| b) {
        return (if lo > hi { 0.0 } else { 1.0 }, 0);
    }
    // The hull of two pictures is bigger than the subject (it can't see hollows), so the angled outline should lie
    // inside the predicted one: count the share of its pixels that do, for each sideways shift of up to a sixth of the
    // picture's width, and keep the best (the middle one of equal bests).
    // The engine centres an angled picture where the straight views' hull lies along its right axis (sculpta
    // `place_angled`), so shift 0 is that place: the middle of the predicted outline, not the model's centre.
    let mid = 0.5 * (lo + hi);
    let reach = (a.w as i64 / 6).max(4);
    let mut scores: Vec<(f64, i64)> = Vec::with_capacity((2 * reach + 1) as usize);
    for shift in -reach..=reach {
        let (mut inside, mut all) = (0usize, 0usize);
        for (j, spans) in rows.iter().enumerate() {
            for i in 0..a.w {
                if !a.m[j * a.w + i] {
                    continue;
                }
                let s = mid + (i as f64 + 0.5 - 0.5 * a.w as f64 + shift as f64) * px;
                all += 1;
                inside += spans.iter().any(|&(s0, s1)| s >= s0 - px && s < s1 + px) as usize;
            }
        }
        scores.push((if all > 0 { inside as f64 / all as f64 } else { 0.0 }, shift));
    }
    let top = scores.iter().map(|x| x.0).fold(0.0f64, f64::max);
    let best: Vec<i64> = scores.iter().filter(|x| x.0 >= top - 1e-9).map(|x| x.1).collect();
    (top, best[best.len() / 2])
}

/// The cut with 2|shift| empty columns added on one side, so its subject moves by `shift` pixels against the centre
/// (+ to the right: the columns go on the left).
fn pad_x(c: &Cut, shift: i64) -> Cut {
    let add = (2 * shift.unsigned_abs()) as usize;
    let (w, h) = (c.mask.w + add, c.mask.h);
    let off = if shift > 0 { add } else { 0 };
    let mut img = Img::new(w, h, [255, 255, 255]);
    let mut m = vec![false; w * h];
    for y in 0..h {
        for x in 0..c.mask.w {
            img.px[y * w + x + off] = c.img.px[y * c.img.w + x];
            m[y * w + x + off] = c.mask.m[y * c.mask.w + x];
        }
    }
    Cut { img, mask: Mask { w, h, m } }
}

fn lab(c: [f32; 3]) -> [f32; 3] {
    let l = c.map(|v| { let v = v / 255.0; if v > 0.04045 { ((v + 0.055) / 1.055).powf(2.4) } else { v / 12.92 } });
    let f = |t: f32| if t > 0.008856 { t.cbrt() } else { 7.787 * t + 16.0 / 116.0 };
    let x = f((0.4124 * l[0] + 0.3576 * l[1] + 0.1805 * l[2]) / 0.9505);
    let y = f(0.2126 * l[0] + 0.7152 * l[1] + 0.0722 * l[2]);
    let z = f((0.0193 * l[0] + 0.1192 * l[1] + 0.9505 * l[2]) / 1.089);
    [116.0 * y - 16.0, 500.0 * (x - y), 200.0 * (y - z)]
}

/// The middle colour of the cells x0..x1 in the rows round `r` (one each side), channel by channel.
fn middle_colour(c: &Cut, r: usize, x0: usize, x1: usize) -> [f32; 3] {
    let mut v: [Vec<u8>; 3] = Default::default();
    for y in r.saturating_sub(1)..=(r + 1).min(c.mask.h - 1) {
        for x in x0..x1 {
            if c.mask.m[y * c.mask.w + x] {
                let q = c.img.get(x, y);
                (0..3).for_each(|k| v[k].push(q[k]));
            }
        }
    }
    v.map(|mut a| { a.sort_unstable(); a.get(a.len() / 2).copied().unwrap_or(0) as f32 })
}

/// How far forward (model x) an arm lies at the point (y, z), read from the side picture. The arm lies over the body
/// there and the outline doesn't show it, but its colour does when the body behind has another one: a sleeve on a
/// waistcoat, a hand on trousers. The arm's colour comes from the front picture at that point. None when the arm
/// touches the body in the front picture's row, when most of the side picture's row has the arm's colour, or when what
/// has it is not about as wide as the arm. Angles don't matter here, so drawn sheets can be read as well.
pub fn side_depth(v: &Views, y: f64, z: f64) -> Option<f64> {
    let [l, w, h] = v.size;
    let fr = v.front.as_ref()?;
    let row = |m: &Mask| ((1.0 - z / h) * m.h as f64).floor() as i64;
    let u = ((y / w + 0.5) * fr.mask.w as f64).floor();
    let (a, b) = row_spans(&fr.mask, row(&fr.mask)).into_iter().find(|s| s.0 as f64 <= u && u < s.1 as f64)?;
    let wide = (b - a) as f64 / fr.mask.w as f64 * w;
    if wide > 0.14 * h || b - a < 4 {
        return None;
    }
    let col = lab(middle_colour(fr, row(&fr.mask) as usize, a + (b - a) / 4, b - (b - a) / 4));
    // the left picture shows the front on its left, a right one on its right
    let (side, sign) = match &v.right { Some(r) if y < 0.0 => (r, 1.0), _ => (&v.left, -1.0) };
    let r = row(&side.mask);
    if r < 0 || r as usize >= side.mask.h {
        return None;
    }
    let (mut all, mut other, mut best, mut start) = (0, 0, (0, 0), None);
    for x in 0..=side.mask.w {
        let mut like = false;
        if x < side.mask.w && side.mask.at(x as i64, r) {
            let q = lab(middle_colour(side, r as usize, x, x + 1));
            // half as strict on lightness: the pictures are shaded
            let d = ((0.5 * (q[0] - col[0])).powi(2) + (q[1] - col[1]).powi(2) + (q[2] - col[2]).powi(2)).sqrt();
            all += 1;
            other += (d > 20.0) as usize;
            like = d < 14.0;
        }
        match (like, start) {
            (true, None) => start = Some(x),
            (false, Some(s)) => {
                if x - s > best.1 - best.0 {
                    best = (s, x);
                }
                start = None;
            }
            _ => {}
        }
    }
    let run = (best.1 - best.0) as f64 / side.mask.w as f64 * l;
    if 4 * other < all || run < 0.5 * wide || run > 1.8 * wide {
        return None;
    }
    Some(sign * (0.5 * (best.0 + best.1) as f64 / side.mask.w as f64 - 0.5) * l)
}

/// How far forward (model x) an arm lies at the point (y, z), read from a picture taken at `deg` degrees round and placed
/// with its `shift` (see `angled_agreement`). The arm's run in that picture's row, nearest to where an arm at `x_guess`
/// would be, gives the arm's middle s along the picture's right axis; with s = -x sin + y cos, x follows. The side
/// picture can't tell: in an A pose the arms lie over the body there. None when the picture is too close to the front or
/// back, or no run lies near enough.
pub fn angled_depth(v: &Views, deg: f64, c: &Cut, shift: i64, y: f64, z: f64, x_guess: f64) -> Option<f64> {
    let h = v.size[2];
    let (sn, cs) = deg.to_radians().sin_cos();
    // about 25 degrees; the limit must not be sin 30, which comes out just under a half
    if sn.abs() < 0.4 {
        return None;
    }
    let (fr, mirrored) = match (&v.front, &v.back) {
        (Some(f), _) => (f, false),
        (None, Some(b)) => (b, true),
        _ => return None,
    };
    let a = &c.mask;
    let px = h / a.h as f64;
    let (_, lo, hi) = predicted_rows(v, fr, mirrored, deg, a);
    if lo > hi {
        return None;
    }
    let mid = 0.5 * (lo + hi);
    let j = ((1.0 - z / h) * a.h as f64).floor() as i64;
    let want = -x_guess * sn + y * cs;
    let mut best: Option<(f64, f64)> = None;
    for (i0, i1) in row_spans(a, j) {
        let (s0, s1) = (mid + (i0 as f64 - 0.5 * a.w as f64 + shift as f64) * px, mid + (i1 as f64 - 0.5 * a.w as f64 + shift as f64) * px);
        // a run as wide as the body is not an arm
        if s1 - s0 > 0.12 * h {
            continue;
        }
        let gap = if want < s0 { s0 - want } else if want > s1 { want - s1 } else { 0.0 };
        if gap < 0.06 * h && best.map_or(true, |b| gap < b.0) {
            best = Some((gap, 0.5 * (s0 + s1)));
        }
    }
    best.map(|(_, sc)| (y * cs - sc) / sn)
}

/// How square a standing figure's body is in section, read from the pictures taken part way round. The hull rounds the
/// body into a superellipse |x/a|^n + |y/b|^n = 1 fitted into the box of the front and side outlines; n = 2 (an ellipse)
/// cut the corners off a chest, hips and thighs, and off the back across the shoulder blades, which the 45 degree
/// pictures show. Each of those pictures shows one front corner and one back corner at its two edges, so the front half
/// and the back half get an exponent each. Row by row between `z0` and `z1` (shares of the height), how far each edge
/// would be from the section's middle is compared with the picture's run. Returns (front exponent, back exponent, how
/// well they fit); with `halves` false both halves take the exponent of the whole width. Each is the median of the
/// pictures' best fits, when at least two pictures pick nearly the same one
/// and the fit is close; otherwise that half takes the exponent that fits the whole width, or stays an ellipse (2). None
/// when nothing could be measured. Drawn pictures that disagree keep the ellipse.
pub fn fit_section(v: &Views, z0: f64, z1: f64, halves: bool) -> Option<(f64, f64, f64)> {
    let [l, w, h] = v.size;
    let fr = v.front.as_ref()?;
    let ns = [1.5f64, 1.75, 2.0, 2.5, 3.0, 3.5, 4.0, 5.0];
    // per picture: (front exponent, its error, back exponent, its error, width exponent, its error)
    let mut picks: Vec<(f64, f64, f64, f64, f64, f64)> = Vec::new();
    let debug = std::env::var("SHEET3D_DEBUG_SECTION").is_ok();
    for (deg, c) in &v.angled {
        let (sn, cs) = deg.to_radians().sin_cos();
        if sn.abs() < 0.5 || cs.abs() < 0.5 {
            continue;
        }
        let a = &c.mask;
        let px = h / a.h as f64;
        let shift = angled_agreement(v, *deg, c).1;
        let (_, lo, hi) = predicted_rows(v, fr, false, *deg, a);
        if lo > hi {
            continue;
        }
        let mid = 0.5 * (lo + hi);
        // (front half width, side half depth, the edge's distance from the section's middle) for each trunk row, for
        // the edge that shows a front corner and the one that shows a back corner. The edge further along the
        // picture's right (+s) shows a back corner when the camera is on the model's left (sin > 0).
        let (mut front, mut back): (Vec<(f64, f64, f64)>, Vec<(f64, f64, f64)>) = (Vec::new(), Vec::new());
        // and the whole width, for a picture whose edges can't be placed apart (a drawing that doesn't sit centred)
        let mut width: Vec<(f64, f64, f64)> = Vec::new();
        let mut z = z0 * h;
        while z < z1 * h {
            z += 0.01 * h;
            let rf = ((1.0 - z / h) * fr.mask.h as f64).floor() as i64;
            let rl = ((1.0 - z / h) * v.left.mask.h as f64).floor() as i64;
            let ra = ((1.0 - z / h) * a.h as f64).floor() as i64;
            let Some((y0, y1)) = row_spans(&fr.mask, rf).iter().map(|&(b0, b1)| (w * (b0 as f64 / fr.mask.w as f64 - 0.5), w * (b1 as f64 / fr.mask.w as f64 - 0.5))).find(|s| s.0 <= 0.0 && s.1 >= 0.0) else { continue };
            let side: Vec<(f64, f64)> = row_spans(&v.left.mask, rl).iter().map(|&(a0, a1)| (l * (0.5 - a1 as f64 / v.left.mask.w as f64), l * (0.5 - a0 as f64 / v.left.mask.w as f64))).collect();
            let Some(&(x0, x1)) = side.iter().max_by(|p, q| (p.1 - p.0).total_cmp(&(q.1 - q.0))) else { continue };
            let sc = -0.5 * (x0 + x1) * sn + 0.5 * (y0 + y1) * cs;
            let spans: Vec<(f64, f64)> = row_spans(a, ra).iter().map(|&(i0, i1)| (mid + (i0 as f64 - 0.5 * a.w as f64 + shift as f64) * px, mid + (i1 as f64 - 0.5 * a.w as f64 + shift as f64) * px)).collect();
            let Some(&(s0, s1)) = spans.iter().find(|s| s.0 <= sc && s.1 >= sc) else { continue };
            let (b, aa) = (0.5 * (y1 - y0), 0.5 * (x1 - x0));
            let (hi_edge, lo_edge) = ((b, aa, s1 - sc), (b, aa, sc - s0));
            width.push((b, aa, 0.5 * (s1 - s0)));
            if sn > 0.0 {
                back.push(hi_edge);
                front.push(lo_edge);
            } else {
                front.push(hi_edge);
                back.push(lo_edge);
            }
        }
        if front.len() < 5 {
            continue;
        }
        // the exponent with the smallest median relative error, and that error
        let best = |rows: &[(f64, f64, f64)]| -> (f64, f64) {
            let err = |n: f64| -> f64 {
                let m = n / (n - 1.0);
                let mut e: Vec<f64> = rows.iter().map(|&(b, a, got)| (((a * sn).abs().powf(m) + (b * cs).abs().powf(m)).powf(1.0 / m) - got) / got).collect();
                e.sort_by(|p, q| p.total_cmp(q));
                e[e.len() / 2]
            };
            ns.iter().map(|&n| (err(n).abs(), n)).min_by(|p, q| p.0.total_cmp(&q.0)).map(|(e, n)| (n, e)).unwrap()
        };
        let ((nf, ef), (nb, eb), (nw, ew)) = (best(&front), best(&back), best(&width));
        if debug {
            eprintln!("fit_section {z0:.2}-{z1:.2} {deg}: front n={nf} err={ef:.3}  back n={nb} err={eb:.3}  width n={nw} err={ew:.3}  ({} rows)", front.len());
        }
        picks.push((nf, ef, nb, eb, nw, ew));
    }
    if picks.len() < 2 {
        return None;
    }
    let pick = |k: usize| -> Option<(f64, f64)> {
        let get = |p: &(f64, f64, f64, f64, f64, f64)| match k {
            0 => (p.0, p.1),
            1 => (p.2, p.3),
            _ => (p.4, p.5),
        };
        let (nmin, nmax) = picks.iter().map(|p| get(p).0).fold((f64::MAX, f64::MIN), |a, n| (a.0.min(n), a.1.max(n)));
        let fit = picks.iter().map(|p| get(p).1).fold(0.0f64, f64::max);
        // nearly the same: 2 and 2.5 or 4 and 5, not 3.5 and 5
        if nmax > 1.3 * nmin || fit > 0.04 {
            return None;
        }
        let mut n: Vec<f64> = picks.iter().map(|p| get(p).0).collect();
        n.sort_by(|p, q| p.total_cmp(q));
        Some((n[n.len() / 2], fit))
    };
    // a half the pictures don't agree on takes the exponent of the whole width
    let w = pick(2);
    let (f, b) = if halves { (pick(0).or(w), pick(1).or(w)) } else { (w, w) };
    match (f, b) {
        (None, None) => None,
        (f, b) => Some((f.map_or(2.0, |x| x.0), b.map_or(2.0, |x| x.0), f.map_or(0.0, |x| x.1).max(b.map_or(0.0, |x| x.1)))),
    }
}
