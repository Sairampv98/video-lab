//! Bodies without legs: fish, sharks, snakes (taxonomy: aquatic, serpentine; CC0 test models, 22 Dec).
//!
//! As a four-legged character the CC0 shark got four legs hung on its fins, and only the part between those legs was
//! rounded. The CC0 snake never finished: its outlines were enlarged to the scale of its small front picture, 11310
//! pixels long. Here the whole body is one row of round sections along its length, the fins stay thin sheets, and the
//! bones run along the body: spine and head in front, a chain of tail bones behind that can wave.

use crate::img::Mask;
use crate::prep::{Kind, Views};
use crate::skel::Chain;

const STATIONS: usize = 41;
/// superellipse exponent of the sections (2 = an ellipse)
const SECTION: f64 = 2.2;

/// A body's outline by columns, from its rear end to its front.
struct Side {
    x: Vec<f64>,
    /// highest and lowest filled point, and the same without anything narrow that stands out (fins)
    top: Vec<f64>,
    bottom: Vec<f64>,
    body_top: Vec<f64>,
    body_bottom: Vec<f64>,
    /// the filled runs of each column, as (lowest, highest)
    runs: Vec<Vec<(f64, f64)>>,
    /// the last column, from the front, that still has the body's middle in it (the notch of a tail fin)
    rear: usize,
}

/// What stands out of a line over less than `win` columns is cut off (a morphological opening).
fn open(p: &[f64], win: usize) -> Vec<f64> {
    let n = p.len();
    let win = win.clamp(1, n);
    let low: Vec<f64> = (0..=n - win).map(|s| p[s..s + win].iter().copied().fold(f64::MAX, f64::min)).collect();
    (0..n).map(|i| low[i.saturating_sub(win - 1)..=i.min(n - win)].iter().copied().fold(f64::MIN, f64::max)).collect()
}

fn side(v: &Views) -> Option<Side> {
    let [l, _, h] = v.size;
    let m = &v.left.mask;
    let mut s = Side { x: vec![], top: vec![], bottom: vec![], body_top: vec![], body_bottom: vec![], runs: vec![], rear: 0 };
    for u in (0..m.w).rev() {
        let mut runs = Vec::new();
        let mut from = None;
        for j in 0..=m.h {
            let on = j < m.h && m.m[j * m.w + u];
            match (on, from) {
                (true, None) => from = Some(j),
                (false, Some(a)) => {
                    runs.push((h * (1.0 - j as f64 / m.h as f64), h * (1.0 - a as f64 / m.h as f64)));
                    from = None;
                }
                _ => {}
            }
        }
        if runs.is_empty() {
            continue;
        }
        s.x.push(l * (0.5 - (u as f64 + 0.5) / m.w as f64));
        s.top.push(runs.iter().map(|r| r.1).fold(f64::MIN, f64::max));
        s.bottom.push(runs.iter().map(|r| r.0).fold(f64::MAX, f64::min));
        s.runs.push(runs);
    }
    if s.x.len() < 24 {
        return None;
    }
    // From the middle back along the body: a tail fin's columns leave its line where only one lobe is left. There the
    // body goes on as it was (it followed the upper lobe, and a gap opened under it).
    let n = s.x.len();
    let height = |i: usize| s.top[i] - s.bottom[i];
    let (mut c, mut thin, mut rear) = (0.5 * (s.top[n / 2] + s.bottom[n / 2]), height(n / 2), 0);
    for i in (0..n / 2).rev() {
        if !s.runs[i].iter().any(|r| r.0 < c && r.1 > c) {
            rear = i + 1;
            break;
        }
        if height(i) <= 1.1 * thin {
            thin = thin.min(height(i));
            c = 0.5 * (s.top[i] + s.bottom[i]);
        }
    }
    s.rear = rear;
    let win = ((n - rear) / 4).max(8);
    let low: Vec<f64> = s.bottom[rear..].iter().map(|z| -z).collect();
    s.body_top = open(&s.top[rear..], win);
    s.body_bottom = open(&low, win).into_iter().map(|z| -z).collect();
    let (t, b) = (s.body_top[0], s.body_bottom[0]);
    s.body_top.splice(0..0, vec![t; rear]);
    s.body_bottom.splice(0..0, vec![b; rear]);
    Some(s)
}

