// Packed as finish, roughness, variant. Assign by model material before meshes are merged.
const oak = [31, 0.43, 0], steel = [37, 0.36, 0], brass = [38, 0.33, 1], black = [38, 0.46, 2], quartz = [17, 0.31, 0];
const ceramic = [48, 0.24, 0], chrome = [37, 0.24, 2], hardwood = [1, 0.48, 0];
export const finishes = { porcelain: ceramic, ceramic, steel, brass, quartz, cotton: [39, 0.79, 2], felt: [39, 0.92, 3], terry: [39, 0.91, 3], plush: [39, 0.9, 3], decking: [27, 1, 0], railing: [28, 1, 0] };
const rock = [45, 0.84, 1], stones = { stone: rock, stone2: rock, stone3: rock, stone4: rock };
export const coatings = {
  basement: { batts: [39, 0.94, 7] },
  foyer: { tread: oak, cap: [31, 0.43, 1] },
  breakfast_nook: { blond: [31, 0.39, 2] },
  thurston_office: { desktop: [31, 0.4, 3] },
  yanie_office: {
    floor: hardwood, maple: [31, 0.4, 4], birch: [31, 0.47, 2], "birch, west": [31, 0.47, 4], "oak, east": [31, 0.44, 4],
    metal: black, chrome: steel, screen: [38, 0.38, 3], pine: [38, 0.48, 2],
    pellicle: [39, 0.74, 6], shelving: [38, 0.42, 2], ceramic, bedding: [39, 0.84, 3],
    leather: [39, 0.55, 0], sisal: [39, 0.8, 1], pouf: [39, 0.82, 3],
  },
  main_bedroom: { floor: hardwood },
  guest_bedroom: {
    floor: hardwood, "oak slat": [31, 0.45, 4], maple: [31, 0.45, 4], birch: [31, 0.53, 4],
    metal: black, chrome, percale: [39, 0.76, 2], mist: [39, 0.88, 3],
    heather: [39, 0.86, 4], ink: [39, 0.94, 5],
  },
  second_floor_w_i_c: {
    floor: hardwood, melamine: [49, 0.52, 0], bronze: [38, 0.47, 1], chrome, denim: [39, 0.83, 4],
  },
  guest_bath: {
    metal: black, chrome, marble: [9, 0.46, 0], courses: [11, 0.54, 0],
    shower: [39, 0.72, 2], sea: [39, 0.94, 5], foam: [39, 0.94, 5],
  },
  living_room: { leather: [39, 0.54, 0] },
  kitchen: {
    "painted jug": [48, 0.24, 1], cobalt: ceramic, glaze: ceramic,
    "dim steel": [37, 0.43, 1], polished: chrome, honey: brass, "rose gold": brass,
    "black glass": [38, 0.22, 3], brownstone: [20, 0.58, 0], tin: [37, 0.4, 3],
    bottle: [38, 0.24, 3], sisal: [39, 0.8, 1], wire: [37, 0.47, 3],
  },
  main_bath: { gold: brass, metal: black },
  main_floor_hall_bath: { granite: [17, 0.55, 1], iron: black },
  second_floor_hall_bath: {
    marble: [9, 0.46, 0], granite: quartz, porcelain: [48, 0.24, 2], gold: brass, metal: black, dark: black,
    walnut: [31, 0.43, 2], amber: [38, 0.24, 3],
  },
  back_yard: {
    ...stones, "stair timber": [43, 0.62, 0], "fence pine": [44, 0.86, 0], "gate iron": [45, 0.48, 0],
    coil: [38, 0.78, 4], guard: [38, 0.46, 2], carrier: [38, 0.31, 3], "drain line": [38, 0.68, 2],
  },
  covered_deck: { ...stones, pipe: black, gutter: [38, 0.5, 2] },
};

export const SATIN_REFLECTION = `f * (0.16 + 0.32 * ceiling + 0.75 * smoothstep(0.99 - rough, 0.99, ray.z))`;

