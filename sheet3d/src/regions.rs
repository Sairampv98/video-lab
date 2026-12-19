//! Split a built model into material regions (skin, top, bottom, belt, ...) found from the colours
//! of its painted surface, so each part has its own material: it can be picked out, recoloured or
//! given another material (a MaterialCraft leather or cloth) in Blender or Godot.
//!
//! Writes two files: `<out>` keeps the painted colours, with one material per region; and
//! `<out stem>_tint.glb`, where each region's colour is one setting (the material's base colour)
//! over a grey picture of its shading, so changing that one colour recolours the part.

use crate::attach::{arr_mut, obj_mut, read_glb, set, write_glb};
use crate::json::J;
use std::collections::HashMap;
use std::path::Path;

pub struct RegionOpts {
    /// how many colour groups to start from (they are merged when close)
    pub max: usize,
    /// colours closer than this (CIE Lab distance) are one group
    pub merge: f64,
    /// a part this big (share of the surface) of a colour group stays its own region
    pub part: f64,
}

impl Default for RegionOpts {
    fn default() -> Self {
        RegionOpts { max: 6, merge: 9.0, part: 1.0 }
    }
}

fn acc_info(j: &J, i: usize) -> (usize, usize, usize, usize, bool, usize) {
    // (offset, stride, count, componentType, normalized, components)
    let a = &j.get("accessors").unwrap().arr()[i];
    let bv = &j.get("bufferViews").unwrap().arr()[a.get("bufferView").and_then(|x| x.us()).unwrap_or(0)];
    let off = bv.get("byteOffset").and_then(|x| x.us()).unwrap_or(0) + a.get("byteOffset").and_then(|x| x.us()).unwrap_or(0);
    let ct = a.get("componentType").and_then(|x| x.us()).unwrap_or(5126);
    let nc = match a.get("type").and_then(|x| x.str()).unwrap_or("SCALAR") {
        "VEC2" => 2,
        "VEC3" => 3,
        "VEC4" => 4,
        "MAT4" => 16,
        _ => 1,
    };
    let cs = match ct {
        5120 | 5121 => 1,
        5122 | 5123 => 2,
        _ => 4,
    };
    let stride = bv.get("byteStride").and_then(|x| x.us()).unwrap_or(nc * cs);
    let count = a.get("count").and_then(|x| x.us()).unwrap_or(0);
    let norm = matches!(a.get("normalized"), Some(J::Bool(true)));
    (off, stride, count, ct, norm, nc)
}

/// Reads an accessor as floats (normalized integers as 0..1).
fn read_f(j: &J, bin: &[u8], i: usize) -> (Vec<f32>, usize) {
    let (off, stride, count, ct, norm, nc) = acc_info(j, i);
    let mut out = Vec::with_capacity(count * nc);
    for k in 0..count {
        for c in 0..nc {
            let o = off + k * stride;
            let v = match ct {
                5126 => f32::from_le_bytes(bin[o + 4 * c..o + 4 * c + 4].try_into().unwrap()),
                5121 => {
                    let x = bin[o + c] as f32;
                    if norm { x / 255.0 } else { x }
                }
                5123 => {
                    let x = u16::from_le_bytes(bin[o + 2 * c..o + 2 * c + 2].try_into().unwrap()) as f32;
                    if norm { x / 65535.0 } else { x }
                }
                _ => 0.0,
            };
            out.push(v);
        }
    }
    (out, nc)
}

fn read_idx(j: &J, bin: &[u8], i: usize) -> Vec<u32> {
    let (off, stride, count, ct, _, _) = acc_info(j, i);
    (0..count)
        .map(|k| {
            let o = off + k * stride;
            match ct {
                5121 => bin[o] as u32,
                5123 => u16::from_le_bytes(bin[o..o + 2].try_into().unwrap()) as u32,
                _ => u32::from_le_bytes(bin[o..o + 4].try_into().unwrap()),
            }
        })
        .collect()
}

fn s2l(c: f64) -> f64 {
    if c <= 0.04045 { c / 12.92 } else { ((c + 0.055) / 1.055).powf(2.4) }
}
fn l2s(c: f64) -> f64 {
    let c = c.clamp(0.0, 1.0);
    if c <= 0.0031308 { c * 12.92 } else { 1.055 * c.powf(1.0 / 2.4) - 0.055 }
}
/// linear RGB to CIE Lab (D65)
fn lab(c: [f64; 3]) -> [f64; 3] {
    let x = (0.4124 * c[0] + 0.3576 * c[1] + 0.1805 * c[2]) / 0.95047;
    let y = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
    let z = (0.0193 * c[0] + 0.1192 * c[1] + 0.9505 * c[2]) / 1.08883;
    let f = |t: f64| if t > 0.008856 { t.cbrt() } else { 7.787 * t + 16.0 / 116.0 };
    let (fx, fy, fz) = (f(x), f(y), f(z));
    [116.0 * fy - 16.0, 500.0 * (fx - fy), 200.0 * (fy - fz)]
}
/// Colour distance with lightness counted at a third: light and shade on one cloth differ mostly in
/// lightness, different cloths and skin mostly in hue and strength of colour.
fn d2(a: [f64; 3], b: [f64; 3]) -> f64 {
    (0.33 * (a[0] - b[0])).powi(2) + (a[1] - b[1]).powi(2) + (a[2] - b[2]).powi(2)
}
fn lum(c: [f64; 3]) -> f64 {
    0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
}

