//! The angle a picture "taken part way round" was really drawn from. Drawn character sheets often label a view 45° that
//! is turned only 20 or 25° (the hare's front_left), and the hull then carves the model as if the picture were seen from
//! 45°: the ears got a tab behind them and every view matched worse. After a first build, the model's own outline is drawn
//! from angles round the stated one and laid over the picture; where another angle fits clearly better, the model is
//! built again with it (`build::build`).

use crate::img::{luma, Img};
use std::path::Path;

/// The model's outline seen from `deg` degrees round (0 front, 90 its left), on a grid of `w` x `h` pixels where `px`
/// metres is one pixel, the model's middle along the picture's right axis at column w/2 and its top at row `top`.
fn outline(tris: &[[[f64; 3]; 3]], deg: f64, w: usize, h: usize, px: f64, top_z: f64, top: f64) -> Vec<bool> {
    let (sn, cs) = deg.to_radians().sin_cos();
    let mut m = vec![false; w * h];
    for t in tris {
        // glTF: x forward, y up, z = -(the model's left)
        let q: Vec<(f64, f64)> = t
            .iter()
            .map(|p| ((-p[0] * sn + (-p[2]) * cs) / px + 0.5 * w as f64, (top_z - p[1]) / px + top))
            .collect();
        let (x0, x1) = (q.iter().map(|a| a.0).fold(f64::INFINITY, f64::min), q.iter().map(|a| a.0).fold(f64::NEG_INFINITY, f64::max));
        let (y0, y1) = (q.iter().map(|a| a.1).fold(f64::INFINITY, f64::min), q.iter().map(|a| a.1).fold(f64::NEG_INFINITY, f64::max));
        let area = (q[1].0 - q[0].0) * (q[2].1 - q[0].1) - (q[2].0 - q[0].0) * (q[1].1 - q[0].1);
        if area.abs() < 1e-12 {
            continue;
        }
        for y in (y0.floor().max(0.0) as usize)..=(y1.ceil().min(h as f64 - 1.0).max(0.0) as usize) {
            for x in (x0.floor().max(0.0) as usize)..=(x1.ceil().min(w as f64 - 1.0).max(0.0) as usize) {
                let (px_, py_) = (x as f64 + 0.5, y as f64 + 0.5);
                let e = |a: (f64, f64), b: (f64, f64)| (b.0 - a.0) * (py_ - a.1) - (b.1 - a.1) * (px_ - a.0);
                let (e0, e1, e2) = (e(q[0], q[1]), e(q[1], q[2]), e(q[2], q[0]));
                if (e0 >= 0.0 && e1 >= 0.0 && e2 >= 0.0) || (e0 <= 0.0 && e1 <= 0.0 && e2 <= 0.0) {
                    m[y * w + x] = true;
                }
            }
        }
    }
    m
}

/// The best overlap (shared / both) of two masks of the same size for sideways shifts of up to `reach` pixels.
fn best_overlap(a: &[bool], b: &[bool], w: usize, h: usize, reach: i64) -> f64 {
    let mut best = 0.0f64;
    let try_shift = |s: i64| -> f64 {
        let (mut and, mut or) = (0usize, 0usize);
        for y in 0..h {
            for x in 0..w {
                let xb = x as i64 - s;
                let bb = xb >= 0 && (xb as usize) < w && b[y * w + xb as usize];
                let aa = a[y * w + x];
                and += (aa && bb) as usize;
                or += (aa || bb) as usize;
            }
        }
        if or == 0 { 0.0 } else { and as f64 / or as f64 }
    };
    let mut at = 0i64;
    for s in (-reach..=reach).step_by(4) {
        let v = try_shift(s);
        if v > best {
            best = v;
            at = s;
        }
    }
    for s in at - 3..=at + 3 {
        best = best.max(try_shift(s));
    }
    best
}

