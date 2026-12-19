//! Turn a cast list (characters and props pulled out of a scenario, as JSON) into ready-to-paste
//! image-model prompts for each one, in the form that builds best, with the file names and the
//! sheet3d commands to build and attach them. The prompt wording comes from the templates in
//! prompt_templates.txt (kept in step with CHARACTER_SHEET_PROMPT.md).

use crate::json::{self, J};
use std::fmt::Write as _;
use std::path::Path;

const TEMPLATES: &str = include_str!("prompt_templates.txt");

fn templates() -> Vec<(String, String)> {
    let mut out = Vec::new();
    for part in TEMPLATES.split("@@").skip(1) {
        let (name, body) = part.split_once('\n').unwrap_or((part, ""));
        out.push((name.trim().to_string(), body.trim_end().to_string()));
    }
    out
}
fn one(t: &[(String, String)], name: &str) -> String {
    t.iter().find(|x| x.0 == name).map(|x| x.1.clone()).unwrap_or_default()
}
fn many(t: &[(String, String)], name: &str) -> Vec<String> {
    t.iter().filter(|x| x.0 == name).map(|x| x.1.clone()).collect()
}

fn s<'a>(j: &'a J, k: &str) -> &'a str {
    j.get(k).and_then(|v| v.str()).unwrap_or("").trim()
}
fn list(j: &J, k: &str) -> Vec<String> {
    j.get(k).map_or(Vec::new(), |v| v.arr().iter().filter_map(|x| x.str().map(|s| s.trim().to_string())).filter(|x| !x.is_empty()).collect())
}
fn num(j: &J, k: &str, d: f64) -> f64 {
    j.get(k).and_then(|v| v.num()).filter(|x| *x > 0.0).unwrap_or(d)
}
/// file-safe id: lower case letters, digits and underscores
fn ident(x: &str) -> String {
    let mut o = String::new();
    for c in x.trim().chars() {
        if c.is_ascii_alphanumeric() {
            o.push(c.to_ascii_lowercase());
        } else if !o.ends_with('_') && !o.is_empty() {
            o.push('_');
        }
    }
    let o = o.trim_end_matches('_').to_string();
    if o.is_empty() { "item".into() } else { o }
}
fn sentence(x: &str) -> String {
    let x = x.trim().trim_end_matches('.');
    let mut c = x.chars();
    match c.next() {
        None => String::new(),
        Some(f) => format!("{}{}.", f.to_uppercase(), c.as_str()),
    }
}

/// The view's file suffix and short name, from the start of its view line.
fn view_file(line: &str) -> (&'static str, &'static str) {
    let l = line.to_ascii_uppercase();
    let pairs: [(&str, &str, &str); 12] = [
        ("BACK-LEFT", "a135", "back-left 45"),
        ("BACK-RIGHT", "a-135", "back-right 45"),
        ("FRONT-LEFT", "a45", "front-left 45"),
        ("FRONT-RIGHT", "a-45", "front-right 45"),
        ("BACK:", "back", "back"),
        ("LEFT SIDE", "left", "left side"),
        ("RIGHT SIDE", "right", "right side"),
        ("TOP", "top", "top"),
        ("FACE CLOSE-UP, FRONT", "face_front", "face close-up, front"),
        ("FACE CLOSE-UP, LEFT", "face_left", "face close-up, side"),
        ("HAND CLOSE-UP, BACK", "hand_back", "hand close-up, back"),
        ("HAND CLOSE-UP, SIDE", "hand_side", "hand close-up, side"),
    ];
    for (k, f, n) in pairs {
        if l.starts_with(k) {
            return (f, n);
        }
    }
    ("view", "view")
}

