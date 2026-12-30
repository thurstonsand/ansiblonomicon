import * as THREE from "three";

/** A room's solid surfaces in linear light, with the walls up regardless of where the viewer stands. */
export function roomProbe(room, mesh, at) {
  const plain = mesh.material, { uniforms: u, side, vertexShader, fragmentShader } = plain;
  const center = new THREE.Vector3(...at);
  const target = new THREE.WebGLCubeRenderTarget(128, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
  const source = new THREE.ShaderMaterial({
    side, vertexShader, fragmentShader, defines: { ROOM_CAPTURE: 1 },
    uniforms: { ...u, skyColor: { value: new THREE.Vector3() }, place: { value: new THREE.Vector3() }, focus: { value: 1 }, inFocus: { value: 1 }, sides: { value: new THREE.Vector4(1, 1, 1, 1) } },
  });
  const reflection = new THREE.ShaderMaterial({
    side, vertexShader, fragmentShader, transparent: true, defines: { ROOM_REFLECTION: 1 },
    uniforms: { ...u, roomMap: { value: target.texture }, probeCenter: { value: center } },
  });
  room.probePasses = [
    { o: new THREE.Mesh(room.far.surface, source), target, room },
    { o: new THREE.Mesh(room.far.surface, reflection), blending: THREE.NoBlending },
  ];
  room.reflect = (detail) => {
    if (detail === room.far) {
      room.probe = undefined;
      target.dispose();
      mesh.material = plain;
      return;
    }
    const eye = new THREE.CubeCamera(0.04, 14, target);
    eye.position.copy(center).divideScalar(12);
    const scene = new THREE.Scene();
    scene.add(new THREE.Mesh(detail.surface, source));
    mesh.material = reflection;
    let sun, bounce, lamps;
    room.probe = (renderer, ambient) => {
      // The lamp and its streamed layer fade independently. Sample the fade in steps instead of redrawing six faces every frame.
      let light = `${Math.round(u.fill.value * 8)}`;
      for (let j = 0; j < u.lamps.value; j++) {
        const i = u.on.value[j], layer = u.baked.value[i], power = 8 * u.slots.value[layer].y, c = u.lightColor.value[i];
        light += `:${layer},${Math.round(c.x * power)},${Math.round(c.y * power)},${Math.round(c.z * power)}`;
      }
      if (room.sun === sun && detail.bounce.shows === bounce && light === lamps) return;
      sun = room.sun; bounce = detail.bounce.shows; lamps = light;
      // A lightning flash lasts one frame. The reflection can survive for minutes.
      source.uniforms.skyColor.value.set(...ambient);
      eye.update(renderer, scene);
    };
  };
}

export const REFLECTION = `
#ifdef ROOM_REFLECTION
uniform samplerCube roomMap;
uniform vec3 probeCenter;
void polished(vec3 at, vec3 n, vec3 eye, inout vec3 base, out vec3 sheen) {
  if (finish.x < 35.5) {
    // The drum and the dark border behind it share one curved sheet of glass.
    vec2 delta = at.xy - vec2(at.x < 783.0 ? 767.4 : 799.3, 20.9);
    float radius = length(delta);
    base = mix(vec3(0.060, 0.055, 0.060), vec3(0.032, 0.030, 0.036), smoothstep(5.4, 9.8, radius));
    n = normalize(vec3(delta * (0.011 + 0.00019 * radius * radius), 1.0));
  }
  float rough = finish.y, f0 = -finish.z, nv = clamp(abs(dot(n, eye)), 0.001, 1.0);
  float f = f0 + (1.0 - f0) * pow(1.0 - nv, 5.0);
  vec3 r = reflect(-eye, n);
  vec3 d = (mix(vec3(edges.x, 0.0, edges.z), vec3(edges.y, roof.x, edges.w), step(vec3(0.0), r)) - at) / r;
  vec3 ray = at + min(min(d.x, d.y), d.z) * r - probeCenter;
  sheen = f * textureLod(roomMap, ray, 7.0 + log2(rough * rough)).rgb;
  base *= f0 < 0.1 ? 1.0 - f : 0.18;
  // GGX with a finite highlight even on smooth glass.
  float a2 = pow(rough, 4.0) + 0.003;
  for (int j = 0; j < lamps; ++j) {
    int i = on[j];
    vec3 l = normalize(lightPos[i] - vPos), h = normalize(l + eye);
    float nl = max(dot(n, l), 0.0), nh = clamp(dot(n, h), 0.0, 1.0);
    float D = a2 / pow(1.0 + nh * nh * (a2 - 1.0), 2.0);
    float V = 0.5 / max(0.001, nl * sqrt(nv * nv * (1.0 - a2) + a2) + nv * sqrt(nl * nl * (1.0 - a2) + a2));
    float fres = f0 + (1.0 - f0) * pow(1.0 - clamp(dot(h, eye), 0.0, 1.0), 5.0);
    sheen += lamplight(vUv, i) * fres * D * V * smoothstep(0.0, 0.25, nl);
  }
}
#endif`;
