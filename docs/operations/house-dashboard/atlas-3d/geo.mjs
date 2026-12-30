// Places public map data in the house frame: feet on the main sheet's axes, +x near north, +z near east.
import fs from "node:fs";

export const home = JSON.parse(fs.readFileSync("site/home.json"));
// The survey's bearings sit 3.6° clockwise of the sheet.
export const NORTH = -3.6;
const c = Math.cos((NORTH * Math.PI) / 180), s = Math.sin((NORTH * Math.PI) / 180);
const FT_LON = 111320 * Math.cos((home.lat * Math.PI) / 180) * 3.28084, FT_LAT = 110950 * 3.28084;

/** Survey pixel (0.15 ft each) to house feet, matched on the garage's south wall and the rear wall. */
export const survey = ([px, py]) => [(353 + (712 - py) * 1.8) / 12, (182 + (px - 432) * 1.8) / 12];

const elements = JSON.parse(fs.readFileSync("site/osm.json")).elements;
const flat = (g) => g.map((p) => [(p.lon - home.lon) * FT_LON, (p.lat - home.lat) * FT_LAT]);
const turn = ([e, n]) => [n * c + e * s, e * c - n * s];
const mid = (pts) => {
  const xs = pts.map((p) => p[0]), zs = pts.map((p) => p[1]);
  return [(Math.min(...xs) + Math.max(...xs)) / 2, (Math.min(...zs) + Math.max(...zs)) / 2];
};
const own = mid(flat(elements.find((e) => e.id === home.building).geometry).map(turn));
const real = mid([survey([432, 712]), survey([769, 378])]);
const shift = [real[0] - own[0], real[1] - own[1]];
export const place = (g) => flat(g).map(turn).map(([x, z]) => [x + shift[0], z + shift[1]]);
export const unplace = (x, z) => {
  const a = x - shift[0], b = z - shift[1];
  return { lon: home.lon + (a * s + b * c) / FT_LON, lat: home.lat + (a * c - b * s) / FT_LAT };
};
export const buildings = elements.filter((e) => e.tags.building && e.id !== home.building).map((e) => place(e.geometry).slice(0, -1));
export const roads = elements.filter((e) => e.tags.highway).map((e) => ({ kind: e.tags.highway, line: place(e.geometry) }));

const tif = fs.readFileSync("site/dem.tif");
const v = new DataView(tif.buffer, tif.byteOffset, tif.length), SIZE = 120, SPAN = 0.0011;
const cell = (i, j) => v.getFloat32(806 + (Math.min(SIZE - 1, Math.max(0, j)) * 128 + Math.min(SIZE - 1, Math.max(0, i))) * 4, true) * 3.28084;
/** Bare-earth elevation in feet above sea level. */
export function ground(x, z) {
  const { lon, lat } = unplace(x, z);
  const a = ((lon - home.lon + SPAN) / (2 * SPAN)) * SIZE - 0.5, b = ((home.lat + SPAN - lat) / (2 * SPAN)) * SIZE - 0.5;
  const i = Math.floor(a), j = Math.floor(b), p = a - i, q = b - j;
  return (cell(i, j) * (1 - p) + cell(i + 1, j) * p) * (1 - q) + (cell(i, j + 1) * (1 - p) + cell(i + 1, j + 1) * p) * q;
}
