// Packed as finish, roughness, variant. Assign by model material before meshes are merged.
const oak = [31, 0.43, 0], steel = [37, 0.36, 0], brass = [38, 0.33, 1], black = [38, 0.46, 2], quartz = [17, 0.31, 0];
const ceramic = [48, 0.24, 0];
export const coatings = {
  foyer: { tread: oak, cap: [31, 0.43, 1] },
  breakfast_nook: { blond: [31, 0.39, 2] },
  thurston_office: { desktop: [31, 0.4, 3] },
  main_bedroom: { floor: [1, 0.48, 0] },
  living_room: { leather: [39, 0.54, 0] },
  kitchen: {
    "painted jug": [48, 0.24, 1], cobalt: ceramic, glaze: ceramic,
    steel, "dim steel": [37, 0.43, 1], polished: [37, 0.24, 2], honey: brass, "rose gold": brass,
    "black glass": [38, 0.22, 3], brownstone: [20, 0.58, 0], tin: [37, 0.4, 3],
    bottle: [38, 0.24, 3], sisal: [39, 0.8, 1], wire: [37, 0.47, 3],
  },
  main_bath: { quartz, steel, gold: brass, metal: black, porcelain: ceramic },
  main_floor_hall_bath: { granite: [17, 0.55, 1], iron: black, steel, porcelain: ceramic },
  wood_deck: {},
};

