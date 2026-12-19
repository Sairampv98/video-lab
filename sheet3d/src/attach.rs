//! Put a separately built prop (a hat, a sword) into a character's GLB, fixed to one of its bones.
//! The prop becomes a child of that bone's node, so it follows the bone rigidly in Blender, Godot
//! and any other glTF viewer, and it stays its own object: it can be moved to another bone later
//! (a hat taken off into the hand).

use crate::json::{self, J};
use std::path::Path;

pub(crate) fn read_glb(path: &Path) -> Result<(J, Vec<u8>), String> {
    let b = std::fs::read(path).map_err(|e| format!("{}: {e}", path.display()))?;
    if b.len() < 20 || &b[0..4] != b"glTF" {
        return Err(format!("{}: not a .glb file", path.display()));
    }
    let jl = u32::from_le_bytes(b[12..16].try_into().unwrap()) as usize;
    let j = json::parse(std::str::from_utf8(&b[20..20 + jl]).map_err(|e| e.to_string())?)?;
    let mut bin = Vec::new();
    let rest = &b[20 + jl..];
    if rest.len() >= 8 {
        let bl = u32::from_le_bytes(rest[0..4].try_into().unwrap()) as usize;
        bin = rest[8..8 + bl].to_vec();
    }
    Ok((j, bin))
}

fn write_json(j: &J, out: &mut String) {
    match j {
        J::Null => out.push_str("null"),
        J::Bool(b) => out.push_str(if *b { "true" } else { "false" }),
        J::Num(n) => {
            if n.fract() == 0.0 && n.abs() < 1e15 {
                out.push_str(&format!("{}", *n as i64));
            } else {
                out.push_str(&format!("{n}"));
            }
        }
        J::Str(s) => {
            out.push('"');
            for c in s.chars() {
                match c {
                    '"' => out.push_str("\\\""),
                    '\\' => out.push_str("\\\\"),
                    '\n' => out.push_str("\\n"),
                    c if (c as u32) < 0x20 => out.push_str(&format!("\\u{:04x}", c as u32)),
                    c => out.push(c),
                }
            }
            out.push('"');
        }
        J::Arr(v) => {
            out.push('[');
            for (i, x) in v.iter().enumerate() {
                if i > 0 {
                    out.push(',');
                }
                write_json(x, out);
            }
            out.push(']');
        }
        J::Obj(v) => {
            out.push('{');
            for (i, (k, x)) in v.iter().enumerate() {
                if i > 0 {
                    out.push(',');
                }
                write_json(&J::Str(k.clone()), out);
                out.push(':');
                write_json(x, out);
            }
            out.push('}');
        }
    }
}

pub(crate) fn write_glb(path: &Path, j: &J, bin: &[u8]) -> Result<(), String> {
    let mut js = String::new();
    write_json(j, &mut js);
    while js.len() % 4 != 0 {
        js.push(' ');
    }
    let mut b = bin.to_vec();
    while b.len() % 4 != 0 {
        b.push(0);
    }
    let total = 12 + 8 + js.len() + 8 + b.len();
    let mut out = Vec::with_capacity(total);
    out.extend_from_slice(b"glTF");
    out.extend_from_slice(&2u32.to_le_bytes());
    out.extend_from_slice(&(total as u32).to_le_bytes());
    out.extend_from_slice(&(js.len() as u32).to_le_bytes());
    out.extend_from_slice(b"JSON");
    out.extend_from_slice(js.as_bytes());
    out.extend_from_slice(&(b.len() as u32).to_le_bytes());
    out.extend_from_slice(b"BIN\0");
    out.extend_from_slice(&b);
    std::fs::write(path, out).map_err(|e| format!("{}: {e}", path.display()))
}