/// Filled extent of each row of a straight view, as (y0, y1).
fn rows(m: &Mask, w: f64) -> Vec<Option<(f64, f64)>> {
    (0..m.h)
        .map(|j| {
            let row = &m.m[j * m.w..(j + 1) * m.w];
            let (a, b) = (row.iter().position(|&q| q)?, row.iter().rposition(|&q| q)?);
            Some((w * (a as f64 / m.w as f64 - 0.5), w * ((b + 1) as f64 / m.w as f64 - 0.5)))
        })
        .collect()
}

/// Half the body's width at each x of the side outline, from a top outline, without the side fins.
fn widths(v: &Views, s: &Side, top: Option<&Mask>, root: Option<f64>) -> Option<Vec<f64>> {
    let [l, w, _] = v.size;
    let t = top?;
    let mut hw = Vec::new();
    let mut last = 0.0;
    for &x in &s.x {
        let u = (((x / l + 0.5) * t.w as f64).max(0.0) as usize).min(t.w - 1);
        let on: Vec<usize> = (0..t.h).filter(|&r| t.m[r * t.w + u]).collect();
        if let (Some(a), Some(b)) = (on.first(), on.last()) {
            last = 0.5 * w * (b + 1 - a) as f64 / t.h as f64;
        }
        hw.push(root.map_or(last, |r| last.min(r)));
    }
    // a small fin stands out over a short piece of the body; a snake's head is at its end
    let n = hw.len();
    let body = open(&hw, n / 4);
    let mut i = 0;
    while i < n {
        let a = i;
        while i < n && hw[i] > body[i] + 1e-9 {
            i += 1;
        }
        if i > a && i < n && i - a < n / 10 && (a..i).any(|q| hw[q] > 1.12 * body[q]) {
            hw[a..i].copy_from_slice(&body[a..i]);
        }
        i = i.max(a + 1);
    }
    Some(hw)
}

/// How thick the body is at its thickest, for the size of the model grid.
pub fn thickness(v: &Views) -> Option<f64> {
    if v.kind != Kind::Legless {
        return None;
    }
    let s = side(v)?;
    Some(s.body_top.iter().zip(&s.body_bottom).map(|(a, b)| a - b).fold(0.0, f64::max))
}

/// An outline from above when there is no such picture: as wide everywhere, for its height, as the front picture shows
/// the body to be. (The guess for four-legged characters gave the tail fin the body's width.)
pub fn top_guess(v: &Views) -> Option<Mask> {
    let [l, w, h] = v.size;
    let s = side(v)?;
    let f = v.front.as_ref().or(v.back.as_ref())?;
    let e = rows(&f.mask, w);
    let k = (0..s.x.len()).max_by(|&a, &b| (s.body_top[a] - s.body_bottom[a]).total_cmp(&(s.body_top[b] - s.body_bottom[b])))?;
    let (top, bottom) = (s.body_top[k], s.body_bottom[k]);
    let mut half: Vec<f64> = (0..=20)
        .map(|i| bottom + (top - bottom) * (0.3 + 0.4 * i as f64 / 20.0))
        .filter_map(|z| e[(((1.0 - z / h) * e.len() as f64).max(0.0) as usize).min(e.len() - 1)])
        .map(|(a, b)| 0.5 * (b - a))
        .collect();
    half.sort_by(|a, b| a.total_cmp(b));
    let most = *half.get(half.len() / 2)?;
    let (tw, th) = (v.left.mask.w, ((w / l) * v.left.mask.w as f64).round().max(8.0) as usize);
    let mut m = Mask { w: tw, h: th, m: vec![false; tw * th] };
    for (i, x) in s.x.iter().enumerate() {
        let u = (((x / l + 0.5) * tw as f64) as usize).min(tw - 1);
        let hw = most * (s.body_top[i] - s.body_bottom[i]) / (top - bottom);
        for r in 0..th {
            if (w * (0.5 - (r as f64 + 0.5) / th as f64)).abs() <= hw.max(0.5 * w / th as f64) {
                m.m[r * tw + u] = true;
            }
        }
    }
    Some(m)
}