export const COATING = `
#ifdef SATIN
  float kind = floor(finish.x);
  bool chrome = kind == 32.0, metal = kind == 37.0, hardware = kind == 38.0;
  bool painted = finish.x == 27.0 || (finish.x == 28.0 && finish.y == 1.0);
  bool ceramic = kind == 48.0;
  bool wood = kind == 31.0;
  bool coated = ceramic || painted || wood || chrome || metal || hardware || kind == 39.0 || kind == 49.0 || ((finish.x == 1.0 || finish.x == 9.0 || finish.x == 11.0 || finish.x == 17.0 || finish.x == 20.0) && finish.y < 1.0);
  float rough = painted ? mix(0.62, 0.35, wet * exposed(at)) : finish.y;
  bool stone = finish.x == 45.0 && finish.z == 1.0;
  coated = coated || stone;
#ifdef GROUNDS
  if (finish.x >= 43.0 && finish.x <= 45.0 && finish.y < 1.0) {
    coated = true;
    rough = mix(finish.y, 0.35, film);
  }
#endif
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
    } else if (finish.x == 20.0 || stone) {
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
      sheen = finish.z == 2.0 ? f * lit * (0.16 + 0.32 * ceiling) : f * skyColor * windowLight * 1.8;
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
      if (finish.z == 4.0) base *= 1.0 + 0.32 * (1.0 - smoothstep(0.05, 0.17, fwidth(face.x))) * sin(face.x * 24.0) * (1.0 - abs(n.y));
      else if (finish.z == 1.0) base *= 0.78 + 1.3 * band * band + 0.52 * f;
      else if (finish.z == 2.0) base += vec3(0.016, 0.012, 0.009) * (band + f);
      else base += vec3(0.025, 0.027, 0.03) * (band * band + 2.0 * f);
    } else if (kind == 39.0) {
      vec2 weave = face * vec2(1.6, 3.6);
      float over = sin(3.14159 * (weave.x + floor(weave.y)));
      float cord = sin(3.14159 * fract(weave.y + 0.07 * over));
      if (finish.z == 7.0) {
        vec2 uv = hungOn == 1 ? at.zy : at.xy;
        float mass = (cloudy(uv * vec2(0.21, 0.16)) - 0.5) * (1.0 - smoothstep(1.0, 2.8, footprint));
        vec2 flow = uv + vec2(1.8, 2.6) * mass;
        float wisps = (cloudy(flow * vec2(0.64, 1.26)) - 0.5) * (1.0 - smoothstep(0.3, 0.8, footprint));
        float grain = (smoothNoise(flow * vec2(1.7, 4.3)) - 0.5) * (1.0 - smoothstep(0.08, 0.24, footprint));
        float fuzz = (smoothNoise(flow * vec2(4.0, 9.0)) - 0.5) * (1.0 - smoothstep(0.04, 0.12, footprint));
        base *= 1.0 + 0.57 * mass + 0.49 * wisps + 0.33 * grain + 0.36 * fuzz;
        base += vec3(0.14, 0.114, 0.103) * pow(1.0 - nv, 2.2);
        surface = normalize(n + vec3(wisps, mass, wisps) * 0.43);
      } else if (finish.z == 6.0) {
        vec2 grid = (abs(n.y) > 0.7 ? at.xz : face) * vec2(5.0, 3.0);
        vec2 thread = cos(6.2831853 * grid) * (1.0 - smoothstep(vec2(0.22), vec2(0.55), fwidth(grid)));
        base *= 0.91 + dot(thread, vec2(0.27, 0.22));
      } else if (finish.z >= 2.0) {
        vec2 uv = abs(n.y) > 0.6 ? at.xz : face;
        vec2 yarn = uv * (finish.z == 4.0 ? vec2(6.0, 9.0) : vec2(12.0));
        float fiber = hash(floor(yarn)) - 0.5;
        float nap = finish.z == 2.0 ? 0.08 : finish.z == 3.0 ? 0.26 : finish.z == 4.0 ? 0.55 : 0.44;
        base *= 1.0 + nap * detail * (fiber + 0.32 * (smoothNoise(uv * 2.3) - 0.5));
        base += (0.012 + 0.04 * nap) * pow(1.0 - nv, 3.0);
      } else if (finish.z == 1.0) base *= 1.0 + detail * (0.36 * (cord - 0.7) + 0.13 * over + 0.1 * (hash(floor(weave)) - 0.5));
      else base += vec3(0.032 * pow(1.0 - nv, 2.0) + 0.006 * detail * smoothNoise(at.xz * 5.0));
    } else {
      if (wood) {
        vec2 grain = finish.z == 1.0 && at.x < 661.0 ? at.xz : at.zx;
        if (finish.z == 2.0 && abs(n.y) < 0.5) grain = face;
        if (finish.z == 4.0 && abs(n.y) < 0.5) grain = face.yx;
        base = mix(base, oak(base, grain), finish.z == 2.0 || finish.z == 4.0 ? 0.42 : 0.62);
      }
      base *= 1.0 - f;
      sheen = lit * ${SATIN_REFLECTION};
    }
  }
#endif`;
