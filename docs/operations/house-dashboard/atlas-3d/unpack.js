// Runs beside the page: undoes what pack.mjs did to a file, so that takes no time from drawing.
import { MeshoptDecoder } from "meshoptimizer/decoder";

const READ = { place: Uint16Array, i16: Int16Array, u16: Uint16Array, f16: Float16Array, u8: Uint8Array, f32: Float32Array };
const kinds = {
  /** Rows stored as their difference from the row above. */
  light(buffer, row) {
    const data = new Uint8Array(buffer);
    for (let i = row; i < data.length; i++) data[i] += data[i - row];
    return [data, [buffer]];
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
onmessage = async ({ data: { id, kind, buffer, row } }) => {
  try { await MeshoptDecoder.ready; const [result, moved] = await kinds[kind](buffer, row); postMessage({ id, result }, moved); }
  catch (error) { postMessage({ id, error }); }
};