/// A snake rather than a fish.
fn is_long(l: f64, thick: f64) -> bool {
    l > 8.0 * thick
}

/// Tips thinner than the grid can hold are taken off (`r` pixels is half of what it holds): the point of a tail fin came
/// out as a crumb floating beside the fin. What a cut leaves loose goes too.
pub fn blunt(m: &Mask, r: f64) -> Mask {
    let fat = m.erode(r.round() as i64).dilate(r.round() as i64);
    let mut kept = Mask { w: m.w, h: m.h, m: m.m.iter().zip(&fat.m).map(|(&a, &b)| a && b).collect() };
    let (lab, sizes) = kept.components();
    if let Some(best) = (0..sizes.len()).max_by_key(|&k| sizes[k]) {
        kept.m.iter_mut().zip(&lab).for_each(|(q, &k)| *q = k as usize == best + 1);
    }
    kept
}

/// Rows (or columns) of an outline that are thinner than the grid can hold, widened to `least` pixels.
pub fn thicken(m: &Mask, least: usize, columns: bool) -> Mask {
    let mut out = Mask { w: m.w, h: m.h, m: m.m.clone() };
    let (n, len) = if columns { (m.w, m.h) } else { (m.h, m.w) };
    let at = |i: usize, k: usize| if columns { k * m.w + i } else { i * m.w + k };
    let least = least.min(len);
    for i in 0..n {
        let (Some(a), Some(b)) = ((0..len).find(|&k| m.m[at(i, k)]), (0..len).rev().find(|&k| m.m[at(i, k)])) else { continue };
        if b + 1 - a < least {
            let from = ((a + b + 1) / 2).saturating_sub(least / 2).min(len - least);
            (from..from + least).for_each(|k| out.m[at(i, k)] = true);
        }
    }
    out
}

