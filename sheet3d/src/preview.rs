//! Small software renderer for GLB files: textures, vertex colours, four views. CPU only.

use crate::img::Img;
use crate::json::{self, J};

pub struct Tri {
    pub p: [[f64; 3]; 3],
    pub c: [[f32; 3]; 3],
    pub uv: Option<[[f32; 2]; 3]>,
    pub tex: Option<usize>,
    /// smooth vertex normals, when the file has them (shaded like Blender's "smooth")
    pub n: Option<[[f64; 3]; 3]>,
}

pub struct Scene {
    pub tris: Vec<Tri>,
    pub textures: Vec<Img>,
}

fn mat_mul(a: &[f64; 16], b: &[f64; 16]) -> [f64; 16] {
    let mut o = [0.0; 16];
    for c in 0..4 {
        for r in 0..4 {
            o[c * 4 + r] = (0..4).map(|k| a[k * 4 + r] * b[c * 4 + k]).sum();
        }
    }
    o
}

fn node_matrix(n: &J) -> [f64; 16] {
    if let Some(m) = n.get("matrix") {
        let mut o = [0.0; 16];
        for i in 0..16 {
            o[i] = m.idx(i).and_then(|v| v.num()).unwrap_or(0.0);
        }
        return o;
    }
    let t = n.get("translation").map(|a| [0, 1, 2].map(|i| a.idx(i).and_then(J::num).unwrap_or(0.0))).unwrap_or([0.0; 3]);
    let s = n.get("scale").map(|a| [0, 1, 2].map(|i| a.idx(i).and_then(J::num).unwrap_or(1.0))).unwrap_or([1.0; 3]);
    let q = n.get("rotation").map(|a| [0, 1, 2, 3].map(|i| a.idx(i).and_then(J::num).unwrap_or(0.0))).unwrap_or([0.0, 0.0, 0.0, 1.0]);
    let (x, y, z, w) = (q[0], q[1], q[2], q[3]);
    let r = [
        1.0 - 2.0 * (y * y + z * z),
        2.0 * (x * y + z * w),
        2.0 * (x * z - y * w),
        2.0 * (x * y - z * w),
        1.0 - 2.0 * (x * x + z * z),
        2.0 * (y * z + x * w),
        2.0 * (x * z + y * w),
        2.0 * (y * z - x * w),
        1.0 - 2.0 * (x * x + y * y),
    ];
    [
        r[0] * s[0], r[1] * s[0], r[2] * s[0], 0.0,
        r[3] * s[1], r[4] * s[1], r[5] * s[1], 0.0,
        r[6] * s[2], r[7] * s[2], r[8] * s[2], 0.0,
        t[0], t[1], t[2], 1.0,
    ]
}

struct Glb<'a> {
    j: J,
    bin: &'a [u8],
}

impl<'a> Glb<'a> {
    fn view(&self, bv: usize) -> Option<&'a [u8]> {
        let v = self.j.get("bufferViews")?.idx(bv)?;
        let off = v.get("byteOffset").and_then(J::us).unwrap_or(0);
        let len = v.get("byteLength")?.us()?;
        self.bin.get(off..off + len)
    }
    /// Accessor as rows of f64 (normalized integers mapped to 0..1).
    fn accessor(&self, ai: usize) -> Option<Vec<Vec<f64>>> {
        let a = self.j.get("accessors")?.idx(ai)?;
        let count = a.get("count")?.us()?;
        let ncomp = match a.get("type")?.str()? {
            "SCALAR" => 1,
            "VEC2" => 2,
            "VEC3" => 3,
            "VEC4" => 4,
            _ => return None,
        };
        let ct = a.get("componentType")?.us()?;
        let csize = match ct {
            5120 | 5121 => 1,
            5122 | 5123 => 2,
            _ => 4,
        };
        let norm = matches!(a.get("normalized"), Some(J::Bool(true)));
        let bvi = a.get("bufferView")?.us()?;
        let bv = self.j.get("bufferViews")?.idx(bvi)?;
        let stride = bv.get("byteStride").and_then(J::us).unwrap_or(ncomp * csize);
        let data = self.view(bvi)?;
        let off = a.get("byteOffset").and_then(J::us).unwrap_or(0);
        let mut out = Vec::with_capacity(count);
        for i in 0..count {
            let mut row = Vec::with_capacity(ncomp);
            for c in 0..ncomp {
                let p = off + i * stride + c * csize;
                let b = data.get(p..p + csize)?;
                let v = match ct {
                    5121 => {
                        let x = b[0] as f64;
                        if norm { x / 255.0 } else { x }
                    }
                    5123 => {
                        let x = u16::from_le_bytes([b[0], b[1]]) as f64;
                        if norm { x / 65535.0 } else { x }
                    }
                    5125 => u32::from_le_bytes([b[0], b[1], b[2], b[3]]) as f64,
                    5126 => f32::from_le_bytes([b[0], b[1], b[2], b[3]]) as f64,
                    _ => 0.0,
                };
                row.push(v);
            }
            out.push(row);
        }
        Some(out)
    }
}

