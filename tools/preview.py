# Headless preview: imports each .glb given after "--", renders front and back views side by side
# (workbench, flat grey) to <outdir>/<name>_front.png / _back.png.
# blender -b --python tools/preview.py -- <outdir> <a.glb> [<b.glb> ...]
import bpy, sys, os, math
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
outdir, files = os.path.abspath(args[0]), [os.path.abspath(a) for a in args[1:]]
os.makedirs(outdir, exist_ok=True)

for f in files:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=f)
    for o in [o for o in bpy.context.scene.objects if o.type == 'MESH' and o.name.startswith('Icosphere')]:
        bpy.data.objects.remove(o)  # glTF importer's bone display shape
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    pts = [o.matrix_world @ v.co for o in meshes for v in o.data.vertices]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    centre, size = (lo + hi) / 2, max(hi - lo)

    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_WORKBENCH'
    scene.display.shading.light = 'STUDIO'
    scene.display.shading.color_type = 'SINGLE'
    scene.display.shading.show_cavity = True
    scene.render.resolution_x = scene.render.resolution_y = 900
    scene.render.film_transparent = False
    world = bpy.data.worlds.new("w"); scene.world = world
    world.color = (0.12, 0.12, 0.12)

    cam_data = bpy.data.cameras.new("cam"); cam_data.type = 'ORTHO'; cam_data.ortho_scale = size * 1.1
    cam = bpy.data.objects.new("cam", cam_data); scene.collection.objects.link(cam); scene.camera = cam
    name = os.path.splitext(os.path.basename(f))[0]
    # Unreal X forward becomes glTF/Blender -Y after import; try both and label by sign.
    for label, d in (("front", Vector((0, -1, 0))), ("back", Vector((0, 1, 0)))):
        cam.location = centre + d * size * 3
        cam.rotation_euler = (d * -1).to_track_quat('-Z', 'Z').to_euler()
        scene.render.filepath = os.path.join(outdir, f"{name}_{label}.png")
        bpy.ops.render.render(write_still=True)
    print("RENDERED", name, "bounds", tuple(round(v, 3) for v in lo), tuple(round(v, 3) for v in hi))