/// The body as round sections along its length, in the engine's language, with boxes that let the fins through, and
/// the rounding of the cut. `front` is the front outline without the side fins, `top` the outline from above.
pub fn barrel(v: &Views, front: Option<&Mask>, top: Option<&Mask>, root: Option<f64>, cell: f64) -> Option<(String, f64)> {
    if v.kind != Kind::Legless {
        return None;
    }
    let [l, w, h] = v.size;
    let mut s = side(v)?;
    let n = s.x.len();
    let fr = front.map(|m| rows(m, w));
    let half_front = |z: f64| -> f64 {
        let Some(e) = &fr else { return 0.5 * w };
        let j = (((1.0 - z / h) * e.len() as f64).max(0.0) as usize).min(e.len() - 1);
        e[j].map_or(0.0, |(a, b)| 0.5 * (b - a))
    };
    let hw = widths(v, &s, top, root).unwrap_or_else(|| vec![0.5 * w; n]);
    let yc = {
        let mut c: Vec<f64> = fr.iter().flatten().flatten().map(|(a, b)| 0.5 * (a + b)).collect();
        c.sort_by(|a, b| a.total_cmp(b));
        c.get(c.len() / 2).copied().unwrap_or(0.0)
    };
    let least = 1.2 * cell;
    // A back fin can be longer than the piece that `open` cuts off, and the fish got a block for a rear end. So the
    // body's height follows its width in the picture from above, with the proportion the front picture shows.
    let tall = s.body_top.iter().zip(&s.body_bottom).map(|(a, b)| a - b).fold(0.0, f64::max);
    if let (Some(e), Some(_), false) = (&fr, &v.top, is_long(l, tall)) {
        let k = (0..n).max_by(|&a, &b| hw[a].total_cmp(&hw[b])).unwrap();
        let half = |j: usize| e[j].map_or(0.0, |(a, b)| 0.5 * (b - a));
        let widest = (0..e.len()).max_by(|&a, &b| half(a).total_cmp(&half(b))).unwrap();
        let wide = |j: &usize| half(*j) >= 0.3 * half(widest);
        let (a, b) = ((0..=widest).rev().take_while(wide).last().unwrap_or(widest), (widest..e.len()).take_while(wide).last().unwrap_or(widest));
        let z = |j: f64| h * (1.0 - j / e.len() as f64);
        let (zt, zb) = (z(a as f64), z((b + 1) as f64));
        let end = 0.5 * (s.body_top[s.rear] + s.body_bottom[s.rear]);
        for i in 0..n {
            let t = if i >= k { 1.0 } else { (i.max(s.rear) - s.rear.min(k)) as f64 / (k - s.rear.min(k)).max(1) as f64 };
            let mid = end + t * (0.5 * (zt + zb) - end);
            let reach = 0.55 * (zt - zb) * (hw[i] / hw[k]).min(1.0);
            // ahead of the widest point only the fins above and below the body's own height go
            let (up, down) = if i >= k { (zt, zb) } else { (mid + reach, mid - reach) };
            s.body_top[i] = s.body_top[i].min(up).max(mid);
            s.body_bottom[i] = s.body_bottom[i].max(down).min(mid);
        }
    }
    // what stands out above or below the body is a fin if it is thin there; else (a big head) it belongs to the body
    let mut boxes = Vec::new();
    let (mut tops, mut bottoms) = (s.top.clone(), s.bottom.clone());
    for up in [true, false] {
        let out = |i: usize| if up { s.top[i] - s.body_top[i] } else { s.body_bottom[i] - s.bottom[i] };
        let mut i = 0;
        while i < n {
            if out(i) <= 1e-9 {
                i += 1;
                continue;
            }
            let a = i;
            while i < n && out(i) > 1e-9 {
                i += 1;
            }
            let k = (a..i).max_by(|&p, &q| out(p).total_cmp(&out(q))).unwrap();
            let mid = if up { s.body_top[k] + 0.5 * out(k) } else { s.body_bottom[k] - 0.5 * out(k) };
            let mut wide: Vec<f64> = hw[a..i].to_vec();
            wide.sort_by(|p, q| p.total_cmp(q));
            let half = half_front(mid).min(wide[wide.len() / 2]);
            if out(k) < 0.12 * (s.body_top[k] - s.body_bottom[k]) || half > 0.4 * out(k).max(2.5 * least) {
                continue;
            }
            let half = half.max(least) + cell;
            let c = 0.5 * (s.body_top[k] + s.body_bottom[k]);
            let (z0, z1) = if up { (c, 2.0 * h) } else { (-h, c) };
            // a fin at the rear end goes on past it
            let x0 = if a == 0 { -l } else { s.x[a] };
            let x1 = if i == n { l } else { s.x[i - 1] };
            boxes.push(format!("    box(({:.4}, {:.4}, {:.4}), r=0, at=({:.4}, {yc:.4}, {:.4})),\n", x1 - x0, 2.0 * half, z1 - z0, 0.5 * (x0 + x1), 0.5 * (z0 + z1)));
            for q in a..i {
                if up {
                    tops[q] = s.body_top[q];
                } else {
                    bottoms[q] = s.body_bottom[q];
                }
            }
        }
    }
    let (x0, x1) = (s.x[0], s.x[n - 1]);
    let step = (x1 - x0) / (STATIONS - 1) as f64;
    let table: Vec<[f64; 3]> = (0..STATIONS)
        .map(|i| {
            let x = x0 + step * i as f64;
            let near: Vec<usize> = (0..n).filter(|&q| (s.x[q] - x).abs() <= 0.5 * step + 1e-9).collect();
            let mean = |p: &[f64]| near.iter().map(|&q| p[q]).sum::<f64>() / near.len().max(1) as f64;
            let (t, b) = (mean(&tops), mean(&bottoms));
            [0.5 * (t + b), (0.5 * (t - b)).max(least), mean(&hw).max(least)]
        })
        .collect();
    let smooth: Vec<[f64; 3]> = (0..STATIONS)
        .map(|i| {
            let (a, b, c) = (table[i.saturating_sub(1)], table[i], table[(i + 1).min(STATIONS - 1)]);
            [0, 1, 2].map(|k| 0.25 * a[k] + 0.5 * b[k] + 0.25 * c[k])
        })
        .collect();
    let mut along = vec![0.0];
    for p in smooth.windows(2) {
        along.push(along[along.len() - 1] + step.hypot(p[1][0] - p[0][0]));
    }
    let total = along[STATIONS - 1];
    let path: Vec<String> = smooth.iter().enumerate().map(|(i, q)| format!("({:.4}, {yc:.4}, {:.4})", x0 + step * i as f64, q[0])).collect();
    // a touch larger than the outlines, which trim it
    let secs: Vec<String> = smooth.iter().zip(&along).map(|(q, t)| format!("({:.4}, {:.4}, {:.4}, {SECTION})", t / total, 1.02 * q[2], 1.03 * q[1])).collect();
    let thick = table.iter().map(|q| 2.0 * q[1]).fold(0.0, f64::max);
    let mut text = format!("loft([{}],\n    [{}], cap=0.5)", path.join(", "), secs.join(", "));
    // a snake's head is its widest part, so the front picture shows the head's own shape and the head keeps it; a fish's
    // head tapers, and came out as a box
    if is_long(l, thick) {
        let head = x0 + 0.94 * (x1 - x0);
        boxes.push(format!("    box(({:.4}, {:.4}, {:.4}), r=0, at=({:.4}, 0, {:.4})),\n", l, 2.0 * w, 3.0 * h, head + 0.5 * l, 0.5 * h));
    }
    if !boxes.is_empty() {
        text.push_str(&format!("\n  | add([\n{}  ], k={:.4})", boxes.concat(), 0.05 * thick));
    }
    Some((text, 0.03 * thick))
}

