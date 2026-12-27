shader_type spatial;
// Strands from a recording: the picture holds the computed points, this makes of them what strands.comp makes (OP_DRAW).
render_mode cull_disabled;
#include "hair_look.gdshaderinc"
#include "hair_shape.gdshaderinc"
#include "replay_hair.gdshaderinc"