// --- small helpers on the JSON tree ---
pub(crate) fn obj_mut<'a>(j: &'a mut J) -> &'a mut Vec<(String, J)> {
    match j {
        J::Obj(v) => v,
        _ => panic!("not an object"),
    }
}
pub(crate) fn arr_mut<'a>(j: &'a mut J, k: &str) -> &'a mut Vec<J> {
    let o = obj_mut(j);
    if !o.iter().any(|(a, _)| a == k) {
        o.push((k.to_string(), J::Arr(Vec::new())));
    }
    match &mut o.iter_mut().find(|(a, _)| a == k).unwrap().1 {
        J::Arr(v) => v,
        _ => panic!("{k} is not a list"),
    }
}
pub(crate) fn set(j: &mut J, k: &str, v: J) {
    let o = obj_mut(j);
    match o.iter_mut().find(|(a, _)| a == k) {
        Some(e) => e.1 = v,
        None => o.push((k.to_string(), v)),
    }
}
fn remove(j: &mut J, k: &str) {
    obj_mut(j).retain(|(a, _)| a != k);
}
/// Add `off` to the index stored at key `k`, if present.
fn shift(j: &mut J, k: &str, off: usize) {
    if let Some(n) = j.get(k).and_then(|v| v.us()) {
        set(j, k, J::Num((n + off) as f64));
    }
}
fn len(j: &J, k: &str) -> usize {
    j.get(k).map_or(0, |v| v.arr().len())
}

// --- 4x4 matrices (column-major, as glTF) ---
type M = [f64; 16];
fn ident() -> M {
    let mut m = [0.0; 16];
    m[0] = 1.0;
    m[5] = 1.0;
    m[10] = 1.0;
    m[15] = 1.0;
    m
}
fn mul(a: &M, b: &M) -> M {
    let mut r = [0.0; 16];
    for c in 0..4 {
        for rr in 0..4 {
            r[c * 4 + rr] = (0..4).map(|k| a[k * 4 + rr] * b[c * 4 + k]).sum();
        }
    }
    r
}
fn node_matrix(n: &J) -> M {
    if let Some(m) = n.get("matrix") {
        let v: Vec<f64> = m.arr().iter().filter_map(|x| x.num()).collect();
        if v.len() == 16 {
            return v.try_into().unwrap();
        }
    }
    let t: Vec<f64> = n.get("translation").map_or(vec![0.0; 3], |a| a.arr().iter().filter_map(|x| x.num()).collect());
    let q: Vec<f64> = n.get("rotation").map_or(vec![0.0, 0.0, 0.0, 1.0], |a| a.arr().iter().filter_map(|x| x.num()).collect());
    let s: Vec<f64> = n.get("scale").map_or(vec![1.0; 3], |a| a.arr().iter().filter_map(|x| x.num()).collect());
    let (x, y, z, w) = (q[0], q[1], q[2], q[3]);
    let r = [
        1.0 - 2.0 * (y * y + z * z), 2.0 * (x * y + z * w), 2.0 * (x * z - y * w),
        2.0 * (x * y - z * w), 1.0 - 2.0 * (x * x + z * z), 2.0 * (y * z + x * w),
        2.0 * (x * z + y * w), 2.0 * (y * z - x * w), 1.0 - 2.0 * (x * x + y * y),
    ];
    let mut m = ident();
    for c in 0..3 {
        for rr in 0..3 {
            m[c * 4 + rr] = r[c * 3 + rr] * s[c];
        }
    }
    m[12] = t[0];
    m[13] = t[1];
    m[14] = t[2];
    m
}
/// Inverse of a rigid (rotation + uniform scale + translation) matrix.
fn inv_rigid(m: &M) -> M {
    let s2 = m[0] * m[0] + m[1] * m[1] + m[2] * m[2];
    let mut r = ident();
    for c in 0..3 {
        for rr in 0..3 {
            r[c * 4 + rr] = m[rr * 4 + c] / s2;
        }
    }
    let t = [m[12], m[13], m[14]];
    for rr in 0..3 {
        r[12 + rr] = -(0..3).map(|k| r[k * 4 + rr] * t[k]).sum::<f64>();
    }
    r
}
fn world_matrix(j: &J, node: usize) -> M {
    let nodes = j.get("nodes").map_or(&[][..], |n| n.arr());
    let parent = |i: usize| nodes.iter().position(|n| n.get("children").map_or(false, |c| c.arr().iter().any(|x| x.us() == Some(i))));
    let mut chain = vec![node];
    while let Some(p) = parent(*chain.last().unwrap()) {
        chain.push(p);
    }
    let mut m = ident();
    for &i in chain.iter().rev() {
        m = mul(&m, &node_matrix(&nodes[i]));
    }
    m
}

