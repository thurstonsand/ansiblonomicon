const escapeXml = (value) =>
  String(value).replace(
    /[&<>"']/g,
    (c) =>
      ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&apos;",
      })[c],
  );
const POLAROID_LIFE = 15 * 60 * 1000;
const MODE_NAMES = {
  off: "Off",
  heat: "Heat",
  cool: "Cool",
  heat_cool: "Heat/cool",
  auto: "Auto",
  dry: "Dry",
  fan_only: "Fan",
};
const HOLDS = {
  lights: (room) =>
    !!room.lights &&
    (room.hold.scenes || []).every(
      (scene) =>
        /^([01]\d|2[0-3]):[0-5]\d$/.test(scene.from) &&
        /^(scene|script)\./.test(scene.entity || ""),
    ),
  lock: (room) => !!room.entity?.startsWith("lock."),
  toggle: (room) => !!room.entity?.startsWith("cover."),
};
const resource = (type, text) => ({
  location: `data:${type},${encodeURIComponent(text)}`,
  cache: true,
});
// Hue Icons by arallsopp, CC BY-NC-SA 4.0, revision 4604f9ad40f251f829da9ac27a82dac74666742c.
// https://github.com/arallsopp/hass-hue-icons — unchanged paths; no icon-pack installation required.
const FIXTURE_PATHS = {
  "house:floor-lamp-full-shade":
    "M7 2H17V22H7Z M8 6V7H16V6Z M8 11V12H16V11Z M8 16V17H16V16Z",
  "house:homepod":
    "M5 6C5 1 19 1 19 6V18C19 23 5 23 5 18ZM7 6C7 8.5 17 8.5 17 6C17 3.5 7 3.5 7 6Z",
  "house:nest-hub":
    "M3 3H21Q23 3 23 5V16Q23 18 21 18H3Q1 18 1 16V5Q1 3 3 3ZM3 5V15H21V5ZM8 19H16L18 22H6Z",
  "hue:floor-spot":
    "M16.31,10.71c-0.89,0.32-2.1-0.77-2.68-2.43c-0.59-1.66-0.34-3.26,0.56-3.57c0.89-0.32,2.09,0.77,2.68,2.43 C17.46,8.8,17.21,10.4,16.31,10.71 M18.28,6.64c-0.88-2.43-2.67-4.02-4-3.56L5.37,7.22c-1.02,0.39-1.16,2.4-0.32,4.48 c0.84,2.08,2.57,3.56,3.59,3.17l1.12-0.41v2.81c-2.2,0.08-3.96,0.53-4.39,1.11c-0.07,0.09-0.11,0.19-0.11,0.28v0.94 c0,0.78,2.35,1.41,5.25,1.41s5.25-0.63,5.25-1.41v-0.94c0-0.71-1.96-1.29-4.5-1.39v-3.31l6.18-2.07 C18.78,11.42,19.15,9.07,18.28,6.64",
  "hue:iris":
    "M19.2,13.75c-1.15-0.38-2.85-1.48-5.14-3.78c-1.84-1.84-3.29-3.88-3.76-5.12c-0.1-0.27,0.14-0.54,0.43-0.49 c0.29,0.05,0.69,0.18,1.2,0.42c1.39,0.64,2.66,1.48,4.25,3.07c1.59,1.59,2.43,2.86,3.07,4.25c0.25,0.52,0.37,0.93,0.42,1.22 C19.72,13.59,19.46,13.83,19.2,13.75 M16.53,16.88c-0.05,0.16-0.2,0.26-0.36,0.26c-0.04,0-0.08,0-0.11-0.02 c-1.03-0.34-2.32-1.17-3.77-2.44c-1.72,0.95-4.54,2.06-4.47,2.54c0.14,0.92-0.41,1.43-1.45,0.39c-1.04-1.04-0.53-1.59,0.39-1.45 c0.48,0.07,1.61-2.78,2.55-4.5C8.18,10.32,7.29,8.96,6.93,8C6.85,7.8,6.95,7.59,7.14,7.52c0.19-0.07,0.41,0.02,0.48,0.22 C8.1,9,9.57,11,11.3,12.73c2.53,2.53,4.11,3.4,4.99,3.68C16.48,16.47,16.59,16.68,16.53,16.88 M20.43,11.8 c-1.44-3.09-5.12-6.8-8.18-8.24C11,2.97,10.08,2.87,9.51,3.16C9.44,3.2,9.38,3.25,9.3,3.29c-0.75,0.5-1.48,1.08-2.16,1.75 c-4.23,4.22-5.9,9.4-1.73,13.57c4.12,4.11,9.36,2.5,13.59-1.72c0.67-0.67,1.24-1.39,1.73-2.12c0.03-0.05,0.06-0.09,0.09-0.14 C21.14,14.06,21.04,13.09,20.43,11.8",
  "hue:signe-gradient-floor":
    "M12.2,13V1.4c0-0.3-0.2-0.5-0.5-0.5H9.8H9.2c-0.3,0-0.5,0.2-0.5,0.5v12.5c-0.3,0.3-0.6,0.6-0.6,1v0.3v6.3 c0,0.1,0,0.1,0,0.2c0.2,1.1,2.2,1.7,4.1,1.7s3.9-0.6,4.1-1.7c0-0.1,0-0.1,0-0.2v-6.3v-0.3C16.5,13.5,14.3,12.9,12.2,13z M11.2,14 c0,0.1-0.2,0.3-0.5,0.3s-0.5-0.2-0.5-0.3V1.9h1V14z",
  "hue:signe-gradient-table":
    "M11.6,15.5V1.4c0-0.3-0.2-0.5-0.5-0.5H8.4H7.5C7.2,0.9,7,1.1,7,1.4v15.3C6.5,17,6.2,17.4,6.2,18v2.6 c0,1.7,2.9,2.5,5.8,2.5s5.8-0.9,5.8-2.5V18C17.8,16.2,14.6,15.4,11.6,15.5z M10.6,16.8c0,0.1-0.1,0.5-0.8,0.5 c-0.7,0-0.8-0.4-0.8-0.5V1.9h1.7V16.8z",
  "hue:table-shade":
    "M14.16,5.77c-1.18,0.3-3.12,0.3-4.3,0C8.7,5.47,8.73,4.99,9.91,4.71c1.16-0.29,3.03-0.29,4.19,0 C15.28,4.99,15.32,5.47,14.16,5.77 M18.71,11.2l-2.03-6.93L16.66,4.2c-0.19-0.43-1.11-0.85-2.75-1.07c-1.25-0.17-2.52-0.17-3.77,0 C8.51,3.35,7.59,3.76,7.41,4.2L7.37,4.31L5.29,11.2c-0.03,0.1-0.05,0.2-0.04,0.3c0.17,1.14,2.23,2.06,6,2.17v3.6 c-1.83,0.1-3.3,0.54-3.66,1.11c-0.06,0.09-0.09,0.19-0.09,0.28v0.94 c0,0.78,2.02,1.41,4.5,1.41c2.48,0,4.5-0.63,4.5-1.41v-0.94 c0-0.7-1.62-1.27-3.75-1.39v-3.6c3.77-0.11,5.82-1.03,5.99-2.17C18.76,11.4,18.74,11.3,18.71,11.2",
};
// Top-down silhouettes drawn to scale at 1 unit = 40mm, nose toward -y, rendered rotated to face the bays.
const CAR_SHAPES = {
  beetle: `<path class="car-wheel" d="M-27 -39.7H-19V-23.7H-27ZM19 -39.7H27V-23.7H19ZM-27 23.7H-19V39.7H-27ZM19 23.7H27V39.7H19Z"/><path class="car-body" d="M-22 -15L-27 -13.5V-9.5L-22 -8.5ZM22 -15L27 -13.5V-9.5L22 -8.5Z"/><path class="car-body" d="M0 -53.5C11 -53.5 19.5 -50.5 22.5 -44C24.2 -39 24.6 -33 24.6 -27C24.6 -18 23.8 -8 23.8 2C23.8 12 24.8 20 24.8 29C24.8 38 24 46 20 50.5C16 53.2 9 53.5 0 53.5C-9 53.5 -16 53.2 -20 50.5C-24 46 -24.8 38 -24.8 29C-24.8 20 -23.8 12 -23.8 2C-23.8 -8 -24.6 -18 -24.6 -27C-24.6 -33 -24.2 -39 -22.5 -44C-19.5 -50.5 -11 -53.5 0 -53.5Z"/><path class="car-glass" d="M-15 -23.5C-5 -24.5 5 -24.5 15 -23.5C17.5 -20 19 -15.5 19.5 -11H-19.5C-19 -15.5 -17.5 -20 -15 -23.5Z"/><path class="car-glass" d="M-19.2 7H19.2C18.8 12 17.5 17 15 20.5C6 21.5 -6 21.5 -15 20.5C-17.5 17 -18.8 12 -19.2 7Z"/>`,
  model3: `<path class="car-wheel" d="M-25.5 -45.5H-18.5V-29.5H-25.5ZM18.5 -45.5H25.5V-29.5H18.5ZM-25.5 26.4H-18.5V42.4H-25.5ZM18.5 26.4H25.5V42.4H18.5Z"/><path class="car-body" d="M-21 -13L-25.5 -11.5V-7.5L-21 -6.5ZM21 -13L25.5 -11.5V-7.5L21 -6.5Z"/><path class="car-body" d="M0 -58.7C8 -58.7 14 -57.6 17.5 -55C21 -52 23.1 -46 23.1 -34C23.3 -10 23.1 12 22.6 32C22.3 44 21.8 52.5 20 55.8C17 58.2 8 58.7 0 58.7C-8 58.7 -17 58.2 -20 55.8C-21.8 52.5 -22.3 44 -22.6 32C-23.1 12 -23.3 -10 -23.1 -34C-23.1 -46 -21 -52 -17.5 -55C-14 -57.6 -8 -58.7 0 -58.7Z"/><path class="car-glass" d="M-11.5 -31C-4 -32.2 4 -32.2 11.5 -31C15 -27 17.4 -20 17.8 -12C18 -8 18 -4 18 -1H-18C-18 -4 -18 -8 -17.8 -12C-17.4 -20 -15 -27 -11.5 -31Z"/><path class="car-glass" d="M-18 2H18C17.8 12 16.5 22 14 28C12.5 31 7 32 0 32C-7 32 -12.5 31 -14 28C-16.5 22 -17.8 12 -18 2Z"/>`,
};

const GRADIENT_MODES = new Set(["ring", "fan", "strip", "radial", "blend"]);

const buildSubEmitters = (rootPoint, minX, minY, maxX, maxY) => {
  const clampX = (x) => Math.max(minX + 1.5, Math.min(maxX - 1.5, x));
  const clampY = (y) => Math.max(minY + 1.5, Math.min(maxY - 1.5, y));
  const flux = rootPoint.glowPercent ?? 100;
  const g = rootPoint.gradient;
  if (g === "ring") {
    return Array.from({ length: 5 }, (_, k) => {
      const angle = -90 + k * 72;
      const rad = (angle * Math.PI) / 180;
      return {
        ...rootPoint,
        x: clampX(rootPoint.x + Math.cos(rad) * 4),
        y: clampY(rootPoint.y + Math.sin(rad) * 4),
        glowPercent: flux / 5,
        beam: { angle, spread: 105, reach: 66 },
      };
    });
  }
  if (g === "fan" && rootPoint.beam) {
    const spread = rootPoint.beam.spread ?? 115;
    return Array.from({ length: 5 }, (_, k) => {
      const t = k / 4 - 0.5;
      return {
        ...rootPoint,
        glowPercent: flux / 5,
        beam: {
          ...rootPoint.beam,
          angle: rootPoint.beam.angle + t * spread * 0.72,
          spread: Math.max(36, spread * 0.45),
        },
      };
    });
  }
  if (g === "strip" && rootPoint.beam) {
    const spread = rootPoint.beam.spread ?? 140;
    const rad = (rootPoint.beam.angle * Math.PI) / 180;
    const tx = -Math.sin(rad);
    const ty = Math.cos(rad);
    const span = rootPoint.gradientSpan ?? 28;
    return Array.from({ length: 5 }, (_, k) => {
      const t = k / 4 - 0.5;
      return {
        ...rootPoint,
        x: clampX(rootPoint.x + tx * t * span),
        y: clampY(rootPoint.y + ty * t * span),
        glowPercent: flux / 5,
        beam: {
          ...rootPoint.beam,
          angle: rootPoint.beam.angle + t * 44,
          spread: Math.max(55, spread * 0.52),
        },
      };
    });
  }
  return null;
};

const splitRadialBands = (direct, bounce, point, minX, minY, width, height, gw, gh) => {
  const reach = point.beam?.reach ?? 80;
  const rSpan = (point.beam ? 36 * (reach / 65) : 29) * 1.45;
  const bands = Array.from({ length: 5 }, () => ({
    direct: new Float32Array(gw * gh),
    bounce: new Float32Array(gw * gh),
  }));
  const sigma2 = 2 * 0.26 * 0.26;
  const weights = new Float64Array(5);
  for (let gy = 0; gy < gh; gy++) {
    const py = minY + (gy + 0.5) * (height / gh);
    for (let gx = 0; gx < gw; gx++) {
      const px = minX + (gx + 0.5) * (width / gw);
      const idx = gy * gw + gx;
      const u = Math.min(1, Math.hypot(px - point.x, py - point.y) / rSpan);
      let sum = 0;
      for (let k = 0; k < 5; k++) {
        const diff = u - k / 4;
        const w = Math.exp(-(diff * diff) / sigma2);
        weights[k] = w;
        sum += w;
      }
      const dVal = direct[idx];
      const bVal = bounce[idx];
      for (let k = 0; k < 5; k++) {
        const wn = weights[k] / sum;
        bands[k].direct[idx] = dVal * wn;
        bands[k].bounce[idx] = bVal * wn;
      }
    }
  }
  return bands;
};

const expandPlacements = (entries) =>
  entries.flatMap(([entity, point]) => [
    [entity, point, 0],
    ...(point.extraPoints || []).map((extra, i) => [
      entity,
      { ...point, ...extra, beam: extra.beam ?? point.beam },
      i + 1,
    ]),
  ]);

const validateBeam = (beam, entity) => {
  if (
    !entity.startsWith("light.") ||
    typeof beam !== "object" ||
    beam === null ||
    !Number.isFinite(beam.angle) ||
    (beam.spread !== undefined &&
      (!Number.isFinite(beam.spread) ||
        beam.spread <= 0 ||
        beam.spread > 360)) ||
    (beam.reach !== undefined &&
      (!Number.isFinite(beam.reach) || beam.reach <= 0))
  )
    throw new Error(`Invalid beam for "${entity}".`);
};

// Precomputed 2D direct + 1-bounce Lambertian wall radiosity for rooms with directional lights.
const parsePathContours = (d) => {
  const tokens = d.match(/[a-zA-Z]|-?(?:\d+\.?\d*|\.\d+)/g) || [];
  const contours = [];
  let current = null,
    i = 0,
    cmd = "",
    cx = 0,
    cy = 0,
    sx = 0,
    sy = 0;
  const num = () => {
    const raw = tokens[i++];
    if (raw === undefined || /^[a-zA-Z]$/.test(raw))
      throw new Error(`Expected coordinate after "${cmd}" in room radiosity.`);
    return Number(raw);
  };
  const push = (nx, ny) => {
    if (!current) {
      current = [];
      contours.push(current);
    }
    if (Math.hypot(nx - cx, ny - cy) > 1e-6)
      current.push({ x1: cx, y1: cy, x2: nx, y2: ny });
    cx = nx;
    cy = ny;
  };
  while (i < tokens.length) {
    if (/^[a-zA-Z]$/.test(tokens[i])) cmd = tokens[i++];
    if (cmd === "M" || cmd === "m") {
      const nx = cmd === "m" ? cx + num() : num();
      const ny = cmd === "m" ? cy + num() : num();
      cx = sx = nx;
      cy = sy = ny;
      current = [];
      contours.push(current);
      cmd = cmd === "m" ? "l" : "L";
    } else if (cmd === "L" || cmd === "l") {
      push(cmd === "l" ? cx + num() : num(), cmd === "l" ? cy + num() : num());
    } else if (cmd === "H" || cmd === "h") {
      push(cmd === "h" ? cx + num() : num(), cy);
    } else if (cmd === "V" || cmd === "v") {
      push(cx, cmd === "v" ? cy + num() : num());
    } else if (cmd === "Z" || cmd === "z") {
      push(sx, sy);
      current = null;
      cmd = "";
    } else {
      throw new Error(
        `Unsupported or misplaced SVG path token "${cmd || tokens[i]}" in room radiosity.`,
      );
    }
  }
  return contours.filter((c) => c.length > 0);
};

const subtractOpenings = (seg, openings) => {
  const dx = seg.x2 - seg.x1;
  const dy = seg.y2 - seg.y1;
  const len = Math.hypot(dx, dy);
  if (len < 1e-6) return [];
  const ux = dx / len;
  const uy = dy / len;
  const cuts = [];
  for (const op of openings) {
    const d1 = Math.abs((op.x1 - seg.x1) * uy - (op.y1 - seg.y1) * ux);
    const d2 = Math.abs((op.x2 - seg.x1) * uy - (op.y2 - seg.y1) * ux);
    if (d1 > 1.5 || d2 > 1.5) continue;
    const p1 = ((op.x1 - seg.x1) * ux + (op.y1 - seg.y1) * uy) / len;
    const p2 = ((op.x2 - seg.x1) * ux + (op.y2 - seg.y1) * uy) / len;
    const a = Math.max(0, Math.min(p1, p2));
    const b = Math.min(1, Math.max(p1, p2));
    if (b - a > 1e-4) cuts.push([a, b]);
  }
  if (!cuts.length) return [seg];
  cuts.sort((a, b) => a[0] - b[0]);
  const out = [];
  let t = 0;
  for (const [a, b] of cuts) {
    if (a > t + 1e-4)
      out.push({
        x1: seg.x1 + dx * t,
        y1: seg.y1 + dy * t,
        x2: seg.x1 + dx * a,
        y2: seg.y1 + dy * a,
      });
    t = Math.max(t, b);
  }
  if (t < 1 - 1e-4)
    out.push({
      x1: seg.x1 + dx * t,
      y1: seg.y1 + dy * t,
      x2: seg.x2,
      y2: seg.y2,
    });
  return out;
};

const segmentsIntersect = (ax, ay, bx, by, s) => {
  const rdx = bx - ax,
    rdy = by - ay;
  const sdx = s.x2 - s.x1,
    sdy = s.y2 - s.y1;
  const denom = rdx * sdy - rdy * sdx;
  if (Math.abs(denom) < 1e-7) return false;
  const qpx = s.x1 - ax,
    qpy = s.y1 - ay;
  const t = (qpx * sdy - qpy * sdx) / denom;
  const u = (qpx * rdy - qpy * rdx) / denom;
  const eps = Math.min(0.45, 0.25 / Math.max(Math.hypot(rdx, rdy), 1e-6));
  return t > eps && t < 1 - eps && u > 0.001 && u < 0.999;
};

const beamResponse = (dx, dy, angleDeg, spreadDeg) => {
  const rad = (angleDeg * Math.PI) / 180;
  const d = Math.hypot(dx, dy);
  if (d < 1e-4) return 1;
  const cosT = (dx * Math.cos(rad) + dy * Math.sin(rad)) / d;
  const half = ((spreadDeg * 0.5) * Math.PI) / 180;
  const cosEdge = Math.cos(Math.min(Math.PI * 0.92, half * 1.18));
  if (cosT <= cosEdge) return 0.03;
  const u = Math.max(0, (cosT - cosEdge) / (1 - cosEdge));
  return 0.03 + 0.97 * u ** 1.55;
};

const beamIntegral = (beam) => {
  if (!beam) return Math.PI * 2;
  const spread = beam.spread ?? 120;
  const steps = 180;
  let sum = 0;
  for (let i = 0; i < steps; i++) {
    const a = (i / steps) * Math.PI * 2;
    sum += beamResponse(Math.cos(a), Math.sin(a), 0, spread);
  }
  return (sum / steps) * Math.PI * 2;
};

const buildRoomRadiosity = (room, floor, lights) => {
  const contours = parsePathContours(room.path);
  let minX = Infinity,
    minY = Infinity,
    maxX = -Infinity,
    maxY = -Infinity,
    convex = contours.length === 1;
  const openings = (floor.openings || [])
    .filter((o) => !o.between || o.between.includes(room.id))
    .flatMap((o) => parsePathContours(o.path).flat());

  const solidWalls = [];
  const patches = [];
  const subdivide = (seg, nx, ny) => {
    const len = Math.hypot(seg.x2 - seg.x1, seg.y2 - seg.y1);
    const n = Math.max(1, Math.round(len / 5));
    const step = len / n;
    for (let i = 0; i < n; i++) {
      const t = (i + 0.5) / n;
      patches.push({
        x: seg.x1 + (seg.x2 - seg.x1) * t,
        y: seg.y1 + (seg.y2 - seg.y1) * t,
        nx,
        ny,
        ds: step,
      });
    }
  };

  for (const contour of contours) {
    let signedArea2 = 0,
      prevCross = 0;
    for (let i = 0; i < contour.length; i++) {
      const s = contour[i];
      const next = contour[(i + 1) % contour.length];
      minX = Math.min(minX, s.x1, s.x2);
      minY = Math.min(minY, s.y1, s.y2);
      maxX = Math.max(maxX, s.x1, s.x2);
      maxY = Math.max(maxY, s.y1, s.y2);
      signedArea2 += s.x1 * s.y2 - s.x2 * s.y1;
      const cross =
        (s.x2 - s.x1) * (next.y2 - next.y1) -
        (s.y2 - s.y1) * (next.x2 - next.x1);
      if (Math.abs(cross) > 1e-4) {
        if (prevCross && Math.sign(cross) !== Math.sign(prevCross))
          convex = false;
        prevCross = cross;
      }
    }
    const normalSign = signedArea2 >= 0 ? 1 : -1;
    for (const seg of contour) {
      for (const s of subtractOpenings(seg, openings)) {
        solidWalls.push(s);
        const len = Math.hypot(s.x2 - s.x1, s.y2 - s.y1);
        subdivide(
          s,
          (normalSign * -(s.y2 - s.y1)) / len,
          (normalSign * (s.x2 - s.x1)) / len,
        );
      }
    }
  }

  const solidPartitions =
    room.partitions && room.solidPartitions !== false
      ? parsePathContours(room.partitions)
          .flat()
          .flatMap((s) => subtractOpenings(s, openings))
      : [];
  for (const s of solidPartitions) {
    const len = Math.hypot(s.x2 - s.x1, s.y2 - s.y1);
    const nx = -(s.y2 - s.y1) / len;
    const ny = (s.x2 - s.x1) / len;
    subdivide(s, nx, ny);
    subdivide(s, -nx, -ny);
  }
  const blockers = convex
    ? solidPartitions
    : [...solidWalls, ...solidPartitions];

  const width = maxX - minX;
  const height = maxY - minY;
  const scale = Math.min(1 / 2.5, 72 / Math.max(width, height));
  const gw = Math.max(16, Math.round(width * scale));
  const gh = Math.max(16, Math.round(height * scale));
  const occluded = (ax, ay, bx, by) =>
    blockers.length > 0 &&
    blockers.some((s) => segmentsIntersect(ax, ay, bx, by, s));

  const computeMaps = () => {
    const maps = new Map();
    const accumulateEmitter = (point, direct, bounce) => {
      const beam = point.beam || null;
      const spread = beam?.spread ?? 120;
      const reach = beam?.reach ?? 80;
      const flux = (point.glowPercent ?? 100) / 100;
      const omega = beamIntegral(beam);
      const peakIntensity = (flux * 1.85) / omega;
      const rDirect = beam ? 36 * (reach / 65) : 29;
      const rWall = beam ? 26 : 22;
      const rBounce = 24;
      const directScale = beam ? 0.92 : 1.55;

      const litPatches = [];
      for (const w of patches) {
        const dx = w.x - point.x;
        const dy = w.y - point.y;
        const d = Math.hypot(dx, dy);
        const cosInc = -(dx * w.nx + dy * w.ny) / Math.max(d, 1e-4);
        if (cosInc <= 0) continue;
        if (occluded(point.x, point.y, w.x + w.nx * 0.5, w.y + w.ny * 0.5))
          continue;
        const angF = beam ? beamResponse(dx, dy, beam.angle, spread) : 1;
        const E = (peakIntensity * angF * cosInc) / (1 + (d / rWall) ** 2.2);
        if (E > 0.004) litPatches.push({ ...w, flux: E * w.ds });
      }

      for (let gy = 0; gy < gh; gy++) {
        const py = minY + (gy + 0.5) * (height / gh);
        for (let gx = 0; gx < gw; gx++) {
          const px = minX + (gx + 0.5) * (width / gw);
          const idx = gy * gw + gx;

          if (!occluded(point.x, point.y, px, py)) {
            const dx = px - point.x;
            const dy = py - point.y;
            const d = Math.hypot(dx, dy);
            const angF = beam ? beamResponse(dx, dy, beam.angle, spread) : 1;
            direct[idx] +=
              (peakIntensity * directScale * angF) /
              (1 + (d / rDirect) ** 2.25);
          }

          let bSum = 0;
          for (let k = 0; k < litPatches.length; k++) {
            const p = litPatches[k];
            const rx = px - p.x;
            const ry = py - p.y;
            const rd = Math.hypot(rx, ry);
            const cosOut = (rx * p.nx + ry * p.ny) / Math.max(rd, 1e-4);
            if (cosOut <= 0) continue;
            if (occluded(p.x + p.nx * 0.5, p.y + p.ny * 0.5, px, py))
              continue;
            bSum += (p.flux * cosOut) / (1 + (rd / rBounce) ** 2.2);
          }
          bounce[idx] += bSum * (0.24 / Math.PI);
        }
      }
    };

    for (const [entity, rootPoint] of lights) {
      const subEmitters = buildSubEmitters(rootPoint, minX, minY, maxX, maxY);
      if (subEmitters) {
        maps.set(
          entity,
          subEmitters.map((sub) => {
            const direct = new Float32Array(gw * gh);
            const bounce = new Float32Array(gw * gh);
            accumulateEmitter(sub, direct, bounce);
            return { direct, bounce };
          }),
        );
        continue;
      }
      const direct = new Float32Array(gw * gh);
      const bounce = new Float32Array(gw * gh);
      const emitters = [
        rootPoint,
        ...(rootPoint.extraPoints || []).map((extra) => ({
          ...rootPoint,
          ...extra,
          beam: extra.beam ?? rootPoint.beam,
        })),
      ];
      for (const point of emitters) accumulateEmitter(point, direct, bounce);
      maps.set(
        entity,
        rootPoint.gradient === "radial"
          ? splitRadialBands(
              direct,
              bounce,
              rootPoint,
              minX,
              minY,
              width,
              height,
              gw,
              gh,
            )
          : [{ direct, bounce }],
      );
    }
    return maps;
  };

  return {
    minX,
    minY,
    width,
    height,
    gw,
    gh,
    reflectance: room.reflectance ?? 0.62,
    lights,
    maps: null,
    computeMaps,
    sig: "",
    dataUrl: "",
  };
};

