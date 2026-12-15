#include "film.hpp"
// Episode 1, "find 63": WHITEOUT-style grey-box previz used to dial in blocking, lenses and cuts.
// Same layout as ep01_binary_search.glb (three.js, Y up): cell i sits at x = -7.5 + i.
// Object groups double as the ID matte colours used by the style pass (see style_pass.py):
//   GROUND 0 floor | SET 1 dimmed cells | 12 live cells | 8 found cell | 9 low | 2 high | 4 mid | 10 range bar

static const int VALUES[16] = {3, 8, 12, 17, 21, 26, 30, 35, 41, 47, 52, 58, 63, 70, 77, 85};
static const int STEPS[4][3] = {{0, 7, 15}, {8, 11, 15}, {12, 13, 15}, {12, 12, 12}};   // low, mid, high
static const double STEP_AT[4] = {0.6, 3.6, 5.6, 7.6};                                    // seconds each step lands

double cellX(double i) { return -7.5 + i; }
double ease(double x) { x = sat(x); return x * x * x * (x * (x * 6 - 15) + 10); }       // smootherstep, zero accel at ends

// Pointer index at time t: glide 0.5 s from the previous step to the next.
double pointerAt(double t, int which) {
    double v = STEPS[0][which];
    for (int k = 1; k < 4; k++) v = mix(v, double(STEPS[k][which]), ease((t - STEP_AT[k] + 0.5) / 0.5));
    return v;
}
int stepAt(double t) { int k = 0; for (int i = 0; i < 4; i++) if (t >= STEP_AT[i]) k = i; return k; }

void pointer(Scene& s, double x, double h, int group, unsigned col) {
    s.group = group;
    s.box({}, {x, h + 0.55, 0}, {0.08, 0.7, 0.08}, col);                // stem
    s.tube({x, h + 0.22, 0}, {x, h - 0.02, 0}, 0.2, 0.0, col, 12);        // arrow head, tip down
}

void stage(Scene& s, Beat& t) {
    const double T = t.seconds;
    const int k = stepAt(T);
    const double lo = pointerAt(T, 0), mi = pointerAt(T, 1), hi = pointerAt(T, 2);
    // ---- cameras: one per shot (position, look-at, lens in mm) ----
    if (t.shot == 0) {        // establish: slow push from high and wide
        const double u = ease(t.u);
        s.camera(mix(V{-1.0, 5.6, 16.5}, V{0, 3.6, 13.0}, u), {0, 0.6, 0}, mix(30., 33., u));
    } else if (t.shot == 1) { // track along the row at cell height while the range halves
        const double u = ease(t.u);
        s.camera(V{mix(-2.5, 3.5, u), 1.6, 6.2}, V{mix(0.5, 4.5, u), 0.7, 0}, 28);
    } else {                  // found: push in on index 12, slight roll for energy
        const double u = ease(t.u);
        s.camera(mix(V{cellX(12) - 3.0, 1.7, 6.4}, V{cellX(12) - 1.3, 1.5, 4.6}, u), {cellX(12), 1.15, 0}, mix(35., 45., u), 0.03 * (1 - u));
    }
    s.farFog = 60; s.sun = {.5, .9, .35};
    s.group = GROUND;
    s.box({}, {0, -0.1, 0}, {60, 0.2, 40}, 0xc9c6bb);
    s.group = SET;
    s.box({}, {0, 1.2, -6}, {30, 2.4, 0.3}, 0x8d99a3);                   // back wall for depth cues
    if (s.empty) return;
    // ---- the array: live cells stand, dropped cells sink 0.35 m and go dark ----
    for (int i = 0; i < 16; i++) {
        const bool live = i >= STEPS[k][0] && i <= STEPS[k][2];
        double sink = 0;
        if (!live) {   // find the step that dropped it, sink over 0.4 s after that step
            int d = 0; for (int q = 1; q < 4; q++) if (!(i >= STEPS[q][0] && i <= STEPS[q][2])) { d = q; break; }
            sink = 0.35 * ease((T - STEP_AT[d]) / 0.4);
        }
        const bool found = k == 3 && i == 12;
        const double pop = found ? 0.25 * ease((T - STEP_AT[3]) / 0.3) : 0;
        s.group = found ? 8 : (live ? 12 : SET);
        const unsigned col = found ? 0x3fd0c9 : (live ? 0xe8e4d8 : 0x5b6470);
        s.box({}, {cellX(i), 0.45 - sink + pop, 0}, {0.86, 0.86, 0.86}, col);
        // value tick on the front face: taller bar = bigger value (stands in for the number label)
        s.group = 13;
        s.box({}, {cellX(i), 0.12 - sink + pop + 0.6 * VALUES[i] / 85.0, 0.44}, {0.5, 0.06, 0.02}, 0x30343a);
    }
    // ---- range bar under the live cells ----
    s.group = 10;
    const double a = cellX(lo) - 0.45, b = cellX(hi) + 0.45;
    s.box({}, {(a + b) / 2, 0.02, 0.75}, {b - a, 0.04, 0.25}, 0x8a5cc7);
    // ---- pointers: low (blue) and high (red) at one height, mid (gold) above them ----
    pointer(s, cellX(lo), 1.05, 9, 0x2e78bd);
    pointer(s, cellX(hi), 1.05, 2, 0xd9472b);
    if (T > STEP_AT[0]) pointer(s, cellX(mi), 1.05 + 0.9 * ease((T - STEP_AT[0]) / 0.4), 4, 0xffcb6c);
}
const Film film{30, {{"Establish", 90, stage}, {"Halve", 120, stage}, {"Found", 90, stage}}};