/// Every vertex position of a GLB (in its own file frame, meshes' node transforms applied).
fn positions(j: &J, bin: &[u8], only_mesh: Option<usize>) -> Vec<[f64; 3]> {
    let mut out = Vec::new();
    let nodes = j.get("nodes").map_or(&[][..], |n| n.arr());
    for (ni, n) in nodes.iter().enumerate() {
        let Some(mi) = n.get("mesh").and_then(|m| m.us()) else { continue };
        if only_mesh.map_or(false, |o| o != mi) {
            continue;
        }
        // skinned meshes are placed by their bones' bind pose, which is the identity here
        let m = if n.get("skin").is_some() { ident() } else { world_matrix(j, ni) };
        let Some(mesh) = j.get("meshes").and_then(|ms| ms.idx(mi)) else { continue };
        for p in mesh.get("primitives").map_or(&[][..], |p| p.arr()) {
            let Some(ai) = p.get("attributes").and_then(|a| a.get("POSITION")).and_then(|a| a.us()) else { continue };
            let a = &j.get("accessors").unwrap().arr()[ai];
            let bv = &j.get("bufferViews").unwrap().arr()[a.get("bufferView").and_then(|x| x.us()).unwrap_or(0)];
            let off = bv.get("byteOffset").and_then(|x| x.us()).unwrap_or(0) + a.get("byteOffset").and_then(|x| x.us()).unwrap_or(0);
            let stride = bv.get("byteStride").and_then(|x| x.us()).unwrap_or(12);
            let count = a.get("count").and_then(|x| x.us()).unwrap_or(0);
            for k in 0..count {
                let o = off + k * stride;
                let f = |i: usize| f32::from_le_bytes(bin[o + 4 * i..o + 4 * i + 4].try_into().unwrap()) as f64;
                let (x, y, z) = (f(0), f(1), f(2));
                out.push([m[0] * x + m[4] * y + m[8] * z + m[12], m[1] * x + m[5] * y + m[9] * z + m[13], m[2] * x + m[6] * y + m[10] * z + m[14]]);
            }
        }
    }
    out
}

/// Where a hat sits: the crown's width a quarter of the way up the hat is matched to the head's
/// width, as high on the head as the head is that wide. In glTF's frame (Y up). Returns the world
/// position for the prop's bottom centre.
fn hat_place(body: &[[f64; 3]], prop: &[[f64; 3]]) -> Option<[f64; 3]> {
    let top = body.iter().map(|p| p[1]).fold(f64::MIN, f64::max);
    let bot = body.iter().map(|p| p[1]).fold(f64::MAX, f64::min);
    let h = top - bot;
    let (plo, phi) = (prop.iter().map(|p| p[1]).fold(f64::MAX, f64::min), prop.iter().map(|p| p[1]).fold(f64::MIN, f64::max));
    let ph = phi - plo;
    let band = |pts: &[[f64; 3]], y: f64, dy: f64| -> Option<(f64, f64, f64)> {
        let s: Vec<&[f64; 3]> = pts.iter().filter(|p| (p[1] - y).abs() < dy).collect();
        if s.len() < 8 {
            return None;
        }
        let (x0, x1) = (s.iter().map(|p| p[0]).fold(f64::MAX, f64::min), s.iter().map(|p| p[0]).fold(f64::MIN, f64::max));
        let (z0, z1) = (s.iter().map(|p| p[2]).fold(f64::MAX, f64::min), s.iter().map(|p| p[2]).fold(f64::MIN, f64::max));
        Some(((x0 + x1) / 2.0, (z0 + z1) / 2.0, (z1 - z0).max(x1 - x0)))
    };
    // the prop's width a quarter of the way up; a low-poly prop (a plain band) may have no vertex near there, so fall back
    // to the width of its whole lower half
    let crown = match band(prop, plo + 0.25 * ph, 0.03 * ph) {
        Some((_, _, w)) => w,
        None => band(prop, plo + 0.25 * ph, 0.26 * ph)?.2,
    };
    // walk down from the top of the head in 2 mm steps, at most 20% of the height
    let mut y = top - 0.002 * h;
    while y > top - 0.2 * h {
        if let Some((cx, cz, w)) = band(body, y, 0.004 * h) {
            if w >= 0.95 * crown {
                return Some([cx, y - 0.25 * ph, cz]);
            }
        }
        y -= 0.002 * h;
    }
    let (cx, cz, _) = band(body, top - 0.1 * h, 0.01 * h)?;
    Some([cx, top - 0.12 * h, cz])
}

pub struct AttachOpts {
    pub bone: String,
    /// metres in the model's frame (+X front, +Y left, Z up), added to the automatic place
    pub offset: [f64; 3],
    /// place the prop's bottom centre exactly here (model frame), instead of the automatic place
    pub at: Option<[f64; 3]>,
}