/// Bones along the middle of the body: two for the spine, two for the neck, one for the head, and a tail chain, five
/// bones for a fish and twelve for a snake.
pub fn skeleton(v: &Views, notes: &mut Vec<String>) -> Vec<Chain> {
    let [l, _, _] = v.size;
    let Some(s) = side(v) else {
        notes.push("the side outline is too small to place bones in".into());
        return Vec::new();
    };
    let n = s.x.len();
    let thick = s.body_top.iter().zip(&s.body_bottom).map(|(a, b)| a - b).fold(0.0, f64::max);
    let long = is_long(l, thick);
    let top = v.top.as_ref().filter(|_| v.top_shape_ok).map(|c| &c.mask);
    let hw = widths(v, &s, top, v.wing_root).unwrap_or_else(|| vec![0.25 * thick; n]);
    // the body's own run at a column: the one its middle is in, else the tallest (an open mouth)
    let run = |i: usize| -> (f64, f64) {
        let c = 0.5 * (s.body_top[i] + s.body_bottom[i]);
        let tallest = s.runs[i].iter().copied().max_by(|a, b| (a.1 - a.0).total_cmp(&(b.1 - b.0))).unwrap();
        s.runs[i].iter().copied().find(|r| r.0 < c && r.1 > c).unwrap_or(tallest)
    };
    let rear = (s.rear + n / 50).min(n / 2);
    let joint = |t: f64| -> [f64; 4] {
        let i = (rear as f64 + t * (n - 1 - rear) as f64).round() as usize;
        let (a, b) = run(i);
        // the outline carries on as high as it is at the body, where a fin starts
        let (a, b) = (a.max(s.body_bottom[i]), b.min(s.body_top[i]));
        [s.x[i], 0.0, 0.5 * (a + b), (0.1 * (b - a)).min(0.4 * hw[i]).max(0.0003 * l)]
    };
    let chain = |name: &str, parent: Option<&str>, t: Vec<f64>| Chain { name: name.into(), parent: parent.map(String::from), joints: t.into_iter().map(joint).collect() };
    let (hip, chest, neck, bones) = if long { (0.80, 0.88, 0.95, 12) } else { (0.52, 0.68, 0.80, 5) };
    notes.push(format!(
        "skeleton (legless): spine at x={:.3} to {:.3}, {bones} tail bones back to x={:.3}{}",
        joint(hip)[0],
        joint(chest)[0],
        joint(0.0)[0],
        if long { " (a long body, like a snake's)" } else { "" }
    ));
    vec![
        chain("spine", None, vec![hip, 0.5 * (hip + chest), chest]),
        chain("neck", Some("spine_2"), vec![chest, 0.5 * (chest + neck), neck]),
        chain("head", Some("neck_2"), vec![neck, 0.5 * (neck + 0.99)]),
        chain("tail", Some("spine_1"), (0..=bones).map(|k| hip * (1.0 - k as f64 / bones as f64)).collect()),
    ]
}
