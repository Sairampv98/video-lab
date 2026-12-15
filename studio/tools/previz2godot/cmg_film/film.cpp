// A generic cpp-motion-guide film: it plays any shot spec, so a new shot needs no C++ and no rebuild.
// spec2cmg.py evaluates the shot spec (tools/previz2godot/shotspec.py) once per frame and writes a bake file;
// this film reads it at start-up from the path in the SHOTSPEC_BAKE environment variable and draws it.
//
// Bake file (little-endian), already converted to the renderer's Y-up metres:
//   char magic[4] = "SSB1"; int32 fps, frames, n_shots, n_shapes, floor_on; uint32 floor_color
//   n_shots  x { char name[48]; int32 length }
//   n_shapes x { int32 prim (0 box, 1 ball, 2 cyl), group; uint32 color; float size[3] }
//   frames   x { float cam[8] = position xyz, target xyz, lens mm, roll rad;
//                n_shapes x { float visible; float basis[9] (columns x, y, z); float origin[3] } }
#include "film.hpp"
#include <cstdlib>

namespace spec {
struct ShapeInfo { int prim, group; unsigned color; float size[3]; };
int fps = 24, frames = 0, n_shapes = 0, floor_on = 1; unsigned floor_color = 0xE9E2D4;
vector<string> shot_names;
vector<ShapeInfo> shapes;
vector<float> bake;          // frames x (8 + n_shapes * 13)
int stride() { return 8 + n_shapes * 13; }

template <class T> void rd(FILE* f, T* p, size_t n = 1) {
    if (fread(p, sizeof(T), n, f) != n) throw runtime_error("bake file is truncated");
}
}

void stage(Scene& s, Beat& b) {
    using namespace spec;
    const float* fr = &bake[size_t(b.frame) * stride()];
    s.camera({fr[0], fr[1], fr[2]}, {fr[3], fr[4], fr[5]}, fr[6], fr[7]);
    s.farFog = 60;
    if (floor_on) {
        s.group = GROUND;
        const double R = 40;
        s.quad({-R, 0, -R}, {-R, 0, R}, {R, 0, R}, {R, 0, -R}, floor_color);
    }
    for (int i = 0; i < n_shapes; i++) {
        const float* q = fr + 8 + i * 13;
        if (q[0] < 0.5f) continue;
        const ShapeInfo& sh = shapes[i];
        Frame t{{q[10], q[11], q[12]}, {{q[1], q[2], q[3]}, {q[4], q[5], q[6]}, {q[7], q[8], q[9]}}};
        s.group = sh.group;
        V size{sh.size[0], sh.size[1], sh.size[2]};
        if (sh.prim == 0) {
            s.box(t, O, size, sh.color);
        } else if (sh.prim == 1) {
            s.ball(t, O, size, sh.color, {}, 16);
        } else {
            // cylinder along the shape's local Y (the spec's local Z, converted), radius size.x, height size.y
            V a = t(V{0, -size.y / 2, 0}), c = t(V{0, size.y / 2, 0});
            double r = sh.size[0] * t.b.x.len();
            s.tube(a, c, r, r, sh.color, 16);
        }
    }
}

static Film load() {
    using namespace spec;
    const char* path = getenv("SHOTSPEC_BAKE");
    if (!path) throw runtime_error("set SHOTSPEC_BAKE to the bake file written by spec2cmg.py");
    FILE* f = fopen(path, "rb");
    if (!f) throw runtime_error(string("cannot open ") + path);
    char magic[4]; rd(f, magic, 4);
    if (memcmp(magic, "SSB1", 4)) throw runtime_error("not a shot-spec bake (SSB1)");
    int n_shots; rd(f, &fps); rd(f, &frames); rd(f, &n_shots); rd(f, &n_shapes); rd(f, &floor_on); rd(f, &floor_color);
    Film film{fps, {}};
    for (int i = 0; i < n_shots; i++) {
        char name[48]; int len; rd(f, name, 48); rd(f, &len);
        name[47] = 0; shot_names.push_back(name);
        film.shots.push_back({nullptr, len, stage});
    }
    for (int i = 0; i < n_shots; i++) film.shots[i].name = shot_names[i].c_str();
    shapes.resize(n_shapes);
    for (auto& sh : shapes) { rd(f, &sh.prim); rd(f, &sh.group); rd(f, &sh.color); rd(f, sh.size, 3); }
    bake.resize(size_t(frames) * stride());
    rd(f, bake.data(), bake.size());
    fclose(f);
    return film;
}

const Film film = load();
