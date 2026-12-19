Depth from the pictures (optional, added Dec 19, 2026)

A depth model (Depth Anything V2 Small, Apache 2.0 licence) works out from each plain picture how
near or far each spot is. The build then cuts in where the depth shows a hollow that the outlines
can't: the dip between a mane and the chest, the hollow under a chin. It only cuts in (at most
6 cm on a 1.8 m figure), never cuts into the side picture's outline, and leaves the edges alone.

Needs Python 3.9 or newer:   pip install onnxruntime numpy pillow scipy
and the model file model_q4.onnx (with model_q4.onnx_data beside it) from the ONNX version of
Depth Anything V2 Small. Only the Small model has the Apache licence; Base and Large are
non-commercial.

Steps (in the folder of a finished build, for example lion_model):
1. Depth for the front and back pictures the build made:
     python make_depth.py lion_model/front.png lion_model/back.png --model model_q4.onnx
2. Depth limits from those and the built model:
     python depth_limits.py lion_model lion_model/front_depth.png lion_model/back_depth.png
   It writes depth_front.png and depth_back.png into the build folder and prints depth_range=(..).
3. In lion_model/model.sculpta, add to the hull(...) line, before its closing bracket:
     , depth_front="depth_front.png", depth_back="depth_back.png", depth_range=(the two numbers it printed)
4. Run the engine again:   sculpta eval --out lion_model/model.glb lion_model/model.sculpta
   (run it from inside the build folder so it finds the pictures)

On a CPU the depth takes a few seconds a picture; the rebuild takes as long as the first build.