struct Tex {
    w: usize,
    h: usize,
    rgba: Vec<u8>,
}

struct Prim {
    mesh: usize,
    prim: usize,
    material: Option<usize>,
    textured: bool,
    hand: bool,
    pos: Vec<f32>,
    uv: Option<Vec<f32>>,
    col: Option<(Vec<f32>, usize)>,
    idx: Vec<u32>,
}

struct Tri {
    p: usize,
    v: [u32; 3],
    lin: [f64; 3],
    area: f64,
    y: f64,
}

pub fn regions(model: &Path, out: &Path, o: &RegionOpts) -> Result<String, String> {
    let (mut j, mut bin) = read_glb(model)?;
    // --- the base colour picture ---
    let tex_of_mat = |j: &J, m: usize| -> Option<usize> {
        let mat = j.get("materials")?.idx(m)?;
        let t = mat.get("pbrMetallicRoughness")?.get("baseColorTexture")?.get("index")?.us()?;
        j.get("textures")?.idx(t)?.get("source")?.us()
    };
    let mut images: HashMap<usize, Tex> = HashMap::new();
    // --- the primitives of every mesh a node uses ---
    let mut meshes_used: Vec<usize> = j.get("nodes").map_or(Vec::new(), |n| n.arr().iter().filter_map(|x| x.get("mesh").and_then(|m| m.us())).collect());
    meshes_used.sort();
    meshes_used.dedup();
    let mut prims: Vec<Prim> = Vec::new();
    for &mi in &meshes_used {
        let mesh = &j.get("meshes").unwrap().arr()[mi];
        let name = mesh.get("name").and_then(|n| n.str()).unwrap_or("").to_string();
        for (pi, p) in mesh.get("primitives").map_or(&[][..], |p| p.arr()).iter().enumerate() {
            let at = p.get("attributes").ok_or("primitive without attributes")?;
            let Some(pa) = at.get("POSITION").and_then(|x| x.us()) else { continue };
            let Some(ia) = p.get("indices").and_then(|x| x.us()) else { continue };
            if p.get("mode").and_then(|m| m.us()).unwrap_or(4) != 4 {
                continue;
            }
            let material = p.get("material").and_then(|m| m.us());
            let img = material.and_then(|m| tex_of_mat(&j, m));
            if let Some(ii) = img {
                if !images.contains_key(&ii) {
                    let im = &j.get("images").unwrap().arr()[ii];
                    let bvi = im.get("bufferView").and_then(|x| x.us()).ok_or("only pictures inside the .glb are read")?;
                    let bv = &j.get("bufferViews").unwrap().arr()[bvi];
                    let off = bv.get("byteOffset").and_then(|x| x.us()).unwrap_or(0);
                    let len = bv.get("byteLength").and_then(|x| x.us()).unwrap_or(0);
                    let data = &bin[off..off + len];
                    let d = if im.get("mimeType").and_then(|m| m.str()) == Some("image/jpeg") { crate::png::decode_jpeg(data)? } else { crate::png::decode(data)? };
                    images.insert(ii, Tex { w: d.w as usize, h: d.h as usize, rgba: d.rgba });
                }
            }
            let uv = if img.is_some() { at.get("TEXCOORD_0").and_then(|x| x.us()).map(|a| read_f(&j, &bin, a).0) } else { None };
            let col = at.get("COLOR_0").and_then(|x| x.us()).map(|a| read_f(&j, &bin, a));
            prims.push(Prim {
                mesh: mi,
                prim: pi,
                material,
                textured: uv.is_some(),
                hand: name.starts_with("hand"),
                pos: read_f(&j, &bin, pa).0,
                uv,
                col,
                idx: read_idx(&j, &bin, ia),
            });
        }
    }
    if prims.is_empty() {
        return Err("no triangles in the model".into());
    }
    let img_of = |p: &Prim| p.material.and_then(|m| tex_of_mat(&j, m));
    // --- one colour per triangle (linear RGB), from the picture times the vertex colour ---
    let vcol = |p: &Prim, v: usize, images: &HashMap<usize, Tex>| -> [f64; 3] {
        let mut c = [1.0f64; 3];
        if let Some((cv, nc)) = &p.col {
            for k in 0..3 {
                c[k] = cv[v * nc + k] as f64;
            }
        }
        if let (Some(uv), Some(t)) = (&p.uv, img_of(p).and_then(|i| images.get(&i))) {
            let x = ((uv[2 * v] as f64 * t.w as f64) as isize).clamp(0, t.w as isize - 1) as usize;
            let y = ((uv[2 * v + 1] as f64 * t.h as f64) as isize).clamp(0, t.h as isize - 1) as usize;
            let px = &t.rgba[4 * (y * t.w + x)..4 * (y * t.w + x) + 3];
            for k in 0..3 {
                c[k] *= s2l(px[k] as f64 / 255.0);
            }
        }
        c
    };
    let mut tris: Vec<Tri> = Vec::new();
    let (mut ymin, mut ymax) = (f64::MAX, f64::MIN);
    for (pi, p) in prims.iter().enumerate() {
        for t in p.idx.chunks(3) {
            if t.len() < 3 {
                continue;
            }
            let q = |v: u32| [p.pos[3 * v as usize] as f64, p.pos[3 * v as usize + 1] as f64, p.pos[3 * v as usize + 2] as f64];
            let (a, b, c) = (q(t[0]), q(t[1]), q(t[2]));
            let u = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
            let w = [c[0] - a[0], c[1] - a[1], c[2] - a[2]];
            let cr = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]];
            let area = 0.5 * (cr[0] * cr[0] + cr[1] * cr[1] + cr[2] * cr[2]).sqrt();
            let mut lin = [0.0; 3];
            for &v in t {
                let c = vcol(p, v as usize, &images);
                for k in 0..3 {
                    lin[k] += c[k] / 3.0;
                }
            }
            let y = (a[1] + b[1] + c[1]) / 3.0;
            ymin = ymin.min(y);
            ymax = ymax.max(y);
            tris.push(Tri { p: pi, v: [t[0], t[1], t[2]], lin, area, y });
        }
    }
    let n = tris.len();
    let total: f64 = tris.iter().map(|t| t.area).sum::<f64>().max(1e-12);
    let labs: Vec<[f64; 3]> = tris.iter().map(|t| lab(t.lin)).collect();
    // --- colour groups: area-weighted k-means in Lab, started from spread-out colours ---
    let k = o.max.clamp(2, 12);
    let mut cent: Vec<[f64; 3]> = Vec::new();
    {
        let mut m = [0.0; 3];
        for (i, t) in tris.iter().enumerate() {
            for c in 0..3 {
                m[c] += labs[i][c] * t.area / total;
            }
        }
        // first: the colour covering most area near the mean; then farthest-point picks
        let mut best = (f64::MAX, 0);
        for i in 0..n {
            let d = d2(labs[i], m);
            if d < best.0 {
                best = (d, i);
            }
        }
        cent.push(labs[best.1]);
        while cent.len() < k {
            let mut far = (0.0, 0);
            for i in (0..n).step_by((n / 20000).max(1)) {
                let d = cent.iter().map(|c| d2(labs[i], *c)).fold(f64::MAX, f64::min) * tris[i].area.sqrt();
                if d > far.0 {
                    far = (d, i);
                }
            }
            cent.push(labs[far.1]);
        }
    }
    let mut label = vec![0usize; n];
    for _ in 0..15 {
        for i in 0..n {
            label[i] = (0..cent.len()).min_by(|&a, &b| d2(labs[i], cent[a]).total_cmp(&d2(labs[i], cent[b]))).unwrap();
        }
        let mut s = vec![[0.0; 4]; cent.len()];
        for i in 0..n {
            let a = tris[i].area;
            for c in 0..3 {
                s[label[i]][c] += labs[i][c] * a;
            }
            s[label[i]][3] += a;
        }
        for (c, v) in cent.iter_mut().zip(&s) {
            if v[3] > 0.0 {
                *c = [v[0] / v[3], v[1] / v[3], v[2] / v[3]];
            }
        }
    }
    // merge groups whose colours are close
    let mut group: Vec<usize> = (0..cent.len()).collect();
    loop {
        let mut best: Option<(f64, usize, usize)> = None;
        for a in 0..cent.len() {
            for b in a + 1..cent.len() {
                if group[a] != a || group[b] != b {
                    continue;
                }
                let d = d2(cent[a], cent[b]).sqrt();
                if d < o.merge && best.map_or(true, |x| d < x.0) {
                    best = Some((d, a, b));
                }
            }
        }
        let Some((_, a, b)) = best else { break };
        for g in group.iter_mut() {
            if *g == b {
                *g = a;
            }
        }
    }
    for l in label.iter_mut() {
        *l = group[*l];
    }
    // --- neighbours across edges (vertices matched by position, so seams between pictures join) ---
    let mut vid: HashMap<(i64, i64, i64), u32> = HashMap::new();
    let key = |p: &Prim, v: u32| ((p.pos[3 * v as usize] as f64 * 1e5).round() as i64, (p.pos[3 * v as usize + 1] as f64 * 1e5).round() as i64, (p.pos[3 * v as usize + 2] as f64 * 1e5).round() as i64);
    let mut gv: Vec<[u32; 3]> = Vec::with_capacity(n);
    for t in &tris {
        let p = &prims[t.p];
        let mut g = [0u32; 3];
        for c in 0..3 {
            let k = key(p, t.v[c]);
            let l = vid.len() as u32;
            g[c] = *vid.entry(k).or_insert(l);
        }
        gv.push(g);
    }
    let mut edges: HashMap<(u32, u32), Vec<u32>> = HashMap::new();
    for (i, g) in gv.iter().enumerate() {
        for c in 0..3 {
            let (a, b) = (g[c], g[(c + 1) % 3]);
            edges.entry((a.min(b), a.max(b))).or_default().push(i as u32);
        }
    }
    let mut nb: Vec<Vec<u32>> = vec![Vec::new(); n];
    for ts in edges.values() {
        for &a in ts {
            for &b in ts {
                if a != b {
                    nb[a as usize].push(b);
                }
            }
        }
    }
    drop(edges);
    // smooth speckle: a triangle takes the label most of its neighbours share
    for _ in 0..3 {
        let old = label.clone();
        for i in 0..n {
            let mut cnt: Vec<(usize, usize)> = Vec::new();
            for &b in &nb[i] {
                let l = old[b as usize];
                match cnt.iter_mut().find(|x| x.0 == l) {
                    Some(x) => x.1 += 1,
                    None => cnt.push((l, 1)),
                }
            }
            if let Some(&(l, c)) = cnt.iter().max_by_key(|x| x.1) {
                if l != old[i] && c >= 2 {
                    label[i] = l;
                }
            }
        }
    }
    // --- connected pieces of one colour group ---
    let comps = |label: &[usize]| -> (Vec<usize>, Vec<f64>) {
        let mut comp = vec![usize::MAX; n];
        let mut areas = Vec::new();
        for s in 0..n {
            if comp[s] != usize::MAX {
                continue;
            }
            let id = areas.len();
            let mut a = 0.0;
            let mut st = vec![s];
            comp[s] = id;
            while let Some(i) = st.pop() {
                a += tris[i].area;
                for &b in &nb[i] {
                    let b = b as usize;
                    if comp[b] == usize::MAX && label[b] == label[i] {
                        comp[b] = id;
                        st.push(b);
                    }
                }
            }
            areas.push(a);
        }
        (comp, areas)
    };
    // small pieces (under 0.3% of the surface) take the label of the piece around them
    for _ in 0..3 {
        let (comp, areas) = comps(&label);
        let mut change: HashMap<usize, HashMap<usize, usize>> = HashMap::new();
        for i in 0..n {
            if areas[comp[i]] < 0.003 * total {
                for &b in &nb[i] {
                    let b = b as usize;
                    if comp[b] != comp[i] {
                        *change.entry(comp[i]).or_default().entry(label[b]).or_insert(0) += 1;
                    }
                }
            }
        }
        if change.is_empty() {
            break;
        }
        let to: HashMap<usize, usize> = change.into_iter().filter_map(|(c, m)| m.into_iter().max_by_key(|x| x.1).map(|x| (c, x.0))).collect();
        for i in 0..n {
            if let Some(&l) = to.get(&comp[i]) {
                label[i] = l;
            }
        }
    }
    let (comp, areas) = comps(&label);
    // --- regions: big pieces of a colour group stay apart (a top and trousers of the same
    // leather); small ones join the biggest piece of their group (both feet join the skin) ---
    let mut by_label: HashMap<usize, Vec<usize>> = HashMap::new();
    for (c, _) in areas.iter().enumerate() {
        by_label.entry(usize::MAX).or_default();
        let _ = c;
    }
    let mut comp_label = vec![0usize; areas.len()];
    for i in 0..n {
        comp_label[comp[i]] = label[i];
    }
    for c in 0..areas.len() {
        by_label.entry(comp_label[c]).or_default().push(c);
    }
    by_label.remove(&usize::MAX);
    let mut region_of_comp = vec![usize::MAX; areas.len()];
    let mut nreg = 0usize;
    let mut labels_sorted: Vec<usize> = by_label.keys().cloned().collect();
    labels_sorted.sort();
    for l in labels_sorted {
        let mut cs = by_label[&l].clone();
        cs.sort_by(|a, b| areas[*b].total_cmp(&areas[*a]));
        let first = nreg;
        nreg += 1;
        region_of_comp[cs[0]] = first;
        for &c in &cs[1..] {
            if areas[c] >= o.part * total {
                region_of_comp[c] = nreg;
                nreg += 1;
            } else {
                region_of_comp[c] = first;
            }
        }
    }
    let mut region: Vec<usize> = (0..n).map(|i| region_of_comp[comp[i]]).collect();
    // A big region reaching from the legs up past the waist is usually a top and trousers of
    // one colour (a leather tunic over leather trousers). Split it where a dark band (a belt)
    // crosses it, or else where it is narrowest, between 40% and 65% of the height.
    {
        let hand_regions: Vec<usize> = {
            let mut v: Vec<usize> = (0..n).filter(|&i| prims[tris[i].p].hand).map(|i| region[i]).collect();
            v.sort();
            v.dedup();
            v
        };
        let hgt = (ymax - ymin).max(1e-9);
        let nr0 = nreg;
        for r in 0..nr0 {
            if hand_regions.contains(&r) {
                continue;
            }
            let ids: Vec<usize> = (0..n).filter(|&i| region[i] == r).collect();
            let area: f64 = ids.iter().map(|&i| tris[i].area).sum();
            if area < 0.15 * total {
                continue;
            }
            let fr = |i: usize| (tris[i].y - ymin) / hgt;
            let below: f64 = ids.iter().filter(|&&i| fr(i) < 0.35).map(|&i| tris[i].area).sum();
            let above: f64 = ids.iter().filter(|&&i| fr(i) > 0.55).map(|&i| tris[i].area).sum();
            if below < 0.15 * area || above < 0.15 * area {
                continue;
            }
            // per 1% of height: area and mean lightness
            let mut bins = vec![(0.0f64, 0.0f64); 100];
            for &i in &ids {
                let b = ((fr(i) * 100.0) as usize).min(99);
                bins[b].0 += tris[i].area;
                bins[b].1 += labs[i][0] * tris[i].area;
            }
            let lmed = {
                let mut v: Vec<f64> = bins.iter().filter(|b| b.0 > 0.0).map(|b| b.1 / b.0).collect();
                v.sort_by(|a, b| a.total_cmp(b));
                v.get(v.len() / 2).cloned().unwrap_or(50.0)
            };
            let window = 40..66;
            let dark = window.clone().filter(|&b| bins[b].0 > 0.0).min_by(|&a, &b| (bins[a].1 / bins[a].0).total_cmp(&(bins[b].1 / bins[b].0)));
            let (cut, belt) = match dark {
                Some(b) if bins[b].1 / bins[b].0 < 0.8 * lmed => {
                    // the band: neighbouring bins about as dark
                    let lb = bins[b].1 / bins[b].0;
                    let (mut b0, mut b1) = (b, b);
                    while b0 > 0 && bins[b0 - 1].0 > 0.0 && bins[b0 - 1].1 / bins[b0 - 1].0 < lb + 0.5 * (lmed - lb) && b - b0 < 4 {
                        b0 -= 1;
                    }
                    while b1 < 99 && bins[b1 + 1].0 > 0.0 && bins[b1 + 1].1 / bins[b1 + 1].0 < lb + 0.5 * (lmed - lb) && b1 - b < 4 {
                        b1 += 1;
                    }
                    (b, Some((b0, b1)))
                }
                _ => (window.clone().filter(|&b| bins[b].0 > 0.0).min_by(|&a, &b| bins[a].0.total_cmp(&bins[b].0)).unwrap_or(50), None),
            };
            let top = nreg;
            nreg += 1;
            let band = if belt.is_some() {
                nreg += 1;
                Some(nreg - 1)
            } else {
                None
            };
            for &i in &ids {
                let b = ((fr(i) * 100.0) as usize).min(99);
                if let (Some((b0, b1)), Some(bi)) = (belt, band) {
                    if b >= b0 && b <= b1 && labs[i][0] < 0.5 * (lmed + bins[cut].1 / bins[cut].0.max(1e-12)) {
                        region[i] = bi;
                        continue;
                    }
                }
                if b > cut {
                    region[i] = top;
                }
            }
        }
    }
    // drop empty region numbers
    {
        let mut used: Vec<usize> = region.clone();
        used.sort();
        used.dedup();
        let map: HashMap<usize, usize> = used.iter().enumerate().map(|(k, &r)| (r, k)).collect();
        for r in region.iter_mut() {
            *r = map[r];
        }
        nreg = used.len();
    }
    // --- describe and name the regions ---
    struct Reg {
        area: f64,
        lin: [f64; 3],
        ys: Vec<(f64, f64)>,
        hand: f64,
    }
    let mut regs: Vec<Reg> = (0..nreg).map(|_| Reg { area: 0.0, lin: [0.0; 3], ys: Vec::new(), hand: 0.0 }).collect();
    for i in 0..n {
        let r = &mut regs[region[i]];
        let a = tris[i].area;
        r.area += a;
        for c in 0..3 {
            r.lin[c] += tris[i].lin[c] * a;
        }
        r.ys.push((tris[i].y, a));
        if prims[tris[i].p].hand {
            r.hand += a;
        }
    }
    let hgt = (ymax - ymin).max(1e-9);
    let mut names: Vec<String> = Vec::new();
    let mut lines: Vec<String> = Vec::new();
    // skin: the region holding most of the built hands
    let skin = regs.iter().enumerate().filter(|(_, r)| r.hand > 0.0).max_by(|a, b| a.1.hand.total_cmp(&b.1.hand)).map(|x| x.0);
    let mut used: HashMap<String, usize> = HashMap::new();
    for (ri, r) in regs.iter_mut().enumerate() {
        for c in 0..3 {
            r.lin[c] /= r.area.max(1e-12);
        }
        r.ys.sort_by(|a, b| a.0.total_cmp(&b.0));
        let q = |f: f64| -> f64 {
            let mut acc = 0.0;
            for &(y, a) in &r.ys {
                acc += a;
                if acc >= f * r.area {
                    return (y - ymin) / hgt;
                }
            }
            1.0
        };
        let (lo, mid, hi) = (q(0.05), q(0.5), q(0.95));
        let base = if Some(ri) == skin {
            "skin".to_string()
        } else if hi < 0.08 {
            "feet".to_string()
        } else if hi - lo < 0.08 {
            "band".to_string()
        } else if mid > 0.8 && lo > 0.65 {
            "hair".to_string()
        } else if mid > 0.75 {
            "head".to_string()
        } else if mid > 0.45 {
            "top".to_string()
        } else {
            "bottom".to_string()
        };
        let cnt = used.entry(base.clone()).or_insert(0);
        *cnt += 1;
        let name = if *cnt == 1 { base } else { format!("{base}_{cnt}") };
        let srgb = [l2s(r.lin[0]), l2s(r.lin[1]), l2s(r.lin[2])];
        lines.push(format!(
            "- {name}: {:.0}% of the surface, from {:.0}% to {:.0}% of the height, colour #{:02x}{:02x}{:02x}",
            100.0 * r.area / total,
            100.0 * lo,
            100.0 * hi,
            (srgb[0] * 255.0) as u8,
            (srgb[1] * 255.0) as u8,
            (srgb[2] * 255.0) as u8
        ));
        names.push(name);
    }
    // --- per-region shading picture for the tint version ---
    // texel labels: each textured triangle marks the texels its UV triangle covers
    let mut tex_label: HashMap<usize, Vec<u16>> = HashMap::new();
    for (&ii, t) in &images {
        tex_label.insert(ii, vec![u16::MAX; t.w * t.h]);
    }
    for (i, tr) in tris.iter().enumerate() {
        let p = &prims[tr.p];
        let (Some(uv), Some(ii)) = (&p.uv, img_of(p)) else { continue };
        let t = &images[&ii];
        let lab_ = tex_label.get_mut(&ii).unwrap();
        let pts: Vec<(f64, f64)> = tr.v.iter().map(|&v| (uv[2 * v as usize] as f64 * t.w as f64, uv[2 * v as usize + 1] as f64 * t.h as f64)).collect();
        let (x0, x1) = (pts.iter().map(|p| p.0).fold(f64::MAX, f64::min).floor() as isize - 1, pts.iter().map(|p| p.0).fold(f64::MIN, f64::max).ceil() as isize + 1);
        let (y0, y1) = (pts.iter().map(|p| p.1).fold(f64::MAX, f64::min).floor() as isize - 1, pts.iter().map(|p| p.1).fold(f64::MIN, f64::max).ceil() as isize + 1);
        if x1 - x0 > 64 || y1 - y0 > 64 {
            continue;
        }
        let ar = (pts[1].0 - pts[0].0) * (pts[2].1 - pts[0].1) - (pts[2].0 - pts[0].0) * (pts[1].1 - pts[0].1);
        for y in y0.max(0)..=y1.min(t.h as isize - 1) {
            for x in x0.max(0)..=x1.min(t.w as isize - 1) {
                let (px, py) = (x as f64 + 0.5, y as f64 + 0.5);
                let e = |a: (f64, f64), b: (f64, f64)| (b.0 - a.0) * (py - a.1) - (px - a.0) * (b.1 - a.1);
                let (e0, e1, e2) = (e(pts[0], pts[1]), e(pts[1], pts[2]), e(pts[2], pts[0]));
                let tol = 0.75 * ar.abs().sqrt().max(1.0);
                let inside = if ar >= 0.0 { e0 >= -tol && e1 >= -tol && e2 >= -tol } else { e0 <= tol && e1 <= tol && e2 <= tol };
                if inside {
                    lab_[y as usize * t.w + x as usize] = region[i] as u16;
                }
            }
        }
    }
    // per region: mean colour and a scale so the grey shading stays at or under white
    let mut stats = vec![(0.0f64, [0.0f64; 3], 0.0f64, Vec::<f64>::new()); nreg]; // (count, sum lin, sum lum, ratios)
    for (&ii, t) in &images {
        let lab_ = &tex_label[&ii];
        for k in 0..t.w * t.h {
            let r = lab_[k];
            if r == u16::MAX {
                continue;
            }
            let px = &t.rgba[4 * k..4 * k + 3];
            if px.iter().all(|&v| v >= 254) {
                continue; // the white spot untextured triangles point at
            }
            let c = [s2l(px[0] as f64 / 255.0), s2l(px[1] as f64 / 255.0), s2l(px[2] as f64 / 255.0)];
            let s = &mut stats[r as usize];
            s.0 += 1.0;
            for q in 0..3 {
                s.1[q] += c[q];
            }
            s.2 += lum(c);
            if k % 7 == 0 {
                s.3.push(lum(c));
            }
        }
    }
    // regions with no picture (vertex colours only): take the triangle colours
    let mut mean = vec![[0.0; 3]; nreg];
    let mut lmean = vec![0.0; nreg];
    let mut scale = vec![1.0; nreg];
    for r in 0..nreg {
        let s = &mut stats[r];
        if s.0 > 0.0 {
            mean[r] = [s.1[0] / s.0, s.1[1] / s.0, s.1[2] / s.0];
            lmean[r] = s.2 / s.0;
            s.3.sort_by(|a, b| a.total_cmp(b));
            let p99 = s.3.get((s.3.len() as f64 * 0.99) as usize).cloned().unwrap_or(lmean[r]);
            let mx = mean[r].iter().cloned().fold(0.0, f64::max).max(1e-6);
            scale[r] = (p99 / lmean[r].max(1e-6)).min(1.0 / mx).max(1.0);
        } else {
            mean[r] = regs[r].lin;
            lmean[r] = lum(regs[r].lin);
        }
    }
    let mut new_imgs: HashMap<usize, Vec<u8>> = HashMap::new();
    for (&ii, t) in &images {
        let lab_ = &tex_label[&ii];
        let mut rgb = vec![0u8; t.w * t.h * 3];
        for k in 0..t.w * t.h {
            let px = &t.rgba[4 * k..4 * k + 3];
            let r = lab_[k];
            let g = if r == u16::MAX || px.iter().all(|&v| v >= 254) {
                // texels no triangle covers keep their brightness; the white spot stays white
                if px.iter().all(|&v| v >= 254) { 1.0 } else { lum([s2l(px[0] as f64 / 255.0), s2l(px[1] as f64 / 255.0), s2l(px[2] as f64 / 255.0)]) }
            } else {
                let c = [s2l(px[0] as f64 / 255.0), s2l(px[1] as f64 / 255.0), s2l(px[2] as f64 / 255.0)];
                lum(c) / (lmean[r as usize].max(1e-6) * scale[r as usize])
            };
            let v = (l2s(g) * 255.0).round().clamp(0.0, 255.0) as u8;
            rgb[3 * k..3 * k + 3].copy_from_slice(&[v, v, v]);
        }
        new_imgs.insert(ii, crate::png::encode_rgb(t.w as u32, t.h as u32, &rgb));
    }
    // --- write both files ---
    let tint_path = {
        let stem = out.file_stem().and_then(|s| s.to_str()).unwrap_or("model_regions");
        out.with_file_name(format!("{stem}_tint.glb"))
    };
    let base_j = j.clone();
    let base_bin = bin.clone();
    for tint in [false, true] {
        let mut jj = base_j.clone();
        let mut bb = base_bin.clone();
        let push_view = |jj: &mut J, bb: &mut Vec<u8>, data: &[u8], target: Option<u64>| -> usize {
            while bb.len() % 4 != 0 {
                bb.push(0);
            }
            let off = bb.len();
            bb.extend_from_slice(data);
            let mut v = vec![("buffer".to_string(), J::Num(0.0)), ("byteOffset".to_string(), J::Num(off as f64)), ("byteLength".to_string(), J::Num(data.len() as f64))];
            if let Some(t) = target {
                v.push(("target".to_string(), J::Num(t as f64)));
            }
            let views = arr_mut(jj, "bufferViews");
            views.push(J::Obj(v));
            views.len() - 1
        };
        // the tint version's grey pictures replace the painted ones
        let mut new_image_index: HashMap<usize, usize> = HashMap::new();
        if tint {
            for (&ii, data) in &new_imgs {
                let bvi = push_view(&mut jj, &mut bb, data, None);
                let imgs = arr_mut(&mut jj, "images");
                imgs.push(J::Obj(vec![("bufferView".into(), J::Num(bvi as f64)), ("mimeType".into(), J::Str("image/png".into())), ("name".into(), J::Str("shading".into()))]));
                let new_img = imgs.len() - 1;
                let texs = arr_mut(&mut jj, "textures");
                let old_t = texs.iter().position(|t| t.get("source").and_then(|s| s.us()) == Some(ii));
                let mut tobj = vec![("source".to_string(), J::Num(new_img as f64))];
                if let Some(s) = old_t.and_then(|ot| texs[ot].get("sampler").cloned()) {
                    tobj.push(("sampler".into(), s));
                }
                texs.push(J::Obj(tobj));
                new_image_index.insert(ii, texs.len() - 1);
            }
        }
        // materials: one per (region, original material)
        let mut mat_for: HashMap<(usize, Option<usize>), usize> = HashMap::new();
        let orig_mats: Vec<J> = jj.get("materials").map_or(Vec::new(), |m| m.arr().to_vec());
        // primitives split by region; untextured ones in the tint version get grey vertex colours
        let mut new_prims: HashMap<(usize, usize), Vec<J>> = HashMap::new();
        for (pi, p) in prims.iter().enumerate() {
            let mut per: Vec<Vec<u32>> = vec![Vec::new(); nreg];
            for (i, t) in tris.iter().enumerate() {
                if t.p == pi {
                    per[region[i]].extend_from_slice(&t.v);
                }
            }
            // grey vertex colours (tint, untextured triangles of any primitive)
            let mut color_acc: Option<usize> = None;
            if tint {
                if let Some((cv, nc)) = &p.col {
                    let nv = cv.len() / nc;
                    let mut g: Vec<f32> = vec![1.0; nv * 4];
                    let mut set_ = vec![false; nv];
                    for (i, t) in tris.iter().enumerate() {
                        if t.p != pi {
                            continue;
                        }
                        let r = region[i];
                        for &v in &t.v {
                            let v = v as usize;
                            if set_[v] {
                                continue;
                            }
                            let c = [cv[v * nc] as f64, cv[v * nc + 1] as f64, cv[v * nc + 2] as f64];
                            if c.iter().all(|&x| x > 0.995) {
                                set_[v] = true; // textured spot: stays white, the picture does the work
                                continue;
                            }
                            let gg = (lum(c) / (lmean[r].max(1e-6) * scale[r])).min(1.0) as f32;
                            g[4 * v..4 * v + 4].copy_from_slice(&[gg, gg, gg, 1.0]);
                            set_[v] = true;
                        }
                    }
                    let bytes: Vec<u8> = g.iter().flat_map(|x| x.to_le_bytes()).collect();
                    let bvi = push_view(&mut jj, &mut bb, &bytes, Some(34962));
                    let accs = arr_mut(&mut jj, "accessors");
                    accs.push(J::Obj(vec![("bufferView".into(), J::Num(bvi as f64)), ("componentType".into(), J::Num(5126.0)), ("count".into(), J::Num(nv as f64)), ("type".into(), J::Str("VEC4".into()))]));
                    color_acc = Some(accs.len() - 1);
                }
            }
            let old = jj.get("meshes").unwrap().arr()[p.mesh].get("primitives").unwrap().arr()[p.prim].clone();
            let mut list = Vec::new();
            for r in 0..nreg {
                if per[r].is_empty() {
                    continue;
                }
                let bytes: Vec<u8> = per[r].iter().flat_map(|x| x.to_le_bytes()).collect();
                let bvi = push_view(&mut jj, &mut bb, &bytes, Some(34963));
                let cnt = per[r].len();
                let accs = arr_mut(&mut jj, "accessors");
                accs.push(J::Obj(vec![("bufferView".into(), J::Num(bvi as f64)), ("componentType".into(), J::Num(5125.0)), ("count".into(), J::Num(cnt as f64)), ("type".into(), J::Str("SCALAR".into()))]));
                let ai = accs.len() - 1;
                let key_ = (r, p.material);
                let mi = match mat_for.get(&key_) {
                    Some(&m) => m,
                    None => {
                        let mut m = p.material.and_then(|m| orig_mats.get(m).cloned()).unwrap_or(J::Obj(Vec::new()));
                        let suffix = if p.textured || !prims.iter().any(|q| q.textured) { String::new() } else { " (vertex colours)".into() };
                        set(&mut m, "name", J::Str(format!("{}{}", names[r], suffix)));
                        if tint {
                            let f = mean[r];
                            let s = scale[r];
                            let mut pbr = m.get("pbrMetallicRoughness").cloned().unwrap_or(J::Obj(Vec::new()));
                            set(&mut pbr, "baseColorFactor", J::Arr(vec![J::Num((f[0] * s).min(1.0)), J::Num((f[1] * s).min(1.0)), J::Num((f[2] * s).min(1.0)), J::Num(1.0)]));
                            if let Some(ti) = pbr.get("baseColorTexture").and_then(|t| t.get("index")).and_then(|x| x.us()) {
                                let src = jj.get("textures").and_then(|t| t.idx(ti)).and_then(|t| t.get("source")).and_then(|s| s.us());
                                if let Some(nt) = src.and_then(|s| new_image_index.get(&s)) {
                                    let mut bt = pbr.get("baseColorTexture").cloned().unwrap();
                                    set(&mut bt, "index", J::Num(*nt as f64));
                                    set(&mut pbr, "baseColorTexture", bt);
                                }
                            }
                            set(&mut m, "pbrMetallicRoughness", pbr);
                        }
                        let mats = arr_mut(&mut jj, "materials");
                        mats.push(m);
                        let idx = mats.len() - 1;
                        mat_for.insert(key_, idx);
                        idx
                    }
                };
                let mut np = old.clone();
                set(&mut np, "indices", J::Num(ai as f64));
                set(&mut np, "material", J::Num(mi as f64));
                if let Some(ca) = color_acc {
                    let mut at = np.get("attributes").cloned().unwrap();
                    set(&mut at, "COLOR_0", J::Num(ca as f64));
                    set(&mut np, "attributes", at);
                }
                list.push(np);
            }
            new_prims.insert((p.mesh, p.prim), list);
        }
        // replace each mesh's primitives
        let meshes = arr_mut(&mut jj, "meshes");
        for (mi, m) in meshes.iter_mut().enumerate() {
            let old: Vec<J> = m.get("primitives").map_or(Vec::new(), |p| p.arr().to_vec());
            let mut out_p = Vec::new();
            for (pi, p) in old.into_iter().enumerate() {
                match new_prims.remove(&(mi, pi)) {
                    Some(list) => out_p.extend(list),
                    None => out_p.push(p),
                }
            }
            set(m, "primitives", J::Arr(out_p));
        }
        // the old materials stay (unused ones are harmless); the buffer grows
        let bl = bb.len();
        if let Some(J::Arr(bufs)) = obj_mut(&mut jj).iter_mut().find(|(k, _)| k == "buffers").map(|(_, v)| v) {
            if let Some(b0) = bufs.get_mut(0) {
                set(b0, "byteLength", J::Num(bl as f64));
            }
        }
        write_glb(if tint { &tint_path } else { out }, &jj, &bb)?;
    }
    let _ = &mut bin;
    let _ = &mut j;
    Ok(format!(
        "{} regions found:\n{}\nwrote {} (painted colours, one material per region)\nwrote {} (each region's colour is its material's base colour over a grey shading picture: change that colour to recolour the part)",
        nreg,
        lines.join("\n"),
        out.display(),
        tint_path.display()
    ))
}