pub fn attach(model: &Path, prop: &Path, out: &Path, o: &AttachOpts) -> Result<String, String> {
    let (mut j, mut bin) = read_glb(model)?;
    let (pj, pbin) = read_glb(prop)?;
    let nodes_n = len(&j, "nodes");
    let bone = (0..nodes_n)
        .find(|&i| j.get("nodes").unwrap().arr()[i].get("name").and_then(|n| n.str()) == Some(o.bone.as_str()))
        .ok_or_else(|| {
            let names: Vec<String> = j.get("skins").and_then(|s| s.idx(0)).and_then(|s| s.get("joints")).map_or(vec![], |js| {
                js.arr().iter().filter_map(|x| x.us()).filter_map(|i| j.get("nodes").unwrap().arr()[i].get("name").and_then(|n| n.str()).map(String::from)).collect()
            });
            format!("no bone named '{}' in {}; bones: {}", o.bone, model.display(), names.join(", "))
        })?;
    // where it goes (glTF frame: x = model x, y = model z, z = -model y)
    let to_gl = |p: [f64; 3]| [p[0], p[2], -p[1]];
    let body_pts = positions(&j, &bin, None);
    let prop_pts = positions(&pj, &pbin, None);
    if prop_pts.is_empty() {
        return Err(format!("{}: no mesh in it", prop.display()));
    }
    let pmin = [0, 1, 2].map(|k| prop_pts.iter().map(|p| p[k]).fold(f64::MAX, f64::min));
    let pmax = [0, 1, 2].map(|k| prop_pts.iter().map(|p| p[k]).fold(f64::MIN, f64::max));
    let pbot = [(pmin[0] + pmax[0]) / 2.0, pmin[1], (pmin[2] + pmax[2]) / 2.0];
    let place = match o.at {
        Some(a) => to_gl(a),
        None if o.bone.starts_with("head") => hat_place(&body_pts, &prop_pts).ok_or("couldn't find the head's shape to place the prop on")?,
        // other bones: the prop's middle at the bone's own position
        None => {
            let m = world_matrix(&j, bone);
            [m[12], m[13] + (pbot[1] - (pmin[1] + pmax[1]) / 2.0), m[14]]
        }
    };
    let off = to_gl(o.offset);
    let place = [place[0] + off[0], place[1] + off[1], place[2] + off[2]];
    // world transform of the prop root: translate so its bottom centre lands on `place`
    let mut world = ident();
    world[12] = place[0] - pbot[0];
    world[13] = place[1] - pbot[1];
    world[14] = place[2] - pbot[2];
    let local = mul(&inv_rigid(&world_matrix(&j, bone)), &world);

    // append the prop's binary data and every list, with indices moved past the model's own
    let boff = (bin.len() + 3) / 4 * 4;
    bin.resize(boff, 0);
    bin.extend_from_slice(&pbin);
    let (bv0, acc0, mesh0, mat0, tex0, img0, smp0) =
        (len(&j, "bufferViews"), len(&j, "accessors"), len(&j, "meshes"), len(&j, "materials"), len(&j, "textures"), len(&j, "images"), len(&j, "samplers"));
    for mut bv in pj.get("bufferViews").map_or(vec![], |v| v.arr().to_vec()) {
        let o2 = bv.get("byteOffset").and_then(|x| x.us()).unwrap_or(0);
        set(&mut bv, "byteOffset", J::Num((o2 + boff) as f64));
        set(&mut bv, "buffer", J::Num(0.0));
        arr_mut(&mut j, "bufferViews").push(bv);
    }
    for mut a in pj.get("accessors").map_or(vec![], |v| v.arr().to_vec()) {
        shift(&mut a, "bufferView", bv0);
        arr_mut(&mut j, "accessors").push(a);
    }
    for mut im in pj.get("images").map_or(vec![], |v| v.arr().to_vec()) {
        shift(&mut im, "bufferView", bv0);
        arr_mut(&mut j, "images").push(im);
    }
    for s in pj.get("samplers").map_or(vec![], |v| v.arr().to_vec()) {
        arr_mut(&mut j, "samplers").push(s);
    }
    for mut t in pj.get("textures").map_or(vec![], |v| v.arr().to_vec()) {
        shift(&mut t, "source", img0);
        shift(&mut t, "sampler", smp0);
        arr_mut(&mut j, "textures").push(t);
    }
    for mut m in pj.get("materials").map_or(vec![], |v| v.arr().to_vec()) {
        if let Some(mut pbr) = m.get("pbrMetallicRoughness").cloned() {
            for k in ["baseColorTexture", "metallicRoughnessTexture"] {
                if let Some(mut t) = pbr.get(k).cloned() {
                    shift(&mut t, "index", tex0);
                    set(&mut pbr, k, t);
                }
            }
            set(&mut m, "pbrMetallicRoughness", pbr);
        }
        for k in ["normalTexture", "occlusionTexture", "emissiveTexture"] {
            if let Some(mut t) = m.get(k).cloned() {
                shift(&mut t, "index", tex0);
                set(&mut m, k, t);
            }
        }
        arr_mut(&mut j, "materials").push(m);
    }
    for mut me in pj.get("meshes").map_or(vec![], |v| v.arr().to_vec()) {
        let mut prims = Vec::new();
        for mut p in me.get("primitives").map_or(vec![], |v| v.arr().to_vec()) {
            if let Some(mut at) = p.get("attributes").cloned() {
                // a prop rides one bone rigidly: drop any skin data it came with
                remove(&mut at, "JOINTS_0");
                remove(&mut at, "WEIGHTS_0");
                for (_, v) in obj_mut(&mut at).iter_mut() {
                    if let Some(n) = v.us() {
                        *v = J::Num((n + acc0) as f64);
                    }
                }
                set(&mut p, "attributes", at);
            }
            shift(&mut p, "indices", acc0);
            shift(&mut p, "material", mat0);
            prims.push(p);
        }
        set(&mut me, "primitives", J::Arr(prims));
        arr_mut(&mut j, "meshes").push(me);
    }
    // the prop's nodes, then one holder node under the bone
    let pnodes = pj.get("nodes").map_or(vec![], |v| v.arr().to_vec());
    let pn = pnodes.len();
    let roots: Vec<usize> = pj
        .get("scenes")
        .and_then(|s| s.idx(pj.get("scene").and_then(|x| x.us()).unwrap_or(0)))
        .and_then(|s| s.get("nodes"))
        .map_or((0..pn).collect(), |r| r.arr().iter().filter_map(|x| x.us()).collect());
    for mut n in pnodes {
        shift(&mut n, "mesh", mesh0);
        remove(&mut n, "skin");
        if let Some(c) = n.get("children").cloned() {
            set(&mut n, "children", J::Arr(c.arr().iter().filter_map(|x| x.us()).map(|i| J::Num((i + nodes_n) as f64)).collect()));
        }
        arr_mut(&mut j, "nodes").push(n);
    }
    // a build folder's file is always model.glb: name the prop after its folder then
    let mut name = prop.file_stem().map_or("prop".into(), |s| s.to_string_lossy().to_string());
    if name == "model" {
        if let Some(d) = prop.canonicalize().ok().and_then(|p| p.parent().and_then(|d| d.file_name()).map(|d| d.to_string_lossy().to_string())) {
            name = d;
        }
    }
    let holder = J::Obj(vec![
        ("name".into(), J::Str(format!("{name}_on_{}", o.bone))),
        ("matrix".into(), J::Arr(local.iter().map(|&x| J::Num(x)).collect())),
        ("children".into(), J::Arr(roots.iter().map(|&i| J::Num((i + nodes_n) as f64)).collect())),
    ]);
    let holder_i = nodes_n + pn;
    arr_mut(&mut j, "nodes").push(holder);
    {
        let bn = &mut arr_mut(&mut j, "nodes")[bone];
        let mut c = bn.get("children").map_or(vec![], |c| c.arr().to_vec());
        c.push(J::Num(holder_i as f64));
        set(bn, "children", J::Arr(c));
    }
    let blen = bin.len();
    if let Some(b0) = arr_mut(&mut j, "buffers").get_mut(0) {
        set(b0, "byteLength", J::Num(blen as f64));
    }
    write_glb(out, &j, &bin)?;
    let _ = mesh0;
    Ok(format!(
        "{} put on bone '{}' (its bottom centre at x {:.3}, y {:.3}, z {:.3} m in the model's frame); it moves with that bone and can be moved to another bone in Blender or Godot",
        name, o.bone, place[0], -place[2], place[1]
    ))
}