pub fn load_glb(path: &std::path::Path) -> Result<Scene, String> {
    let data = std::fs::read(path).map_err(|e| e.to_string())?;
    if data.len() < 20 || &data[0..4] != b"glTF" {
        return Err("not a GLB file".into());
    }
    let jlen = u32::from_le_bytes(data[12..16].try_into().unwrap()) as usize;
    let jtxt = std::str::from_utf8(&data[20..20 + jlen]).map_err(|_| "bad GLB JSON")?;
    let j = json::parse(jtxt)?;
    let bstart = 20 + jlen;
    let bin: &[u8] = if data.len() >= bstart + 8 { &data[bstart + 8..] } else { &[] };
    let g = Glb { j, bin };
    // Textures.
    let mut textures = Vec::new();
    let mut tex_index = Vec::new();
    for t in g.j.get("textures").map(J::arr).unwrap_or(&[]) {
        let img = t
            .get("source")
            .and_then(J::us)
            .and_then(|s| g.j.get("images")?.idx(s))
            .and_then(|im| im.get("bufferView")?.us())
            .and_then(|bv| g.view(bv))
            .and_then(|bytes| Img::load_png_bytes(bytes).ok())
            .map(|(i, _)| i);
        match img {
            Some(i) => {
                tex_index.push(Some(textures.len()));
                textures.push(i);
            }
            None => tex_index.push(None),
        }
    }
    let mut tris = Vec::new();
    let nodes = g.j.get("nodes").map(J::arr).unwrap_or(&[]).to_vec();
    let roots: Vec<usize> = g
        .j
        .get("scenes")
        .and_then(|s| s.idx(g.j.get("scene").and_then(J::us).unwrap_or(0)))
        .and_then(|s| s.get("nodes"))
        .map(|n| n.arr().iter().filter_map(J::us).collect())
        .unwrap_or_else(|| (0..nodes.len()).collect());
    let ident = [1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0];
    let mut stack: Vec<(usize, [f64; 16])> = roots.iter().map(|&r| (r, ident)).collect();
    while let Some((ni, parent)) = stack.pop() {
        let Some(n) = nodes.get(ni) else { continue };
        let m = mat_mul(&parent, &node_matrix(n));
        for c in n.get("children").map(J::arr).unwrap_or(&[]) {
            if let Some(c) = c.us() {
                stack.push((c, m));
            }
        }
        let Some(mi) = n.get("mesh").and_then(J::us) else { continue };
        let Some(mesh) = g.j.get("meshes").and_then(|ms| ms.idx(mi)) else { continue };
        for prim in mesh.get("primitives").map(J::arr).unwrap_or(&[]) {
            let attr = match prim.get("attributes") {
                Some(a) => a,
                None => continue,
            };
            let Some(pos) = attr.get("POSITION").and_then(J::us).and_then(|a| g.accessor(a)) else { continue };
            let col = attr.get("COLOR_0").and_then(J::us).and_then(|a| g.accessor(a));
            let uv = attr.get("TEXCOORD_0").and_then(J::us).and_then(|a| g.accessor(a));
            let nrm = attr.get("NORMAL").and_then(J::us).and_then(|a| g.accessor(a));
            let idx: Vec<usize> = match prim.get("indices").and_then(J::us).and_then(|a| g.accessor(a)) {
                Some(v) => v.iter().map(|r| r[0] as usize).collect(),
                None => (0..pos.len()).collect(),
            };
            let mat = prim.get("material").and_then(J::us).and_then(|m| g.j.get("materials")?.idx(m));
            let pbr = mat.and_then(|m| m.get("pbrMetallicRoughness"));
            let base = pbr
                .and_then(|p| p.get("baseColorFactor"))
                .map(|a| [0, 1, 2].map(|i| a.idx(i).and_then(J::num).unwrap_or(1.0) as f32))
                .unwrap_or([0.8, 0.8, 0.8]);
            let tex = pbr
                .and_then(|p| p.get("baseColorTexture"))
                .and_then(|t| t.get("index"))
                .and_then(J::us)
                .and_then(|t| tex_index.get(t).copied().flatten());
            let lin2srgb = |x: f64| -> f32 {
                let x = x.clamp(0.0, 1.0);
                (if x <= 0.0031308 { 12.92 * x } else { 1.055 * x.powf(1.0 / 2.4) - 0.055 }) as f32
            };
            let xf = |p: &Vec<f64>| -> [f64; 3] {
                [
                    m[0] * p[0] + m[4] * p[1] + m[8] * p[2] + m[12],
                    m[1] * p[0] + m[5] * p[1] + m[9] * p[2] + m[13],
                    m[2] * p[0] + m[6] * p[1] + m[10] * p[2] + m[14],
                ]
            };
            for t in idx.chunks(3) {
                if t.len() < 3 {
                    break;
                }
                let p = [xf(&pos[t[0]]), xf(&pos[t[1]]), xf(&pos[t[2]])];
                let c = [0, 1, 2].map(|k| {
                    let vc = col.as_ref().and_then(|cc| cc.get(t[k])).map(|r| [lin2srgb(r[0]), lin2srgb(r[1]), lin2srgb(r[2])]).unwrap_or([1.0; 3]);
                    // the factor is linear like the vertex colours: shown in sRGB too
                    [vc[0] * lin2srgb(base[0] as f64), vc[1] * lin2srgb(base[1] as f64), vc[2] * lin2srgb(base[2] as f64)]
                });
                let uvt = match (&uv, tex) {
                    (Some(u), Some(_)) => Some([0, 1, 2].map(|k| [u[t[k]][0] as f32, u[t[k]][1] as f32])),
                    _ => None,
                };
                let xn = |q: &Vec<f64>| -> [f64; 3] {
                    let unit = |v: [f64; 3]| {
                        let l = (v[0] * v[0] + v[1] * v[1] + v[2] * v[2]).sqrt().max(1e-12);
                        [v[0] / l, v[1] / l, v[2] / l]
                    };
                    unit([
                        m[0] * q[0] + m[4] * q[1] + m[8] * q[2],
                        m[1] * q[0] + m[5] * q[1] + m[9] * q[2],
                        m[2] * q[0] + m[6] * q[1] + m[10] * q[2],
                    ])
                };
                let n = nrm.as_ref().and_then(|nn| Some([xn(nn.get(t[0])?), xn(nn.get(t[1])?), xn(nn.get(t[2])?)]));
                tris.push(Tri { p, c, uv: uvt, tex, n });
            }
        }
    }
    if tris.is_empty() {
        return Err("no triangles in the GLB".into());
    }
    Ok(Scene { tris, textures })
}

