"""Export a fused, watertight Pocket Viper appearance buck in millimeters.

Run on pocket-viper-studio.blend. The buck has fixed wheels and a solid body.
"""

import argparse
import sys
from pathlib import Path

import bmesh
import bpy


def connected_components(bm):
    remaining = set(bm.verts)
    while remaining:
        seed = remaining.pop()
        stack = [seed]
        component = [seed]
        while stack:
            current = stack.pop()
            for edge in current.link_edges:
                vert = edge.other_vert(current)
                if vert in remaining:
                    remaining.remove(vert)
                    stack.append(vert)
                    component.append(vert)
        yield component


def export(path):
    scene = bpy.context.scene
    parts = [obj for obj in scene.objects if obj.type == "MESH" and obj.name != "Neutral seamless sweep"]
    if "Painted fuselage" not in scene.objects or len(parts) < 10:
        raise ValueError("Open the Pocket Viper studio blend before running this export")
    bpy.ops.object.select_all(action="DESELECT")
    for obj in parts:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = scene.objects["Painted fuselage"]
    bpy.ops.object.convert(target="MESH")
    bpy.ops.object.join()
    obj = bpy.context.object
    obj.name = "Pocket Viper appearance buck"
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    mod = obj.modifiers.new("Fused appearance model", "REMESH")
    mod.mode = "VOXEL"
    mod.voxel_size = .018
    bpy.ops.object.modifier_apply(modifier=mod.name)
    mod = obj.modifiers.new("Simplify STL", "DECIMATE")
    mod.ratio = .46
    bpy.ops.object.modifier_apply(modifier=mod.name)

    bm = bmesh.new()
    bm.from_mesh(obj.data)
    components = sorted(connected_components(bm), key=len, reverse=True)
    if len(components) > 1:
        scraps = [v for part in components[1:] for v in part]
        if len(scraps) > len(components[0])*.003:
            raise ValueError("Remesh left substantial disconnected material")
        bmesh.ops.delete(bm, geom=scraps, context="VERTS")
    if not bm.faces or any(not e.is_manifold or not e.is_contiguous for e in bm.edges):
        raise ValueError("Appearance mesh is not a closed manifold")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    bounds = [(min(v.co[i] for v in bm.verts),max(v.co[i] for v in bm.verts)) for i in range(3)]
    dims = [hi-lo for lo,hi in bounds]
    scale = 150/dims[0]
    for v in bm.verts:
        v.co.x = (v.co.x-sum(bounds[0])/2)*scale
        v.co.y = (v.co.y-sum(bounds[1])/2)*scale
        v.co.z = (v.co.z-bounds[2][0])*scale
    if bm.calc_volume(signed=True) <= 0:
        raise ValueError("Appearance mesh has nonpositive volume")
    bm.to_mesh(obj.data)
    bm.free()
    path.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.stl_export(filepath=str(path),export_selected_objects=True,
                          forward_axis="Y",up_axis="Z")
    print("Watertight appearance buck (L x W x H, mm):", *(f"{v*scale:.1f}" for v in dims))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=Path(__file__).resolve().parent
                        /"project"/"renders"/"pocket-viper-appearance-150mm.stl")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    export(args.out.resolve())
