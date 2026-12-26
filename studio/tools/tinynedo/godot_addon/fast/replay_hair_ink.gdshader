shader_type spatial;
// The ink round replayed hair (cloud batch 43)
render_mode unshaded, cull_disabled, shadows_disabled;
#define HAIR_INK
#include "hair_ink.gdshaderinc"
#include "hair_shape.gdshaderinc"
#include "replay_hair.gdshaderinc"
