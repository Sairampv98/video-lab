#include "film.hpp"
#include "events.hpp"   // written by make_events.py from timeline.json: E_* seconds, FRAMES
// Sample s03 (M03 cpp-motion-guide + CPU style pass): e01-06 "the higher-or-lower game, 1 to 100".
// 100 columns in a 10 x 10 staircase (height = value), so the order is visible. The guess 50 rises as an amber pole;
// "higher" kills 1 to 50 (they sink and go slate); then guess 30 shows the risk: 70 left, the bigger piece, in red.
// Groups = style-pass colours: 0 floor, 1 slate, 12 cream, 9 blue, 2 red, 4 amber, 8 teal, 10 violet, 13 ink.
double ease(double x) { x = sat(x); return x * x * x * (x * (x * 6 - 15) + 10); }
V colPos(int v) { int i = v - 1, r = i / 10, c = i % 10; return V{-4.5 + c, 0, 4.5 - r}; }      // v=1 front-left, v=100 back-right
double colH(int v) { return 0.18 + 0.034 * v; }
void stage(Scene& s, Beat& t) {
    const double T = t.seconds;
    // ---- cameras (cut on the sentences, eased inside each) ----
    if (T < E_GUESS - 0.3) { const double u = ease(T / (E_GUESS - 0.3)); s.camera(mix(V{13.0, 10.5, 13.0}, V{11.0, 11.0, 13.5}, u), {0, 2.0, 0}, 32); }   // from the low end: the tall columns never block the lens
    else if (T < E_HALF - 0.3) { const double u = ease((T - E_GUESS + 0.3) / (E_HALF - E_GUESS)); s.camera(mix(V{11.0, 9.0, 11.0}, V{9.5, 8.5, 10.0}, u), {1.0, 2.2, 0}, 32); }
    else if (T < E_OTHER - 0.3) { const double u = ease((T - E_HALF + 0.3) / (E_OTHER - E_HALF)); s.camera(mix(V{-7.0, 9.5, 10.0}, V{-5.5, 10.0, 8.5}, u), {0, 0.4, -0.5}, 30); }
    else { const double u = ease((T - E_OTHER + 0.3) / 3.5); s.camera(mix(V{11.5, 6.5, 7.5}, V{10.0, 7.2, 9.5}, u), {0, 1.0, 0}, 32); }
    s.farFog = 70; s.sun = {.45, .9, .3};
    s.group = GROUND; s.box({}, {0, -0.1, 0}, {60, 0.2, 60}, 0xc9c6bb);
    if (s.empty) return;
    const double appear = T - 0.3;
    // ---- higher / lower: two big arrows beside the grid ----
    const double hl = ease((T - E_HIGHER + 0.2) / 0.4);
    if (hl > 0) { s.group = 9; s.box({}, {-7.0, 0.9 * hl + 0.4, 0}, {0.3, 1.6 * hl, 0.3}, 0x2e78bd); s.tube({-7.0, 1.6 * hl + 0.9, 0}, {-7.0, 2.4 * hl + 1.0, 0}, 0.55 * hl, 0.0, 0x2e78bd, 16); }
    const double ll = ease((T - E_LOWER + 0.2) / 0.4);
    if (ll > 0) { s.group = 2; s.box({}, {-8.4, 1.3, 0}, {0.3, 1.6 * ll, 0.3}, 0xd9472b); s.tube({-8.4, 0.5, 0}, {-8.4, 0.5 - 0.8 * ll, 0}, 0.55 * ll, 0.0, 0xd9472b, 16); }
    // ---- which split is on screen: guess 50 (kills 1..50) until "any other", then guess 30 (keeps 31..100, the bigger piece) ----
    const bool second = T >= E_OTHER - 0.3;
    const int guess = second ? 30 : 50;
    for (int v = 1; v <= 100; v++) {
        const double rise = ease((appear - 0.012 * v) / 0.45);
        if (rise <= 0) continue;
        double h = colH(v) * rise, sink = 0; int grp = 12; unsigned col = 0xe8e4d8;
        if (!second && v <= 50) { const double d = ease((T - E_DEAD) / 0.6); sink = d * (colH(v) + 0.1); if (d > 0.3) { grp = 1; col = 0x5b6470; } }
        if (second) { const double k = ease((T - E_RISK + 0.2) / 0.5); if (v > 30 && k > 0.3) { grp = 2; col = 0xd9472b; } if (v < 30 && k > 0.3) { grp = 9; col = 0x2e78bd; } }
        if (v == guess && T > (second ? E_OTHER : E_FIFTY) - 0.1) { grp = 4; col = 0xffcb6c; }
        V p = colPos(v);
        s.group = grp; s.box({}, {p.x, h / 2 - sink, p.z}, {0.84, h, 0.84}, col);
    }
    // ---- the guess pole: rises out of its column ----
    const double pt = second ? E_OTHER : E_FIFTY;
    const double pole = ease((T - pt + 0.1) / 0.5);
    if (pole > 0) { V p = colPos(guess); s.group = 4; s.box({}, {p.x, colH(guess) + 1.0 * pole, p.z}, {0.16, 2.0 * pole, 0.16}, 0xffcb6c);
        s.ball({}, {p.x, colH(guess) + 2.1 * pole, p.z}, {0.64 * pole, 0.64 * pole, 0.64 * pole}, 0xffcb6c); }
    // ---- the line between the halves (violet), on "half" ----
    const double cut = ease((T - E_HALF) / 0.5) * (second ? 0 : 1);
    if (cut > 0) { s.group = 10; s.box({}, {0, 0.03, 0}, {10.6 * cut, 0.06, 0.14}, 0x8a5cc7); }
}
const Film film{30, {{"Game", FRAMES, stage}}};