/// For each angled picture of a built model (the mask file in `dir` and its stated angle): the angle it fits best, its
/// overlap there and at the stated angle. Angles from 30° before to 30° past the stated one are tried, in steps of 5°.
pub fn fit(dir: &Path, glb: &Path, pictures: &[(String, f64)]) -> Result<Vec<(f64, f64, f64)>, String> {
    fit_within(dir, glb, pictures, 6)
}

/// How well a build matches its pictures, to choose between two builds: the mean overlap of the straight outlines
/// (front, back, left and right masks in `dir`, at their own angles) and of the angled ones, each at the angle it fits best.
pub fn total(dir: &Path, glb: &Path, angled: &[(String, f64)]) -> Result<f64, String> {
    let straight: Vec<(String, f64)> = [("front", 0.0), ("back", 180.0), ("left", 90.0), ("right", -90.0)]
        .iter()
        .filter(|(n, _)| dir.join(format!("{n}_mask.png")).exists())
        .map(|(n, d)| (format!("{n}_mask.png"), *d))
        .collect();
    let a = fit_within(dir, glb, &straight, 0)?;
    let b = fit_within(dir, glb, angled, 6)?;
    let all: Vec<f64> = a.iter().chain(b.iter()).map(|x| x.1).collect();
    Ok(if all.is_empty() { 0.0 } else { all.iter().sum::<f64>() / all.len() as f64 })
}

fn fit_within(dir: &Path, glb: &Path, pictures: &[(String, f64)], steps: i32) -> Result<Vec<(f64, f64, f64)>, String> {
    let scene = crate::preview::load_glb(glb)?;
    let tris: Vec<[[f64; 3]; 3]> = scene.tris.iter().map(|t| t.p).collect();
    let (lo, hi) = tris.iter().flatten().fold((f64::INFINITY, f64::NEG_INFINITY), |m, p| (m.0.min(p[1]), m.1.max(p[1])));
    let mut out = Vec::new();
    for (file, deg) in pictures {
        let (img, _) = Img::load(dir.join(file).to_str().unwrap_or(""))?;
        let (w, h) = (img.w / 2, img.h / 2);      // half size is enough to tell the angle
        let pic: Vec<bool> = (0..w * h).map(|i| luma(img.get(2 * (i % w), 2 * (i / w))) > 127.0).collect();
        let rows: Vec<usize> = (0..h).filter(|&y| (0..w).any(|x| pic[y * w + x])).collect();
        let (Some(&r0), Some(&r1)) = (rows.first(), rows.last()) else { out.push((*deg, 0.0, 0.0)); continue };
        let px = (hi - lo) / ((r1 - r0 + 1) as f64);
        let score = |d: f64| best_overlap(&pic, &outline(&tris, d, w, h, px, hi, r0 as f64), w, h, (w / 6) as i64);
        let at_stated = score(*deg);
        let (mut best, mut best_d) = (at_stated, *deg);
        for k in -steps..=steps {
            let d = deg + 5.0 * k as f64;
            let v = score(d);
            if v > best + 1e-9 {
                best = v;
                best_d = d;
            }
        }
        out.push((best_d, best, at_stated));
    }
    Ok(out)
}

/// The angled pictures a Sculpta script shapes the hull with: ("angleN_mask.png", degrees) in its `hull(... angled=[...])`.
pub fn shaping(script: &str) -> Vec<(String, f64)> {
    let Some(i) = script.find("hull(") else { return Vec::new() };
    let Some(a) = script[i..].find("angled=[") else { return Vec::new() };
    let rest = &script[i + a + 8..];
    let end = rest.find(']').unwrap_or(rest.len());
    rest[..end]
        .split(')')
        .filter_map(|part| {
            let part = part.trim_start_matches([',', ' ', '(']);
            let (f, d) = part.split_once(',')?;
            Some((f.trim().trim_matches('"').to_string(), d.trim().parse().ok()?))
        })
        .collect()
}