export const COATING = `
#ifdef SATIN
  bool chrome = finish.x == 32.0, metal = finish.x == 37.0, hardware = finish.x == 38.0;
  bool painted = finish.x == 27.0 || (finish.x == 28.0 && finish.y == 1.0);
  bool ceramic = finish.x == 48.0;
  bool coated = ceramic || painted || finish.x == 31.0 || chrome || metal || hardware || finish.x == 17.0 || finish.x == 20.0 || finish.x == 39.0 || (finish.x == 1.0 && finish.y < 1.0);
  float rough = painted ? mix(0.62, 0.35, wet * exposed(at)) : finish.y;
  float nv = clamp(abs(dot(n, eye)), 0.0, 1.0), f = 0.0;
  float footprint = max(fwidth(at.x), max(fwidth(at.y), fwidth(at.z)));
  vec3 surface = n;
  if (coated) {
    float detail = 1.0 - smoothstep(0.06, 0.28, footprint);
    float streak = 0.0;
    if (metal) {
      streak = 0.12 * detail * (smoothNoise(face * vec2(0.18, 8.0)) - 0.5);
      rough += 0.13 * (cloudy(face * 0.28) - 0.5) + 0.14 * streak;
      surface = normalize(n + vec3(0.0, 0.036 * streak, 0.0));
    } else if (finish.x == 20.0) {
      vec2 p = at.xz + at.y * vec2(0.73, 0.91);
      vec2 pits = vec2(smoothNoise(p * 3.3), smoothNoise(p * 4.8 + 17.0)) - 0.5;
      surface = normalize(n + vec3(pits.x, 0.0, pits.y) * detail * 0.24);
      rough += 0.22 * pits.x * detail;
      base *= 1.0 + 0.19 * pits.y * detail;
    }
    vec3 ray = reflect(-eye, surface);
    float f0 = chrome ? finish.z : metal ? 0.55 : hardware && finish.z == 1.0 ? 0.35 : 0.04;
    f = f0 + (1.0 - rough - f0) * pow(1.0 - nv, 5.0);
    float ceiling = smoothstep(-rough, rough, ray.y);
    float band = smoothstep(0.58, 0.98, ray.x) + 0.65 * smoothstep(0.76, 1.0, -ray.z);
    if (ceramic) {
      if (finish.z == 1.0) {
        vec2 p = at.xz - vec2(963.0, 538.4);
        float y = at.y - 36.0, aa = clamp(footprint, 0.01, 0.3);
        float turn = atan(p.y, p.x) * (7.0 / 6.2831853);
        vec2 q = vec2((fract(turn + 0.5) - 0.5) * 2.45, y - 1.7);
        float spots = min(length(q) - 1.05, length(vec2((fract(turn) - 0.5) * 2.0, y - 4.95)) - 0.62);
        float stripes = min(abs(y - 3.9) - 0.3, abs(y - 6.5) - 0.6);
        vec3 cream = vec3(0.8, 0.77, 0.69);
        base = mix(cream, albedo, smoothstep(-aa, aa, min(spots, stripes)));
        base = mix(albedo, base, smoothstep(0.09 - aa, 0.09 + aa, length(vec2(abs(q.x) - 0.38, q.y - 0.2))));
        base = mix(vec3(0.55, 0.22, 0.17), base, smoothstep(0.08 - aa, 0.08 + aa, length(vec2(q.x * 0.5, q.y + 0.48))));
        if (dot(n.xz, p) < 0.0) base = cream;
      }
      base = mix(base, vec3(0.55 + 0.32 * ceiling), f);
      float windowLight = smoothstep(0.89, 0.99, abs(ray.x)) * (1.0 - smoothstep(0.22, 0.42, abs(ray.z)));
      sheen = f * skyColor * windowLight * 1.8;
    } else if (chrome) {
      vec2 hit = at.xy + ray.xy * (781.4 - at.z) / max(ray.z, 0.001);
      float edge = min(36.75 - abs(hit.x - 834.75), min(hit.y - 9.0, 137.0 - hit.y));
      base = f * mix(vec3(0.36, 0.25, 0.16), vec3(0.86, 0.83, 0.78), ceiling) * (0.48 + 0.65 * abs(ray.y));
      sheen = f * smoothstep(-60.0 * rough, 60.0 * rough, edge) * step(0.0, ray.z) * skyColor * 0.55;
    } else if (metal) {
      float reach = at.y * length(ray.xz) / max(0.1, -ray.y);
      float floorLight = (1.0 - ceiling) * smoothstep(0.0, 90.0 * rough, reach);
      if (finish.z == 0.0) base = f * vec3(1.0, 1.02, 1.04) * (0.39 + 0.54 * floorLight + 1.65 * smoothstep(0.78 - rough, 0.94, ray.x) * ceiling + 0.14 * streak);
      else if (finish.z == 2.0) base = vec3(0.34, 0.35, 0.36) * (0.72 + 1.6 * band * band + 0.75 * abs(ray.y) + f - 0.55);
      else base *= 0.69 + 0.87 * band + 0.38 * abs(ray.y);
    } else if (hardware) {
      if (finish.z == 1.0) base *= 0.78 + 1.3 * band * band + 0.52 * f;
      else if (finish.z == 2.0) base += vec3(0.016, 0.012, 0.009) * (band + f);
      else base += vec3(0.025, 0.027, 0.03) * (band * band + 2.0 * f);
    } else if (finish.x == 39.0) {
      vec2 weave = face * vec2(1.6, 3.6);
      float over = sin(3.14159 * (weave.x + floor(weave.y)));
      float cord = sin(3.14159 * fract(weave.y + 0.07 * over));
      if (finish.z == 1.0) base *= 1.0 + detail * (0.36 * (cord - 0.7) + 0.13 * over + 0.1 * (hash(floor(weave)) - 0.5));
      else base += vec3(0.032 * pow(1.0 - nv, 2.0) + 0.006 * detail * smoothNoise(at.xz * 5.0));
    } else {
      if (finish.x == 31.0) {
        vec2 grain = finish.z == 1.0 && at.x < 661.0 ? at.xz : at.zx;
        if (finish.z == 2.0 && abs(n.y) < 0.5) grain = face;
        base = mix(base, oak(base, grain), finish.z == 2.0 ? 0.42 : 0.62);
      }
      base *= 1.0 - f;
      sheen = lit * f * (0.16 + 0.32 * ceiling + 0.75 * smoothstep(0.99 - rough, 0.99, ray.z));
    }
  }
#endif`;