class HouseAtlas extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this.floorId = "main";
    this.roomId = null;
    this.deviceId = null;
    this.listMode = false;
    this.controlRoom = false;
    this.pendingTargets = new Map();
    this.cards = [];
    this.controlStyle = "";
    this.lampCards = [];
    this.polaroids = new Map();
    this.radiosityCache = new Map();
    this.mobile = false;
    this.keyboardNavigation = false;
    this.resizeObserver = new ResizeObserver(() => {
      const mobile = this.getBoundingClientRect().width <= 1000;
      if (mobile !== this.mobile) {
        this.mobile = mobile;
        if (this.helpers) this.renderSceneDocks();
      }
      this.syncTopLayer();
      this.syncRoomShape();
      const host = this.shadowRoot.querySelector(".detail-host");
      if (this.helpers && this.room && host && getComputedStyle(host).getPropertyValue("--controls").trim() !== this.controlStyle)
        this.renderDetails();
      const wrap = this.shadowRoot.querySelector(".map-wrap");
      if (this.helpers && this.roomFocus && wrap && (Number(getComputedStyle(wrap).getPropertyValue("--room-margin")) || 24) !== this.roomMargin)
        this.renderMap();
      this.positionDevices();
      this.positionFloorDevices();
    });
  }

  connectedCallback() {
    this.inputEvents = new AbortController();
    this.ownerDocument.addEventListener(
      "pointerdown",
      () => {
        this.keyboardNavigation = false;
        this.removeAttribute("keyboard-navigation");
      },
      { capture: true, signal: this.inputEvents.signal },
    );
    this.ownerDocument.addEventListener(
      "keydown",
      (event) => {
        if (
          !event.altKey &&
          !event.metaKey &&
          [
            "Tab",
            "Enter",
            " ",
            "ArrowUp",
            "ArrowDown",
            "ArrowLeft",
            "ArrowRight",
            "ContextMenu",
            "F10",
          ].includes(event.key)
        ) {
          this.keyboardNavigation = true;
          this.setAttribute("keyboard-navigation", "");
        }
      },
      { capture: true, signal: this.inputEvents.signal },
    );
    this.mobile = this.getBoundingClientRect().width <= 1000;
    this.resizeObserver.observe(this);
    this.resizeObserver.observe(this.shadowRoot.querySelector(".map-wrap"));
    this.irrigationClock = setInterval(() => this.updateSprinklers(), 15000);
    if (this.helpers) this.renderDetails();
  }

  disconnectedCallback() {
    this.inputEvents.abort();
    this.resizeObserver.disconnect();
    this.lockPage(false);
    clearInterval(this.irrigationClock);
    this.shadowRoot
      .querySelectorAll("dialog[open]")
      .forEach((dialog) => dialog.close());
  }

  setConfig(config) {
    if (!config.floors?.length) throw new Error("House Atlas requires floors.");
    for (const floor of config.floors) {
      for (const room of floor.rooms) {
        if (
          !/^[a-z_]+$/.test(room.id) ||
          !room.name ||
          !room.path ||
          !room.label
        )
          throw new Error("Invalid room definition.");
        for (const vehicle of room.vehicles || [])
          if (!CAR_SHAPES[vehicle.id])
            throw new Error(`No car shape for vehicle "${vehicle.id}".`);
        if (room.hold && !HOLDS[room.hold.action]?.(room))
          throw new Error(`Invalid hold for room "${room.id}".`);
        if (
          room.reflectance !== undefined &&
          (!Number.isFinite(room.reflectance) ||
            room.reflectance < 0 ||
            room.reflectance > 1)
        )
          throw new Error(
            `reflectance must be between 0 and 1 for room "${room.id}".`,
          );
        if (
          room.radiosity !== undefined &&
          typeof room.radiosity !== "boolean"
        )
          throw new Error(`radiosity must be boolean for room "${room.id}".`);
        if (
          room.solidPartitions !== undefined &&
          typeof room.solidPartitions !== "boolean"
        )
          throw new Error(
            `solidPartitions must be boolean for room "${room.id}".`,
          );
      }
    }
    if (!config.override?.startsWith("input_boolean."))
      throw new Error("House Atlas requires an input_boolean override.");
    if (
      config.irrigation &&
      (!/^sensor\.[a-z0-9_]+$/.test(config.irrigation.history) ||
        !/^sensor\.[a-z0-9_]+$/.test(config.irrigation.lastRun) ||
        !/^switch\.[a-z0-9_]+$/.test(config.irrigation.controller))
    )
      throw new Error("Irrigation requires controller and history entities.");
    for (const zone of Object.values(config.irrigation?.zones || {})) {
      if (
        !/^sensor\.[a-z0-9_]+$/.test(zone.entity) ||
        !/^binary_sensor\.[a-z0-9_]+$/.test(zone.running) ||
        !/^switch\.[a-z0-9_]+$/.test(zone.enabled) ||
        !Number.isInteger(zone.station) ||
        zone.station < 0
      )
        throw new Error("Invalid irrigation zone.");
    }
    for (const [entity, point] of Object.entries({
      ...config.placements,
      ...config.irrigation?.markers,
    })) {
      const floor = config.floors.find((floor) => floor.id === point.floor);
      const sprinkler = config.irrigation?.markers[entity];
      if (
        !(sprinkler
          ? /^[a-z_]+$/.test(entity) &&
            point.name &&
            config.irrigation.zones[point.zone]
          : /^(light|lock|cover|camera|climate|media_player|switch)\.[a-z0-9_]+$/.test(
              entity,
            )) ||
        !floor?.rooms.some((room) => room.id === point.room) ||
        !Number.isFinite(point.x) ||
        !Number.isFinite(point.y) ||
        point.x < 0 ||
        point.x > floor.width ||
        point.y < 0 ||
        point.y > floor.height
      )
        throw new Error(`Invalid placement for "${entity}".`);
      if (
        point.door !== undefined &&
        !(
          (point.door === "front" && entity.startsWith("lock.")) ||
          (point.door === "garage" && entity.startsWith("cover."))
        )
      )
        throw new Error(`Invalid door for "${entity}".`);
      if (
        entity.startsWith("light.") &&
        (!point.icon ||
          (!/^mdi:[a-z0-9-]+$/.test(point.icon) && !FIXTURE_PATHS[point.icon]))
      )
        throw new Error(`Choose a fixture icon for "${entity}".`);
      if (
        point.glowPercent !== undefined &&
        (!Number.isFinite(point.glowPercent) ||
          point.glowPercent < 0 ||
          point.glowPercent > 100)
      )
        throw new Error(
          `glowPercent must be between 0 and 100 for "${entity}".`,
        );
      if (
        point.fallbackColor !== undefined &&
        (!Array.isArray(point.fallbackColor) ||
          point.fallbackColor.length !== 3 ||
          point.fallbackColor.some(
            (value) => !Number.isInteger(value) || value < 0 || value > 255,
          ))
      )
        throw new Error(
          `fallbackColor must be three RGB bytes for "${entity}".`,
        );
      if (point.beam !== undefined) validateBeam(point.beam, entity);
      if (
        point.gradient !== undefined &&
        (!entity.startsWith("light.") || !GRADIENT_MODES.has(point.gradient))
      )
        throw new Error(`Invalid gradient mode for "${entity}".`);
      if (
        point.gradientSpan !== undefined &&
        (!entity.startsWith("light.") ||
          !Number.isFinite(point.gradientSpan) ||
          point.gradientSpan <= 0)
      )
        throw new Error(`Invalid gradientSpan for "${entity}".`);
      if (point.extraPoints !== undefined) {
        if (!entity.startsWith("light.") || !Array.isArray(point.extraPoints))
          throw new Error(`Invalid extraPoints for "${entity}".`);
        for (const extra of point.extraPoints) {
          if (
            typeof extra !== "object" ||
            extra === null ||
            !Number.isFinite(extra.x) ||
            !Number.isFinite(extra.y) ||
            extra.x < 0 ||
            extra.x > floor.width ||
            extra.y < 0 ||
            extra.y > floor.height
          )
            throw new Error(`Invalid extraPoints entry for "${entity}".`);
          if (extra.beam !== undefined) validateBeam(extra.beam, entity);
        }
      }
    }
    this.radiosityCache = new Map();
    if (
      !config.thermostats?.length ||
      config.thermostats.some(
        (zone) =>
          !zone.entity?.startsWith("climate.") ||
          !zone.name ||
          (zone.statusEntity !== undefined &&
            !zone.statusEntity?.startsWith("climate.")),
      )
    )
      throw new Error("House Atlas requires named climate thermostats.");
    const [low, high] = config.thermostatScale || [];
    if (!Number.isInteger(low) || !Number.isInteger(high) || low >= high)
      throw new Error("House Atlas requires a thermostatScale of [low, high].");
    if (
      config.thermostatDeadband !== undefined &&
      (typeof config.thermostatDeadband !== "number" ||
        !Number.isFinite(config.thermostatDeadband) ||
        config.thermostatDeadband < 0 ||
        config.thermostatDeadband >= high - low)
    )
      throw new Error(
        "House Atlas thermostatDeadband must be smaller than the scale span.",
      );
    if (
      (config.lamps || []).some(
        (lamp) =>
          !lamp.entity?.startsWith("light.") ||
          !lamp.name ||
          (lamp.sceneArea !== undefined && typeof lamp.sceneArea !== "string"),
      )
    )
      throw new Error("House Atlas lamps must be named lights.");
    this.config = config;
    this.render();
  }

  getCardSize() {
    return 12;
  }

  set hass(hass) {
    const previous = this._hass;
    this._hass = hass;
    if (!this.config) return;
    for (const [entity, pending] of this.pendingTargets) {
      if (hass.states[entity]?.state !== pending.mode)
        this.clearPending(entity);
    }
    this.updateGlobal();
    this.updateControlRoom();
    this.updatePolaroids();
    if (!this.helpers) {
      if (!this.loading) {
        this.loading = window
          .loadCardHelpers()
          .then((helpers) => {
            this.helpers = helpers;
            helpers.importMoreInfoControl("light");
            this.renderMap();
            this.renderDetails();
            this.renderLamps();
          })
          .catch((error) => this.showError(error));
      }
      return;
    }
    // Floorplan binds rules only for entities present when the map is created.
    if (
      Object.entries(this.config.matics || {}).some(
        ([id, robot]) =>
          robot.floor === this.floorId &&
          this.maticPoint(id, previous) !== this.maticPoint(id, hass),
      ) ||
      this.mapEntities(this.floor).some(
        (id) => !previous?.states[id] && hass.states[id],
      )
    ) {
      this.shadowRoot.querySelector(".local-zoom[open]")?.close();
      if (this.room && !this.hasDevices(this.room)) this.selectRoom(null);
      else this.renderMap();
    }
    if (this.map) this.map.hass = hass;
    for (const card of [...this.cards, ...this.lampCards]) card.hass = hass;
    this.updateRoomDevices();
    this.updateSummary();
    this.updateList();
    this.updateLockButtons();
    this.updateScenes();
  }

  get floor() {
    return this.config.floors.find((floor) => floor.id === this.floorId);
  }
  get room() {
    return this.floor.rooms.find((room) => room.id === this.roomId);
  }

  get placements() {
    const result = {
      ...this.config.placements,
      ...this.config.irrigation?.markers,
    };
    for (const [id, robot] of Object.entries(this.config.matics || {})) {
      const point = this.maticPoint(id, this._hass);
      if (point)
        result[id] = {
          floor: robot.floor,
          room: point[0],
          x: point[1],
          y: point[2],
        };
    }
    return result;
  }

  maticPoint(id, hass) {
    const state = hass?.states[id];
    if (!state || ["unknown", "unavailable"].includes(state.state)) return;
    const robot = this.config.matics[id];
    return state.state === "docked"
      ? robot.dock
      : robot.rooms[
          hass.states[`sensor.${id.split(".")[1]}_current_area`]?.state
            ?.trim()
            .toLowerCase()
            .replace(/^the /, "")
        ];
  }

  maticFlag(id, flag) {
    return (
      this._hass.states[`binary_sensor.${id.split(".")[1]}_${flag}`]?.state ===
      "on"
    );
  }

  get roomPlacements() {
    return Object.entries(this.placements).filter(
      ([, point]) => point.floor === this.floorId && point.room === this.roomId,
    );
  }

  get roomFocus() {
    return (
      !this.listMode && !this.controlRoom && this.roomPlacements.length > 0
    );
  }

  hasDevices(room) {
    return !!(
      room.lights?.length ||
      room.entity ||
      room.appliances?.length ||
      Object.values(this.placements).some((p) => p.room === room.id)
    );
  }

  get visiblePlacements() {
    return Object.entries(this.placements).filter(
      ([, point]) =>
        point.floor === this.floorId &&
        (!this.roomFocus || point.room === this.roomId),
    );
  }

  get rooms() {
    return this.config.floors.flatMap((floor) => floor.rooms);
  }

  get lamps() {
    return this.config.lamps || [];
  }

  houseLights() {
    return [
      ...new Set([
        ...this.rooms.flatMap((room) => room.lights || []),
        ...this.lamps.map((lamp) => lamp.entity),
      ]),
    ];
  }

  lightControl(entity) {
    const room = this.rooms.find((room) => room.lights?.includes(entity));
    return (
      room?.controls?.find(
        (control) =>
          control.entity === entity ||
          this._hass.states[control.entity]?.attributes.entity_id?.includes(
            entity,
          ),
      )?.entity ||
      room?.group ||
      entity
    );
  }

  roomLightTargets(room) {
    return room.group
      ? [room.group]
      : [...new Set(room.lights.map((entity) => this.lightControl(entity)))];
  }

  toggleRoomLights(room) {
    const on = room.lights.some((id) => this._hass.states[id]?.state === "on");
    const scene = this.currentScene(room.hold?.scenes || []);
    if (!on && scene) return this.activateScene(scene.entity);
    const targets = this.roomLightTargets(room).filter((id) =>
      ["on", "off"].includes(this._hass.states[id]?.state),
    );
    if (targets.length)
      return this.perform("light", on ? "turn_off" : "turn_on", targets);
  }

  perimeter() {
    return this.rooms
      .filter((room) => /^(lock|cover)\./.test(room.entity || ""))
      .map((room) => {
        const state = this._hass.states[room.entity]?.state;
        const lock = room.entity.startsWith("lock.");
        return {
          entity: room.entity,
          lock,
          name: room.mapNote.replace(/ Door$/, " door"),
          open: lock ? state !== "locked" : state !== "closed",
        };
      });
  }

  pausedSince() {
    return new Date(
      this._hass.states[this.config.override].last_changed,
    ).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
  }

  updateGlobal() {
    const root = this.shadowRoot;
    const on = (id) => this._hass.states[id]?.state === "on";
    const lit = this.houseLights().filter(on).length;
    const lights = root.querySelector(".g-lights");
    lights.hidden = !!this.room || !lit;
    lights.querySelector("b").textContent =
      `${lit} ${lit === 1 ? "light" : "lights"} on`;
    lights.querySelector("small").textContent = [
      ...this.rooms.filter((room) => (room.lights || []).some(on)),
      ...this.lamps.filter((lamp) => on(lamp.entity)),
    ]
      .map((place) => place.name)
      .join(" · ");
    const perimeter = this.perimeter();
    const open = perimeter.filter((door) => door.open);
    const secure = root.querySelector(".g-secure");
    secure.hidden = !open.length;
    secure.querySelector("b").textContent =
      open.length === 1
        ? `${open[0].name} ${open[0].lock ? "unlocked" : "open"}`
        : `${open.length} open`;
    secure.querySelector("small").textContent = open
      .map((door) => door.name)
      .join(" · ");
    root.querySelector(".strip").hidden = lights.hidden && secure.hidden;
    const paused = this._hass.states[this.config.override]?.state === "on";
    const stamp = root.querySelector(".stamp");
    if (stamp.hidden === paused) stamp.removeAttribute("style");
    stamp.hidden = !paused;
    if (paused)
      stamp.querySelector(".since").textContent =
        `since ${this.pausedSince()} · drag off to resume`;
  }

  thermostatAction(entity) {
    const state = this._hass.states[entity];
    const zone = this.config.thermostats.find((z) => z.entity === entity);
    const status = zone?.statusEntity
      ? this._hass.states[zone.statusEntity]
      : null;
    return (
      state?.attributes?.hvac_action ||
      (status && !["unavailable", "unknown"].includes(status.state)
        ? status.attributes?.hvac_action
        : null) ||
      null
    );
  }

  thermostatTicks() {
    const [low, high] = this.config.thermostatScale;
    return Array.from({ length: high - low + 1 }, (_, i) => {
      const left = `${(i / (high - low)) * 100}%`;
      const temp = low + i;
      return `<span class="tick" data-temp="${temp}" style="left:${left}"></span><span class="tick-label" data-temp="${temp}" style="left:${left}">${temp}</span>`;
    }).join("");
  }

  thermostatBodyMarkup(zone) {
    const ticks = this.thermostatTicks();
    return `<p class="offline" hidden></p>${[
      ["temperature", "Target"],
      ["target_temp_low", "Heat to"],
      ["target_temp_high", "Cool to"],
    ]
      .map(
        ([field, label]) =>
          `<section class="setpoint" data-field="${field}" hidden><p class="setpoint-label"><span class="setpoint-name">${label}</span><span class="setpoint-value"></span></p><div class="rule"><button class="step" data-step="-1" aria-label="Lower ${escapeXml(zone.name)} ${label.toLowerCase()}">‹</button><div class="track"><div class="deadband-zone" hidden></div><div class="active-span" hidden></div><div class="ticks">${ticks}</div><div class="target-mark" role="slider" tabindex="0" aria-label="${escapeXml(zone.name)} ${label.toLowerCase()} temperature"><span class="grip"></span></div><div class="measured-mark" role="img"></div></div><button class="step" data-step="1" aria-label="Raise ${escapeXml(zone.name)} ${label.toLowerCase()}">›</button></div></section>`,
      )
      .join("")}`;
  }

  thermostatStepping(attributes = {}) {
    const unit = this._hass.config.unit_system.temperature;
    const step = attributes.target_temp_step || (unit === "°C" ? 0.5 : 1);
    const deadband = Math.max(
      step,
      this.config.thermostatDeadband ?? (unit === "°C" ? 1.5 : 3),
    );
    return { unit, step, deadband };
  }

  zoneView(zone, field = "temperature") {
    const entity = this._hass.states[zone.entity];
    const attributes = entity?.attributes || {};
    const hvacAction = this.thermostatAction(zone.entity);
    const { unit, step, deadband } = this.thermostatStepping(attributes);
    const pending = this.pendingTargets.get(zone.entity);
    const targets = { ...attributes, ...pending?.values };
    const [low, high] = this.config.thermostatScale;
    const absMin = Math.max(low, attributes.min_temp ?? low);
    const absMax = Math.min(high, attributes.max_temp ?? high);
    const min = field === "target_temp_high" ? absMin + deadband : absMin;
    const max = field === "target_temp_low" ? absMax - deadband : absMax;
    const available =
      !!entity && !["unavailable", "unknown"].includes(entity.state);
    const role =
      field === "target_temp_low" ||
      (field === "temperature" && entity?.state === "heat")
        ? "heat"
        : field === "target_temp_high" ||
            (field === "temperature" && entity?.state === "cool")
          ? "cool"
          : "";
    return {
      entity,
      attributes,
      hvacAction,
      unit,
      role,
      range: entity?.state === "heat_cool",
      available,
      adjustable: available && targets[field] != null && min <= max,
      current: attributes.current_temperature ?? null,
      target: targets[field] ?? null,
      pending:
        pending?.values[field] !== undefined &&
        !(
          pending.state === "sent" &&
          attributes[field] === pending.values[field]
        ),
      min,
      max,
      absMin,
      absMax,
      step,
      deadband,
    };
  }

  setTarget(zone, field, value, delay) {
    const view = this.zoneView(zone, field);
    if (!view.adjustable) return;
    const round = (n) => Number((Math.round(n / view.step) * view.step).toFixed(1));
    const target = Math.min(view.max, Math.max(view.min, round(value)));
    const existing = this.pendingTargets.get(zone.entity);
    const pending = existing || {};
    clearTimeout(pending.commit);
    clearTimeout(pending.expiry);
    const explicit = new Set(pending.explicit || []);
    explicit.add(field);
    const values = { ...pending.values, [field]: target };
    if (view.range && field !== "temperature") {
      const otherField =
        field === "target_temp_low" ? "target_temp_high" : "target_temp_low";
      const otherBase = explicit.has(otherField)
        ? values[otherField]
        : view.attributes[otherField];
      if (field === "target_temp_low") {
        if (otherBase != null && otherBase < target + view.deadband - 1e-6) {
          values.target_temp_high = Math.min(
            view.absMax,
            round(target + view.deadband),
          );
        } else if (!explicit.has("target_temp_high")) {
          delete values.target_temp_high;
        }
      } else {
        if (otherBase != null && otherBase > target - view.deadband + 1e-6) {
          values.target_temp_low = Math.max(
            view.absMin,
            round(target - view.deadband),
          );
        } else if (!explicit.has("target_temp_low")) {
          delete values.target_temp_low;
        }
      }
    }
    pending.explicit = explicit;
    pending.values = values;
    pending.mode = view.entity.state;
    pending.state = "draft";
    if (delay !== null)
      pending.commit = setTimeout(() => this.commitTarget(zone.entity), delay);
    this.pendingTargets.set(zone.entity, pending);
    this.updateThermostats();
  }

  async commitTarget(entity) {
    const pending = this.pendingTargets.get(entity);
    if (!pending) return;
    const values = pending.values;
    const state = this._hass.states[entity];
    const attributes = state.attributes;
    const { deadband } = this.thermostatStepping(attributes);
    const isRange = state.state === "heat_cool";
    const targets = isRange
      ? {
          target_temp_low:
            values.target_temp_low ?? attributes.target_temp_low,
          target_temp_high:
            values.target_temp_high ?? attributes.target_temp_high,
        }
      : { temperature: values.temperature };
    if (
      isRange &&
      targets.target_temp_high - targets.target_temp_low < deadband - 1e-6
    ) {
      this.clearPending(entity);
      return;
    }
    pending.state = "sent";
    // Nest reports the new setpoint seconds after the call returns; release the preview if it never does.
    pending.expiry = setTimeout(() => this.clearPending(entity), 30000);
    const reportedLow = attributes.target_temp_low;
    const reportedHigh = attributes.target_temp_high;
    // HA's Matter integration writes heating before cooling; raise cooling first so the device deadband passes.
    const raiseHighFirst =
      isRange &&
      reportedLow != null &&
      reportedHigh != null &&
      targets.target_temp_high > reportedHigh &&
      targets.target_temp_low > reportedHigh - deadband + 1e-6;
    try {
      if (raiseHighFirst) {
        await this._hass.callService("climate", "set_temperature", {
          entity_id: entity,
          target_temp_low: reportedLow,
          target_temp_high: targets.target_temp_high,
        });
        if (this.pendingTargets.get(entity)?.values !== values) return;
      }
      await this._hass.callService("climate", "set_temperature", {
        entity_id: entity,
        ...targets,
      });
    } catch (error) {
      if (this.pendingTargets.get(entity)?.values === values)
        this.clearPending(entity);
      this.showError(error);
    }
  }

  clearPending(entity) {
    clearTimeout(this.pendingTargets.get(entity)?.commit);
    clearTimeout(this.pendingTargets.get(entity)?.expiry);
    this.pendingTargets.delete(entity);
    this.updateThermostats();
  }

  wireThermostat(article, zone) {
    article.querySelector(".hvac-mode").addEventListener("change", (event) => {
      const hvac_mode = event.target.value;
      this.clearPending(zone.entity);
      this.perform("climate", "set_hvac_mode", zone.entity, {
        hvac_mode,
      });
    });
    for (const control of article.querySelectorAll(".setpoint")) {
      const field = control.dataset.field;
      for (const button of control.querySelectorAll(".step"))
        button.addEventListener("click", () => {
          const view = this.zoneView(zone, field);
          this.setTarget(
            zone,
            field,
            view.target + Number(button.dataset.step) * view.step,
            700,
          );
        });
      const mark = control.querySelector(".target-mark");
      const track = control.querySelector(".track");
      const valueAt = (event) => {
        const rect = track.getBoundingClientRect();
        const [low, high] = this.config.thermostatScale;
        const share = (event.clientX - rect.left) / rect.width;
        return low + Math.min(1, Math.max(0, share)) * (high - low);
      };
      let moved = false;
      mark.addEventListener("keydown", (event) => {
        const direction = {
          ArrowLeft: -1,
          ArrowDown: -1,
          ArrowRight: 1,
          ArrowUp: 1,
        }[event.key];
        if (!direction) return;
        event.preventDefault();
        const view = this.zoneView(zone, field);
        this.setTarget(zone, field, view.target + direction * view.step, 700);
      });
      mark.addEventListener("pointerdown", (event) => {
        if (!this.zoneView(zone, field).adjustable) return;
        mark.setPointerCapture(event.pointerId);
        article.classList.add("dragging");
        moved = false;
      });
      mark.addEventListener("pointermove", (event) => {
        if (!article.classList.contains("dragging")) return;
        moved = true;
        this.setTarget(zone, field, valueAt(event), null);
      });
      mark.addEventListener("pointerup", (event) => {
        if (!article.classList.contains("dragging")) return;
        article.classList.remove("dragging");
        if (moved) this.setTarget(zone, field, valueAt(event), 0);
      });
      mark.addEventListener("pointercancel", () => {
        article.classList.remove("dragging");
        if (this.pendingTargets.get(zone.entity)?.state === "draft")
          this.clearPending(zone.entity);
      });
    }
  }

  updateThermostats() {
    if (!this._hass) return;
    const root = this.shadowRoot;
    for (const zone of this.config.thermostats) {
      const pending = this.pendingTargets.get(zone.entity);
      if (
        pending?.state === "sent" &&
        Object.entries(pending.values).every(
          ([field, value]) =>
            this._hass.states[zone.entity]?.attributes[field] === value,
        )
      ) {
        clearTimeout(pending.expiry);
        this.pendingTargets.delete(zone.entity);
      }
    }
    const zones = this.controlRoom
      ? root.querySelectorAll(".zone")
      : root.querySelectorAll(".atlas-dialog.zone");
    for (const article of zones) {
      const zone = this.config.thermostats[article.dataset.zone];
      this.updateThermostat(article, this.zoneView(zone));
      for (const control of article.querySelectorAll(".setpoint")) {
        const field = control.dataset.field;
        const view = this.zoneView(zone, field);
        control.hidden =
          !view.available ||
          (field === "temperature" ? view.range : !view.range);
        if (!control.hidden) this.updateSetpoint(control, view);
      }
    }
  }

  updateControlRoom() {
    if (!this._hass) return;
    this.updateThermostats();
    if (!this.controlRoom) return;
    const root = this.shadowRoot;
    const paused = this._hass.states[this.config.override]?.state === "on";
    const policy = root.querySelector(".policy");
    policy.classList.toggle("paused", paused);
    policy.querySelector(".policy-doors").textContent = this.perimeter()
      .map((door) => door.name)
      .join(" · ");
    policy.querySelector(".policy-toggle").textContent = paused
      ? "Resume"
      : "Pause";
  }

  updateThermostat(article, view) {
    article.classList.toggle("unavailable", !view.available);
    const action = article.querySelector(".action");
    action.hidden = view.available;
    action.textContent = view.available ? "" : "Unavailable";
    const modes = view.attributes.hvac_modes || [];
    const select = article.querySelector(".hvac-mode");
    if (select.dataset.modes !== modes.join()) {
      select.dataset.modes = modes.join();
      select.innerHTML = modes
        .map(
          (mode) =>
            `<option value="${escapeXml(mode)}">${escapeXml(MODE_NAMES[mode] || mode.replaceAll("_", " "))}</option>`,
        )
        .join("");
    }
    select.hidden = !view.available || !modes.length;
    select.value = view.entity?.state || "";
    const offline = article.querySelector(".offline");
    offline.hidden = view.available;
    if (!view.available) {
      const since = new Date(view.entity?.last_changed);
      offline.textContent = `No reading since ${
        since.toDateString() === new Date().toDateString()
          ? since.toLocaleTimeString([], { hour: "numeric", minute: "2-digit" })
          : since.toLocaleDateString([], { month: "short", day: "numeric" })
      }`;
    }
  }

  updateSetpoint(control, view) {
    const format = (value) =>
      `${Number.isInteger(value) ? value : value.toFixed(1)}${view.unit}`;
    const field = control.dataset.field;
    control.dataset.role = view.role;
    const active =
      (view.hvacAction === "heating" && view.role === "heat") ||
      (view.hvacAction === "cooling" && view.role === "cool");
    control.classList.toggle("active", active);
    if (field === "temperature") {
      control.querySelector(".setpoint-name").textContent =
        view.role === "heat"
          ? "Heat to"
          : view.role === "cool"
            ? "Cool to"
            : "Target";
    }
    const valueEl = control.querySelector(".setpoint-value");
    valueEl.hidden = !active || view.target === null;
    valueEl.textContent =
      active && view.target !== null ? format(view.target) : "";
    const values = [view.current, view.target].filter((v) => v !== null);
    const rule = control.querySelector(".rule");
    rule.hidden = !view.available || !values.length;
    if (rule.hidden) return;
    const [low, high] = this.config.thermostatScale;
    const clampShare = (value) =>
      Math.min(100, Math.max(0, ((value - low) / (high - low)) * 100));
    const at = (value) => `${clampShare(value)}%`;
    const deadbandZone = control.querySelector(".deadband-zone");
    if (field === "target_temp_low" && view.max < high) {
      const start = clampShare(view.max);
      deadbandZone.hidden = false;
      deadbandZone.style.left = `${start}%`;
      deadbandZone.style.width = `${100 - start}%`;
    } else if (field === "target_temp_high" && view.min > low) {
      const end = clampShare(view.min);
      deadbandZone.hidden = false;
      deadbandZone.style.left = "0%";
      deadbandZone.style.width = `${end}%`;
    } else {
      deadbandZone.hidden = true;
    }
    for (const mark of control.querySelectorAll("[data-temp]")) {
      const temp = Number(mark.dataset.temp);
      const oob =
        (field === "target_temp_low" && temp > view.max) ||
        (field === "target_temp_high" && temp < view.min);
      mark.classList.toggle("oob", oob);
    }
    const span = control.querySelector(".active-span");
    const showSpan =
      active &&
      view.current !== null &&
      view.target !== null &&
      ((view.role === "heat" && view.current < view.target) ||
        (view.role === "cool" && view.current > view.target));
    if (showSpan) {
      const a = clampShare(Math.min(view.current, view.target));
      const b = clampShare(Math.max(view.current, view.target));
      span.hidden = b <= a;
      span.style.left = `${a}%`;
      span.style.width = `${Math.max(0, b - a)}%`;
    } else {
      span.hidden = true;
    }
    const measured = control.querySelector(".measured-mark");
    measured.hidden = view.current === null;
    if (view.current !== null) {
      measured.style.left = at(view.current);
      measured.setAttribute(
        "aria-label",
        `Measured ${format(view.current)}${active ? `, ${view.hvacAction}` : ""}`,
      );
    }
    const [lower, raise] = control.querySelectorAll(".step");
    lower.disabled = !view.adjustable || view.target <= view.min;
    raise.disabled = !view.adjustable || view.target >= view.max;
    const target = control.querySelector(".target-mark");
    target.hidden = view.target === null;
    target.tabIndex = view.adjustable ? 0 : -1;
    target.setAttribute("aria-disabled", String(!view.adjustable));
    target.classList.toggle("pending", view.pending);
    if (view.target !== null) {
      target.style.left = at(view.target);
      target.setAttribute("aria-valuemin", view.min);
      target.setAttribute("aria-valuemax", view.max);
      target.setAttribute("aria-valuenow", view.target);
      target.setAttribute(
        "aria-valuetext",
        `${format(view.target)}${view.pending ? ", setting" : ""}`,
      );
    }
  }

  setControlRoom(open) {
    this.controlRoom = open;
    if (open) this.listMode = false;
    if (open && this.roomId) {
      this.roomId = null;
      this.renderMap();
      this.renderDetails();
    }
    this.updateMode();
  }

  secureHouse() {
    for (const door of this.perimeter().filter((door) => door.open))
      this.perform(
        door.lock ? "lock" : "cover",
        door.lock ? "lock" : "close_cover",
        door.entity,
      );
  }

  wireThrow(element, tilt, { onThrow, onTap }) {
    const THROW = 130;
    let start = null;
    const distance = (event) => {
      const dx = event.clientX - start.x;
      const dy = event.clientY - start.y;
      return [dx, dy, Math.hypot(dx, dy)];
    };
    element.addEventListener("pointerdown", (event) => {
      if (start) {
        reset();
        return;
      }
      if (event.button || !event.isPrimary) return;
      start = { id: event.pointerId, x: event.clientX, y: event.clientY };
      element.setPointerCapture(event.pointerId);
      element.classList.add("grab");
      element.ownerDocument.addEventListener("pointerdown", reset, true);
    });
    element.addEventListener("pointermove", (event) => {
      if (!start || start.id !== event.pointerId) return;
      const [dx, dy, d] = distance(event);
      element.style.transform = `translate(${dx}px,${dy}px) rotate(${tilt + dx / 10}deg) scale(${1 + Math.min(d, THROW) / 900})`;
      element.style.opacity = Math.max(0.25, 0.94 - d / 320);
      element.classList.toggle("armed", d > THROW);
    });
    const reset = () => {
      element.ownerDocument.removeEventListener("pointerdown", reset, true);
      start = null;
      element.classList.remove("grab", "armed");
      element.style.removeProperty("transform");
      element.style.removeProperty("opacity");
    };
    const release = (event) => {
      if (!start || start.id !== event.pointerId) return;
      const [dx, dy, d] = distance(event);
      reset();
      if (event.type !== "pointerup") return;
      if (d > THROW) {
        element.style.transform = `translate(${dx * 5}px,${dy * 5}px) rotate(${tilt + dx / 2}deg)`;
        element.style.opacity = 0;
        setTimeout(onThrow, 300);
        return;
      }
      if (d < 6) onTap();
    };
    element.addEventListener("pointerup", release);
    element.addEventListener("pointercancel", release);
    element.addEventListener("lostpointercapture", release);
  }

  dismissedPolaroids() {
    return JSON.parse(localStorage.getItem("house-atlas-dismissed") || "{}");
  }

  updatePolaroids() {
    const room = this.rooms.find((room) => room.doorbell);
    if (!room) return;
    const dismissed = this.dismissedPolaroids();
    for (const kind of ["ring", "motion"]) {
      const event = this._hass.states[room.doorbell[kind]];
      const id = event?.attributes.nest_event_id;
      const at = Date.parse(event?.state);
      if (
        !id ||
        !(Date.now() - at < POLAROID_LIFE) ||
        this.polaroids.has(id) ||
        dismissed[id]
      )
        continue;
      const polaroid = {
        id,
        kind,
        at,
        label:
          kind === "ring"
            ? "Ring"
            : { camera_person: "Person", camera_sound: "Sound" }[
                event.attributes.event_type
              ] || "Motion",
        time: new Date(at).toLocaleTimeString([], {
          hour: "numeric",
          minute: "2-digit",
        }),
      };
      this.polaroids.set(id, polaroid);
      this.loadSnapshot(
        polaroid,
        `${room.doorbell.snapshots}/${kind}-${Math.floor(at / 1000) % 1000}.jpg`,
      );
    }
    this.renderPolaroids();
  }

  async loadSnapshot(polaroid, mediaId) {
    const { url } = await this._hass.callWS({
      type: "media_source/resolve_media",
      media_content_id: mediaId,
    });
    // Slots repeat every 1000 seconds, so a file older than the event is an earlier event's frame still awaiting this one.
    const since = Math.floor(polaroid.at / 1000) * 1000;
    for (let attempt = 0; attempt < 10; attempt++) {
      if (!this.polaroids.has(polaroid.id)) return;
      const response = await fetch(this._hass.hassUrl(url), {
        cache: "no-store",
      });
      if (
        response.ok &&
        Date.parse(response.headers.get("last-modified")) >= since
      ) {
        polaroid.photo = URL.createObjectURL(await response.blob());
        this.renderPolaroids();
        return;
      }
      await new Promise((resolve) => setTimeout(resolve, 1000));
    }
  }

  dropPolaroid(id) {
    const polaroid = this.polaroids.get(id);
    if (polaroid.photo) URL.revokeObjectURL(polaroid.photo);
    this.polaroids.delete(id);
    for (const dialog of this.shadowRoot.querySelectorAll(".lightbox"))
      if (dialog.dataset.id === id) dialog.close();
  }

  dismissPolaroid(id) {
    const dismissed = Object.fromEntries(
      Object.entries(this.dismissedPolaroids()).filter(
        ([, at]) => Date.now() - at < POLAROID_LIFE,
      ),
    );
    dismissed[id] = this.polaroids.get(id).at;
    localStorage.setItem("house-atlas-dismissed", JSON.stringify(dismissed));
    this.dropPolaroid(id);
    this.renderPolaroids();
  }

  openPolaroid(id) {
    const polaroid = this.polaroids.get(id);
    const room = this.rooms.find((room) => room.doorbell);
    const dialog = document.createElement("dialog");
    dialog.className = "lightbox";
    dialog.dataset.id = id;
    dialog.setAttribute("aria-label", `${polaroid.label} at ${polaroid.time}`);
    dialog.innerHTML = `<figure>${polaroid.photo ? `<img src="${polaroid.photo}" alt="">` : '<span class="photo"><ha-icon icon="mdi:doorbell-video"></ha-icon></span>'}<figcaption class="caption"><span>${polaroid.label} ·</span> <span>${polaroid.time}</span></figcaption></figure><div class="lightbox-actions"><button class="live"><ha-icon icon="mdi:cctv"></ha-icon>Live</button><button class="dismiss"><ha-icon icon="mdi:close"></ha-icon>Dismiss</button></div>`;
    dialog.addEventListener("click", (event) => {
      if (event.target === dialog) dialog.close();
    });
    dialog.querySelector(".live").addEventListener("click", () => {
      dialog.close();
      this.selectRoom(room.id);
      this.shadowRoot
        .querySelector(".detail-host")
        .scrollIntoView({ block: "nearest" });
    });
    dialog.querySelector(".dismiss").addEventListener("click", () => {
      dialog.close();
      this.dismissPolaroid(id);
    });
    dialog.addEventListener("close", () => dialog.remove());
    this.shadowRoot.append(dialog);
    dialog.showModal();
  }

  renderPolaroids() {
    clearTimeout(this.polaroidExpiry);
    for (const polaroid of this.polaroids.values())
      if (Date.now() - polaroid.at >= POLAROID_LIFE)
        this.dropPolaroid(polaroid.id);
    const next = Math.min(...[...this.polaroids.values()].map((p) => p.at));
    if (this.polaroids.size)
      this.polaroidExpiry = setTimeout(
        () => this.renderPolaroids(),
        next + POLAROID_LIFE - Date.now(),
      );
    const layer = this.shadowRoot.querySelector(".map-wrap .pins");
    const room = this.floor.rooms.find((room) => room.doorbell);
    if (!layer) return;
    const shown = room
      ? [...this.polaroids.values()].sort((a, b) => b.at - a.at).slice(0, 3)
      : [];
    const existing = new Map(
      [...layer.children].map((pin) => [pin.dataset.id, pin]),
    );
    for (const [id, pin] of existing)
      if (!shown.some((polaroid) => polaroid.id === id)) pin.remove();
    shown.forEach((polaroid, index) => {
      let pin = existing.get(polaroid.id);
      if (!pin) {
        const tilt = (polaroid.at % 13) - 6;
        pin = document.createElement("div");
        pin.className = "pin";
        pin.dataset.id = polaroid.id;
        pin.innerHTML = `<div class="polaroid" role="button" tabindex="0" data-polaroid="${polaroid.id}" style="--tilt:${tilt}deg" aria-label="${polaroid.label} at ${polaroid.time}. Opens the snapshot; drag off to dismiss."><span class="photo"><ha-icon icon="mdi:doorbell-video"></ha-icon></span>${polaroid.kind === "ring" ? '<b class="ring-stamp">Ring</b>' : ""}<span class="caption"><span>${polaroid.label} ·</span> <span>${polaroid.time}</span></span></div>`;
        pin
          .querySelector(".photo")
          .style.setProperty(
            "animation-delay",
            `${(polaroid.at - Date.now()) / 1000}s`,
          );
        this.wireThrow(pin.firstChild, tilt, {
          onThrow: () => this.dismissPolaroid(polaroid.id),
          onTap: () => this.openPolaroid(polaroid.id),
        });
        layer.append(pin);
      }
      const [x, y] = room.doorbell.pin;
      pin.style.left = `calc(${(x / this.floor.width) * 100}% - ${index * 18}px)`;
      pin.style.top = `calc(${(y / this.floor.height) * 100}% - ${index * 10}px)`;
      pin.style.zIndex = shown.length - index;
      if (polaroid.photo)
        pin.querySelector(".photo").style.backgroundImage =
          `url(${polaroid.photo})`;
    });
  }

  mapEntities(floor) {
    return floor.rooms.flatMap((room) => [
      ...(room.pickup ? [room.pickup.entity] : []),
      ...(room.vehicles || []).map((vehicle) => vehicle.entity),
    ]);
  }

  summary(room) {
    const ids = room.lights || (room.entity ? [room.entity] : []);
    const robot = Object.keys(this.config.matics || {}).find(
      (id) => this.maticPoint(id, this._hass)?.[0] === room.id,
    );
    if (!ids.length && robot)
      return `${this.deviceName(robot)} · ${this._hass.states[robot].state}`;
    if (!ids.length) return room.note || "No connected devices";
    const states = ids.map(
      (id) => this._hass?.states[id]?.state || "unavailable",
    );
    if (!room.lights) return states[0].replaceAll("_", " ");
    const on = states.filter((state) => state === "on").length;
    const unavailable = states.filter(
      (state) => state === "unavailable",
    ).length;
    const unknown = states.filter((state) => state === "unknown").length;
    return [
      `${on} on`,
      unavailable && `${unavailable} unavailable`,
      unknown && `${unknown} unknown`,
    ]
      .filter(Boolean)
      .join(" · ");
  }

  render() {
    this.shadowRoot.innerHTML = `
      <style>
        :host {
          --atlas-bg: var(--house-atlas-bg, var(--primary-background-color));
          --atlas-surface: var(--house-atlas-surface, var(--card-background-color));
          --atlas-selected: var(--house-atlas-selected, var(--secondary-background-color));
          --atlas-fg: var(--house-atlas-fg, var(--primary-text-color));
          --atlas-muted: var(--house-atlas-muted, var(--secondary-text-color));
          --atlas-border: var(--house-atlas-border, var(--divider-color));
          --atlas-wall: var(--house-atlas-wall, var(--secondary-text-color));
          --atlas-accent: var(--house-atlas-accent, var(--primary-color));
          --atlas-on-accent: var(--house-atlas-on-accent, var(--text-primary-color));
          --atlas-light: var(--house-atlas-light, var(--state-light-active-color));
          --atlas-error: var(--house-atlas-error, var(--error-color));
          --atlas-warning: var(--house-atlas-warning, var(--warning-color));
          --atlas-secure: var(--house-atlas-secure, var(--success-color));
          --atlas-heat: var(--house-atlas-heat, var(--atlas-error));
          --atlas-cool: var(--house-atlas-cool, var(--atlas-accent));
          display: block; container: atlas / inline-size;
          position: relative; z-index: 0; isolation: isolate;
          background: var(--atlas-bg); color: var(--atlas-fg);
          font-family: var(--paper-font-body1_-_font-family, Arial, sans-serif);
          --atlas-fit: calc(100dvh - var(--header-height, 56px) - env(safe-area-inset-top, 0px) - env(safe-area-inset-bottom, 0px));
          min-height: var(--atlas-fit);
        }
        * { box-sizing: border-box; }
        [hidden] { display: none !important; }
        button { font: inherit; color: inherit; cursor: pointer; touch-action: manipulation; min-height: 48px; -webkit-user-select: none; user-select: none; -webkit-touch-callout: none; }
        button:focus-visible { outline: 3px solid var(--atlas-accent); outline-offset: 3px; }
        :host(:not([keyboard-navigation])) button:focus-visible { outline: none; }
        button:disabled { opacity: .45; cursor: default; }
        button:active { transform: translateY(1px); }
        .atlas { display: flex; flex-direction: column; min-height: var(--atlas-fit); max-width: 1440px; margin: auto; padding: 22px 26px 30px; }
        .top { display: flex; align-items: end; justify-content: space-between; gap: 20px; border-bottom: 1px solid var(--atlas-border); padding-bottom: 18px; }
        .eyebrow { font-size: 10px; letter-spacing: .22em; text-transform: uppercase; color: var(--atlas-muted); margin-bottom: 6px; }
        h1 { font: 400 clamp(28px,4vw,42px)/1.1 Georgia,serif; margin: 0; }
        .tools { display: flex; align-items: center; gap: 8px; }
        .mode { background: transparent; border: 1px solid var(--atlas-border); border-radius: 6px; padding: 0 14px; font-size: 12px; white-space: nowrap; }
        .floors { display: flex; gap: 4px; margin: 12px 0 18px; border-bottom: 1px solid var(--atlas-border); }
        .floors button { flex: 1; background: none; border: 0; border-bottom: 3px solid transparent; padding: 12px 8px; }
        .floors button[aria-current=true] { border-color: var(--atlas-accent); color: var(--atlas-accent); font-weight: 600; }
        .control-toggle { --symbol: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.8' stroke-linecap='round'%3E%3Cpath d='M4 7h9m5 0h2M4 12h3m5 0h8M4 17h11'/%3E%3Ccircle cx='15.5' cy='7' r='2.2'/%3E%3Ccircle cx='9.5' cy='12' r='2.2'/%3E%3Ccircle cx='17.5' cy='17' r='2.2'/%3E%3C/svg%3E"); }
        .list-toggle { --symbol: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.8' stroke-linecap='round'%3E%3Cpath d='M9 7h11M9 12h11M9 17h11'/%3E%3Cpath d='M4.5 7h.01M4.5 12h.01M4.5 17h.01' stroke-width='2.8'/%3E%3C/svg%3E"); }
        .tools .mode[aria-pressed=true] { --symbol: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'%3E%3Crect x='4' y='4' width='16' height='16' rx='1.5'/%3E%3Cpath d='M4 10h6m3-6v9h7m-10 7v-5'/%3E%3C/svg%3E"); }
        .back-floor { --symbol: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M14.5 5l-7 7 7 7'/%3E%3C/svg%3E"); }
        /* On the right edge (the wing and the rail), the floor picker is the house's section reduced to a level diagram: one stem with a node for each storey, a ground line between Main and the Basement, and a dashed stem down to it. The Grounds are a node of their own, off the stem. Every floor is a name tag hung on the stem, a pill that hugs its name: the current floor filled, the others in outline, the Basement and the Grounds dashed. Each layout sets the picker's measures. */
        @container style(--top-layer: 1) {
          .floors button { position: relative; isolation: isolate; display: flex; flex: none; align-self: flex-end; align-items: center; justify-content: flex-end; width: auto; min-height: var(--step); padding: 0 calc(var(--axis) + var(--tail)) 0 var(--lead); border: 0; border-radius: var(--cap) 0 0 var(--cap); white-space: nowrap; }
          .floors button::before { content: ""; position: absolute; z-index: -2; top: 0; bottom: 0; right: calc(var(--axis) - 1px); width: 2px; background: var(--atlas-wall); pointer-events: none; }
          .floors button:nth-last-child(2)::before { top: 50%; }
          .floors button[data-floor=basement]::before { bottom: 50%; background: repeating-linear-gradient(var(--atlas-wall) 0 3px, transparent 3px 6px); }
          .floors button[data-floor=basement] { background: linear-gradient(var(--atlas-wall), var(--atlas-wall)) right calc(var(--axis) - 13px) top 0 / 26px 2.5px no-repeat; }
          .floors button[data-floor=grounds] { margin-bottom: 10px; }
          .floors button[data-floor=grounds]::before { display: none; }
          .floors button::after { content: ""; position: absolute; z-index: -1; top: 50%; left: 0; right: calc(var(--axis) - var(--pill) / 2); translate: 0 -50%; box-sizing: border-box; height: var(--pill); border: 1.5px solid var(--atlas-wall); border-radius: calc(var(--pill) / 2); background: radial-gradient(circle at calc(100% - var(--pill) / 2 + 1.5px) 50%, var(--atlas-wall) 0 3px, transparent 4px), var(--atlas-bg); pointer-events: none; }
          .floors button:is([data-floor=basement], [data-floor=grounds])::after { border-style: dashed; }
          .floors button[aria-current=true] { color: var(--atlas-on-accent); }
          .floors button[aria-current=true]::after { border: 0; background: radial-gradient(circle at calc(100% - var(--pill) / 2) 50%, var(--atlas-bg) 0 3.5px, transparent 4.5px), var(--atlas-accent); }
        }
        /* Where the right edge has no column to spare (a phone in portrait), the same name tags stand in a row, lowest floor first: the stem lies on its side between them, dashed down to the Basement, with the ground tick between the Basement and Main, and the Grounds stand apart. A row this narrow has no room for the stem's dot in each tag. The layout sets --picker: row on .floors, with the row's measures. */
        @container style(--picker: row) {
          .floors button { position: relative; isolation: isolate; display: flex; flex: none; align-items: center; min-height: var(--step); padding: 0 var(--lead); border: 0; white-space: nowrap; }
          .floors button::before { content: ""; position: absolute; z-index: -2; top: calc(50% - 1px); left: 0; right: calc(-1 * var(--gap)); height: 2px; background: var(--atlas-wall); pointer-events: none; }
          .floors button:nth-last-child(2)::before { right: 50%; }
          .floors button[data-floor=basement]::before { top: calc(50% - 13px); left: 50%; height: 26px; background: linear-gradient(var(--atlas-wall), var(--atlas-wall)) right calc(var(--gap) / 2 - 1.25px) top 0 / 2.5px 100% no-repeat, repeating-linear-gradient(90deg, var(--atlas-wall) 0 3px, transparent 3px 6px) 0 50% / 100% 2px no-repeat; }
          .floors button[data-floor=grounds] { margin-left: 4px; }
          .floors button[data-floor=grounds]::before { display: none; }
          .floors button::after { content: ""; position: absolute; z-index: -1; inset: 50% 0 auto; translate: 0 -50%; box-sizing: border-box; height: var(--pill); border: 1.5px solid var(--atlas-wall); border-radius: calc(var(--pill) / 2); background: var(--atlas-bg); pointer-events: none; }
          .floors button:is([data-floor=basement], [data-floor=grounds])::after { border-style: dashed; }
          .floors button[aria-current=true] { color: var(--atlas-on-accent); }
          .floors button[aria-current=true]::after { border: 0; background: var(--atlas-accent); }
        }
        /* A focused room's dock shows three whole rows; when more exist, the last 30px fade. */
        .detail-host.more { -webkit-mask-image: linear-gradient(#000 calc(100% - 30px), transparent); mask-image: linear-gradient(#000 calc(100% - 30px), transparent); }
        .layout { flex: 1 0 auto; display: flex; flex-direction: column; }
        .detail-host:empty { display: none; }
        .map-panel { min-width: 0; }
        .map-wrap { width: 100%; margin: auto; }
        .map-wrap.focused { max-width: 800px; }
        .floor-stage { position: relative; width: min(100%,680px); aspect-ratio: var(--floor-ratio); margin: auto; }
        /* The whole floor fits the remaining screen height; the map panel is the size container that measures it. Its bottom padding holds the front-door lock glyph, which hangs below the floor outline. Below 440px the map drops under ~320px wide, where neighbouring tap targets (front door, espresso machine) start to overlap and open the lens instead, so suggestions scroll rather than shrink it further. Screens too short for that floor keep scrolling the full-width map. */
        @media(min-height:500px) {
          .layout:where(:has(> .map-panel > .map-wrap:not([hidden]) > .floor-stage)) { flex: 1 1 0; }
          .map-panel:where(:has(> .map-wrap:not([hidden]) > .floor-stage)) { flex: 1 1 0; min-height: 440px; container-type: size; padding-bottom: 28px; }
          .floor-stage { width: min(100%, 680px, 100cqh * var(--floor-ratio)); }
        }
        .floor-stage > floorplan-card { display: block; width: 100%; height: 100%; }
        .light-map { position: absolute; inset: 0; width: 100%; height: 100%; pointer-events: none; }
        .light-field { isolation: isolate; opacity: .55; }
        .glow { mix-blend-mode: screen; }
        .scene-dock { width: 100%; margin: 16px auto 0; }
        .scene-dock .scenes { gap: 4px; }
        .scene-dock .scene { background: transparent; padding: 0 10px; font-size: 12px; }
        .atlas-dialog { padding: 16px; color: var(--atlas-fg); background: var(--atlas-bg); border: 1px solid var(--atlas-border); border-radius: 12px; width: 340px; max-width: calc(100vw - 24px); max-height: calc(100dvh - 24px); overflow: auto; box-shadow: 0 12px 48px #0005; }
        .atlas-dialog.thermostat-dialog { width: 400px; }
        .atlas-dialog.thermostat-dialog h2 { font-size: 20px; }
        .atlas-dialog.thermostat-dialog .dialog-body { gap: 0; }
        .atlas-dialog.thermostat-dialog .setpoint:is([data-field="temperature"], [data-field="target_temp_low"]) .setpoint-label { margin-top: 8px; }
        .atlas-dialog.thermostat-dialog .more-info { margin-top: 6px; }
        .atlas-dialog:focus { outline: none; }
        .atlas-dialog::backdrop { background: #0003; }
        .atlas-dialog header { display: flex; align-items: center; gap: 8px; }
        .atlas-dialog h2 { margin: 0; flex: 1; font: 400 23px Georgia,serif; }
        .dialog-body { display: grid; gap: 10px; }
        .dialog-body label { font-size: 13px; }
        .dialog-body output { float: right; color: var(--atlas-muted); }
        .dialog-body input { display: block; width: 100%; min-height: 48px; accent-color: var(--atlas-accent); }
        .dialog-body ha-hs-color-picker { display: block; width: min(100%,240px, max(140px,calc(100dvh - 420px))); margin: auto; aspect-ratio: 1; touch-action: none; }
        .dialog-body ha-hs-color-picker:not(:defined) { display: none; }
        .dialog-body ha-hs-color-picker:defined + .wheel-loading { display: none; }
        .white-control input { accent-color: #dfb67e; background: linear-gradient(90deg,#ffa757,#fff4df,#b9d8ff); border-radius: 24px; }
        .white-control > span { display: flex; justify-content: space-between; font-size: 12px; color: var(--atlas-muted); }
        .focus-heading { display: flex; align-items: center; gap: 16px; margin-bottom: 16px; }
        .focus-heading h2 { font: 400 28px/1.2 Georgia,serif; margin: 0; }
        .room-stage { position: relative; height: clamp(300px,52dvh,520px); overflow: hidden; border: 1px solid var(--atlas-border); border-radius: 10px; background: var(--atlas-bg); }
        .map-wrap, .atlas-dialog { -webkit-user-select: none; user-select: none; -webkit-touch-callout: none; }
        .focus-map, .fixture-layer { position: absolute; inset: 0; width: 100%; height: 100%; }
        .focus-map .room-outline { fill: var(--atlas-surface); stroke: var(--atlas-accent); stroke-width: 1.5; }
        .focus-map .neighbor { fill: none; stroke: var(--atlas-border); opacity: .35; }
        .focus-map .opening { fill: none; stroke: var(--atlas-bg); stroke-width: 4; }
        .partitions { fill: none; stroke: var(--atlas-wall); stroke-width: 1.6; pointer-events: none; }
        .fixture-layer { pointer-events: none; }
        .room-power { position: absolute; width: 44px; height: 44px; min-height: 44px; padding: 8px; translate: -50% -50%; pointer-events: auto; border: 0; background: transparent; color: var(--atlas-muted); }
        .room-power svg { width: 28px; height: 20px; }
        .room-power[aria-pressed="true"] { color: var(--atlas-accent); }
        .room-power .switch-thumb { cx: 8px; }
        .room-power[aria-pressed="true"] .switch-thumb { cx: 20px; }
        .room-power:disabled { opacity: .4; }
        .fixture { position: absolute; width: 56px; height: 56px; min-height: 56px; padding: 10px; translate: -50% -50%; border-radius: 50%; background: transparent; border: 0; pointer-events: auto; display: grid; place-items: center; color: var(--fixture-color,var(--atlas-muted)); -webkit-touch-callout: none; -webkit-user-select: none; user-select: none; }
        .fixture > svg, .fixture > ha-icon { width: 26px; height: 26px; filter: drop-shadow(0 1px 1px var(--atlas-bg)); }
        .fixture > * { pointer-events: none; }
        .sprinkler { color: var(--atlas-fg); }
        .sprinkler > svg { width: 38px; height: 34px; }
        .sprinkler-water { display: none; }
        .sprinkler-drops { display: none; stroke-width: 3; stroke-dasharray: 1 7; }
        .sprinkler.running { color: var(--atlas-accent); }
        .sprinkler.running .sprinkler-water { display: initial; }
        .sprinkler.running .sprinkler-drops { display: initial; animation: sprinkler-spray 1.2s linear infinite; }
        .sprinkler-age { position: absolute; left: 49px; top: 23px; white-space: nowrap; font-size: 11px; line-height: 14px; color: var(--atlas-fg); text-shadow: 0 1px 2px var(--atlas-bg); }
        .sprinkler.running .sprinkler-age { display: none; }
        .sprinkler-state { margin: 0; display: flex; align-items: center; gap: 6px; color: var(--atlas-muted); font-size: 12px; }
        .sprinkler-state::before { content: ""; width: 6px; height: 6px; border: 1px solid currentColor; border-radius: 50%; }
        .sprinkler-state.running { color: var(--atlas-accent); }
        .sprinkler-state.running::before { background: currentColor; }
        .sprinkler-history { margin: 0; padding-top: 12px; border-top: 1px solid var(--atlas-border); display: grid; grid-template-columns: 1fr auto; gap: 4px 16px; font-size: 13px; line-height: 1.5; }
        .sprinkler-history dt { color: var(--atlas-muted); font-size: 11px; }
        .sprinkler-history dd { margin: 0; grid-row: 2; }
        .sprinkler-history dt:last-of-type, .sprinkler-history dd:last-of-type { text-align: right; }
        .sprinkler-history [data-log-warning] { display: inline-flex; vertical-align: middle; margin-left: 4px; }
        @keyframes sprinkler-spray { to { stroke-dashoffset: -16; } }
        @media (prefers-reduced-motion: reduce) { .sprinkler.running .sprinkler-drops { animation: none; } }
        .fixture.door { border-radius: 4px; padding: 0; }
        .fixture.door > svg { position: absolute; left: 50%; top: 50%; translate: -50% -50%; overflow: visible; }
        .fixture.garage > svg { overflow: hidden; }
        .door-structure { color: var(--atlas-fg); fill: var(--atlas-bg); stroke: currentColor; stroke-width: 1.5; }
        .door-swing { fill: none; stroke-dasharray: 3 3; opacity: .5; }
        .door-state { position: absolute; width: 22px; height: 22px; background: var(--atlas-bg); border-radius: 4px; display: grid; place-items: center; pointer-events: auto; }
        .door-state svg { width: 16px; height: 16px; }
        .door.garage .door-state { left: calc(50% - 11px); top: calc(50% - 11px); }
        .door.front .door-state { left: calc(50% - 11px); top: 100%; }
        .atlas-dialog.local-zoom { padding: 0; margin: 0; border-radius: 50%; overflow: hidden; }
        .local-zoom::backdrop { background: transparent; }
        .local-zoom .dialog-body, .zoom-stage { width: 100%; height: 100%; }
        .zoom-stage { position: relative; overflow: hidden; background: var(--atlas-bg); }
        .zoom-background { position: absolute; inset: 0; pointer-events: none; }
        .zoom-stage .fixture span { position: absolute; top: 48px; left: 50%; translate: -50% 0; width: 96px; color: var(--atlas-fg); font-size: 11px; line-height: 14px; }
        .fixture.selected { outline: 2px solid var(--atlas-accent); }
        .fixture.unavailable { border: 1px dashed var(--atlas-error); }
        .details { max-width: 800px; margin: 16px auto 0; }
        .detail-heading { position: sticky; top: 0; background: var(--atlas-bg); z-index: 1; display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 22px 20px 16px; border-bottom: 1px solid var(--atlas-border); }
        .detail-heading h2 { font: 400 27px/1.15 Georgia,serif; margin: 0; }
        .close { flex: 0 0 48px; width: 48px; background: none; border: 0; font-size: 28px; font-weight: 300; }
        .detail-body { display: grid; grid-template-columns: repeat(2,minmax(0,1fr)); gap: 12px; }
        .detail-body > hui-picture-entity-card, .detail-body > .lock-actions { grid-column: 1/-1; }
        .status { font-size: 12px; margin: 8px 0 0; color: var(--atlas-muted); }
        .scenes { display: flex; flex-wrap: wrap; gap: 8px; }
        .scene { background: var(--atlas-selected); border: 1px solid var(--atlas-border); border-radius: 6px; padding: 0 14px; font-size: 13px; }
        .scene[aria-pressed=true] {
          background: color-mix(in srgb, var(--atlas-accent) 13%, var(--atlas-surface));
          border-color: color-mix(in srgb, var(--atlas-accent) 40%, var(--atlas-border));
        }
        .section-label { margin: 10px 0 0; font-size: 10px; text-transform: uppercase; letter-spacing: .16em; color: var(--atlas-muted); }
        .error { background: var(--atlas-bg); color: var(--atlas-fg); padding: 12px; border: 1px solid var(--atlas-error); border-radius: 6px; font-size: 13px; }
        .error:empty { display: none; }
        .room-list { display: grid; gap: 8px; }
        .room-row { display: flex; justify-content: space-between; align-items: center; gap: 16px; width: 100%; text-align: left; padding: 15px 16px; border: 1px solid var(--atlas-border); background: var(--atlas-surface); border-radius: 6px; }
        .room-row[aria-pressed=true] { border-color: var(--atlas-accent); background: var(--atlas-selected); }
        .room-row small { display: block; font-size: 12px; margin-top: 6px; color: var(--atlas-muted); }
        .lock-actions { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
        .lock-action { border: 1px solid var(--atlas-accent); background: var(--atlas-accent); color: var(--atlas-on-accent); border-radius: 6px; }
        .lock-action.secondary { background: transparent; color: var(--atlas-accent); }
        .muted { color: var(--atlas-muted); font-size: 13px; line-height: 1.6; }
        .map-wrap[hidden], .room-list[hidden] { display: none; }
        .strip { display: grid; grid-auto-flow: column; grid-auto-columns: minmax(0,1fr); gap: 10px; margin: 18px 0 0; }
        .g-cell { min-width: 0; display: flex; align-items: center; gap: 14px; border: 1px solid var(--atlas-border); background: var(--atlas-surface); border-radius: 8px; padding: 10px 10px 10px 16px; }
        .g-cell[hidden] { display: none; }
        .g-cell ha-icon { color: var(--atlas-muted); flex: 0 0 auto; }
        .g-cell.warn { border-color: var(--atlas-warning); background: color-mix(in srgb, var(--atlas-warning) 16%, var(--atlas-bg)); }
        .g-lights ha-icon { color: var(--atlas-light); }
        .g-cell.warn ha-icon { color: var(--atlas-warning); }
        .g-text { flex: 1; min-width: 0; }
        .g-text b { display: block; font-weight: 600; font-size: 14px; }
        .g-text small { display: block; font-size: 12px; color: var(--atlas-muted); margin-top: 3px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
        .g-cell button { background: var(--atlas-bg); border: 1px solid var(--atlas-border); border-radius: 6px; padding: 0 14px; font-size: 12px; white-space: nowrap; }
        .desk-title { font: 400 24px/1.15 Georgia,serif; margin: 22px 0 16px; padding-bottom: 12px; border-bottom: 1px solid var(--atlas-border); }
        .desk { display: grid; grid-template-columns: repeat(var(--zones),minmax(0,1fr)) minmax(240px,.7fr); gap: 16px; align-items: stretch; }
        .instrument { min-width: 0; border: 1px solid var(--atlas-border); background: var(--atlas-surface); border-radius: 8px; padding: 16px 18px 18px; }
        .instrument-head { display: flex; align-items: center; gap: 12px; min-height: 36px; }
        .instrument-head h2 { font: 400 22px/1.2 Georgia,serif; margin: 0 auto 0 0; }
        .action { font-size: 12px; color: var(--atlas-muted); text-transform: capitalize; }
        .hvac-mode { appearance: none; height: 32px; padding: 0 28px 0 10px; border: 1px solid var(--atlas-border); border-radius: 6px; background: linear-gradient(45deg, transparent 50%, currentColor 50%) right 15px center/5px 5px no-repeat, linear-gradient(135deg, currentColor 50%, transparent 50%) right 10px center/5px 5px no-repeat, var(--atlas-bg); color: inherit; font: inherit; font-size: 12px; cursor: pointer; }
        .hvac-mode:focus-visible { outline: 3px solid var(--atlas-accent); outline-offset: 2px; }
        .zone.unavailable .action { color: var(--atlas-error); }
        .setpoint { --setpoint-color: var(--atlas-accent); }
        .setpoint[data-role="heat"] { --setpoint-color: var(--atlas-heat); }
        .setpoint[data-role="cool"] { --setpoint-color: var(--atlas-cool); }
        .setpoint-label { display: flex; align-items: baseline; gap: .35em; margin: 16px 0 0; font-size: 12px; color: var(--atlas-muted); }
        .setpoint-value { color: inherit; font-variant-numeric: tabular-nums; }
        .setpoint.active .setpoint-label { color: var(--setpoint-color); font-weight: 600; }
        .rule { display: flex; align-items: flex-start; gap: 14px; padding: 18px 0 34px; }
        .track { position: relative; flex: 1; height: 40px; }
        .track::before { content: ""; position: absolute; left: 0; right: 0; top: 20px; border-top: 1px solid var(--atlas-wall); }
        .deadband-zone { position: absolute; top: 10px; height: 11px; background: repeating-linear-gradient(-45deg, color-mix(in srgb, var(--atlas-wall) 18%, transparent), color-mix(in srgb, var(--atlas-wall) 18%, transparent) 3px, transparent 3px, transparent 6px); pointer-events: none; }
        .active-span { position: absolute; top: 16px; height: 8px; border-radius: 4px; background: color-mix(in srgb, var(--setpoint-color) 24%, transparent); pointer-events: none; }
        .tick { position: absolute; top: 10px; width: 1px; height: 10px; translate: -50% 0; background: var(--atlas-wall); }
        .tick.oob { opacity: .35; }
        .tick-label { position: absolute; top: 25px; line-height: 1; translate: -50% 0; font-size: 11px; color: var(--atlas-muted); pointer-events: none; }
        .tick-label.oob { opacity: .4; }
        .measured-mark { position: absolute; top: 0; width: 6px; height: 22px; translate: -50% 0; background: var(--atlas-fg); border-radius: 3px; pointer-events: none; }
        .setpoint.active .measured-mark { background: var(--setpoint-color); }
        .target-mark { position: absolute; top: 0; width: 44px; height: 72px; translate: -50% 0; cursor: grab; touch-action: none; outline: none; }
        .target-mark::before { content: ""; position: absolute; left: 50%; top: 20px; height: 22px; width: 2px; translate: -50% 0; background: var(--setpoint-color); }
        .grip { position: absolute; left: 50%; top: 40px; width: 6px; height: 22px; translate: -50% 0; border-radius: 3px; background: var(--setpoint-color); transition: width .12s, box-shadow .12s; }
        .target-mark:hover .grip { width: 8px; }
        .dragging .grip { width: 10px; box-shadow: 0 3px 8px rgb(0 0 0 / .3); }
        .target-mark:focus-visible .grip { outline: 2px solid var(--setpoint-color); outline-offset: 3px; }
        .target-mark.pending { opacity: .55; }
        .dragging .target-mark { cursor: grabbing; }
        .step { position: relative; flex: 0 0 30px; height: 30px; min-height: 0; margin-top: 5px; display: grid; place-items: center; padding: 0 0 2px; border: 1px solid var(--atlas-border); border-radius: 50%; background: var(--atlas-bg); font-size: 18px; line-height: 1; }
        .step::after { content: ""; position: absolute; inset: -7px; }
        .step:hover:not(:disabled) { border-color: var(--atlas-light); background: color-mix(in srgb, var(--atlas-light) 35%, var(--atlas-bg)); }
        .step:disabled { visibility: hidden; }
        .offline { margin: 10px 0 0; font-size: 13px; color: var(--atlas-muted); }
        .policy { display: flex; flex-direction: column; gap: 12px; }
        .policy-doors { margin: 0; font-size: 13px; line-height: 1.5; color: var(--atlas-muted); }
        .policy-toggle { margin-top: auto; border: 1px solid var(--atlas-border); background: var(--atlas-bg); border-radius: 6px; }
        .policy.paused .policy-toggle { border-color: var(--atlas-accent); background: var(--atlas-accent); color: var(--atlas-on-accent); }
        .lamps { grid-column: 1 / -1; }
        .lamp { display: grid; grid-template-rows: auto auto; align-content: start; }
        .lamp-scenes .section-label { margin-top: 12px; }
        .lamp-scenes .section-label + .scenes { margin-top: 8px; }
        .lamp-tiles { display: grid; grid-template-columns: repeat(auto-fill,minmax(280px,1fr)); gap: 12px; margin-top: 12px; }
        .map-panel { position: relative; }
        .stamp { position: absolute; left: 4%; top: 46%; z-index: 2; transform: rotate(-11deg); padding: 10px 18px; border: 4px double var(--atlas-accent); border-radius: 4px; background: color-mix(in srgb, var(--atlas-bg) 90%, transparent); color: var(--atlas-accent); opacity: .94; font: 700 clamp(15px,3.2cqw,24px)/1.1 Georgia,serif; letter-spacing: .12em; text-transform: uppercase; text-align: center; box-shadow: 0 1px 0 #28282818; touch-action: none; user-select: none; cursor: grab; transition: transform .4s cubic-bezier(.2,.9,.3,1.25), opacity .4s; animation: thunk .35s cubic-bezier(.3,1.6,.5,1); }
        .stamp[hidden] { display: none; }
        .stamp small { display: block; margin-top: 4px; font: 400 11px/1.3 Arial,sans-serif; letter-spacing: .06em; text-transform: none; }
        .stamp.grab { transition: none; cursor: grabbing; box-shadow: 0 10px 24px #28282840; }
        .stamp.armed { border-style: dashed; }
        .stamp.nudge { animation: nudge .45s; }
        .stamp .let-go, .stamp.armed .since { display: none; }
        .stamp.armed .let-go { display: inline; }
        .map-wrap { position: relative; }
        .pins { position: absolute; inset: 0; pointer-events: none; }
        .pin { position: absolute; translate: -50% -100%; width: clamp(72px,21%,116px); pointer-events: auto; animation: pin .5s cubic-bezier(.3,1.5,.5,1) both; }
        .polaroid { position: relative; display: block; padding: 7% 7% 0; background: #fbf8ef; color: #3c3836; border-radius: 2px; box-shadow: 0 2px 6px #28282840, 0 0 0 1px #28282814; transform: rotate(var(--tilt)); touch-action: none; user-select: none; cursor: grab; transition: transform .4s cubic-bezier(.2,.9,.3,1.25), opacity .4s; }
        .polaroid::before { content: ""; position: absolute; z-index: 1; top: -5px; left: 50%; translate: -50% 0; width: 11px; height: 11px; border-radius: 50%; background: var(--atlas-error); box-shadow: 0 1px 2px #28282880; }
        .polaroid:focus-visible { outline: 3px solid var(--atlas-accent); outline-offset: 3px; }
        .polaroid.grab { transition: none; cursor: grabbing; box-shadow: 0 12px 26px #28282855; }
        .polaroid.armed { outline: 2px dashed var(--atlas-error); outline-offset: 4px; }
        .photo { display: grid; place-items: center; aspect-ratio: 3/4; background: #32302f center/cover no-repeat; color: #7c6f64; animation: age 900s linear both; }
        .photo[style*=background-image] ha-icon { display: none; }
        .caption { display: block; padding: 7px 0 9px; font: italic 12px/1.2 Georgia,serif; text-align: center; text-wrap: balance; }
        .caption span { white-space: nowrap; }
        .lightbox { border: 0; padding: 0; background: none; max-width: none; max-height: none; overflow: visible; }
        .lightbox::backdrop { background: #1d2021e0; }
        .lightbox figure { margin: 0; padding: 14px 14px 0; background: #fbf8ef; color: #3c3836; border-radius: 2px; box-shadow: 0 16px 40px #00000080; transform: rotate(-1deg); }
        .lightbox img, .lightbox .photo { display: grid; width: min(86vw, 68vh); aspect-ratio: 1; object-fit: cover; }
        .lightbox .caption { padding: 12px 0 16px; font-size: 20px; }
        .lightbox-actions { display: flex; justify-content: center; gap: 12px; margin-top: 20px; }
        .lightbox-actions button { display: flex; align-items: center; gap: 8px; padding: 0 20px; background: #fbf8ef; color: #3c3836; border: 0; border-radius: 6px; font-size: 15px; }
        .lightbox-actions .dismiss { background: none; color: #fbf8ef; border: 1px solid #fbf8ef80; }
        .ring-stamp { position: absolute; top: 22%; left: 50%; translate: -50% 0; transform: rotate(-14deg); padding: 2px 7px; border: 3px double #cc241d; background: #fbf8efd9; color: #cc241d; font: 700 15px/1.1 Georgia,serif; letter-spacing: .14em; text-transform: uppercase; }
        @keyframes pin { from { transform: translateY(-36px) rotate(10deg) scale(1.2); opacity: 0; } }
        @keyframes age { to { filter: sepia(.75) contrast(.8) brightness(1.1); opacity: .5; } }
        @keyframes thunk { from { transform: rotate(-11deg) scale(1.8); opacity: 0; } }
        @keyframes nudge { 25% { transform: rotate(-6deg) translateX(10px); } 60% { transform: rotate(-14deg) translateX(-4px); } }
        @container atlas (max-width:1000px) {
          .atlas { display: flex; flex-direction: column; padding: 16px 12px 24px; }
          .strip { order: 1; grid-auto-flow: row; grid-auto-columns: auto; gap: 8px; margin-top: 16px; }
          .atlas > .error { order: 2; }
          .g-cell { padding: 6px 6px 6px 12px; gap: 10px; }
          .top { padding-bottom: 12px; }
          .eyebrow { font-size: 9px; }
          .tools { gap: 6px; }
          .mode { padding: 0 10px; }
          .map-wrap { width: 100%; min-width: 0; max-width: 520px; }
          .floor-stage { min-width: 0; }
          .atlas-dialog:not(.local-zoom) { position: fixed; inset: auto 0 12px !important; margin: 0 auto !important; width: min(520px,calc(100% - 24px)); }
          .floors { margin-bottom: 12px; }
          .detail-heading { padding: 24px 18px 12px; }
          .detail-heading h2 { font-size: 26px; }
          .detail-body { grid-template-columns: minmax(0,1fr); }
          .focus-heading { gap: 12px; }
          .focus-heading h2 { font-size: 24px; }
          .room-stage { height: clamp(220px, var(--atlas-fit) - 270px, 360px); }
          .desk-title { margin: 16px 0 12px; }
          .desk { grid-template-columns: repeat(auto-fit,minmax(min(100%,340px),1fr)); gap: 12px; }
          .instrument { padding: 14px 16px 16px; }
        }
        @media(max-height:700px) {
          .atlas { padding-top: 8px; padding-bottom: 12px; }
          .top { padding-bottom: 6px; }
          .eyebrow { display: none; }
          .floors { margin: 4px 0 8px; }
          .desk-title { display: none; }
          .desk { margin-top: 12px; }
          .strip { gap: 6px; margin-top: 8px; }
          .g-cell { padding: 0 0 0 12px; gap: 10px; }
          .g-text small { display: none; }
          .g-cell button { min-height: 44px; }
        }
        /* Landscape screens tall enough for a full-height map (an unfolded iPhone Duo, laptops). The plan stands at the centre of the screen, as large as the height allows, on a gridded canvas that runs to the screen edge. Navigation floats in a 168px wing on the right edge, the side an iPhone Duo keeps its bars on: Back, the floors, then Control Room and Room list with their names. What sits under the map on a phone moves to the left side: suggestions float in the lane beside the plan. */
        @container atlas (min-width:800px) {
          @media(orientation:landscape) and (min-height:520px) {
            .atlas { --wing: max(64px, 168px - env(safe-area-inset-right, 0px)); --nav: calc(var(--wing) + env(safe-area-inset-right, 0px) - 16px); --lane: 200px; position: relative; display: grid; grid-template-columns: minmax(0,1fr) var(--wing); grid-template-rows: auto minmax(0,1fr); height: var(--atlas-fit); min-height: 0; max-width: none; padding: 0; overflow: hidden; }
            .atlas > * { grid-column: 1; grid-row: 1 / -1; }
            /* The wing's parts are shown as popovers in the top layer (syncTopLayer), the only way past HA's content area, which stops short of the right safe area: on an iPhone Duo, the column it reserves for its status bar and toolbars. The wing spans that column; the card gives up only the part of the wing the safe area cannot hold. The wing continues the canvas's grid, so the navigation floats on the canvas. */
            .top, .floors, .back-floor { --top-layer: 1; position: fixed; inset: auto 0 auto auto; height: auto; margin: 0; border: 0; color: inherit; overflow: visible; }
            .top { --grid-x: calc((var(--wing) - 100cqw) / 2 - 14px); top: calc(var(--header-height, 56px) + env(safe-area-inset-top, 0px)); bottom: 0; width: calc(var(--wing) + env(safe-area-inset-right, 0px)); flex-direction: column; align-items: stretch; justify-content: flex-end; gap: 0; padding: 0 8px calc(env(safe-area-inset-bottom, 0px) + 10px); background: linear-gradient(color-mix(in srgb, var(--atlas-border) 24%, transparent) 1px, transparent 1px) var(--grid-x) 0 / 28px 28px, linear-gradient(90deg, color-mix(in srgb, var(--atlas-border) 24%, transparent) 1px, transparent 1px) var(--grid-x) 0 / 28px 28px, var(--atlas-bg); }
            .top > div:first-child { display: none; }
            .tools { flex-direction: column; align-items: stretch; gap: 0; padding: 5px; }
            .tools .mode { position: relative; min-height: 44px; padding: 0 10px 0 42px; border: 0; border-radius: 22px; text-align: left; font-size: 13.5px; text-shadow: 0 0 3px var(--atlas-bg), 0 0 3px var(--atlas-bg); }
            .tools .mode::before { content: ""; position: absolute; left: 12px; top: 50%; translate: 0 -50%; width: 22px; height: 22px; background: currentColor; -webkit-mask: var(--symbol) center / contain no-repeat; mask: var(--symbol) center / contain no-repeat; }
            .tools .mode[aria-pressed=true] { background: color-mix(in srgb, var(--atlas-accent) 18%, transparent); color: var(--atlas-accent); }
            /* Higher floors sit higher, as they do in the house. Back sits above them, as on the rail, so it is in the same place whether the device is folded or open. */
            .floors { --step: 46px; --cap: 23px; --axis: 22px; --pill: 32px; --lead: 14px; --tail: 16px; bottom: calc(env(safe-area-inset-bottom, 0px) + 120px); width: calc(var(--nav) + 16px); flex-direction: column-reverse; gap: 0; padding: 0; background: none; }
            .floors button { font-size: 15px; }
            .floors button[aria-current=true] { font-weight: 700; }
            .back-floor { inset: auto 8px calc(env(safe-area-inset-bottom, 0px) + 138px + var(--floor-count) * 46px) auto; width: var(--nav); height: 44px; padding: 0 45px 0 0; font-size: 13.5px; text-align: right; }
            .layout { position: relative; display: block; min-height: 0; background: linear-gradient(color-mix(in srgb, var(--atlas-border) 24%, transparent) 1px, transparent 1px) 50% 0 / 28px 28px, linear-gradient(90deg, color-mix(in srgb, var(--atlas-border) 24%, transparent) 1px, transparent 1px) 50% 0 / 28px 28px; }
            /* The lanes either side of the plan are equal across the whole screen, so the plan centres on the screen rather than on the canvas and the left lane always fits a suggestion card. */
            .map-panel { display: flex; flex-direction: column; justify-content: center; height: 100%; min-height: 0; container-type: size; padding: 8px max(8px, var(--lane) - var(--wing) - env(safe-area-inset-right, 0px)) 36px var(--lane); }
            .map-panel:has(> .room-list:not([hidden])) { display: block; overflow-y: auto; padding-inline: 16px; }
            .map-wrap { --room-margin: 12; max-width: none; }
            .room-list { grid-template-columns: repeat(2,minmax(0,1fr)); max-width: 640px; margin: auto; }
            .strip { order: 0; grid-row: 1; justify-self: start; align-self: start; z-index: 2; width: calc(var(--lane) - 24px); grid-auto-flow: row; gap: 8px; margin: 12px; }
            .g-cell { flex-wrap: wrap; gap: 6px 8px; padding: 10px; background: color-mix(in srgb, var(--atlas-surface) 88%, transparent); backdrop-filter: blur(10px); box-shadow: 0 6px 24px #0004; }
            .g-cell button { flex: 1 0 100%; }
            .matic-missing { align-self: end; justify-self: start; z-index: 2; margin: 12px; }
            .atlas > .error { order: 0; align-self: end; justify-self: center; z-index: 5; margin: 12px; }
            /* A selected room takes all the space its controls leave. The controls are a dock of scenes and one line per control, brightness inline: a band under the room, or a card at the room's left when the room is drawn tall (.tall-room, set by syncRoomShape from --tall-room) or is about square (--square-room) with more controls than the band holds (--dock-holds), which only the Basement is. A room without mapped devices keeps the whole floor beside a 284px card. Either card is the layout's ::before. The grid applies as soon as the room is focused, before its controls render, so fixtures are placed against the stage's final size. */
            .layout { --tall-room: 1.8; --dock-holds: 6; --square-room: .9; }
            .layout.focused, .layout:has(.details) { display: grid; grid-template-columns: 284px minmax(0,1fr); grid-template-rows: auto auto minmax(0,auto) minmax(0,1fr); padding: 12px; }
            .layout:has(.details)::before { content: ""; grid-column: 1; grid-row: 1 / 4; z-index: 1; border: 1px solid var(--atlas-border); border-radius: 14px; background: color-mix(in srgb, var(--atlas-surface) 86%, transparent); backdrop-filter: blur(14px); box-shadow: 0 12px 40px #0006; }
            .layout.focused > .map-panel, .map-wrap.focused { display: contents; }
            .focus-heading { grid-column: 1; grid-row: 1; z-index: 2; margin: 0; padding: 12px 14px 10px; }
            .scene-dock { grid-column: 1; grid-row: 2; z-index: 2; width: auto; margin: 0; padding: 0 14px 12px; }
            .detail-host { grid-column: 1; grid-row: 3; z-index: 2; min-height: 0; overflow-y: auto; padding: 0 14px 14px; }
            .layout.focused > .detail-host { --controls: inline; }
            .details { margin-top: 0; }
            .detail-body { grid-template-columns: minmax(0,1fr); }
            .room-stage { grid-column: 2; grid-row: 1 / -1; height: auto; margin-left: 12px; border: 0; background: none; overflow: visible; }
            .focus-map { overflow: visible; }
            .layout.focused .stamp { grid-column: 2; grid-row: 1 / -1; }
            .layout:has(.details):not(.focused) > .map-panel { grid-column: 2; grid-row: 1 / -1; padding: 4px 4px 18px 16px; }
            .layout:has(.details):not(.focused) > .detail-host { grid-row: 1 / 4; padding-top: 14px; }
            /* Under the room, the name and scenes share one row, and the controls stand in columns below them. A tile is empty until Home Assistant renders it, so each holds its line from the start and the room is drawn at its final size once. */
            .layout.focused:not(.tall-room) { grid-template-columns: auto minmax(0,1fr); grid-template-rows: minmax(0,1fr) auto minmax(0,auto); }
            .layout.focused:not(.tall-room)::before { grid-column: 1 / -1; grid-row: 2 / 4; }
            .layout.focused:not(.tall-room) .focus-heading { grid-column: 1; grid-row: 2; padding: 10px 6px 8px 14px; }
            .layout.focused:not(.tall-room) .focus-heading h2 { font-size: 22px; white-space: nowrap; }
            .layout.focused:not(.tall-room) .scene-dock { grid-column: 2; grid-row: 2; align-self: center; padding: 10px 12px 8px 6px; }
            .layout.focused:not(.tall-room) .scene-dock .scenes { flex-wrap: nowrap; justify-content: flex-end; overflow-x: auto; scrollbar-width: none; }
            .layout.focused:not(.tall-room) .scene-dock .scene { flex: none; }
            .layout.focused:not(.tall-room) > .detail-host { grid-column: 1 / -1; grid-row: 3; max-height: 214px; margin: 0 12px 12px; padding: 0; border-radius: 0 0 6px 6px; }
            .layout.focused:not(.tall-room) .detail-body { grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 8px; }
            .layout.focused:not(.tall-room) .detail-body > hui-tile-card { min-height: 56px; }
            .layout.focused:not(.tall-room) .detail-body:has(> hui-picture-entity-card) { grid-template-columns: 116px minmax(0,300px) minmax(0,300px); align-items: center; }
            .layout.focused:not(.tall-room) .detail-body > hui-picture-entity-card { grid-column: 1; grid-row: 1; min-height: 116px; }
            .layout.focused:not(.tall-room) .detail-body:has(> hui-picture-entity-card) > .lock-actions { grid-column: 3; grid-row: 1; }
            .layout.focused:not(.tall-room) .room-stage { grid-column: 1 / -1; grid-row: 1; margin: 0 0 10px; }
            .layout.focused:not(.tall-room) .stamp { grid-column: 1 / -1; grid-row: 1; }
            /* Beside the room, a 340px card keeps every control's brightness beside its name, so a room's controls fit without scrolling. */
            .layout.focused.tall-room { grid-template-columns: 340px minmax(0,1fr); }
            .layout.focused.tall-room .focus-heading { flex-wrap: wrap; row-gap: 6px; }
            /* A house-wide warning stays in view during room focus as one line in a corner of the canvas, the one the card leaves free, and the room starts below it. */
            .atlas:has(> .layout.focused) > .strip { width: auto; max-width: 340px; margin: 10px 12px; }
            .atlas:has(> .layout.focused.tall-room) > .strip { justify-self: end; }
            .atlas:has(> .layout.focused) .g-cell { flex-wrap: nowrap; padding: 4px 4px 4px 12px; }
            .atlas:has(> .layout.focused) .g-cell button { flex: 0 0 auto; min-height: 36px; }
            .atlas:has(> .strip:not([hidden])) .layout.focused .room-stage { margin-top: 52px; }
            /* Control Room keeps the wing; suggestions return to a row above the desk. */
            .control-room { grid-row: 2; overflow-y: auto; padding: 0 16px 16px; }
            .atlas:has(> .control-room:not([hidden])) > .strip { position: static; justify-self: stretch; width: auto; grid-auto-flow: column; margin: 12px 16px 0; }
            .atlas:has(> .control-room:not([hidden])) .g-cell { flex-wrap: nowrap; padding: 6px 6px 6px 12px; box-shadow: none; }
            .atlas:has(> .control-room:not([hidden])) .g-cell button { flex: 0 0 auto; }
            .desk-title { display: none; }
            .desk { grid-template-columns: repeat(2,minmax(0,1fr)); margin-top: 12px; }
            .lamps { grid-column: auto; }
            .policy { align-self: start; }
            .lamp-tiles { grid-template-columns: minmax(0,1fr); }
          }
        }
        /* Windows narrower than the wing needs, yet tall enough for the whole floor and wide enough to keep the plan 320px: the card fits the screen exactly, on a gridded canvas with no title. What sits under the map stays under it: suggestions, or a selected room's dock. Control Room and Room list are symbols whose text stays the accessible name. The two layouts nested at the end of this block place the navigation. */
        @container atlas (min-width:372px) and (max-width:799px) {
          @media(min-height:600px) {
            .atlas { position: relative; display: grid; grid-template-rows: minmax(0,1fr) auto auto minmax(0,auto) 0 auto; height: var(--atlas-fit); min-height: 0; max-width: none; overflow: hidden; background: linear-gradient(color-mix(in srgb, var(--atlas-border) 24%, transparent) 1px, transparent 1px) 50% 0 / 28px 28px, linear-gradient(90deg, color-mix(in srgb, var(--atlas-border) 24%, transparent) 1px, transparent 1px) 50% 0 / 28px 28px; }
            .atlas > * { grid-column: 1; }
            .top > div:first-child { display: none; }
            .tools .mode { position: relative; flex: none; min-height: 44px; padding: 0; border: 0; border-radius: 20px; font-size: 0; white-space: nowrap; overflow: hidden; }
            .tools .mode::before, .back-floor::before { content: ""; position: absolute; inset: 0; margin: auto; width: 22px; height: 22px; background: currentColor; -webkit-mask: var(--symbol) center / contain no-repeat; mask: var(--symbol) center / contain no-repeat; }
            .tools .mode[aria-pressed=true] { background: color-mix(in srgb, var(--atlas-accent) 18%, transparent); color: var(--atlas-accent); }
            .layout { display: contents; }
            .map-panel { grid-column: 1; grid-row: 1 / 6; display: flex; flex-direction: column; justify-content: center; min-height: 0; container-type: size; padding: 6px 4px 34px; }
            .map-panel:has(> .room-list:not([hidden])) { display: block; overflow-y: auto; padding: 8px; }
            .map-wrap { --room-margin: 12; }
            .strip { position: relative; z-index: 2; grid-row: 6; order: 0; grid-auto-flow: row; gap: 4px; margin: 4px 4px 6px; }
            .g-cell { background: color-mix(in srgb, var(--atlas-surface) 88%, transparent); -webkit-backdrop-filter: blur(10px); backdrop-filter: blur(10px); }
            .g-cell.warn { background: color-mix(in srgb, var(--atlas-warning) 16%, var(--atlas-bg)); }
            .matic-missing { grid-row: 1 / 6; align-self: end; justify-self: end; z-index: 2; margin: 8px; }
            .atlas > .error { order: 0; grid-row: 1 / 6; align-self: end; justify-self: center; z-index: 5; margin: 8px; }
            /* A selected room takes all the space its dock leaves, the same dock as in the wing. Under the room: its name as a small heading, its scenes in one row, then one line per control with brightness inline; three whole rows show. A tall room (--tall-room) has the dock beside it instead, in a 168px column with each brightness under its name. */
            .atlas:has(> .layout.focused)::before { content: ""; grid-column: 1; grid-row: 2 / 5; z-index: 1; margin: 0 4px; border: 1px solid var(--atlas-border); border-radius: 14px; background: color-mix(in srgb, var(--atlas-surface) 86%, transparent); -webkit-backdrop-filter: blur(14px); backdrop-filter: blur(14px); box-shadow: 0 12px 40px #0006; }
            .layout.focused > .map-panel, .map-wrap.focused, .focus-heading { display: contents; }
            .focus-heading h2 { grid-column: 1; grid-row: 2; z-index: 2; margin: 0; padding: 10px 14px 0 var(--heading-lead, 14px); font: 600 11px/1.2 Arial,sans-serif; letter-spacing: .16em; text-transform: uppercase; color: var(--atlas-muted); }
            .room-stage { grid-column: 1; grid-row: 1; height: auto; margin: 6px 4px 8px; border: 0; background: none; overflow: visible; }
            .focus-map { overflow: visible; }
            .layout.focused .stamp { grid-column: 1; grid-row: 1; }
            .scene-dock { grid-column: 1; grid-row: 3; z-index: 2; width: auto; margin: 0; padding: 8px 10px 6px; }
            .scene-dock .scenes { flex-wrap: nowrap; overflow-x: auto; scrollbar-width: none; }
            .scene-dock .scene { flex: none; min-height: 40px; }
            .detail-host { --controls: inline; grid-column: 1; grid-row: 4; z-index: 2; min-height: 0; max-height: min(calc(var(--atlas-fit) * .38), 208px); overflow-y: auto; margin-bottom: 8px; padding: 0 10px; border-radius: 0 0 8px 8px; }
            .atlas:has(> .layout.focused):not(:has(.scene-dock)) .detail-host { margin-top: 8px; }
            .details { margin-top: 0; }
            .detail-body { gap: 6px; }
            .layout.focused:not(.tall-room) .detail-body > hui-tile-card { min-height: 56px; }
            /* A doorbell's camera is a thumbnail beside its lock; tapping it opens the live view. */
            .detail-body:has(> hui-picture-entity-card) { grid-template-columns: 150px minmax(0,1fr); align-items: start; }
            .detail-body > hui-picture-entity-card { grid-column: 1; grid-row: 1 / span 2; min-height: 150px; }
            .detail-body:has(> hui-picture-entity-card) > .lock-actions { grid-column: 2; }
            .atlas:has(> .layout.focused.tall-room) { --side: 168px; grid-template-rows: auto auto minmax(0,auto) minmax(0,1fr) 0 auto; }
            .atlas:has(> .layout.focused.tall-room)::before { grid-row: 1 / 4; justify-self: start; width: var(--side); margin: 6px 0 0 6px; }
            .layout.focused.tall-room .room-stage { grid-row: 1 / 5; margin-left: calc(var(--side) + 12px); }
            .layout.focused.tall-room .stamp { grid-row: 1 / 5; }
            .layout.focused.tall-room :is(.focus-heading h2, .scene-dock), .layout.focused.tall-room > .detail-host { justify-self: start; width: var(--side); margin-left: 6px; }
            .layout.focused.tall-room .focus-heading h2 { grid-row: 1; padding: 14px 10px 2px; }
            .layout.focused.tall-room .scene-dock { grid-row: 2; padding: 8px 6px 6px; }
            .layout.focused.tall-room .scene-dock .scenes { flex-wrap: wrap; }
            .layout.focused.tall-room > .detail-host { --controls: stacked; grid-row: 3; max-height: none; padding: 0 6px; }
            .layout.focused.tall-room .detail-body:has(> hui-picture-entity-card) { grid-template-columns: minmax(0,1fr); }
            .layout.focused.tall-room .detail-body > :is(hui-picture-entity-card, .lock-actions) { grid-column: 1; grid-row: auto; }
            .layout.focused.tall-room .detail-body > hui-picture-entity-card { min-height: 0; }
            /* The unfolded Duo with HA's sidebar docked has room for more. Under the room, the name and scenes share one row and the controls stand two abreast. Beside it, the column is wide enough for every control to keep its brightness beside its name, and an about-square room with more controls than the band holds moves its dock there too. */
            @container atlas (min-width: 560px) {
              .layout { --dock-holds: 6; --square-room: .9; }
              .layout.focused:not(.tall-room) :is(.focus-heading h2, .scene-dock) { grid-row: 2; align-self: center; }
              .layout.focused:not(.tall-room) .focus-heading h2 { justify-self: start; max-width: 42%; padding: 12px 16px 8px var(--heading-lead, 16px); font: 400 22px/1.2 Georgia,serif; letter-spacing: normal; text-transform: none; color: inherit; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
              .layout.focused:not(.tall-room) .scene-dock { justify-self: end; max-width: 58%; padding: 10px 10px 6px; }
              .layout.focused:not(.tall-room) > .detail-host { max-height: 208px; }
              .layout.focused:not(.tall-room) .detail-body { grid-template-columns: repeat(2, minmax(0,1fr)); }
              .layout.focused:not(.tall-room) .detail-body:has(> hui-picture-entity-card) { grid-template-columns: 116px minmax(0,1fr) minmax(0,1fr); align-items: center; }
              .layout.focused:not(.tall-room) .detail-body:has(> hui-picture-entity-card) > .lock-actions { grid-column: 3; grid-row: 1; }
              .layout.focused:not(.tall-room) .detail-body > hui-picture-entity-card { grid-row: 1; min-height: 116px; }
              .atlas:has(> .layout.focused.tall-room) { --side: 320px; }
              .layout.focused.tall-room .focus-heading h2 { padding: 16px 14px 8px; font: 400 22px/1.2 Georgia,serif; letter-spacing: normal; text-transform: none; color: inherit; }
              .layout.focused.tall-room .scene-dock { padding: 8px 12px 6px; }
              .layout.focused.tall-room > .detail-host { --controls: inline; padding: 0 12px; }
            }
            /* Control Room keeps the rail and scrolls beside it. */
            .control-room { grid-row: 1 / 6; min-height: 0; overflow-y: auto; padding: 0 8px 8px; }
            .desk-title { display: none; }
            .desk { margin-top: 8px; }
            /* Rail: windows shorter than a phone's (an iPhone Duo's cover screen, Split View, the unfolded Duo with HA's sidebar docked). The wing folds to a rail on the same right edge, so opening the device only widens it. Like the wing, the rail is in the top layer; it is as wide as the right safe area, and at least 44px. Its controls stack from the bottom, below the status bar at the column's top: Back while a room is selected, its slot kept free otherwise so the floors never move, then the floors, then Control Room and Room list. */
            @media(max-height:700px) {
              .atlas { --rail: 44px; --edge: max(var(--rail), env(safe-area-inset-right, 0px)); grid-template-columns: minmax(0,1fr) max(0px, var(--rail) - env(safe-area-inset-right, 0px)); padding: 0; }
              .top, .floors, .back-floor { --top-layer: 1; position: fixed; inset: auto 0 auto auto; width: var(--edge); height: auto; margin: 0; border: 0; color: inherit; overflow: visible; }
              .top { container: railtop / inline-size; --grid-x: calc(-50cqw - 14px); top: calc(var(--header-height, 56px) + env(safe-area-inset-top, 0px)); bottom: 0; flex-direction: column; justify-content: flex-end; align-items: center; gap: 0; padding: 0 0 calc(env(safe-area-inset-bottom, 0px) + 8px); background: linear-gradient(color-mix(in srgb, var(--atlas-border) 24%, transparent) 1px, transparent 1px) var(--grid-x) 0 / 28px 28px, linear-gradient(90deg, color-mix(in srgb, var(--atlas-border) 24%, transparent) 1px, transparent 1px) var(--grid-x) 0 / 28px 28px, var(--atlas-bg); }
              .tools { flex-direction: column; width: calc(100% - 8px); gap: 0; padding: 5px; }
              .tools .mode { width: 100%; }
              @container railtop (max-width: 59px) {
                .tools .mode { min-height: 48px; }
              }
              /* The name starts 8px into its 26px pill, which leaves the corners of its first letter 6.5px from the pill's round end against the 9px above and below it; 8px is also the most that keeps Basement's pill inside an 84px rail. The current floor is marked by its fill alone, because bold would push that pill past the rail. */
              .floors { --step: 44px; --cap: 22px; --axis: 16px; --pill: 26px; --lead: 8px; --tail: 8px; container: rail / inline-size; bottom: calc(env(safe-area-inset-bottom, 0px) + 116px); flex-direction: column-reverse; gap: 0; padding: 0; background: none; }
              .floors button { font-size: 11.5px; font-weight: 500; }
              .floors button[aria-current=true] { font-weight: 500; }
              /* Without a safe area to widen it the rail is 44px, too narrow for a word: floor names turn to read up the edge, each in a 72px step that Back's position counts with --tall, and the modes keep only their symbols. */
              @container rail (max-width: 59px) {
                .floors button { display: block; align-self: stretch; width: 100%; height: 72px; min-height: 0; padding: 0; writing-mode: vertical-rl; text-align: center; font-size: 12.5px; line-height: 1; }
                .floors button[data-floor=basement] { background: none; }
                .floors button::before, .floors button::after { display: none; }
                .floors button[aria-current=true] { border-radius: 16px; background: var(--atlas-accent); font-weight: 600; }
              }
              .back-floor { --back: min(48px, var(--edge)); --tall: clamp(0px, (60px - var(--edge)) * 999, 28px); display: block; inset: auto calc((var(--edge) - var(--back)) / 2) calc(env(safe-area-inset-bottom, 0px) + 142px + var(--floor-count) * (44px + var(--tall))) auto; width: var(--back); height: var(--back); padding: 0; border-radius: 50%; background: none; font-size: 0; white-space: nowrap; overflow: hidden; }
              .layout { --tall-room: 1.8; }
            }
            /* Bar: taller windows (an iPhone in portrait) have no right column to give the navigation, and the plan needs the full width. The navigation is one row along the bottom edge, in reach of a thumb: the floors as a row of name tags, then Control Room and Room list. Back leads the room's name in the dock, so it is in reach too. Only the modes are in the top layer, which locks the page; the floors stay in the card, on a strip of canvas that keeps a focused room's neighbours from showing through the row. */
            @media (height > 700px) {
              .atlas { --bar: 60px; --heading-lead: 46px; grid-template-columns: minmax(0,1fr); padding: 0 0 var(--bar); }
              .top { --top-layer: 1; position: fixed; inset: auto 6px calc(env(safe-area-inset-bottom, 0px) + 8px) auto; height: auto; margin: 0; padding: 0; border: 0; background: none; color: inherit; overflow: visible; }
              .tools { gap: 0; }
              .tools .mode { width: 44px; }
              .floors { --picker: row; --step: 44px; --pill: 30px; --lead: clamp(6px, 2.6cqw, 11px); --gap: 8px; position: absolute; z-index: 3; inset: auto 0 0; height: var(--bar); align-items: center; gap: var(--gap); margin: 0; padding: 0 98px 0 8px; border: 0; background: linear-gradient(color-mix(in srgb, var(--atlas-border) 24%, transparent) 1px, transparent 1px) 50% calc(var(--bar) - var(--atlas-fit)) / 28px 28px, linear-gradient(90deg, color-mix(in srgb, var(--atlas-border) 24%, transparent) 1px, transparent 1px) 50% calc(var(--bar) - var(--atlas-fit)) / 28px 28px, var(--atlas-bg); }
              .floors button { font-size: clamp(11px, 3.2cqw, 13px); }
              .back-floor { position: relative; grid-column: 1; grid-row: 2; z-index: 3; justify-self: start; width: 44px; min-height: 44px; margin: -6px 0 -8px 2px; padding: 0; border: 0; font-size: 0; white-space: nowrap; overflow: hidden; }
            }
          }
        }
      </style>
      <main class="atlas" style="--floor-count:${this.config.floors.length}">
        <header class="top"><div><div class="eyebrow">Loch Highland</div><h1>House</h1></div><div class="tools"><button class="mode control-toggle" aria-pressed="false">Control Room</button><button class="mode list-toggle" aria-pressed="false">Room list</button></div></header>
        <section class="strip" aria-label="Suggested actions" hidden>
          <div class="g-cell g-lights" hidden><ha-icon icon="mdi:lightbulb-group-outline"></ha-icon><div class="g-text"><b></b><small></small></div><button>Turn all off</button></div>
          <div class="g-cell g-secure warn" hidden><ha-icon icon="mdi:shield-alert-outline"></ha-icon><div class="g-text"><b></b><small></small></div><button>Secure</button></div>
        </section>
        <section class="control-room" aria-label="Control Room" hidden>
          <h2 class="desk-title">Control Room</h2>
          <div class="desk" style="--zones:${this.config.thermostats.length}">
            ${this.config.thermostats
              .map(
                (zone, index) =>
                  `<article class="instrument zone" data-zone="${index}"><header class="instrument-head"><h2>${escapeXml(zone.name)}</h2><span class="action"></span><select class="hvac-mode" aria-label="${escapeXml(zone.name)} mode"></select></header>${this.thermostatBodyMarkup(zone)}</article>`,
              )
              .join("")}
            <article class="instrument policy"><header class="instrument-head"><h2>Auto-lock &amp; close</h2></header><p class="policy-doors"></p><button class="policy-toggle"></button></article>
            ${this.lamps.length ? '<article class="instrument lamps"><header class="instrument-head"><h2>Lamps</h2></header><div class="lamp-tiles"></div></article>' : ""}
          </div>
        </section>
        <nav class="floors" aria-label="Floors">${this.config.floors.map((floor) => `<button data-floor="${escapeXml(floor.id)}" aria-current="${floor.id === this.floorId}">${escapeXml(floor.name)}</button>`).join("")}</nav>
        <button class="mode matic-missing" hidden></button>
        <div class="layout"><section class="map-panel" aria-label="Floor map"><div class="map-wrap"></div><div class="room-list" hidden></div><div class="stamp" hidden>Auto-lock paused<small><span class="since"></span><span class="let-go">let go to resume</span></small></div></section><div class="detail-host"></div></div>
        <p class="error" role="alert"></p>
      </main>`;
    // The map resizes with the space left beside or below the controls, not only with the card.
    this.resizeObserver.observe(this.shadowRoot.querySelector(".map-wrap"));
    this.shadowRoot.querySelectorAll("[data-floor]").forEach((button) =>
      button.addEventListener("click", () => {
        this.floorId = button.dataset.floor;
        this.roomId = null;
        this.deviceId = null;
        this.shadowRoot
          .querySelectorAll("[data-floor]")
          .forEach((tab) =>
            tab.setAttribute(
              "aria-current",
              String(tab.dataset.floor === this.floorId),
            ),
          );
        this.renderMap();
        this.renderDetails();
      }),
    );
    this.shadowRoot
      .querySelector(".list-toggle")
      .addEventListener("click", () => {
        const listMode = this.controlRoom || !this.listMode;
        this.setControlRoom(false);
        this.listMode = listMode;
        this.selectRoom(null);
        this.updateMode();
      });
    this.shadowRoot
      .querySelector(".control-toggle")
      .addEventListener("click", () => this.setControlRoom(!this.controlRoom));
    this.shadowRoot
      .querySelector(".g-lights button")
      .addEventListener("click", () =>
        this.perform("light", "turn_off", [
          ...this.rooms
            .filter((room) => room.lights?.length)
            .flatMap((room) => this.roomLightTargets(room)),
          ...this.lamps.map((lamp) => lamp.entity),
        ]),
      );
    this.shadowRoot
      .querySelector(".g-secure button")
      .addEventListener("click", () => this.secureHouse());
    this.shadowRoot
      .querySelectorAll(".zone")
      .forEach((article) =>
        this.wireThermostat(
          article,
          this.config.thermostats[article.dataset.zone],
        ),
      );
    this.shadowRoot
      .querySelector(".policy-toggle")
      .addEventListener("click", () =>
        this.perform(
          "input_boolean",
          this._hass.states[this.config.override]?.state === "on"
            ? "turn_off"
            : "turn_on",
          this.config.override,
        ),
      );
    const stamp = this.shadowRoot.querySelector(".stamp");
    this.wireThrow(stamp, -11, {
      onThrow: () =>
        this.perform("input_boolean", "turn_off", this.config.override),
      onTap: () => {
        stamp.classList.remove("nudge");
        void stamp.offsetWidth;
        stamp.classList.add("nudge");
      },
    });
    if (this._hass) this.updateGlobal();
    this.shadowRoot
      .querySelector(".atlas")
      .addEventListener("ll-custom", (event) => {
        if (event.detail.atlas_room) {
          event.stopPropagation();
          // Floorplan still fires the tap when a long press is released; it holds at 400 ms.
          const held = performance.now() - this.pressedAt >= 400;
          const room = this.floor.rooms.find(
            (room) => room.id === event.detail.atlas_room,
          );
          if (!(held && room?.hold)) this.selectRoom(event.detail.atlas_room);
        } else if (event.detail.atlas_hold) {
          event.stopPropagation();
          this.hold(event.detail.atlas_hold);
        }
      });
    const mapWrap = this.shadowRoot.querySelector(".map-wrap");
    mapWrap.addEventListener("contextmenu", (event) => event.preventDefault());
    mapWrap.addEventListener(
      "pointerdown",
      () => (this.pressedAt = performance.now()),
      true,
    );
    this.shadowRoot
      .querySelector(".atlas")
      .addEventListener("keydown", (event) => {
        if (event.key === "Escape" && this.roomId) {
          event.stopPropagation();
          this.selectRoom(null);
        } else if (event.key === "Escape" && this.controlRoom) {
          event.stopPropagation();
          this.setControlRoom(false);
        }
        if (event.key === "Enter" || event.key === " ") {
          const target = event
            .composedPath()
            .find((node) => node.dataset?.room || node.dataset?.polaroid);
          if (target?.dataset.polaroid) {
            event.preventDefault();
            this.openPolaroid(target.dataset.polaroid);
          } else if (target) {
            event.preventDefault();
            this.selectRoom(target.dataset.room);
          }
        }
      });
    if (this.helpers) {
      this.renderMap();
      this.renderDetails();
      this.renderLamps();
    }
  }

  updateMode() {
    const root = this.shadowRoot;
    const list = root.querySelector(".list-toggle");
    const listing = this.listMode && !this.controlRoom;
    list.textContent = listing ? "Floor map" : "Room list";
    list.setAttribute("aria-pressed", String(listing));
    const control = root.querySelector(".control-toggle");
    control.textContent = this.controlRoom ? "Floor map" : "Control Room";
    control.setAttribute("aria-pressed", String(this.controlRoom));
    root.querySelector(".control-room").hidden = !this.controlRoom;
    root.querySelector(".floors").hidden = this.controlRoom;
    root.querySelector(".layout").hidden = this.controlRoom;
    root.querySelector(".map-wrap").hidden = this.listMode;
    root.querySelector(".room-list").hidden = !this.listMode;
    this.updateMaticControls();
    this.updateList();
    this.updateControlRoom();
    this.syncTopLayer();
  }

  // The wing and rail layouts flag the parts that belong on the right edge with --top-layer. Those move into the top
  // layer, the only way past HA's clipped content area into the right safe area; other layouts keep them in the card.
  // Those layouts fit the screen exactly, so HA's page, which scrolls the window, is locked while they show: otherwise iOS
  // rubber-bands it under the card, and a swipe on the edge or past the end of Control Room drags the whole page.
  syncTopLayer() {
    const elements = [...this.shadowRoot.querySelectorAll(".top, .floors, .back-floor")];
    this.lockPage(elements.some((element) => getComputedStyle(element).getPropertyValue("--top-layer").trim() === "1"));
    for (const element of elements) {
      const edge = getComputedStyle(element).getPropertyValue("--top-layer").trim() === "1";
      if (edge && !element.matches(":popover-open")) {
        element.popover = "manual";
        element.showPopover();
      } else if (!edge && element.popover) {
        if (element.matches(":popover-open")) element.hidePopover();
        element.removeAttribute("popover");
      }
    }
  }

  lockPage(locked) {
    const page = this.ownerDocument.documentElement.style;
    if (locked) {
      page.setProperty("overflow", "hidden");
      page.setProperty("overscroll-behavior", "none");
    } else {
      page.removeProperty("overflow");
      page.removeProperty("overscroll-behavior");
    }
  }

  selectRoom(id) {
    if (
      id &&
      !this.floor.rooms.some((room) => room.id === id && this.hasDevices(room))
    )
      return;
    this.roomId = id;
    this.deviceId = null;
    if (id && this.roomPlacements.length) this.listMode = false;
    this.renderMap();
    this.renderDetails();
    if (id && this.keyboardNavigation)
      this.shadowRoot
        .querySelector(".back-floor, .detail-body button")
        ?.focus({ preventScroll: true });
    else if (!id && this.keyboardNavigation)
      this.shadowRoot
        .querySelector(`[data-floor="${this.floorId}"]`)
        ?.focus({ preventScroll: true });
    else if (!id) this.shadowRoot.activeElement?.blur();
  }

  renderMap() {
    if (!this.helpers || !this._hass) return;
    this.updateGlobal();
    this.shadowRoot
      .querySelector(".layout")
      .classList.toggle("focused", this.roomFocus);
    this.shadowRoot
      .querySelector(".map-wrap")
      .classList.toggle("focused", this.roomFocus);
    if (this.roomFocus) {
      this.updateMode();
      this.renderRoomMap();
      return;
    }
    const floor = this.floor;
    const styles = `
      svg{font-family:Arial,sans-serif;color:var(--atlas-fg);background:var(--atlas-bg);-webkit-user-select:none;user-select:none;-webkit-touch-callout:none}
      /* Floorplan forces ":host svg *{pointer-events:all!important}"; overlays inside rooms must pass presses through. */
      svg g.vehicle *,svg g.pickup *,svg g.stairs *,svg .partitions{pointer-events:none!important}
      .room.held .wall{animation:held .6s ease-out}
      @keyframes held{40%{fill:var(--atlas-light);stroke:var(--atlas-accent);stroke-width:4}}
      .room{outline:none}
      .room.connected{cursor:pointer}
      .wall{stroke:var(--atlas-wall);stroke-width:1.6;stroke-linejoin:round;fill:var(--atlas-bg)}
      .partitions{fill:none;stroke:var(--atlas-wall);stroke-width:1.6}
      .room.connected .wall{fill:var(--atlas-surface)}
      .room.outdoor .wall{fill:url(#deck);stroke-dasharray:5 3}
      .room:focus-visible .wall,.room.selected .wall{fill:var(--atlas-selected);stroke:var(--atlas-accent);stroke-width:2.5}
      .room.outdoor:focus-visible .wall,.room.outdoor.selected .wall{fill:url(#deck)}
      @media(hover:hover){.room.connected:hover .wall{fill:var(--atlas-selected);stroke:var(--atlas-accent);stroke-width:2.5}.room.outdoor.connected:hover .wall{fill:url(#deck)}}
      .opening{stroke:var(--atlas-bg);stroke-width:5;fill:none;pointer-events:none}
      .label{fill:var(--atlas-fg);font-size:13px;text-anchor:middle;pointer-events:none}
      .status{fill:var(--atlas-muted);font-size:10px;text-anchor:middle;pointer-events:none}
      .context{fill:url(#hatch);stroke:var(--atlas-border);stroke-width:1}
      .context-label{fill:var(--atlas-muted);font-size:11px;text-anchor:middle}
      .stairs{stroke:var(--atlas-wall);stroke-width:1;fill:none;pointer-events:none}
      .pickup{display:none;pointer-events:none;text-anchor:middle}
      .pickup.visible{display:inline}
      .pickup-bin{display:none}
      .pickup.garbage .garbage-bin,.pickup.recycling .recycling-bin{display:inline}
      .garbage-bin{color:var(--house-atlas-garbage,#79740e)}
      .recycling-bin{color:var(--house-atlas-recycling,#458588)}
      .pickup.garbage.recycling .recycling-bin{transform:translateX(32px)}
      .pickup-body{fill:currentColor}
      .pickup-lid{fill:currentColor;stroke:var(--atlas-bg);stroke-width:.5}
      .pickup-window{fill:var(--atlas-bg);opacity:.85}
      .vehicle{display:none;pointer-events:none}
      .vehicle.visible{display:inline}
      .car-body{fill:currentColor;stroke:var(--atlas-wall);stroke-width:.8;stroke-linejoin:round}
      .car-wheel{fill:var(--atlas-wall)}
      .car-glass{fill:var(--atlas-wall);opacity:.45}
      .car-beetle{color:#fcfcfe}
      .car-model3{color:#f7f6f3}
    `;
    const rooms = floor.rooms
      .map((room) => {
        const connected = this.hasDevices(room);
        const [x, y] = room.label;
        const lines = room.lines || [room.name];
        const showStatus =
          connected &&
          !room.lights &&
          this.config.placements?.[room.entity]?.door !== "garage";
        return `<g id="room-${room.id}" data-room="${room.id}" class="room ${connected ? "connected" : ""} ${room.outdoor ? "outdoor" : ""}" ${connected ? 'tabindex="0" role="button"' : 'role="group"'} aria-label="${escapeXml(room.name)}"><path class="wall" d="${escapeXml(room.path)}"/>${room.partitions ? `<path class="partitions" d="${escapeXml(room.partitions)}"/>` : ""}<text class="label">${lines.map((line, i) => `<tspan x="${x}" y="${y + i * 17}">${escapeXml(line)}</tspan>`).join("")}</text>${showStatus ? `<text id="status-${room.id}" class="status" x="${x}" y="${y + lines.length * 17 + 5}">${escapeXml(room.mapNote || "")}</text>` : ""}</g>`;
      })
      .join("");
    const openings = (floor.openings || [])
      .map(
        ({ path }) =>
          `<path class="opening" aria-hidden="true" d="${escapeXml(path)}"/>`,
      )
      .join("");
    const pickups = floor.rooms
      .filter((room) => room.pickup)
      .map((room) => {
        const [x, y] = room.pickup.position;
        const bins = ["garbage", "recycling"]
          .map(
            (type) =>
              `<g class="pickup-bin ${type}-bin"><path class="pickup-body" d="M-10 6H10L8 31H-8Z"/><path class="pickup-lid" d="M-12 3H12V7H-12ZM-8 0H8L10 3H-10Z"/><path class="pickup-window" d="M0 13L5 16V22L0 25L-5 22V16Z"/></g>`,
          )
          .join("");
        return `<g id="pickup-${room.id}" class="pickup" transform="translate(${x} ${y})" role="img" aria-labelledby="pickup-title-${room.id}"><title id="pickup-title-${room.id}"></title>${bins}</g>`;
      })
      .join("");
    const vehicles = floor.rooms
      .flatMap((room) =>
        (room.vehicles || []).map((vehicle) => {
          const [x, y] = vehicle.position;
          const title = `vehicle-title-${room.id}-${vehicle.id}`;
          return `<g id="vehicle-${room.id}-${vehicle.id}" class="vehicle car-${vehicle.id}" transform="translate(${x} ${y}) rotate(90)" role="img" aria-labelledby="${title}"><title id="${title}"></title>${CAR_SHAPES[vehicle.id]}</g>`;
        }),
      )
      .join("");
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${floor.width} ${floor.height}" role="group" aria-label="${escapeXml(floor.name)} floor rooms"><defs><pattern id="hatch" patternUnits="userSpaceOnUse" width="6" height="6"><path d="M0 6L6 0" stroke="var(--atlas-border)" stroke-width=".6"/></pattern><pattern id="deck" patternUnits="userSpaceOnUse" width="12" height="12"><rect width="12" height="12" fill="var(--atlas-surface)"/><path d="M0 11H12" stroke="var(--atlas-border)" stroke-width=".7"/></pattern></defs>${floor.context || ""}${rooms}${floor.stairs || ""}${openings}${pickups}${vehicles}</svg>`;
    const rules = floor.rooms
      .filter((room) => this.hasDevices(room))
      .map((room) => ({
        element: `room-${room.id}`,
        tap_action: { action: "fire-dom-event", atlas_room: room.id },
        hold_action: room.hold
          ? { action: "fire-dom-event", atlas_hold: room.id }
          : { action: "none" },
        double_tap_action: false,
      }));
    for (const room of floor.rooms) {
      if (room.pickup) {
        rules.push({
          entity: room.pickup.entity,
          element: `pickup-${room.id}`,
          state_action: {
            action: "call-service",
            service: "floorplan.class_set",
            service_data: {
              class: `> const types = entity.attributes.pickup_types || []; if (!['tomorrow', 'today'].includes(entity.state) || !types.some(type => ['Garbage', 'Recycling'].includes(type))) return 'pickup'; return 'pickup visible' + (types.includes('Garbage') ? ' garbage' : '') + (types.includes('Recycling') ? ' recycling' : '');`,
            },
          },
        });
        rules.push({
          entity: room.pickup.entity,
          element: `pickup-title-${room.id}`,
          state_action: {
            action: "call-service",
            service: "floorplan.text_set",
            service_data: {
              text: `> return (entity.attributes.pickup_types || []).join(' and ') + ' pickup ' + entity.state;`,
            },
          },
        });
      }
      for (const vehicle of room.vehicles || []) {
        rules.push({
          entity: vehicle.entity,
          element: `vehicle-${room.id}-${vehicle.id}`,
          state_action: {
            action: "call-service",
            service: "floorplan.class_set",
            service_data: {
              class: `> return 'vehicle car-${vehicle.id}' + (entity.state === 'on' ? ' visible' : '');`,
            },
          },
        });
        rules.push({
          entity: vehicle.entity,
          element: `vehicle-title-${room.id}-${vehicle.id}`,
          state_action: {
            action: "call-service",
            service: "floorplan.text_set",
            service_data: {
              text: `> return '${vehicle.name} ' + (entity.state === 'on' ? 'parked' : 'away');`,
            },
          },
        });
      }
      if (
        room.entity &&
        !room.lights &&
        this.config.placements?.[room.entity]?.door !== "garage"
      ) {
        rules.push({
          entity: room.entity,
          element: `status-${room.id}`,
          state_action: {
            action: "call-service",
            service: "floorplan.text_set",
            service_data: {
              text: `> return ({ opening: '▲ opening', closing: '▼ closing' })[entity.state] || entity.state.replaceAll('_', ' ');`,
            },
          },
        });
      }
    }
    const card = this.helpers.createCardElement({
      type: "custom:floorplan-card",
      config: {
        image: resource("image/svg+xml", svg),
        stylesheet: resource("text/css", styles),
        rules,
        console_log_level: "error",
      },
    });
    card.style.setProperty("--ha-card-border-width", "0");
    card.style.setProperty("--ha-card-background", "transparent");
    card.hass = this._hass;
    this.map = card;
    const mapWrap = this.shadowRoot.querySelector(".map-wrap");
    mapWrap.style.setProperty("--floor-ratio", floor.width / floor.height);
    const pins = document.createElement("div");
    pins.className = "pins";
    const stage = document.createElement("div");
    stage.className = "floor-stage";
    stage.innerHTML = `<svg class="light-map" viewBox="0 0 ${floor.width} ${floor.height}" aria-hidden="true">${this.lightFields()}</svg><div class="fixture-layer"></div>`;
    stage.prepend(card);
    stage.append(pins);
    mapWrap.replaceChildren(stage);
    this.positionFloorDevices();
    this.renderSceneDocks();
    this.renderPolaroids();
    this.updateMode();
  }

  deviceName(entity) {
    if (this.sprinklerZone(entity)) return this.placements[entity].name;
    const state = this._hass.states[entity];
    return state ? this._hass.formatEntityName(state) : entity;
  }

  roomUsesRadiosity(room, floor = this.floor) {
    if (room.radiosity) return true;
    return Object.entries(this.config.placements || {}).some(
      ([entity, point]) =>
        entity.startsWith("light.") &&
        point.floor === floor.id &&
        point.room === room.id &&
        (point.beam || point.gradient),
    );
  }

  roomRadiosity(room, floor = this.floor) {
    const key = `${floor.id}:${room.id}`;
    let entry = this.radiosityCache.get(key);
    if (!entry) {
      const lights = Object.entries(this.config.placements || {}).filter(
        ([entity, point]) =>
          entity.startsWith("light.") &&
          point.floor === floor.id &&
          point.room === room.id,
      );
      entry = buildRoomRadiosity(room, floor, lights);
      this.radiosityCache.set(key, entry);
    }
    return entry;
  }

  lightSegments(entity, point) {
    const state = this._hass.states[entity];
    if (!state || state.state !== "on") return null;
    const parentBri = (state.attributes.brightness ?? 255) / 255;
    const parentRgb = state.attributes.rgb_color ||
      point.fallbackColor || [213, 210, 202];
    const group = state.attributes.group_entities;
    if (Array.isArray(group) && group.length > 1) {
      const segs = [];
      for (const segId of group) {
        const s = this._hass.states[segId];
        if (!s || s.state !== "on") continue;
        segs.push({
          bri: (s.attributes.brightness ?? state.attributes.brightness ?? 255) / 255,
          rgb: s.attributes.rgb_color || parentRgb,
        });
      }
      if (segs.length) return segs;
    }
    return [{ bri: parentBri, rgb: parentRgb }];
  }

  renderRoomRadiosity(entry) {
    const active = [];
    for (const [entity, point] of entry.lights) {
      const segments = this.lightSegments(entity, point);
      if (segments) active.push({ entity, segments });
    }
    const sig = active
      .map(
        ({ entity, segments }) =>
          `${entity}:${segments
            .map(({ bri, rgb }) => `${Math.round(bri * 255)}:${rgb.join(",")}`)
            .join(";")}`,
      )
      .join("|");
    if (sig === entry.sig) return entry.dataUrl;
    entry.sig = sig;
    if (!active.length) {
      entry.dataUrl = "";
      return "";
    }
    if (!entry.maps) entry.maps = entry.computeMaps();
    const count = entry.gw * entry.gh;
    if (!entry.canvas) {
      entry.canvas = document.createElement("canvas");
      entry.canvas.width = entry.gw;
      entry.canvas.height = entry.gh;
      entry.ctx = entry.canvas.getContext("2d");
      entry.img = entry.ctx.createImageData(entry.gw, entry.gh);
      entry.rBuf = new Float32Array(count);
      entry.gBuf = new Float32Array(count);
      entry.bBuf = new Float32Array(count);
    } else {
      entry.rBuf.fill(0);
      entry.gBuf.fill(0);
      entry.bBuf.fill(0);
    }
    const { rBuf, gBuf, bBuf, reflectance } = entry;
    const bounceGain = reflectance * 1.4;
    for (const { entity, segments } of active) {
      const subMaps = entry.maps.get(entity);
      if (subMaps.length === 1) {
        const { direct, bounce } = subMaps[0];
        let rSum = 0,
          gSum = 0,
          bSum = 0;
        for (const { bri, rgb } of segments) {
          rSum += (rgb[0] / 255) * bri;
          gSum += (rgb[1] / 255) * bri;
          bSum += (rgb[2] / 255) * bri;
        }
        const inv = 1 / segments.length;
        const r = rSum * inv;
        const g = gSum * inv;
        const b = bSum * inv;
        for (let i = 0; i < count; i++) {
          const lum = direct[i] + bounce[i] * bounceGain;
          if (lum <= 0.001) continue;
          rBuf[i] += r * lum;
          gBuf[i] += g * lum;
          bBuf[i] += b * lum;
        }
      } else {
        for (let k = 0; k < subMaps.length; k++) {
          const { direct, bounce } = subMaps[k];
          const seg =
            segments[
              Math.min(
                segments.length - 1,
                Math.floor((k * segments.length) / subMaps.length),
              )
            ];
          const r = (seg.rgb[0] / 255) * seg.bri;
          const g = (seg.rgb[1] / 255) * seg.bri;
          const b = (seg.rgb[2] / 255) * seg.bri;
          for (let i = 0; i < count; i++) {
            const lum = direct[i] + bounce[i] * bounceGain;
            if (lum <= 0.001) continue;
            rBuf[i] += r * lum;
            gBuf[i] += g * lum;
            bBuf[i] += b * lum;
          }
        }
      }
    }
    const data = entry.img.data;
    for (let i = 0; i < count; i++) {
      const p = i * 4;
      const maxC = Math.max(rBuf[i], gBuf[i], bBuf[i]);
      if (maxC <= 0.002) {
        data[p + 3] = 0;
      } else {
        const mapped = 1 - Math.exp(-maxC * 1.15);
        data[p] = Math.round((rBuf[i] / maxC) * 255);
        data[p + 1] = Math.round((gBuf[i] / maxC) * 255);
        data[p + 2] = Math.round((bBuf[i] / maxC) * 255);
        data[p + 3] = Math.round(Math.min(1, mapped) * 255);
      }
    }
    entry.ctx.putImageData(entry.img, 0, 0);
    entry.dataUrl = entry.canvas.toDataURL();
    return entry.dataUrl;
  }

  lightFields(prefix = "") {
    return this.floor.rooms
      .filter((room) => !this.roomFocus || room.id === this.roomId)
      .map((room) => {
        const inner = this.roomUsesRadiosity(room)
          ? (() => {
              const rad = this.roomRadiosity(room);
              return `<image class="glow" data-radiosity="${room.id}" x="${rad.minX}" y="${rad.minY}" width="${rad.width}" height="${rad.height}" preserveAspectRatio="none" style="display:none"/>`;
            })()
          : expandPlacements(this.visiblePlacements)
              .map(([entity, point], i) =>
                entity.startsWith("light.") && point.room === room.id
                  ? `<radialGradient id="${prefix}glow-${i}"><stop offset="0"/><stop offset=".35" stop-opacity=".6"/><stop offset="1" stop-opacity="0"/></radialGradient><circle class="glow" data-glow="${entity}" cx="${point.x}" cy="${point.y}" r="65" fill="url(#${prefix}glow-${i})"/>`
                  : "",
              )
              .join("");
        return `<defs><clipPath id="${prefix}clip-${room.id}"><path d="${escapeXml(room.path)}"/></clipPath></defs><g class="light-field" clip-path="url(#${prefix}clip-${room.id})">${inner}</g>`;
      })
      .join("");
  }

  fixtureIcon(entity) {
    if (this.config.matics?.[entity]) {
      const state = this._hass.states[entity];
      const cleaning = state.state === "cleaning";
      const problem = this.maticFlag(entity, "problem");
      return `<svg viewBox="0 0 36 36" aria-hidden="true" style="width:34px;height:34px;color:var(--atlas-${problem ? "error" : cleaning ? "accent" : "fg"})"><g fill="none" stroke="currentColor" stroke-width="2">${cleaning ? '<circle cx="18" cy="18" r="16" stroke-dasharray="5 3"/>' : state.state === "docked" ? '<path d="M4 23v6h28v-6"/>' : ""}<rect x="7" y="10" width="22" height="16" rx="5" fill="var(--atlas-bg)"/><path d="M12 15h12"/></g>${problem ? '<text x="27" y="12" fill="currentColor" font-size="15" font-weight="bold">!</text>' : ""}</svg>`;
    }
    if (this.sprinklerZone(entity))
      return '<svg viewBox="0 0 40 34" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" aria-hidden="true"><g class="sprinkler-water"><path d="M20 22Q8 -4 2 16M20 22Q32 -4 38 16"/><path class="sprinkler-drops" d="M20 22Q8 -4 2 16M20 22Q32 -4 38 16"/></g><path d="M12 29H28M17 29V24H23V29M15 24H25"/></svg><time class="sprinkler-age"></time>';
    const icon =
      this.placements[entity].icon ||
      {
        lock: "mdi:lock-outline",
        cover: "mdi:garage",
        camera: "mdi:cctv",
        climate: "mdi:thermostat",
        media_player: "mdi:speaker",
        switch: "mdi:power-socket-us",
      }[entity.split(".")[0]];
    return FIXTURE_PATHS[icon]
      ? `<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" fill-rule="evenodd" d="${FIXTURE_PATHS[icon]}"/></svg>`
      : `<ha-icon icon="${escapeXml(icon)}" aria-hidden="true"></ha-icon>`;
  }

  fixtureButton(entity, choose, pointIndex = 0) {
    const button = document.createElement("button");
    button.className = "fixture";
    button.dataset.device = entity;
    button.dataset.pointIndex = String(pointIndex);
    button.innerHTML = this.fixtureIcon(entity);
    if (this.sprinklerZone(entity)) button.classList.add("sprinkler");
    const door = this.placements[entity].door;
    if (door && !choose) {
      button.classList.add("door", door);
      button.innerHTML =
        door === "front"
          ? '<svg viewBox="0 0 60 36" aria-hidden="true"><g class="door-structure"><path d="M0 28H60" stroke-width="5"/><path d="M4 28H29V32H4Z"/><path d="M56 28L39 7L36 10L53 31Z"/><path class="door-swing" d="M30 28A26 26 0 0 1 39 7"/></g></svg>'
          : '<svg aria-hidden="true"><g class="door-structure garage-panel"></g></svg>';
      button.innerHTML += '<span class="door-state" aria-hidden="true"></span>';
    }
    const activate = (event, adjust) => {
      event.stopPropagation();
      if (choose) choose(entity, adjust);
      else this.resolveFixture(event, entity, button, adjust);
    };
    let timer,
      origin,
      scrolling,
      suppressClick = false;
    const cancel = () => {
      clearTimeout(timer);
      origin = null;
      scrolling?.abort();
    };
    button.onpointerdown = (event) => {
      if (event.button !== 0) return;
      suppressClick = false;
      origin = [event.clientX, event.clientY];
      scrolling = new AbortController();
      window.addEventListener(
        "scroll",
        () => {
          suppressClick = true;
          cancel();
        },
        { capture: true, passive: true, signal: scrolling.signal },
      );
      timer = setTimeout(() => {
        suppressClick = true;
        cancel();
        if (button.isConnected) activate(event, true);
      }, 450);
    };
    button.onpointermove = (event) => {
      if (
        origin &&
        Math.hypot(event.clientX - origin[0], event.clientY - origin[1]) > 8
      ) {
        suppressClick = true;
        cancel();
      }
    };
    button.onpointerup = cancel;
    button.onpointerleave = cancel;
    button.onpointercancel = () => {
      suppressClick = true;
      cancel();
    };
    button.oncontextmenu = (event) => {
      event.preventDefault();
      cancel();
      suppressClick = true;
      activate(event, true);
    };
    button.onkeydown = (event) => {
      if (
        event.key === "ContextMenu" ||
        (event.shiftKey && event.key === "F10")
      ) {
        event.preventDefault();
        activate(event, true);
      }
    };
    button.onclick = (event) => {
      if (suppressClick && event.detail !== 0) {
        suppressClick = false;
        return;
      }
      activate(event, false);
    };
    return button;
  }

  activateFixture(entity, anchor, adjust) {
    if (this.config.matics?.[entity]) return this.openMatic(entity, anchor);
    if (this.sprinklerZone(entity)) {
      this.openSprinkler(entity, anchor);
      return;
    }
    const domain = entity.split(".")[0];
    const state = this._hass.states[entity]?.state;
    if (
      adjust ||
      !["light", "switch", "lock", "cover"].includes(domain) ||
      (domain === "lock" && this.placements[entity].door !== "front")
    ) {
      this.openDevice(entity, anchor);
    } else if (![undefined, "unknown", "unavailable"].includes(state)) {
      if (domain === "lock") {
        if (["locked", "unlocked"].includes(state))
          this.perform(domain, state === "locked" ? "unlock" : "lock", entity);
      } else
        this.perform(
          domain,
          "toggle",
          domain === "light" ? this.lightControl(entity) : entity,
        );
    }
  }

  resolveFixture(event, entity, anchor, adjust) {
    // Keyboard and assistive activation already identify one specific device.
    if (
      event instanceof KeyboardEvent ||
      (event.type === "click" && event.detail === 0)
    ) {
      this.activateFixture(entity, anchor, adjust);
      return;
    }
    const stage = anchor.closest(".room-stage, .floor-stage");
    const svg = stage.querySelector(".focus-map, .light-map");
    const point = new DOMPoint(event.clientX, event.clientY).matrixTransform(
      svg.getScreenCTM().inverse(),
    );
    const room = this.floor.rooms.find((room) =>
      svg.querySelector(`#clip-${room.id} path`)?.isPointInFill(point),
    );
    const candidates = [...stage.querySelectorAll("[data-device]")].filter(
      (button) => {
        return [button, button.querySelector(".door-state")]
          .filter(Boolean)
          .some((target) => {
            const rect = target.getBoundingClientRect();
            return (
              event.clientX >= rect.left &&
              event.clientX <= rect.right &&
              event.clientY >= rect.top &&
              event.clientY <= rect.bottom
            );
          });
      },
    );
    const sameDevice =
      candidates.length > 1 &&
      new Set(candidates.map((button) => button.dataset.device)).size === 1;
    const sameLightGroup =
      !adjust &&
      candidates.length > 1 &&
      candidates.every((button) =>
        button.dataset.device.startsWith("light."),
      ) &&
      new Set(
        candidates.map((button) => this.lightControl(button.dataset.device)),
      ).size === 1;
    if (candidates.length === 1 || sameDevice || sameLightGroup)
      this.activateFixture(candidates[0].dataset.device, candidates[0], adjust);
    else if (candidates.length > 1)
      this.openLocalZoom(candidates, anchor, adjust);
    else if (!adjust && room && this.hasDevices(room)) this.selectRoom(room.id);
  }

  openLocalZoom(candidates, anchor, adjust) {
    const entries = candidates.map((button) => {
      const base = this.placements[button.dataset.device];
      const idx = Number(button.dataset.pointIndex || 0);
      return [
        button.dataset.device,
        idx > 0 ? { ...base, ...base.extraPoints[idx - 1] } : base,
      ];
    });
    const rooms = this.rooms.filter((room) =>
      entries.some(([, point]) => point.room === room.id),
    );
    const multipleRooms = rooms.length > 1;
    const dialog = this.openDialog(
      multipleRooms ? "Choose a device" : rooms[0].name,
      anchor,
    );
    dialog.classList.add("local-zoom");
    dialog.querySelector("header").remove();
    const diameter = Math.min(300, innerWidth - 24, innerHeight - 24);
    dialog.style.width = `${diameter}px`;
    dialog.style.height = `${diameter}px`;
    const body = dialog.querySelector(".dialog-body");
    body.innerHTML = `<div class="zoom-stage"><div class="zoom-background" inert></div><svg class="light-map" aria-hidden="true">${this.lightFields("zoom-")}</svg><div class="fixture-layer"></div></div>`;
    const stage = body.querySelector(".zoom-stage");
    const size = stage.clientWidth;
    const xs = entries.map(([, p]) => p.x),
      ys = entries.map(([, p]) => p.y);
    const cx = (Math.min(...xs) + Math.max(...xs)) / 2,
      cy = (Math.min(...ys) + Math.max(...ys)) / 2;
    let separation = Infinity;
    for (let i = 0; i < entries.length; i++)
      for (let j = i + 1; j < entries.length; j++)
        separation = Math.min(
          separation,
          Math.max(Math.abs(xs[i] - xs[j]), Math.abs(ys[i] - ys[j])),
        );
    const radius = Math.max(
      ...entries.map(([, p]) => Math.hypot(p.x - cx, p.y - cy)),
    );
    const scale = Math.min(16, 80 / separation, (size / 2 - 64) / radius);
    const viewBox = `${cx - size / scale / 2} ${cy - size / scale / 2} ${size / scale} ${size / scale}`;
    const mapStage = anchor.closest(".room-stage, .floor-stage");
    const source = this.roomFocus
      ? mapStage.querySelector(".focus-map")
      : this.map.shadowRoot
          .querySelector("floorplan-element")
          .shadowRoot.querySelector("svg");
    const background = source.cloneNode(true);
    // Copy the rendered SVG styles so the lens matches Floorplan's stateful map,
    // including deck patterns, stairs and parked cars, without duplicating its renderer.
    const originals = [source, ...source.querySelectorAll("*")];
    const copies = [background, ...background.querySelectorAll("*")];
    originals.forEach((original, i) => {
      const style = getComputedStyle(original);
      for (const property of [
        "fill",
        "stroke",
        "stroke-width",
        "stroke-dasharray",
        "opacity",
        "display",
        "color",
        "font-family",
        "font-size",
        "text-anchor",
        "transform",
      ])
        copies[i].style.setProperty(property, style.getPropertyValue(property));
      copies[i].removeAttribute("tabindex");
    });
    background
      .querySelectorAll(".light-field")
      .forEach((field) => field.remove());
    background.setAttribute("viewBox", viewBox);
    background.setAttribute("aria-hidden", "true");
    background.style.width = "100%";
    background.style.height = "100%";
    stage
      .querySelector(".zoom-background")
      .attachShadow({ mode: "open" })
      .append(background);
    stage.querySelector(".light-map").setAttribute("viewBox", viewBox);
    const center = new DOMPoint(cx, cy).matrixTransform(
      mapStage.querySelector(".focus-map, .light-map").getScreenCTM(),
    );
    dialog.style.left = `${Math.max(12, Math.min(innerWidth - diameter - 12, center.x - diameter / 2))}px`;
    dialog.style.top = `${Math.max(12, Math.min(innerHeight - diameter - 12, center.y - diameter / 2))}px`;
    const separated = separation * scale >= 64;
    const layer = stage.querySelector(".fixture-layer");
    for (const [index, [entity, point]] of entries.entries()) {
      const original = candidates.find(
        (button) => button.dataset.device === entity,
      );
      const button = this.fixtureButton(entity, (selected, held) => {
        dialog.close();
        this.activateFixture(selected, original, adjust || held);
      });
      if (separated) {
        button.style.left = `${size / 2 + (point.x - cx) * scale}px`;
        button.style.top = `${size / 2 + (point.y - cy) * scale}px`;
      } else {
        const angle = (index * 2 * Math.PI) / entries.length;
        button.style.left = `${size / 2 + Math.cos(angle) * (size / 2 - 64)}px`;
        button.style.top = `${size / 2 + Math.sin(angle) * (size / 2 - 64)}px`;
        button.innerHTML += `<span>${escapeXml(this.deviceName(entity))}</span>`;
      }
      const roomName = multipleRooms
        ? rooms.find((room) => room.id === point.room).name
        : "";
      button.dataset.roomName = roomName;
      layer.append(button);
    }
    this.updateRoomDevices();
    if (this.keyboardNavigation)
      layer.querySelector("button").focus({ preventScroll: true });
  }

  positionFloorDevices() {
    const stage = this.shadowRoot.querySelector(".floor-stage");
    if (!stage || !this.isConnected) return;
    const rect = stage.getBoundingClientRect();
    if (!rect.width) return;
    const layer = stage.querySelector(".fixture-layer");
    const signature = `${rect.width}:${rect.height}`;
    if (layer.dataset.size === signature) return;
    layer.dataset.size = signature;
    if (!layer.childElementCount)
      layer.replaceChildren(
        ...expandPlacements(this.visiblePlacements).map(([entity, , idx]) =>
          this.fixtureButton(entity, false, idx),
        ),
        ...this.roomPowerButtons(),
      );
    this.positionDevices();
    this.updateRoomDevices();
  }

  roomPowerButtons() {
    return this.floor.rooms
      .filter(
        (room) =>
          room.lights?.length && (!this.roomFocus || room.id === this.roomId),
      )
      .map((room) => {
        const button = document.createElement("button");
        button.className = "room-power";
        button.dataset.powerRoom = room.id;
        button.innerHTML =
          '<svg viewBox="0 0 28 20" aria-hidden="true"><rect x="1" y="3" width="26" height="14" rx="7" fill="none" stroke="currentColor" stroke-width="1.5"/><circle class="switch-thumb" cy="10" r="4" fill="currentColor"/></svg>';
        button.onclick = (event) => {
          event.stopPropagation();
          this.toggleRoomLights(room);
        };
        return button;
      });
  }

  garageWidth(entity) {
    const state = this._hass.states[entity];
    const position =
      state?.state === "closed"
        ? 0
        : (state?.attributes.current_position ??
          (state?.state === "open" ? 100 : 0));
    return 6 + Math.max(0, Math.min(100, position)) * 0.94;
  }

  renderRoomMap() {
    this.map = null;
    const room = this.room;
    const devices = expandPlacements(this.roomPlacements);
    const wrap = this.shadowRoot.querySelector(".map-wrap");
    const outlines = this.floor.rooms
      .map(
        (r) =>
          `<path class="${r.id === room.id ? "room-outline" : "neighbor"}" d="${escapeXml(r.path)}"/>${r.partitions ? `<path class="partitions" d="${escapeXml(r.partitions)}"/>` : ""}`,
      )
      .join("");
    const openings = (this.floor.openings || [])
      .map(({ path }) => `<path class="opening" d="${escapeXml(path)}"/>`)
      .join("");
    wrap.innerHTML = `<header class="focus-heading"><button class="mode back-floor">← ${escapeXml(this.floor.name)}</button><h2>${escapeXml(room.name)}</h2></header><div class="room-stage"><svg class="focus-map" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="${escapeXml(room.name)} device locations">${outlines}${this.lightFields()}${openings}</svg><div class="fixture-layer"></div></div>`;
    wrap.querySelector(".back-floor").onclick = () => this.selectRoom(null);
    this.stageObserver?.disconnect();
    this.stageObserver = new ResizeObserver(() => this.positionDevices());
    this.stageObserver.observe(wrap.querySelector(".room-stage"));
    this.syncTopLayer();
    const svg = wrap.querySelector(".focus-map");
    const box = svg.querySelector(".room-outline").getBBox();
    this.roomMargin = Number(getComputedStyle(wrap).getPropertyValue("--room-margin")) || 24;
    const left = Math.min(box.x, ...devices.map(([, p]) => p.x)) - this.roomMargin;
    const top = Math.min(box.y, ...devices.map(([, p]) => p.y)) - this.roomMargin;
    const right =
      Math.max(box.x + box.width, ...devices.map(([, p]) => p.x)) + this.roomMargin;
    // A front door's lock badge hangs below the door, so the door keeps the stacked layout's 24 units under it.
    const bottom =
      Math.max(box.y + box.height, ...devices.map(([, p]) => p.y + (p.door === "front" ? Math.max(0, 24 - this.roomMargin) : 0))) + this.roomMargin;
    svg.setAttribute(
      "viewBox",
      `${left} ${top} ${right - left} ${bottom - top}`,
    );
    this.roomAspect = (bottom - top) / (right - left);
    this.syncRoomShape();
    wrap
      .querySelector(".fixture-layer")
      .replaceChildren(
        ...devices.map(([entity, , idx]) =>
          this.fixtureButton(entity, false, idx),
        ),
        ...this.roomPowerButtons(),
      );
    this.updateRoomDevices();
    this.positionDevices();
    this.renderSceneDocks();
  }

  positionDevices() {
    const stage = this.shadowRoot.querySelector(".room-stage, .floor-stage");
    if (!stage || !this.isConnected) return;
    const svg = stage.querySelector(".focus-map, .light-map");
    const rect = stage.getBoundingClientRect();
    const matrix = svg.getScreenCTM();
    if (!matrix || !rect.width) return;
    expandPlacements(this.visiblePlacements).forEach(([entity, point, idx]) => {
      const button = stage.querySelector(
        `[data-device="${entity}"][data-point-index="${idx}"]`,
      );
      if (!button) return;
      const anchor = new DOMPoint(point.x, point.y).matrixTransform(matrix);
      button.style.left = `${anchor.x - rect.left}px`;
      button.style.top = `${anchor.y - rect.top}px`;
      if (point.door) {
        const width =
          (point.door === "front" ? 34 : this.garageWidth(entity)) * matrix.a;
        const height = (point.door === "front" ? 20.4 : 132) * matrix.d;
        if (point.door === "garage")
          button.style.left = `${anchor.x - rect.left + width / 2}px`;
        button.style.width = `${Math.max(56, width)}px`;
        button.style.height = `${Math.max(56, height)}px`;
        button.querySelector("svg").style.width = `${width}px`;
        button.querySelector("svg").style.height = `${height}px`;
      }
    });
    for (const button of stage.querySelectorAll("[data-power-room]")) {
      const room = this.floor.rooms.find(
        (room) => room.id === button.dataset.powerRoom,
      );
      const [x, y] = room.power || [room.label[0], room.label[1] - 26];
      const anchor = new DOMPoint(x, y).matrixTransform(matrix);
      button.style.left = `${anchor.x - rect.left}px`;
      button.style.top = `${anchor.y - rect.top}px`;
    }
  }

  updateRoomDevices() {
    this.updateMaticControls();
    const stage = this.shadowRoot.querySelector(".room-stage, .floor-stage");
    if (!stage) return;
    this.visiblePlacements.forEach(([entity, point]) => {
      if (this.sprinklerZone(entity)) return;
      const domain = entity.split(".")[0];
      const state = this._hass.states[entity];
      const available =
        state && !["unavailable", "unknown"].includes(state.state);
      const active =
        available &&
        ["on", "playing", "open", "unlocked"].includes(state.state);
      const hvacAction =
        available && domain === "climate"
          ? this.thermostatAction(entity)
          : null;
      const color = !available
        ? "var(--atlas-error)"
        : domain === "light" && active
          ? state.attributes.rgb_color
            ? `rgb(${state.attributes.rgb_color.join(",")})`
            : point.fallbackColor
              ? `rgb(${point.fallbackColor.join(",")})`
              : "#d5d2ca"
          : domain === "climate"
            ? hvacAction === "heating"
              ? "var(--atlas-heat)"
              : hvacAction === "cooling"
                ? "var(--atlas-cool)"
                : "var(--atlas-muted)"
            : ["lock", "cover"].includes(domain)
              ? state.state === (domain === "lock" ? "locked" : "closed")
                ? "var(--atlas-secure)"
                : "var(--atlas-warning)"
              : active
                ? "var(--atlas-accent)"
                : "var(--atlas-muted)";
      let status = available ? state.state.replaceAll("_", " ") : "Unavailable";
      if (domain === "climate" && available && hvacAction)
        status = hvacAction.replaceAll("_", " ");
      if (
        domain === "light" &&
        active &&
        state.attributes.brightness !== undefined
      )
        status = `${Math.round((state.attributes.brightness / 255) * 100)}%`;
      const name = this.deviceName(entity);
      for (const button of this.shadowRoot.querySelectorAll(
        `[data-device="${entity}"]`,
      )) {
        if (["light", "switch"].includes(domain))
          button.setAttribute("aria-pressed", String(!!active));
        button.classList.toggle("unavailable", !available);
        button.classList.toggle("selected", entity === this.deviceId);
        const label = button.dataset.roomName
          ? `${name} · ${button.dataset.roomName}`
          : name;
        button.setAttribute("aria-label", `${label} · ${status}`);
        button.title = `${label} · ${status}${domain === "light" ? " · Hold for controls" : ""}`;
        button.style.setProperty("--fixture-color", color);
        const robotState =
          this.config.matics?.[entity] &&
          `${status}:${this.maticFlag(entity, "problem")}`;
        if (robotState && button.dataset.robotState !== robotState) {
          button.querySelector("svg").outerHTML = this.fixtureIcon(entity);
          button.dataset.robotState = robotState;
        }
        const panel = button.querySelector(".garage-panel");
        if (panel) {
          const width = this.garageWidth(entity);
          panel.parentElement.setAttribute("viewBox", `0 0 ${width} 132`);
          panel.setAttribute("transform", `translate(${width - 100} 0)`);
          panel.innerHTML =
            '<rect x="1" y="3" width="98" height="126" rx="1"/><path d="M25 3V129M50 3V129M75 3V129" opacity=".45"/>';
        }
        const indicator = button.querySelector(".door-state");
        if (indicator) {
          const path = !available
            ? "M12 4V14M12 18V20"
            : domain === "lock"
              ? `${state.state === "locked" ? "M7 11V8A5 5 0 0 1 17 8V11" : "M7 11V8A5 5 0 0 1 17 8"}M5 11H19V21H5ZM12 15V18`
              : state.state === "closed"
                ? "M4 5H20V21H4ZM4 10H20M4 15H20"
                : state.state === "open"
                  ? "M4 21V3H20V21M8 9L12 5L16 9"
                  : state.state === "opening"
                    ? "M5 15L12 8L19 15M5 9L12 2L19 9"
                    : state.state === "closing"
                      ? "M5 9L12 16L19 9M5 15L12 22L19 15"
                      : "M12 4V14M12 18V20";
          indicator.innerHTML = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="${path}"/></svg>`;
        }
      }
      for (const glow of this.shadowRoot.querySelectorAll(
        `[data-glow="${entity}"]`,
      )) {
        glow.style.opacity = active
          ? ((state.attributes.brightness ?? 255) / 255) *
            ((point.glowPercent ?? 100) / 100)
          : 0;
        glow.previousElementSibling
          .querySelectorAll("stop")
          .forEach((stop) => stop.setAttribute("stop-color", color));
      }
    });
    const radiosityImages = this.shadowRoot.querySelectorAll("[data-radiosity]");
    if (radiosityImages.length) {
      const rendered = new Map();
      for (const img of radiosityImages) {
        const roomId = img.dataset.radiosity;
        if (!rendered.has(roomId)) {
          const room = this.floor.rooms.find((r) => r.id === roomId);
          rendered.set(
            roomId,
            room ? this.renderRoomRadiosity(this.roomRadiosity(room)) : "",
          );
        }
        const dataUrl = rendered.get(roomId);
        if (dataUrl) {
          if (img.getAttribute("href") !== dataUrl)
            img.setAttribute("href", dataUrl);
          img.style.display = "";
        } else {
          img.removeAttribute("href");
          img.style.display = "none";
        }
      }
    }
    for (const button of stage.querySelectorAll("[data-power-room]")) {
      const room = this.floor.rooms.find(
        (room) => room.id === button.dataset.powerRoom,
      );
      const on = room.lights.some(
        (id) => this._hass.states[id]?.state === "on",
      );
      button.disabled = !room.lights.some((id) =>
        ["on", "off"].includes(this._hass.states[id]?.state),
      );
      button.setAttribute("aria-pressed", String(on));
      button.setAttribute(
        "aria-label",
        `${room.name}: turn ${on ? "off" : "on"} all lights`,
      );
      button.title = button.getAttribute("aria-label");
    }
    this.positionDevices();
    const doorDialog = this.shadowRoot.querySelector("[data-door][open]");
    if (doorDialog) {
      for (const card of doorDialog.cards) card.hass = this._hass;
      const state = this._hass.states[doorDialog.dataset.door]?.state;
      for (const button of doorDialog.querySelectorAll("[data-lock-action]"))
        button.disabled =
          !["locked", "unlocked"].includes(state) ||
          state === `${button.dataset.lockAction}ed`;
    }
    this.updateSprinklers();
    this.updateDeviceDialog();
  }

  sprinklerZone(marker) {
    const point = this.config?.irrigation?.markers[marker];
    return point && this.config.irrigation.zones[point.zone];
  }

  sprinklerInfo(marker) {
    const zone = this.sprinklerZone(marker);
    const states = this._hass.states;
    const running = states[zone.running]?.state;
    const status = states[zone.entity]?.state;
    const available =
      ["on", "off"].includes(running) &&
      status &&
      !["unknown", "unavailable"].includes(status);
    let run =
      states[this.config.irrigation.history]?.attributes.runs?.[zone.station];
    const latest = states[this.config.irrigation.lastRun];
    if (
      latest?.attributes.last_run_station === zone.station &&
      Number.isFinite(Date.parse(latest.state)) &&
      (!run || Date.parse(latest.state) > Date.parse(run.ended_at))
    )
      run = {
        ended_at: latest.state,
        duration_seconds: latest.attributes.last_run_duration,
      };
    return {
      zone,
      run,
      available,
      active: available && running === "on",
      status,
    };
  }

  updateSprinklers() {
    if (!this._hass || !this.config?.irrigation) return;
    for (const marker of Object.keys(this.config.irrigation.markers)) {
      const { run, available, active, status } = this.sprinklerInfo(marker);
      const age = run
        ? Math.max(
            0,
            Math.floor((Date.now() - Date.parse(run.ended_at)) / 60000),
          )
        : null;
      const elapsed =
        age === null
          ? "No run recorded"
          : age === 0
            ? "Just stopped"
            : age < 60
              ? `${age}m ago`
              : age < 1440
                ? `${Math.floor(age / 60)}h ago`
                : `${Math.floor(age / 1440)}d ago`;
      for (const button of this.shadowRoot.querySelectorAll(
        `[data-device="${marker}"]`,
      )) {
        button.classList.toggle("running", !!active);
        button.classList.toggle("unavailable", !available);
        const label = `${this.deviceName(marker)} · ${available ? (active ? "Running" : status) : "Unavailable"} · ${elapsed}`;
        button.setAttribute("aria-label", label);
        button.title = label;
        const time = button.querySelector(".sprinkler-age");
        time.textContent = available ? elapsed : "Offline";
        if (run) time.dateTime = run.ended_at;
      }
    }
    const dialog = this.shadowRoot.querySelector("[data-sprinkler][open]");
    if (!dialog) return;
    const { zone, run, available, active, status } = this.sprinklerInfo(
      dialog.dataset.sprinkler,
    );
    const indicator = dialog.querySelector("[data-run-status]");
    indicator.classList.toggle("running", !!active);
    indicator.textContent = available
      ? active
        ? "Watering"
        : status.replaceAll("_", " ")
      : "Offline";
    const completed = dialog.querySelector("[data-run-completed]");
    completed.textContent = run
      ? new Date(run.ended_at).toLocaleString(this._hass.locale.language, {
          month: "short",
          day: "numeric",
          hour: "numeric",
          minute: "2-digit",
          timeZone: this._hass.config.time_zone,
        })
      : "Not recorded";
    if (run) {
      completed.dateTime = run.ended_at;
      completed.title = new Date(run.ended_at).toLocaleString(
        this._hass.locale.language,
        { timeZone: this._hass.config.time_zone },
      );
    }
    const seconds = run?.duration_seconds;
    dialog.querySelector("[data-run-duration]").textContent = Number.isFinite(
      seconds,
    )
      ? `${Math.floor(seconds / 60)}m ${seconds % 60}s`
      : "Unknown";
    const history = this._hass.states[this.config.irrigation.history];
    dialog.querySelector("[data-log-warning]").hidden =
      !!history?.attributes.log_available &&
      Date.now() - Date.parse(history.state) < 180000;
    const queued = status === "waiting";
    const enabled = this._hass.states[zone.enabled]?.state === "on";
    const controllerEnabled =
      this._hass.states[this.config.irrigation.controller]?.state === "on";
    dialog.querySelector("[data-sprinkler-run]").hidden = active || queued;
    dialog.querySelector("[data-sprinkler-stop]").hidden = !active && !queued;
    dialog.querySelector("label").hidden = active || queued;
    dialog.querySelector("input").disabled =
      !available || active || queued || dialog.dataset.pending === "true";
    dialog.querySelector("[data-sprinkler-run]").disabled =
      !available ||
      active ||
      queued ||
      !enabled ||
      !controllerEnabled ||
      dialog.dataset.pending === "true";
    dialog.querySelector("[data-sprinkler-stop]").disabled =
      !available || dialog.dataset.pending === "true";
    dialog.querySelector("[data-sprinkler-run]").textContent =
      dialog.dataset.pending === "true"
        ? "Sending…"
        : active
          ? "Running"
          : queued
            ? "Queued"
            : !available
              ? "Offline"
              : !controllerEnabled
                ? "Controller disabled"
                : !enabled
                  ? "Zone disabled"
                  : "Run";
  }

  updateMaticControls() {
    const missing = this.shadowRoot.querySelector(".matic-missing");
    const id = Object.keys(this.config?.matics || {}).find(
      (id) =>
        this.config.matics[id].floor === this.floorId &&
        !this.maticPoint(id, this._hass),
    );
    if (missing) {
      missing.hidden = !id || this.controlRoom;
      if (id && this._hass) {
        missing.textContent = `${this.deviceName(id)} · ${this._hass?.states[id]?.state || "unavailable"} · Location unknown`;
        missing.onclick = () => this.openMatic(id, missing);
      }
    }
    const dialog = this.shadowRoot.querySelector("[data-matic][open]");
    if (!dialog) return;
    const entity = dialog.dataset.matic,
      key = entity.split(".")[1],
      states = this._hass.states;
    const state = states[entity],
      point = this.maticPoint(entity, this._hass);
    const room = this.rooms.find((r) => r.id === point?.[0]);
    const status = state ? this._hass.formatEntityState(state) : "Unavailable";
    const refill = {
      heading_to_sink: " · Heading to the sink",
      waiting_for_refill: " · Waiting for a refill",
    }[state?.attributes.water_refill];
    const trip =
      state?.attributes.going_to === "sink"
        ? " · Heading to the sink"
        : state?.attributes.going_to
          ? " · On its way"
          : "";
    const problem = this.maticFlag(entity, "problem");
    dialog.querySelector("[data-status]").textContent =
      `${status} · ${room?.name || "Location unknown"}${refill || trip}${problem ? " · Needs attention" : ""}`;
    const battery = states[`sensor.${key}_battery`]?.state;
    dialog.querySelector("small").textContent =
      battery && !["unknown", "unavailable"].includes(battery)
        ? `Battery ${battery}%`
        : "Battery unknown";
    const active = ["cleaning", "paused", "returning"].includes(state?.state);
    const start = dialog.querySelector("[data-start]"),
      end = dialog.querySelector("[data-stop]"),
      sink = dialog.querySelector("[data-sink]");
    const toDock = this.maticSendsToDock(state);
    start.hidden = active;
    start.disabled =
      dialog.pending ||
      state?.state !== "docked" ||
      problem ||
      this.maticFlag(entity, "low_charge") ||
      !!state.attributes.recharge_and_resume;
    end.hidden = !active && !toDock;
    end.disabled = end.hidden || dialog.pending;
    end.textContent = toDock ? "Send to dock" : "Stop clean & dock";
    sink.disabled =
      dialog.pending ||
      !["docked", "idle"].includes(state?.state) ||
      !!state.attributes.recharge_and_resume;
  }

  maticSendsToDock(state) {
    return state?.state === "idle" || !!state?.attributes.going_to;
  }

  openMatic(entity, anchor) {
    const dialog = this.openDialog(this.deviceName(entity), anchor);
    dialog.dataset.matic = entity;
    dialog.querySelector(".dialog-body").innerHTML =
      '<b data-status></b><small></small><button class="scene" data-start>Start clean</button><button class="scene" data-stop>Stop clean &amp; dock</button><button class="scene" data-sink>Summon to sink</button>';
    for (const [selector, command] of [
      [
        "[data-start]",
        () => [
          "matic_robot",
          "run_selected_plan",
          { entity_id: entity, run_behavior: "intelligent" },
        ],
      ],
      [
        "[data-stop]",
        () =>
          this.maticSendsToDock(this._hass.states[entity])
            ? ["vacuum", "return_to_base", { entity_id: entity }]
            : [
                "matic_robot",
                "stop_intelligent_cleaning",
                { entity_id: entity, include_unmanaged: true },
              ],
      ],
      [
        "[data-sink]",
        () => [
          "vacuum",
          "send_command",
          { entity_id: entity, command: "sink_summon" },
        ],
      ],
    ]) {
      const button = dialog.querySelector(selector);
      button.onclick = async () => {
        this.updateMaticControls();
        if (button.disabled || button.hidden) return;
        dialog.pending = true;
        this.updateMaticControls();
        try {
          await this._hass.callService(...command());
          dialog.close();
        } catch (error) {
          dialog.querySelector(".error").textContent =
            error.message || String(error);
          dialog.pending = false;
          this.updateMaticControls();
        }
      };
    }
    this.updateMaticControls();
    if (!this.mobile && anchor)
      dialog.style.top = `${Math.max(12, Math.min(innerHeight - dialog.offsetHeight - 12, anchor.getBoundingClientRect().top))}px`;
  }

  openSprinkler(marker, anchor) {
    const zone = this.sprinklerZone(marker);
    const linked = Object.values(this.config.irrigation.markers).filter(
      (point) => point.zone === this.placements[marker].zone,
    );
    const title =
      linked.length > 1
        ? linked.map((point) => point.name).join(" + ")
        : this.deviceName(marker);
    const dialog = this.openDialog(title, anchor);
    dialog.dataset.sprinkler = marker;
    dialog.querySelector(".dialog-body").innerHTML =
      '<p class="sprinkler-state" data-run-status></p><button class="scene" data-sprinkler-run title="Manual runs bypass rain and weather protection.">Run</button><button class="scene" data-sprinkler-stop>Stop</button><label title="The controller stops watering even if this page closes.">Auto-stop <output>15 min</output><input aria-label="Manual run duration" type="range" min="1" max="15" step="1" value="15"></label><dl class="sprinkler-history"><dt>Last stopped<span data-log-warning role="img" aria-label="History offline; showing the last known completion" title="History offline; showing the last known completion"><svg width="12" height="12" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-linecap="round" aria-hidden="true"><path d="M8 2L15 14H1ZM8 6V9"/><circle cx="8" cy="11.5" r=".6" fill="currentColor"/></svg></span></dt><dd><time data-run-completed></time></dd><dt>Runtime</dt><dd data-run-duration></dd></dl>';
    const duration = dialog.querySelector("input");
    duration.oninput = () => {
      dialog.querySelector("output").textContent = `${duration.value} min`;
    };
    const command = async (run) => {
      const minutes = Number(duration.value);
      if (
        dialog.dataset.pending === "true" ||
        (run && (!Number.isInteger(minutes) || minutes < 1 || minutes > 15))
      )
        return;
      dialog.dataset.pending = "true";
      this.updateSprinklers();
      await this.perform(
        "opensprinkler",
        run ? "run_station" : "stop",
        zone.entity,
        run ? { run_seconds: minutes * 60, queue_option: "append" } : {},
      );
      dialog.dataset.pending = "false";
      this.updateSprinklers();
    };
    dialog.querySelector("[data-sprinkler-run]").onclick = () => command(true);
    dialog.querySelector("[data-sprinkler-stop]").onclick = () =>
      command(false);
    this.updateSprinklers();
    if (!this.mobile && anchor)
      dialog.style.top = `${Math.max(12, Math.min(innerHeight - dialog.offsetHeight - 12, anchor.getBoundingClientRect().top))}px`;
  }

  openDialog(title, anchor) {
    this.shadowRoot.querySelector(".atlas-dialog[open]")?.close();
    const dialog = document.createElement("dialog");
    dialog.className = "atlas-dialog";
    dialog.tabIndex = -1;
    dialog.setAttribute("aria-label", title);
    dialog.innerHTML = `<header><h2>${escapeXml(title)}</h2><button class="close" aria-label="Close controls">×</button></header><div class="dialog-body"></div><p class="error" role="alert"></p>`;
    this.shadowRoot.append(dialog);
    dialog.querySelector(".close").onclick = () => dialog.close();
    let outside = false;
    dialog.onpointerdown = (e) => {
      outside = e.target === dialog;
    };
    dialog.onclick = (e) => {
      if (outside && e.target === dialog) dialog.close();
    };
    dialog.onkeydown = (e) => e.stopPropagation();
    dialog.onclose = () => {
      dialog.remove();
      if (
        this.deviceId === dialog.dataset.light ||
        this.deviceId === dialog.dataset.thermostat
      )
        this.deviceId = null;
      this.updateRoomDevices();
      if (anchor?.isConnected && !this.shadowRoot.querySelector("dialog[open]"))
        anchor.focus({ preventScroll: true });
      else if (
        dialog.dataset.matic &&
        !this.shadowRoot.querySelector("dialog[open]")
      )
        (
          this.shadowRoot.querySelector(
            `[data-device="${dialog.dataset.matic}"]`,
          ) ||
          this.shadowRoot.querySelector(".matic-missing:not([hidden])") ||
          this.shadowRoot.querySelector('[data-floor][aria-current="true"]')
        )?.focus({ preventScroll: true });
    };
    dialog.showModal();
    if (!this.keyboardNavigation) dialog.focus({ preventScroll: true });
    this.positionDialog(dialog, anchor);
    return dialog;
  }

  positionDialog(dialog, anchor) {
    if (this.mobile || !anchor) return;
    const rect = anchor.getBoundingClientRect();
    dialog.style.margin = "0";
    dialog.style.left = `${Math.max(12, Math.min(innerWidth - dialog.offsetWidth - 12, rect.right + 12))}px`;
    dialog.style.top = `${Math.max(12, Math.min(innerHeight - dialog.offsetHeight - 12, rect.top))}px`;
  }

  openThermostat(entity, anchor) {
    const index = this.config.thermostats.findIndex(
      (zone) => zone.entity === entity,
    );
    if (index === -1) return false;
    if (
      this.deviceId === entity &&
      this.shadowRoot.querySelector(".atlas-dialog[data-thermostat]")
    )
      return true;
    const zone = this.config.thermostats[index];
    const dialog = this.openDialog(zone.name, anchor);
    this.deviceId = entity;
    dialog.classList.add("thermostat-dialog", "zone");
    dialog.dataset.zone = String(index);
    dialog.dataset.thermostat = entity;
    const close = dialog.querySelector("header .close");
    close.insertAdjacentHTML(
      "beforebegin",
      `<span class="action"></span><select class="hvac-mode" aria-label="${escapeXml(zone.name)} mode"></select>`,
    );
    const body = dialog.querySelector(".dialog-body");
    body.innerHTML = `${this.thermostatBodyMarkup(zone)}<button class="mode more-info">More controls</button>`;
    body.querySelector(".more-info").onclick = () => {
      dialog.close();
      this.moreInfo(entity);
    };
    this.wireThermostat(dialog, zone);
    this.updateThermostats();
    this.updateRoomDevices();
    this.positionDialog(dialog, anchor);
    return true;
  }

  moreInfo(entity) {
    this.dispatchEvent(
      new CustomEvent("hass-more-info", {
        detail: { entityId: entity },
        bubbles: true,
        composed: true,
      }),
    );
  }

  openDevice(entity, anchor) {
    const room = this.rooms.find(
      (room) => room.entity === entity && room.doorbell,
    );
    if (room) {
      const dialog = this.openDialog(this.deviceName(entity), anchor);
      dialog.dataset.door = entity;
      dialog.cards = [];
      const body = dialog.querySelector(".dialog-body");
      for (const config of [
        {
          type: "picture-entity",
          entity: room.doorbell.camera,
          camera_view: "live",
          show_name: false,
          show_state: false,
        },
        {
          type: "tile",
          entity,
          tap_action: { action: "more-info" },
          icon_tap_action: { action: "more-info" },
        },
      ]) {
        const card = this.helpers.createCardElement(config);
        card.hass = this._hass;
        dialog.cards.push(card);
        body.append(card);
      }
      const actions = document.createElement("div");
      actions.className = "lock-actions";
      for (const action of ["lock", "unlock"]) {
        const button = document.createElement("button");
        button.className = "lock-action secondary";
        button.dataset.lockAction = action;
        button.textContent = action === "lock" ? "Lock" : "Unlock";
        button.onclick = () => this.perform("lock", action, entity);
        actions.append(button);
      }
      body.append(actions);
      this.updateRoomDevices();
      if (!this.mobile && anchor)
        dialog.style.top = `${Math.max(12, Math.min(innerHeight - dialog.offsetHeight - 12, anchor.getBoundingClientRect().top))}px`;
      return;
    }
    if (this.openThermostat(entity, anchor)) return;
    if (!entity.startsWith("light.")) {
      this.moreInfo(entity);
      return;
    }
    if (
      this.deviceId === entity &&
      this.shadowRoot.querySelector(".atlas-dialog")
    )
      return;
    const dialog = this.openDialog(this.deviceName(entity), anchor);
    this.deviceId = entity;
    dialog.dataset.light = entity;
    const body = dialog.querySelector(".dialog-body");
    const attrs = this._hass.states[entity]?.attributes || {};
    const modes = attrs.supported_color_modes || [];
    body.innerHTML = `<button class="scene light-power"></button>`;
    if (modes.some((mode) => !["onoff", "unknown"].includes(mode)))
      body.innerHTML +=
        '<label>Brightness <output></output><input aria-label="Brightness" type="range" min="0" max="100" data-light-value="brightness"></label>';
    if (
      modes.some((mode) => ["hs", "xy", "rgb", "rgbw", "rgbww"].includes(mode))
    )
      body.innerHTML +=
        '<ha-hs-color-picker aria-label="Light color"></ha-hs-color-picker><p class="muted wheel-loading">Loading color wheel… More controls also opens Home Assistant’s picker.</p>';
    if (
      modes.includes("color_temp") &&
      attrs.min_color_temp_kelvin &&
      attrs.max_color_temp_kelvin
    )
      body.innerHTML += `<label class="white-control">White light<input aria-label="White temperature" type="range" min="${attrs.min_color_temp_kelvin}" max="${attrs.max_color_temp_kelvin}" step="1" data-light-value="color_temp_kelvin"><span><span>Warm</span><span>Cool</span></span></label>`;
    body.innerHTML += '<button class="mode more-info">More controls</button>';
    const wheel = body.querySelector("ha-hs-color-picker");
    if (wheel) {
      wheel.addEventListener("cursor-moved", (event) => {
        wheel.dataset.dragging = String(event.detail.value !== undefined);
      });
      wheel.addEventListener("value-changed", (event) => {
        const [hue, saturation] = event.detail.value;
        this.perform("light", "turn_on", entity, {
          hs_color: [hue, saturation * 100],
        });
      });
    }
    body.querySelector(".light-power").onclick = () =>
      this.perform("light", "toggle", entity);
    body.querySelector(".more-info").onclick = () => {
      dialog.close();
      this.moreInfo(entity);
    };
    for (const input of body.querySelectorAll("input")) {
      input.oninput = () => {
        if (input.dataset.lightValue === "brightness")
          body.querySelector("output").textContent = `${input.value}%`;
      };
      input.onchange = () => {
        const key = input.dataset.lightValue;
        const value =
          key === "brightness"
            ? Math.round((Number(input.value) * 255) / 100)
            : Number(input.value);
        this.perform("light", "turn_on", entity, { [key]: value });
      };
    }
    this.updateRoomDevices();
    if (!this.mobile && anchor)
      dialog.style.top = `${Math.max(12, Math.min(innerHeight - dialog.offsetHeight - 12, anchor.getBoundingClientRect().top))}px`;
  }

  updateDeviceDialog() {
    const dialog = this.shadowRoot.querySelector("[data-light]");
    if (!dialog) return;
    const state = this._hass.states[dialog.dataset.light];
    const available =
      state && !["unknown", "unavailable"].includes(state.state);
    const power = dialog.querySelector(".light-power");
    power.disabled = !available;
    power.textContent = available
      ? state.state === "on"
        ? "Turn off"
        : "Turn on"
      : "Unavailable";
    const wheel = dialog.querySelector("ha-hs-color-picker");
    if (wheel) {
      wheel.disabled = !available;
      if (available && wheel.dataset.dragging !== "true") {
        const [hue, saturation] = state.attributes.hs_color || [0, 0];
        wheel.value = [hue, saturation / 100];
      }
    }
    for (const input of dialog.querySelectorAll("input")) {
      input.disabled = !available;
      if (!available || this.shadowRoot.activeElement === input) continue;
      const key = input.dataset.lightValue;
      if (key === "brightness") {
        input.value =
          state.state === "off"
            ? 0
            : Math.round(((state.attributes.brightness ?? 255) * 100) / 255);
        dialog.querySelector("output").textContent = `${input.value}%`;
      } else if (state.attributes[key] != null)
        input.value = state.attributes[key];
    }
  }

  updateList() {
    const list = this.shadowRoot.querySelector(".room-list");
    if (!list || !this.listMode) return;
    if (list.dataset.floor !== this.floorId) {
      list.replaceChildren(
        ...this.floor.rooms.map((room) => {
          const button = document.createElement("button");
          button.className = "room-row";
          button.dataset.id = room.id;
          button.disabled = !this.hasDevices(room);
          button.innerHTML = `<span>${escapeXml(room.name)}<small></small></span>`;
          button.addEventListener("click", () => this.selectRoom(room.id));
          return button;
        }),
      );
      list.dataset.floor = this.floorId;
    }
    for (const button of list.children) {
      const room = this.floor.rooms.find(
        (room) => room.id === button.dataset.id,
      );
      button.disabled = !this.hasDevices(room);
      button.setAttribute("aria-pressed", String(this.roomId === room.id));
      button.querySelector("small").textContent = this.summary(room);
    }
  }

  updateSummary() {
    const target = this.shadowRoot.querySelector(".status");
    if (target && this.room) target.textContent = this.summary(this.room);
  }

  renderLamps() {
    this.lampCards = [];
    const tiles = this.lamps.map(({ entity, name, sceneArea }) => {
      const card = this.helpers.createCardElement({
        type: "tile",
        entity,
        name,
        color: "amber",
        tap_action: { action: "toggle" },
        icon_tap_action: { action: "toggle" },
        hold_action: { action: "more-info" },
        icon_hold_action: { action: "more-info" },
        features: [{ type: "light-brightness" }],
      });
      card.hass = this._hass;
      this.lampCards.push(card);
      const lamp = document.createElement("div");
      lamp.append(card);
      lamp.className = "lamp";
      if (sceneArea) {
        const scenes = document.createElement("section");
        scenes.className = "lamp-scenes";
        scenes.dataset.area = sceneArea;
        lamp.append(scenes);
      }
      return lamp;
    });
    this.shadowRoot.querySelector(".lamp-tiles")?.replaceChildren(...tiles);
    this.updateScenes();
  }

  renderDetails() {
    const host = this.shadowRoot.querySelector(".detail-host");
    const room = this.room;
    this.cards = [];
    this.controlStyle = getComputedStyle(host).getPropertyValue("--controls").trim();
    host.replaceChildren();
    host.classList.remove("more");
    if (!room) return;
    const details = document.createElement("section");
    details.className = "details";
    details.setAttribute("aria-label", "Room controls");
    host.append(details);
    details.innerHTML = '<div class="detail-body"></div>';
    details.onkeydown = (e) => e.stopPropagation();
    const body = details.querySelector(".detail-body");
    const hint = () => host.classList.toggle("more", host.scrollHeight - host.scrollTop - host.clientHeight > 6);
    host.onscroll = hint;
    this.detailObserver?.disconnect();
    this.detailObserver = new ResizeObserver(hint);
    this.detailObserver.observe(host);
    this.detailObserver.observe(body);
    const add = (config, target = body) => {
      const card = this.helpers.createCardElement(config);
      card.hass = this._hass;
      this.cards.push(card);
      target.append(card);
    };
    if (room.doorbell)
      add({
        type: "picture-entity",
        entity: room.doorbell.camera,
        camera_view: "live",
        show_name: false,
        show_state: false,
      });
    if (room.lights) {
      const controls = [
        ...(room.group ? [{ entity: room.group, name: "Room lighting" }] : []),
        ...(room.controls ||
          room.lights.map((entity) => ({
            entity,
            name: this.deviceName(entity),
          }))),
      ];
      controls.forEach(({ entity, name }) =>
        add({
          type: "tile",
          entity,
          name,
          color: "amber",
          tap_action: { action: "toggle" },
          icon_tap_action: { action: "toggle" },
          hold_action: { action: "more-info" },
          icon_hold_action: { action: "more-info" },
          features: [{ type: "light-brightness" }],
          ...(this.controlStyle === "inline" ? { features_position: "inline" } : {}),
        }),
      );
    }
    if (room.entity?.startsWith("lock.")) {
      add({
        type: "tile",
        entity: room.entity,
        tap_action: { action: "more-info" },
        icon_tap_action: { action: "more-info" },
      });
      const actions = document.createElement("div");
      actions.className = "lock-actions";
      for (const action of ["lock", "unlock"]) {
        const button = document.createElement("button");
        button.className = `lock-action ${action === "lock" ? "secondary" : ""}`;
        button.dataset.lockAction = action;
        button.textContent = action === "lock" ? "Lock" : "Unlock";
        button.addEventListener("click", () =>
          this.perform("lock", action, room.entity),
        );
        actions.append(button);
      }
      body.append(actions);
      this.updateLockButtons();
    } else if (room.entity?.startsWith("cover.")) {
      // The frontend's "toggle" action closes a moving door; cover.toggle stops it.
      const toggle = {
        action: "perform-action",
        perform_action: "cover.toggle",
        target: { entity_id: room.entity },
      };
      add({
        type: "tile",
        entity: room.entity,
        name: "Garage Door",
        tap_action: toggle,
        icon_tap_action: toggle,
        hold_action: { action: "more-info" },
        icon_hold_action: { action: "more-info" },
      });
    } else if (
      !room.lights &&
      !room.entity &&
      !room.appliances &&
      !this.roomFocus
    ) {
      const text = document.createElement("p");
      text.className = "muted";
      text.textContent = room.note || "No connected devices in this room yet.";
      body.append(text);
    }
    if (room.entity?.startsWith("media_player."))
      add({
        type: "tile",
        entity: room.entity,
        name: room.mapNote,
        tap_action: { action: "more-info" },
        icon_tap_action: { action: "more-info" },
        features:
          this.controlStyle === "inline"
            ? [{ type: "media-player-playback" }]
            : [
                { type: "media-player-playback" },
                { type: "media-player-volume-slider" },
              ],
        ...(this.controlStyle === "inline" ? { features_position: "inline" } : {}),
      });
    for (const { entity, name } of room.appliances || [])
      add({
        type: "tile",
        entity,
        name,
        tap_action: { action: "toggle" },
        icon_tap_action: { action: "toggle" },
        hold_action: { action: "more-info" },
        icon_hold_action: { action: "more-info" },
      });
    if (!this.roomFocus && (room.scenes || room.hueScenes)) {
      const scenes = document.createElement("section");
      scenes.className = "hue-scenes";
      body.append(scenes);
      this.updateScenes();
    }
    const error = document.createElement("p");
    error.className = "error";
    error.setAttribute("role", "alert");
    body.append(error);
    this.syncRoomShape();
    // The controls now hold their final height, so the room is placed against it here, without waiting a frame for the stage observer.
    this.positionDevices();
  }

  // The layout decides, on .layout, when a focused room's controls stand beside it instead of under it: the room is drawn more
  // than --tall-room times as tall as wide, or more than --square-room with more controls than the dock under it holds (--dock-holds).
  syncRoomShape() {
    const layout = this.shadowRoot.querySelector(".layout");
    if (!layout) return;
    const style = getComputedStyle(layout);
    const tall = Number(style.getPropertyValue("--tall-room"));
    const holds = Number(style.getPropertyValue("--dock-holds"));
    const crowded =
      Boolean(holds) &&
      this.roomAspect > Number(style.getPropertyValue("--square-room")) &&
      this.shadowRoot.querySelectorAll(".detail-body > :not(.error)").length > holds;
    layout.classList.toggle("tall-room", Boolean(tall) && (this.roomAspect > tall || crowded));
  }

  renderSceneDocks() {
    const wrap = this.shadowRoot.querySelector(".map-wrap");
    if (!wrap || !this._hass) return;
    wrap.querySelectorAll(".scene-dock").forEach((dock) => dock.remove());
    if (!this.roomFocus || !(this.room.scenes || this.room.hueScenes)) return;
    const dock = document.createElement("section");
    dock.className = "scene-dock";
    dock.setAttribute("aria-label", `${this.room.name} scenes`);
    dock.dataset.sceneRoom = this.roomId;
    wrap.append(dock);
    this.updateScenes();
  }

  roomScenes(room) {
    return room.scenes
      ? room.scenes.map(({ entity, name, activeWhen }) => {
          const state = this._hass.states[entity]?.state;
          return {
            entity,
            name,
            activeWhen,
            unavailable:
              !state ||
              state === "unavailable" ||
              (state === "unknown" && !entity.startsWith("scene.")),
          };
        })
      : room.hueScenes
        ? this.hueScenes(room.id)
        : [];
  }

  sceneActive({ entity, activeWhen, unavailable }) {
    if (unavailable) return false;
    const { states, entities } = this._hass;
    const scene = activeWhen ? activeWhen.scene : entity;
    if (scene) {
      const name = states[scene]?.attributes.name;
      const selector = this.hueSelectors.get(entities?.[scene]?.device_id);
      if (
        !name ||
        states[scene].state === "unavailable" ||
        states[selector]?.state !== name
      )
        return false;
    }
    if (!activeWhen) return true;
    const lights = activeWhen.group
      ? states[activeWhen.group]?.attributes.entity_id
      : activeWhen.lights;
    return (
      !!lights?.length &&
      lights.every((id) => {
        const light = states[id];
        if (light?.state !== activeWhen.state) return false;
        if (!activeWhen.colorTempKelvin) return true;
        const attrs = light.attributes;
        // Hue reports the nearest whole mirek: a 2700 K request returns 2702 K.
        return (
          attrs.brightness === activeWhen.brightness &&
          attrs.color_mode === "color_temp" &&
          Math.round(1e6 / attrs.color_temp_kelvin) ===
            Math.round(1e6 / activeWhen.colorTempKelvin)
        );
      })
    );
  }

  updateScenes() {
    if (!this.hueSelectors || this.sceneRegistry !== this._hass.entities) {
      this.sceneRegistry = this._hass.entities;
      this.hueSelectors = new Map();
      for (const entry of Object.values(this.sceneRegistry || {})) {
        if (
          entry.platform === "hue" &&
          entry.device_id &&
          /^select\..+_scene$/.test(entry.entity_id)
        )
          this.hueSelectors.set(entry.device_id, entry.entity_id);
      }
    }
    for (const container of this.shadowRoot.querySelectorAll(
      "[data-scene-room]",
    )) {
      const room = this.rooms.find((r) => r.id === container.dataset.sceneRoom);
      this.fillScenes(container, "", this.roomScenes(room), "");
    }
    for (const container of this.shadowRoot.querySelectorAll(".lamp-scenes"))
      this.fillScenes(
        container,
        "Hue scenes",
        this.hueScenes(container.dataset.area),
        "No Hue scenes for this lamp.",
      );
    const container = this.shadowRoot.querySelector(".hue-scenes");
    if (!container || !this.room) return;
    this.fillScenes(
      container,
      this.room.scenes ? "Scenes" : "Hue scenes",
      this.roomScenes(this.room),
      "No Hue scenes in this room.",
    );
  }

  fillScenes(container, label, scenes, empty) {
    const compact = container.classList.contains("scene-dock");
    const visible = compact ? scenes.slice(0, 3) : scenes;
    const signature = JSON.stringify(scenes);
    if (container.dataset.scenes === signature) {
      container
        .querySelectorAll(".scene[aria-pressed]")
        .forEach((button, i) => {
          button.setAttribute("aria-pressed", this.sceneActive(visible[i]));
        });
      return;
    }
    container.dataset.scenes = signature;
    container.innerHTML = `${label ? `<p class="section-label">${label}</p>` : ""}<div class="scenes"></div>`;
    for (const scene of visible) {
      const button = document.createElement("button");
      button.className = "scene";
      button.textContent = scene.name;
      button.setAttribute("aria-pressed", this.sceneActive(scene));
      button.disabled = scene.unavailable;
      button.addEventListener("click", async () => {
        button.disabled = true;
        button.setAttribute("aria-busy", "true");
        await this.activateScene(scene.entity);
        button.removeAttribute("aria-busy");
        button.disabled = scene.unavailable;
      });
      container.querySelector(".scenes").append(button);
    }
    if (compact && scenes.length > 3) {
      const more = document.createElement("button");
      more.className = "scene";
      more.textContent = "⋯";
      more.setAttribute("aria-label", "More scenes");
      more.onclick = () => {
        const room = this.rooms.find(
          (r) => r.id === container.dataset.sceneRoom,
        );
        const dialog = this.openDialog(`${room.name} scenes`, more);
        dialog.querySelector(".dialog-body").dataset.sceneRoom = room.id;
        this.updateScenes();
      };
      container.querySelector(".scenes").append(more);
    }
    if (!scenes.length && empty)
      container.innerHTML += `<p class="muted">${empty}</p>`;
  }

  activateScene(entity) {
    const hue = this._hass.entities?.[entity]?.platform === "hue";
    return this.perform(
      hue ? "hue" : entity.split(".")[0],
      hue ? "activate_scene" : "turn_on",
      entity,
      hue ? { dynamic: true } : {},
    );
  }

  hueScenes(area) {
    return Object.values(this._hass.entities || {})
      .filter((entity) => {
        const device = this._hass.devices?.[entity.device_id];
        return (
          entity.platform === "hue" &&
          entity.entity_id.startsWith("scene.") &&
          (entity.area_id || device?.area_id) === area &&
          !entity.hidden &&
          this._hass.states[entity.entity_id]
        );
      })
      .map((entity) => ({
        entity: entity.entity_id,
        name: this._hass.formatEntityName(this._hass.states[entity.entity_id], {
          type: "entity",
        }),
        unavailable:
          this._hass.states[entity.entity_id].state === "unavailable",
      }))
      .sort((a, b) => a.name.localeCompare(b.name));
  }

  updateLockButtons() {
    if (!this.room?.entity?.startsWith("lock.")) return;
    const state = this._hass.states[this.room.entity]?.state;
    const unavailable =
      !state ||
      ["unknown", "unavailable", "locking", "unlocking"].includes(state);
    this.shadowRoot.querySelectorAll("[data-lock-action]").forEach((button) => {
      button.disabled =
        unavailable ||
        state ===
          (button.dataset.lockAction === "lock" ? "locked" : "unlocked");
    });
  }

  hold(id) {
    const room = this.floor.rooms.find((room) => room.id === id);
    window.dispatchEvent(new CustomEvent("haptic", { detail: "medium" }));
    const element = this.mapRoom(id);
    element?.classList.remove("held");
    void element?.getBBox();
    element?.classList.add("held");
    if (room.hold.action === "toggle")
      return this.perform("cover", "toggle", room.entity);
    if (room.hold.action === "lock")
      return this.perform("lock", "lock", room.entity);
    return this.toggleRoomLights(room);
  }

  // Each entry starts at `from`, house time, and runs until the next; the latest one carries past midnight.
  currentScene(scenes) {
    if (!scenes.length) return null;
    const now = new Intl.DateTimeFormat("en-GB", {
      hour: "2-digit",
      minute: "2-digit",
      hourCycle: "h23",
      timeZone: this._hass.config.time_zone,
    }).format(new Date());
    const sorted = [...scenes].sort((a, b) => a.from.localeCompare(b.from));
    return sorted.filter((scene) => scene.from <= now).pop() || sorted.at(-1);
  }

  mapRoom(id) {
    const walk = (node) => {
      if (node.dataset?.room === id) return node;
      for (const child of [
        ...(node.shadowRoot?.children || []),
        ...node.children,
      ]) {
        const found = walk(child);
        if (found) return found;
      }
    };
    return this.map && walk(this.map);
  }

  async perform(domain, service, entity, data = {}) {
    const error =
      this.shadowRoot.querySelector(
        ".atlas-dialog[open] .error, .details .error",
      ) || this.shadowRoot.querySelector(".atlas > .error");
    if (error) error.textContent = "";
    try {
      await this._hass.callService(domain, service, {
        entity_id: entity,
        ...data,
      });
    } catch (error) {
      this.showError(error);
    }
  }

  showError(error) {
    const target =
      this.shadowRoot.querySelector(
        ".atlas-dialog[open] .error, .details .error",
      ) || this.shadowRoot.querySelector(".atlas > .error");
    if (target) target.textContent = error.message || String(error);
  }
}

customElements.define("house-atlas-card", HouseAtlas);
window.customCards = window.customCards || [];
window.customCards.push({
  type: "house-atlas-card",
  name: "House Atlas",
  description: "Loch Highland: floor maps and room controls.",
});
