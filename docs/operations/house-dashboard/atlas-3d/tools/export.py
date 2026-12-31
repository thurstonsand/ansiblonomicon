"""Check a real kitchen GLB without a bake: sh py.sh tools/export.py

For another model, save triangles(objects) just before export and compare it
with triangles(bpy.context.selected_objects) after importing the GLB into an
empty scene. Both snapshots are in Blender world metres, not accessor order.
"""

import sys
import tempfile

import bpy
import numpy as np
from scipy.sparse.csgraph import maximum_bipartite_matching
from scipy.spatial import cKDTree


def triangles(objects):
    """Expand evaluated, indexed faces; UV seams may split any vertex."""
    graph = bpy.context.evaluated_depsgraph_get()
    faces = []
    for obj in objects:
        if obj.type != "MESH":
            continue
        evaluated = obj.evaluated_get(graph)
        mesh = evaluated.data
        mesh.calc_loop_triangles()
        v = np.empty(len(mesh.vertices) * 3, np.float32)
        mesh.vertices.foreach_get("co", v)
        t = np.empty(len(mesh.loop_triangles) * 3, np.int32)
        mesh.loop_triangles.foreach_get("vertices", t)
        w = np.array(evaluated.matrix_world)
        world = v.reshape(-1, 3) @ w[:3, :3].T + w[:3, 3]
        faces.append(world[t.reshape(-1, 3)])
    return np.concatenate(faces)


def compare(before, after):
    """Require a one-to-one match, allowing cyclic corner order but not flipped faces."""
    if not len(before) or len(before) != len(after):
        raise ValueError(f"triangles: {len(before)} evaluated, {len(after)} exported")
    # Allow float32 rounding at house scale (10 micrometres per coordinate).
    tolerance = 1e-5
    # Find nearby centres first, then compare all three corners. Matching the
    # candidates one-to-one also catches lost copies of coincident faces.
    edges = cKDTree(before.mean(axis=1)).sparse_distance_matrix(
        cKDTree(after.mean(axis=1)), tolerance, p=np.inf, output_type="coo_matrix"
    )
    a, b = before[edges.row], after[edges.col]
    edges.data.fill(0)
    for shift in range(3):
        agrees = abs(a - np.roll(b, shift, axis=1)) <= tolerance
        edges.data[agrees.all(axis=(1, 2))] = 1
    edges.eliminate_zeros()
    pairs = maximum_bipartite_matching(edges.tocsr(), perm_type="column")
    missing = np.flatnonzero(pairs < 0)
    if len(missing):
        center = before[missing[0]].mean(axis=0).round(5)
        raise ValueError(
            f"{len(missing)}/{len(before)} unmatched triangles; first near {center} m"
        )
    print(
        f"{len(before)} evaluated triangles matched one-to-one within 0.01 mm per coordinate"
    )


if __name__ == "__main__":
    sys.path.insert(0, "model")
    import kitchen

    bpy.ops.wm.read_factory_settings(use_empty=True)
    parts = kitchen.ceiling() + kitchen.glass_wall()
    for part in parts:
        part.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project()
    bpy.ops.object.mode_set(mode="OBJECT")
    before = triangles(parts)
    print(
        f"Kitchen ceiling and window: {sum(len(o.data.vertices) for o in parts)} source vertices"
    )
    with tempfile.TemporaryDirectory() as at:
        path = f"{at}/kitchen.glb"
        bpy.ops.export_scene.gltf(
            filepath=path,
            use_selection=True,
            export_apply=True,
            export_materials="EXPORT",
            export_vertex_color="ACTIVE",
        )
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=path)
        imported = bpy.context.scene.objects
        print(
            f"{sum(len(o.data.vertices) for o in imported if o.type == 'MESH')} imported vertices"
        )
        compare(before, triangles(imported))