fn sample_tex(t: &Img, u: f32, v: f32) -> [f32; 3] {
    let x = (u.clamp(0.0, 1.0) * t.w as f32).min(t.w as f32 - 1.0) as usize;
    let y = (v.clamp(0.0, 1.0) * t.h as f32).min(t.h as f32 - 1.0) as usize;
    let p = t.get(x, y);
    [p[0] as f32 / 255.0, p[1] as f32 / 255.0, p[2] as f32 / 255.0]
}

/// Orthographic render, camera looking along -dir with the given up vector (glTF space: Y up).
fn render_view(s: &Scene, dir: [f64; 3], up: [f64; 3], w: usize, h: usize) -> Img {
    let norm = |v: [f64; 3]| {
        let l = (v[0] * v[0] + v[1] * v[1] + v[2] * v[2]).sqrt().max(1e-12);
        [v[0] / l, v[1] / l, v[2] / l]
    };
    let cross = |a: [f64; 3], b: [f64; 3]| [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
    let dot = |a: [f64; 3], b: [f64; 3]| a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
    let d = norm(dir);
    let r = norm(cross(up, d));
    let u = cross(d, r);
    // Frame the bounding box.
    let (mut lo, mut hi) = ([f64::MAX; 2], [f64::MIN; 2]);
    for t in &s.tris {
        for p in &t.p {
            let a = [dot(*p, r), dot(*p, u)];
            for k in 0..2 {
                lo[k] = lo[k].min(a[k]);
                hi[k] = hi[k].max(a[k]);
            }
        }
    }
    let span = ((hi[0] - lo[0]) / w as f64).max((hi[1] - lo[1]) / h as f64) * 1.12;
    let cx = 0.5 * (lo[0] + hi[0]);
    let cy = 0.5 * (lo[1] + hi[1]);
    let mut img = Img::new(w, h, [236, 238, 242]);
    let mut zb = vec![f64::MIN; w * h];
    let light = norm([d[0] + 0.3 * u[0] - 0.3 * r[0], d[1] + 0.3 * u[1] - 0.3 * r[1], d[2] + 0.3 * u[2] - 0.3 * r[2]]);
    for t in &s.tris {
        let sp: Vec<[f64; 3]> = t
            .p
            .iter()
            .map(|p| [(dot(*p, r) - cx) / span + w as f64 / 2.0, h as f64 / 2.0 - (dot(*p, u) - cy) / span, dot(*p, d)])
            .collect();
        let n = norm(cross([t.p[1][0] - t.p[0][0], t.p[1][1] - t.p[0][1], t.p[1][2] - t.p[0][2]], [t.p[2][0] - t.p[0][0], t.p[2][1] - t.p[0][1], t.p[2][2] - t.p[0][2]]));
        let lam = dot(n, light).abs() as f32;
        let shade = 0.35 + 0.65 * lam;
        let area = (sp[1][0] - sp[0][0]) * (sp[2][1] - sp[0][1]) - (sp[2][0] - sp[0][0]) * (sp[1][1] - sp[0][1]);
        if area.abs() < 1e-12 {
            continue;
        }
        let x0 = sp.iter().map(|p| p[0]).fold(f64::MAX, f64::min).floor().max(0.0) as usize;
        let x1 = (sp.iter().map(|p| p[0]).fold(f64::MIN, f64::max).ceil() as usize).min(w - 1);
        let y0 = sp.iter().map(|p| p[1]).fold(f64::MAX, f64::min).floor().max(0.0) as usize;
        let y1 = (sp.iter().map(|p| p[1]).fold(f64::MIN, f64::max).ceil() as usize).min(h - 1);
        for y in y0..=y1 {
            for x in x0..=x1 {
                let (px, py) = (x as f64 + 0.5, y as f64 + 0.5);
                let w0 = ((sp[1][0] - px) * (sp[2][1] - py) - (sp[2][0] - px) * (sp[1][1] - py)) / area;
                let w1 = ((sp[2][0] - px) * (sp[0][1] - py) - (sp[0][0] - px) * (sp[2][1] - py)) / area;
                let w2 = 1.0 - w0 - w1;
                if w0 < -1e-9 || w1 < -1e-9 || w2 < -1e-9 {
                    continue;
                }
                let z = w0 * sp[0][2] + w1 * sp[1][2] + w2 * sp[2][2];
                let k = y * w + x;
                if z <= zb[k] {
                    continue;
                }
                zb[k] = z;
                let (a, b, c) = (w0 as f32, w1 as f32, w2 as f32);
                let mut col = [0.0f32; 3];
                for i in 0..3 {
                    col[i] = a * t.c[0][i] + b * t.c[1][i] + c * t.c[2][i];
                }
                if let (Some(uv), Some(ti)) = (t.uv, t.tex) {
                    let uu = a * uv[0][0] + b * uv[1][0] + c * uv[2][0];
                    let vv = a * uv[0][1] + b * uv[1][1] + c * uv[2][1];
                    let tc = sample_tex(&s.textures[ti], uu, vv);
                    for i in 0..3 {
                        col[i] *= tc[i];
                    }
                }
                let shade = match &t.n {
                    Some(vn) => {
                        let nn = norm([0, 1, 2].map(|i| w0 * vn[0][i] + w1 * vn[1][i] + w2 * vn[2][i]));
                        (0.35 + 0.65 * dot(nn, light).abs()) as f32
                    }
                    None => shade,
                };
                img.px[k] = [0, 1, 2].map(|i| ((col[i] * shade).clamp(0.0, 1.0) * 255.0) as u8);
            }
        }
    }
    img
}

/// Four views in one picture: front, left side, top, three-quarter. glTF is Y up; the model front is +X.
pub fn render_scene(s: &Scene, w: usize, h: usize) -> Img {
    let (tw, th) = (w / 2, h / 2);
    let views = [
        ([1.0, 0.0, 0.0], [0.0, 1.0, 0.0]),
        ([0.0, 0.0, -1.0], [0.0, 1.0, 0.0]),
        ([0.0, 1.0, 0.0], [0.0, 0.0, -1.0]),
        ([1.0, 0.7, -0.9], [0.0, 1.0, 0.0]),
    ];
    let mut out = Img::new(w, h, [255; 3]);
    for (k, (d, u)) in views.iter().enumerate() {
        let v = render_view(s, *d, *u, tw - 4, th - 4);
        out.blit(&v, (k % 2) * tw + 2, (k / 2) * th + 2);
    }
    out
}

pub fn render_glb(path: &std::path::Path, w: usize, h: usize) -> Result<Img, String> {
    Ok(render_scene(&load_glb(path)?, w, h))
}
