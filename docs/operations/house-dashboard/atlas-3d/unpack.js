// Runs beside the page: undoes what pack.mjs did to a file, so that takes no time from drawing.
import { MeshoptDecoder } from "meshoptimizer/decoder";

const READ = { place: Uint16Array, i16: Int16Array, u16: Uint16Array, f16: Float16Array, u8: Uint8Array, f32: Float32Array };
const kinds = {
  // How much light of each color reaches each corner of the tree. The needles let little past a hand's width.
  tree({ positions, lights }) {
    // Each bulb can reach only its own foot of height and the two beside it. Keep the original summation order.
    const near = new Float32Array(5 * (positions.length / 3)), bands = new Map();
    for (const light of lights) {
      const at = Math.floor(light[1]);
      for (let y = at - 1; y <= at + 1; y++) {
        if (!bands.has(y)) bands.set(y, []);
        bands.get(y).push(light);
      }
    }
    for (let i = 0; i < positions.length / 3; i++) {
      const x = positions[i * 3], y = positions[i * 3 + 1], z = positions[i * 3 + 2];
      for (const bulb of bands.get(Math.floor(y)) ?? []) {
        const far = (x - bulb[0]) ** 2 + (y - bulb[1]) ** 2 + (z - bulb[2]) ** 2;
        if (far < 1) near[i * 5 + bulb[3]] += Math.exp(-5 * Math.sqrt(far)) / (far + 0.006) / 180;
      }
    }
    return [near, [near.buffer]];
  },
  mesh(buffer) {
    const length = new DataView(buffer).getUint32(0, true), parts = JSON.parse(new TextDecoder().decode(new Uint8Array(buffer, 4, length))), blocks = new Uint8Array(buffer, 4 + length), moved = [];
    const read = ({ from, length, count, stride, mode }) => { const out = new Uint8Array(count * stride); MeshoptDecoder.decodeGltfBuffer(out, count, stride, blocks.subarray(from, from + length), mode); return out.buffer; };
    const sent = (array) => { moved.push(array.buffer); return array; };
    const made = parts.map(({ index, attributes, ...about }) => ({
      ...about, index: index && sent(new Uint32Array(read(index))),
      attributes: attributes.map(({ name, size, type, low, step, ...block }) => {
        const data = new READ[type](read(block));
        if (type !== "place") return { name, type, data: sent(data), size: type === "f32" ? size : data.length / block.count };
        const place = new Float32Array(block.count * 3);
        for (let i = 0; i < block.count; i++) for (let k = 0; k < 3; k++) place[i * 3 + k] = low[k] + data[i * 4 + k] * step;
        return { name, type: "f32", data: sent(place), size: 3 };
      }),
    }));
    return [made, moved];
  },
  // Safari converts a whole picture again for every slice of it handed over, so pictures leave here as plain bytes
  async picture(buffer) {
    const image = await createImageBitmap(new Blob([buffer], { type: "image/webp" }), { colorSpaceConversion: "none", premultiplyAlpha: "none" }), { width, height } = image, on = new OffscreenCanvas(width, height).getContext("2d", { willReadFrequently: true });
    on.drawImage(image, 0, 0);
    image.close();
    const { data } = on.getImageData(0, 0, width, height);
    return [{ width, height, data }, [data.buffer]];
  },
};
onmessage = async ({ data: { id, kind, input } }) => {
  try { await MeshoptDecoder.ready; const [result, moved] = await kinds[kind](input); postMessage({ id, result }, moved); }
  catch (error) { postMessage({ id, error }); }
};
setInterval(() => {}, 100); // Safari can let a worker with nothing to do sleep through a message for a second
