"""A real lens, for the depth of field of a shot: thin-lens sums on a 36 mm wide sensor.

    near, far = limits(lens_mm, f_stop, focus_m)      what is sharp, in metres (far is inf at and past the hyperfocal distance)
    disc(lens_mm, f_stop, focus_m, at_m)              how wide the blur disc of a point at `at_m` is, as a share of the
                                                      picture's width (0 where it is in focus)

The circle of confusion is the sensor's width over 1500 (0.024 mm): a point smaller than that on the sensor counts as sharp.
previz2godot/godot_addon/shot_look.gd does the same sums in Godot every frame (keep the two the same; tests/test_macro_camera.py
holds them together).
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
