# Click test: editing a character in Blender by hand

For a reviewer with desktop control (DECISIONS row 15b-19). The edits below were tried by script only. This test finds out
whether a person can do them in Blender's window. Paste everything under the line.

Desktop control is slow when it hunts for menus. So: one task at a time, keyboard shortcuts, `F3` (search a command by name)
instead of menus, and a look at the screen only after a command, not after every key. Stop a task after 10 minutes and write
down where it got stuck; that is a result too.

---

You test how well a person can edit a video-lab character in Blender 5.3 on this Windows computer. Work in the Blender window
with mouse and keyboard. Do not use Blender's Python console or scripts for the tasks: a script already did them, and the
question is whether a person can. Do not install anything, do not change files in the repository, and send nothing online.

Setup: make a folder `D:\video-studio-out\blender-click-test`. Copy
`C:\Users\user\work\video-lab\studio\samples\sheet3d\many_legs\model.glb` into it. For each task start with a new, empty scene,
import that copy (File > Import > glTF 2.0), and export the result as `task<N>.glb` (File > Export > glTF 2.0, format
glTF Binary) into the folder. Take one screenshot at the end of each task.

1. **Paint.** Texture Paint tab: cover one dark patch on the abdomen with the purple beside it. Pack the image, export.
2. **Hole.** Select the body, Edit Mode, `A`, then `M` > By Distance. Back in Object Mode, duplicate the body and hide the copy.
   Add a cylinder through the top of the abdomen. Body: Boolean modifier, Difference, above Armature, apply. Delete the
   cylinder. Copy the bone weights back from the hidden copy with a Data Transfer modifier (Vertex Groups, Nearest Face
   Interpolated), above Armature, apply. Delete the copy, export.
3. **Hat, attached.** Add a cylinder on the head, give it a black material, put it in a vertex group named `head` with weight 1,
   select it, then the body, `Ctrl+J`. Export. In Pose Mode, does the hat follow the head bone?
4. **Split.** Take one leg off as its own closed object with a Boolean (Intersect for the leg, Difference for the body). Export.
5. **Simplify.** Decimate modifier at 0.1, above Armature, apply. Export.
6. **Bones for a tongue.** Add a long flat shape under the head. In the skeleton's Edit Mode add three bones in a row along it,
   the first a child of `head`. Bind the shape to them, bend them in Pose Mode, join it to the body, export.

After each export, run this in PowerShell and keep its output (it only reads the file):

    cd C:\Users\user\work\video-lab\studio
    ..\.venv\Scripts\python.exe -I tools\bones.py list D:\video-studio-out\blender-click-test\task2.glb

Report for each task: done, partly or stuck; minutes; the step that was hardest to find; any instruction above that does not
match what Blender shows (quote the real label); what looked wrong in the picture; and the output of the check. End with the
three changes to these instructions that would help the next person most. Do not praise.
