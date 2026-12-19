# Lion king's crown

Goes on: bhasuraka, head

## 1. First message (makes the FRONT view)

Save it as `lion_crown_front.png`.

```
I need reference pictures of one object so a program can build a 3D model from them. The program measures the object's outline and colours in each picture, so accuracy and consistency matter more than beauty. In this chat I will ask for one view per message. Start with the FRONT view.

Object: Lion king's crown: A solid gold crown: a wide closed band with five short, solid triangular points on top and three large red stones set in the front of the band; no open arches or gaps. About 0.20 m tall.

Rules for every picture in this chat:
1. One view only: the object alone. No grid, no panels, no labels, no text, no second copy, no hands holding it.
2. Square picture, at least 1024 x 1024 pixels. Plain, flat, pure white background. No floor, no table, no shadow on the ground, no reflections, no glow, no white outline round the object.
3. Orthographic camera, like a technical drawing: no perspective. Side views are exactly level with the object's middle; the top view looks straight down.
4. The whole object is in the picture, centred, filling about 85% of the picture, with a small white margin all round.
5. Even, flat light from all sides. No strong shadows, no shiny highlights, no mirror-like reflections.
6. Every surface is opaque: draw glass as frosted or tinted, never clear, so the background can't be seen through the object.
7. Where the object has a real hole through it (a handle, a ring, the gap between a chair's back and seat), the plain white background shows through the hole, with no shadow inside it.
8. Avoid pure white parts on the object itself; draw them off-white or light grey, so they aren't mistaken for background.
9. No logos, brand names or writing anywhere.
10. The object stays exactly the same in every picture. Only the camera moves round it, as if the object stood still on a turntable.

Now draw the FRONT view: the camera looks straight at the object's front, level with its middle.
```

## 2. One message per view

Attach `lion_crown_front.png` if the image model takes a picture.

1. `lion_crown_back.png` (the back view):
```
Same object, same size, same lighting, same plain white background, and all the same rules as before. Use the FRONT picture as the reference: do not change the design, shape, colours, materials or proportions. The object stays still and only the camera moves round it.
The object's top and bottom are at the same height in the picture as in the FRONT picture (except in the TOP view).

Now draw this view: BACK: the camera is directly behind the object.
```
2. `lion_crown_left.png` (the left side view):
```
Same object, same size, same lighting, same plain white background, and all the same rules as before. Use the FRONT picture as the reference: do not change the design, shape, colours, materials or proportions. The object stays still and only the camera moves round it.
The object's top and bottom are at the same height in the picture as in the FRONT picture (except in the TOP view).

Now draw this view: LEFT SIDE: the camera looks straight at the object's own left side, level with its middle. Its front points to the LEFT edge of the picture.
```
3. `lion_crown_right.png` (the right side view):
```
Same object, same size, same lighting, same plain white background, and all the same rules as before. Use the FRONT picture as the reference: do not change the design, shape, colours, materials or proportions. The object stays still and only the camera moves round it.
The object's top and bottom are at the same height in the picture as in the FRONT picture (except in the TOP view).

Now draw this view: RIGHT SIDE: the camera looks straight at the object's own right side, level with its middle. Its front points to the RIGHT edge of the picture.
```
4. `lion_crown_top.png` (the top view):
```
Same object, same size, same lighting, same plain white background, and all the same rules as before. Use the FRONT picture as the reference: do not change the design, shape, colours, materials or proportions. The object stays still and only the camera moves round it.
The object's top and bottom are at the same height in the picture as in the FRONT picture (except in the TOP view).

Now draw this view: TOP: the camera is directly above and looks straight down, orthographic. The object's front points to the TOP edge of the picture.
```

## 3. Build it

```
sheet3d build --prop --height 0.20 --front lion_crown_front.png --back lion_crown_back.png --left lion_crown_left.png --right lion_crown_right.png --top lion_crown_top.png --out lion_crown_model
```