/// Sets the base colour of the materials whose names (before any bracket) are given:
/// `top=#1f4f9a`. For a `_tint.glb` from `regions`, that recolours the part.
pub fn recolour(model: &Path, out: &Path, pairs: &[(String, [f64; 3])]) -> Result<String, String> {
    let (mut j, bin) = read_glb(model)?;
    let mut done: Vec<String> = Vec::new();
    let mats = arr_mut(&mut j, "materials");
    for m in mats.iter_mut() {
        let name = m.get("name").and_then(|n| n.str()).unwrap_or("").split(" (").next().unwrap_or("").to_string();
        if let Some((_, c)) = pairs.iter().find(|(n, _)| *n == name) {
            let mut pbr = m.get("pbrMetallicRoughness").cloned().unwrap_or(J::Obj(Vec::new()));
            let lin = [s2l(c[0]), s2l(c[1]), s2l(c[2])];
            set(&mut pbr, "baseColorFactor", J::Arr(vec![J::Num(lin[0]), J::Num(lin[1]), J::Num(lin[2]), J::Num(1.0)]));
            set(m, "pbrMetallicRoughness", pbr);
            done.push(name);
        }
    }
    done.sort();
    done.dedup();
    let missing: Vec<&str> = pairs.iter().map(|p| p.0.as_str()).filter(|n| !done.iter().any(|d| d == n)).collect();
    if done.is_empty() {
        return Err(format!("no material called {} in {}", missing.join(" or "), model.display()));
    }
    write_glb(out, &j, &bin)?;
    let list = match done.len() {
        1 => done[0].clone(),
        k => format!("{} and {}", done[..k - 1].join(", "), done[k - 1]),
    };
    let mut msg = format!("recoloured {list}; wrote {}", out.display());
    if !missing.is_empty() {
        msg.push_str(&format!(" (no material called {})", missing.join(", ")));
    }
    if !model.to_string_lossy().contains("_tint") {
        msg.push_str("\nnote: on a file that isn't a _tint.glb the new colour multiplies the painted one");
    }
    Ok(msg)
}
