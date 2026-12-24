# Pictures of the Godot editor for the plugin's README

`s1.gd`, `s2.gd` and `s3.gd` drive a real Godot 4.8 editor through the walkthrough without a script and save its window as pictures.
They click through the dialogs and set most values directly. `annotate.py` draws the red numbered boxes and the captions.

1. Make a new project with the add-on in `addons/godot_tinynedo` and a model `animal.glb`. Put the `.gd` files in its folder `.shoot`.
2. In `project.godot` add the autoload `Shoot="*res://.shoot/s1.gd"`.
3. Set `SHOOT_OUT` to a folder for the pictures. Set `APPDATA` and `LOCALAPPDATA` to empty folders, so that your own editor
   settings stay as they are.
4. Run `godot --editor --single-window --windowed --resolution 1500x860 --path PROJECT`. It quits by itself.
5. Do the same with `s2.gd` and then `s3.gd` in the same project.
6. `python annotate.py PICTURES OUT`, then look at every picture: when the scene tree scrolls after a mark was read, the box is on the
   wrong row. In steps 13 and 14 the `y` in the JSON file had to be corrected by hand.