pub fn prompts(cast: &Path, out: &Path) -> Result<String, String> {
    let text = std::fs::read_to_string(cast).map_err(|e| format!("{}: {e}", cast.display()))?;
    // the cast list may come pasted with a ```json fence round it
    let body = match (text.find('{'), text.rfind('}')) {
        (Some(a), Some(b)) if b > a => &text[a..=b],
        _ => return Err("the cast list should be the JSON the scenario prompt gives (starting with {)".into()),
    };
    let j = json::parse(body).map_err(|e| format!("{}: not valid JSON ({e})", cast.display()))?;
    std::fs::create_dir_all(out).map_err(|e| format!("{}: {e}", out.display()))?;
    let t = templates();
    let style = {
        let st = s(&j, "style");
        if st.is_empty() { "stylised 3D render (smooth shapes, clean colours, like a 3D animated film)".to_string() } else { st.to_string() }
    };
    let chars = j.get("characters").map_or(Vec::new(), |c| c.arr().to_vec());
    let props = j.get("props").map_or(Vec::new(), |c| c.arr().to_vec());
    let mut index = String::new();
    let title = s(&j, "scenario");
    let _ = writeln!(index, "# Pictures to make{}\n", if title.is_empty() { String::new() } else { format!(": {title}") });
    let _ = writeln!(index, "Style for everything: {style}\n");
    let _ = writeln!(index, "Make each one in its own new chat with the image model, following its file. Then build the props, the characters, and attach the props (commands at the end of each file).\n");
    let mut prop_ids: Vec<(String, String)> = Vec::new(); // (id, name)
    for p in &props {
        let name = s(p, "name");
        let id = if s(p, "id").is_empty() { ident(name) } else { ident(s(p, "id")) };
        prop_ids.push((id, name.to_string()));
    }
    let prop_name = |n: &str| -> String {
        let k = ident(n);
        prop_ids.iter().find(|(id, nm)| *id == k || ident(nm) == k).map(|x| x.1.to_lowercase()).unwrap_or_else(|| n.replace('_', " "))
    };
    let find_prop = |n: &str| -> String {
        let k = ident(n);
        prop_ids.iter().find(|(id, nm)| *id == k || ident(nm) == k).map(|x| x.0.clone()).unwrap_or(k)
    };
    // --- characters ---
    let _ = writeln!(index, "## Characters\n");
    for c in &chars {
        let name = s(c, "name");
        let id = if s(c, "id").is_empty() { ident(name) } else { ident(s(c, "id")) };
        let quad = s(c, "kind").eq_ignore_ascii_case("quadruped");
        let h = num(c, "height_m", if quad { 1.0 } else { 1.7 });
        let wears = list(c, "wears");
        let holds = list(c, "holds");
        let mut desc = String::new();
        desc.push_str(&sentence(&format!("{name}: {}", s(c, "look"))));
        if !s(c, "clothes").is_empty() {
            desc.push(' ');
            desc.push_str(&sentence(&format!("Wearing {}", s(c, "clothes"))));
        }
        if !s(c, "hair_or_fur").is_empty() {
            desc.push(' ');
            desc.push_str(&sentence(s(c, "hair_or_fur")));
        }
        desc.push(' ');
        desc.push_str(&sentence(&format!("About {h:.2} m tall")));
        if !wears.is_empty() || !holds.is_empty() {
            let mut all: Vec<String> = wears.iter().chain(holds.iter()).map(|w| prop_name(w)).collect();
            all.dedup();
            let what = match all.len() {
                1 => all[0].clone(),
                k => format!("{} and {}", all[..k - 1].join(", "), all[k - 1]),
            };
            desc.push(' ');
            desc.push_str(&sentence(&format!("Draw the character WITHOUT the {what}: {} made separately", if all.len() == 1 { "it is" } else { "they are" })));
        }
        let tail = s(c, "tail");
        let tail_line = if tail.is_empty() || tail.eq_ignore_ascii_case("none") { String::new() } else { format!("Tail: {}\n", tail.trim_end_matches('.')) };
        let main = one(&t, "character_main").replace("{CHARACTER}", desc.trim()).replace("{TAIL}", &tail_line).replace("{STYLE}", &style);
        let follow = one(&t, "followup");
        let mut f = String::new();
        let _ = writeln!(f, "# {name}\n");
        let _ = writeln!(f, "{}\n", sentence(s(c, "notes")));
        let _ = writeln!(f, "## 1. First message (makes the FRONT view)\n\nSave the picture as `{id}_front.png`.\n\n```\n{main}\n```\n");
        let _ = writeln!(f, "## 2. One message per view, in this order\n\nIn the same chat, send these one at a time. Attach `{id}_front.png` to each if the image model takes a picture, and save each picture under its name. The face close-ups are optional; the program doesn't use them.\n");
        let mut files: Vec<(String, String)> = Vec::new();
        for (k, v) in many(&t, "view").iter().enumerate() {
            let (suf, short) = view_file(v);
            if quad && suf.starts_with("hand") {
                continue;
            }
            let optional = suf.starts_with("face");
            let _ = writeln!(f, "{}. `{id}_{suf}.png`{} (the {short} view):\n```\n{}\n```", k + 1, if optional { ", optional" } else { "" }, follow.replace("{VIEW}", v));
            files.push((suf.to_string(), format!("{id}_{suf}.png")));
        }
        if !quad {
            let _ = writeln!(f, "\n## 3. Base body (for separate clothes and hair), in a new chat\n\nAttach `{id}_front.png` and send this; save it as `{id}_base_front.png`:\n\n```\n{}\n```\n\nThen for each of BACK, LEFT and RIGHT: attach `{id}_base_front.png` and `{id}_back.png` (then `_left`, `_right`), send this, and save as `{id}_base_back.png`, `{id}_base_left.png`, `{id}_base_right.png`:\n\n```\n{}\n```\n", one(&t, "base1"), one(&t, "base2"));
        }
        let fname = |suf: &str| files.iter().find(|x| x.0 == suf).map(|x| x.1.clone()).unwrap_or_default();
        let mut cmd = format!(
            "sheet3d build --character --kind {} --height {h:.2} --front {id}_front.png --back {} --left {} --right {} --top {} --angled {}:45 --angled {}:-45 --angled {}:135 --angled {}:-135",
            if quad { "quadruped" } else { "biped" },
            fname("back"),
            fname("left"),
            fname("right"),
            fname("top"),
            fname("a45"),
            fname("a-45"),
            fname("a135"),
            fname("a-135")
        );
        if !quad {
            let _ = write!(cmd, " --hand-back {} --hand-side {}", fname("hand_back"), fname("hand_side"));
        }
        let _ = write!(cmd, " --out {id}_model");
        let _ = writeln!(f, "## {}. Build it\n\n```\n{cmd}\n```\n", if quad { 3 } else { 4 });
        if !wears.is_empty() || !holds.is_empty() {
            let mut at = String::new();
            let mut cur = format!("{id}_model/model.glb");
            let mut k = 0;
            for (w, bone) in wears.iter().map(|w| (w, "head")).chain(holds.iter().map(|w| (w, "grip_r"))) {
                k += 1;
                let pid = find_prop(w);
                let next = format!("{id}_with_props_{k}.glb");
                let _ = writeln!(at, "sheet3d attach {cur} {pid}_model/model.glb --bone {bone} --out {next}");
                cur = next;
            }
            let _ = writeln!(f, "Then, once its props are built, put them on (the last file has them all):\n\n```\n{at}```\n");
        }
        let _ = writeln!(index, "- **{name}** (`{id}.md`): {}", s(c, "look"));
        std::fs::write(out.join(format!("{id}.md")), f).map_err(|e| e.to_string())?;
    }
    // --- props ---
    let _ = writeln!(index, "\n## Props\n");
    for (p, (id, name)) in props.iter().zip(&prop_ids) {
        let h = num(p, "height_m", 0.3);
        let mut desc = sentence(&format!("{name}: {}", s(p, "look")));
        desc.push(' ');
        desc.push_str(&sentence(&format!("About {h:.2} m tall")));
        let main = one(&t, "prop_main").replace("{OBJECT}", desc.trim());
        let follow = "Same object, same size, same lighting, same plain white background, and all the same rules as before. Use the FRONT picture as the reference: do not change the design, shape, colours, materials or proportions. The object stays still and only the camera moves round it.\nThe object's top and bottom are at the same height in the picture as in the FRONT picture (except in the TOP view).\n\nNow draw this view: {VIEW}".to_string();
        let holes = matches!(p.get("holes"), Some(J::Bool(true)));
        let mut f = String::new();
        let _ = writeln!(f, "# {name}\n");
        if !s(p, "goes_on").is_empty() {
            let _ = writeln!(f, "Goes on: {}\n", s(p, "goes_on"));
        }
        let _ = writeln!(f, "## 1. First message (makes the FRONT view)\n\nSave it as `{id}_front.png`.\n\n```\n{main}\n```\n");
        let _ = writeln!(f, "## 2. One message per view\n\nAttach `{id}_front.png` if the image model takes a picture.\n");
        let mut files = Vec::new();
        for (k, v) in many(&t, "prop_view").iter().enumerate() {
            let (suf, short) = view_file(v);
            let _ = writeln!(f, "{}. `{id}_{suf}.png` (the {short} view):\n```\n{}\n```", k + 1, follow.replace("{VIEW}", v));
            files.push(format!("{id}_{suf}.png"));
        }
        let cmd = format!(
            "sheet3d build --prop --height {h:.2} --front {id}_front.png --back {} --left {} --right {} --top {}{} --out {id}_model",
            files.first().cloned().unwrap_or_default(),
            files.get(1).cloned().unwrap_or_default(),
            files.get(2).cloned().unwrap_or_default(),
            files.get(3).cloned().unwrap_or_default(),
            if holes { " --keep-holes" } else { "" }
        );
        let _ = writeln!(f, "\n## 3. Build it\n\n```\n{cmd}\n```");
        let _ = writeln!(index, "- **{name}** (`{id}.md`): {}", s(p, "look"));
        std::fs::write(out.join(format!("{id}.md")), f).map_err(|e| e.to_string())?;
    }
    let sets = j.get("set_pieces").map_or(Vec::new(), |c| c.arr().to_vec());
    if !sets.is_empty() {
        let _ = writeln!(index, "\n## Set pieces (for the environment, not built by this tool yet)\n");
        for sp in &sets {
            let _ = writeln!(index, "- **{}**: {}", s(sp, "name"), s(sp, "notes"));
        }
    }
    let warn = list(&j, "warnings");
    if !warn.is_empty() {
        let _ = writeln!(index, "\n## Things to know\n");
        for w in &warn {
            let _ = writeln!(index, "- {w}");
        }
    }
    std::fs::write(out.join("INDEX.md"), &index).map_err(|e| e.to_string())?;
    Ok(format!("wrote {} character and {} prop prompt files, and INDEX.md, to {}", chars.len(), props.len(), out.display()))
}
