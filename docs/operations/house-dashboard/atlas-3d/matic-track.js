// Map metres, counterclockwise from +x. Atlas looks down on x,z; the mesh faces -z.
export function project({ x, z, angle, regions = [] }, [u, v], heading, t) {
  const c = Math.cos(angle) / 0.0254, s = Math.sin(angle) / 0.0254;
  const px = x + u * c + v * s, pz = z + u * s - v * c;
  const pose = { x: px, z: pz, yaw: heading - angle - Math.PI / 2, t };
  // Local SLAM drift: blend surveyed translations, never constrain a pose to a room.
  for (const { start, end, top, bottom, margin, dx, dz } of regions) {
    const weight = fade(px - start, end - start) * fade(Math.max(top - pz, pz - bottom), margin);
    pose.x += weight * dx;
    pose.z += weight * dz;
  }
  return pose;
}

function fade(distance, span) {
  return Math.max(0, Math.min(1, 1 - distance / span));
}

export function verified(map, data) {
  return !!map?.key && data.map_session_verified && data.map_floor_coherent && data.map_session_key === map.key;
}

export function current(map, data, now) {
  const p = data.pose;
  if (!verified(map, data) || !p?.map_floor_coherent || p.map_session_key !== map.key || !Number.isFinite(p.pose_age_seconds) || p.pose_age_seconds > 5 || Math.abs(now - p.observed_at) > 5) return;
  if (p.position?.length === 2 && [...p.position, p.heading, p.observed_at].every(Number.isFinite)) return project(map, p.position, p.heading, p.observed_at);
}

export function continuous(a, b) {
  return a && !b.cut && b.t >= a.t && b.t - a.t <= 5 && Math.hypot(b.x - a.x, b.z - a.z) <= 24;
}

export function between(a, b, k) {
  const turn = b.yaw - a.yaw;
  return { x: a.x + k * (b.x - a.x), z: a.z + k * (b.z - a.z), yaw: a.yaw + k * Math.atan2(Math.sin(turn), Math.cos(turn)), t: a.t + k * (b.t - a.t) };
}

export function recording(map, data) {
  if (!map?.key || data.map_session_key !== map.key) throw new Error("This recording belongs to a different map.");
  const points = [];
  for (const [i, segment] of data.segments.entries()) {
    let cut = true;
    for (const [j, point] of segment.entries()) {
      const heading = data.headings?.[i]?.[j];
      if (![point[0], point[1], point[2], heading].every(Number.isFinite)) { cut = true; continue; }
      const p = project(map, point, heading, point[2]);
      p.cut = cut || !continuous(points.at(-1), p);
      points.push(p);
      cut = false;
    }
  }
  if (points.length < 2) throw new Error("Too few positions with headings to replay.");
  // Archives round to seconds. Preserve the order of fixes sharing a timestamp.
  for (let i = 0, end; i < points.length; i = end) {
    end = i + 1;
    while (end < points.length && points[end].t === points[i].t) end++;
    for (let j = i; j < end; j++) points[j].t += (j - i) / (end - i);
  }
  return points;
}
