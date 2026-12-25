"""A real lens, for the depth of field of a shot: thin-lens sums on a 36 mm wide sensor.

    near, far = limits(lens_mm, f_stop, focus_m)      what is sharp, in metres (far is inf at and past the hyperfocal distance)
    disc(lens_mm, f_stop, focus_m, at_m)              how wide the blur disc of a point at `at_m` is, as a share of the
                                                      picture's width (0 where it is in focus)
    godot(lens_mm, f_stop, focus_m, width_px)         Godot's depth of field for it (CameraAttributesPractical)

Godot blurs with one strength for both sides, and its ramp from sharp to that strength is steep (measured 24 Dec: with the
blur starting 3 m in front of a board, the board was 81% sharp when the ramp was 12 m long and fully blurred when it was 6 m:
the blur is nearly all there half way along the ramp). So `godot` takes the disc of a point at a quarter of the focus distance
(three times a far point's) as the strength, starts the blur at the near and far limits, reaches full strength at a quarter of
the focus distance in front and at twice it behind. Behind, that is up to three times blurrier than a real lens; in front of a
quarter of the distance, less blurred. Godot's blur is about PX_PER_AMOUNT pixels wide at strength 1, whatever the size of the
picture (measured at 640 and 1280 wide), and stops at strength 1.
"""
import math

SENSOR_MM = 36.0
COC_MM = SENSOR_MM / 1500.0


def hyperfocal(lens_mm, f_stop, coc_mm=COC_MM):
    return (lens_mm * lens_mm / (f_stop * coc_mm) + lens_mm) / 1000.0


def limits(lens_mm, f_stop, focus_m, coc_mm=COC_MM):
    """(near, far) in metres of what is sharp when focused at focus_m"""
    f, s = lens_mm / 1000.0, max(focus_m, lens_mm / 1000.0 * 1.001)
    H = hyperfocal(lens_mm, f_stop, coc_mm)
    near = s * (H - f) / (H + s - 2 * f)
    far = s * (H - f) / (H - s) if s < H else math.inf
    return near, far


def disc(lens_mm, f_stop, focus_m, at_m, sensor_mm=SENSOR_MM):
    """the blur disc of a point at at_m, as a share of the picture's width"""
    f = lens_mm / 1000.0
    s, d = max(focus_m, f * 1.001), max(at_m, f * 1.001)
    c = (f * f / f_stop) * abs(d - s) / (d * (s - f))       # metres on the sensor
    return c * 1000.0 / sensor_mm


PX_PER_AMOUNT = 140.0


def godot(lens_mm, f_stop, focus_m, width_px):
    """{near, near_transition, far (None: no far blur), far_transition, amount} for CameraAttributesPractical"""
    near, far = limits(lens_mm, f_stop, focus_m)
    full = disc(lens_mm, f_stop, focus_m, focus_m / 4.0)
    out = {'near': max(near, 0.0005), 'near_transition': max(near - focus_m / 4.0, 0.0005),
           'amount': min(full * width_px / PX_PER_AMOUNT, 1.0), 'far': None, 'far_transition': 0.0}
    if math.isfinite(far):
        out['far'] = far
        out['far_transition'] = max(2.0 * (2.0 * focus_m - far), 0.0005)     # nearly all there half way along (see above)
    return out
