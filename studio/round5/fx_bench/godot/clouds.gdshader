shader_type sky;

// Procedural cloud sky for the Round 5 FX bench: layered fbm noise projected on a cloud plane,
// lit toward the sun direction. No textures. Sky shaders run for every background pixel.
uniform vec3 zenith : source_color = vec3(0.04, 0.10, 0.24);
uniform vec3 horizon : source_color = vec3(0.80, 0.50, 0.32);
uniform vec3 cloud_lit : source_color = vec3(1.0, 0.94, 0.88);
uniform vec3 cloud_dark : source_color = vec3(0.20, 0.23, 0.30);
uniform vec3 sun_dir = vec3(-0.45, 0.68, 0.45);
uniform float cover = 0.50;
uniform float cloud_scale = 1.6;

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453123); }

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), u.x),
	           mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), u.x), u.y);
}

float fbm(vec2 p) {
	float v = 0.0;
	float a = 0.5;
	for (int i = 0; i < 6; i++) {
		v += a * noise(p);
		p = p * 2.03 + vec2(17.3, 9.1);
		a *= 0.5;
	}
	return v;
}

void sky() {
	vec3 d = normalize(EYEDIR);
	float up = clamp(d.y, 0.0, 1.0);
	vec3 base = mix(horizon, zenith, pow(up, 0.45));
	float tt = 1.0 / max(d.y, 0.10);
	vec2 uv = d.xz * tt * cloud_scale;
	float n = fbm(uv) * 0.72 + fbm(uv * 1.9 + vec2(4.2, 8.1)) * 0.28;
	float c = smoothstep(1.0 - cover - 0.18, 1.0 - cover + 0.20, n - up * 0.10);
	float sd = clamp(dot(d, normalize(sun_dir)), 0.0, 1.0);
	vec3 cloud = mix(cloud_dark, cloud_lit, clamp(pow(sd, 3.0) * 1.3 + (n - 0.45), 0.0, 1.0));
	vec3 col = mix(base, cloud, c * smoothstep(0.02, 0.12, d.y));
	col += vec3(1.0, 0.82, 0.55) * pow(sd, 12.0) * 0.4;
	COLOR = col;
}
