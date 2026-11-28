# Renders G4_Top (tan) over Hoodie_PCU_HoodDown (black) from the open .blend, in the rest pose and in a
# rifle-ready pose (arms down and forward, elbows bent), to Source/Previews/<prefix>_<pose>_<view>.png.
# blender -b Source/G4Hoodie_fit.blend --python tools/render_combo.py -- <prefix>
import bpy, os, sys, math
from mathutils import Vector, Matrix

prefix = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "combo"
root = os.path.abspath(os.path.join(os.path.dirname(bpy.data.filepath), ".."))
sc = bpy.context.scene
rig = bpy.data.objects["SK_Mannequin"]
for c in bpy.data.collections:
    if c.name == "Reference": c.hide_render = True

def mat(name, col):
    m = bpy.data.materials.new(name); m.diffuse_color = col; return m
for name, col in (("G4_Top", (0.55, 0.45, 0.3, 1)), ("Hoodie_PCU_HoodDown", (0.04, 0.04, 0.04, 1))):
    o = bpy.data.objects[name]; o.data.materials.clear(); o.data.materials.append(mat(name + "_prev", col))

sc.render.engine = 'BLENDER_WORKBENCH'
sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'MATERIAL'
sc.display.shading.show_backface_culling = False
sc.render.resolution_x = sc.render.resolution_y = 900
w = bpy.data.worlds.new("w"); w.color = (0.25, 0.25, 0.25); sc.world = w
cd = bpy.data.cameras.new("c"); cd.type = 'ORTHO'; cd.ortho_scale = 1.15
cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam

def rotate_bone(name, axis, deg):
    """Rotate a pose bone about a world axis through its head."""
    pb = rig.pose.bones[name]
    bpy.context.view_layer.update()
    head = pb.head.copy()
    R = Matrix.Translation(head) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-head)
    pb.matrix = R @ pb.matrix
    bpy.context.view_layer.update()

def shoot(pose):
    c = Vector((0, 0, 1.27))
    for view, d in (("front", Vector((0, -1, 0))), ("back", Vector((0, 1, 0))), ("left", Vector((1, 0, 0))), ("top", Vector((0, -0.4, 1)).normalized())):
        cam.location = c + d * 3
        cam.rotation_euler = (-d).to_track_quat('-Z', 'Y' if view != "top" else 'Z').to_euler()
        sc.render.filepath = os.path.join(root, "Source", "Previews", f"{prefix}_{pose}_{view}.png")
        bpy.ops.render.render(write_still=True)

shoot("rest")
for s, sign in (("l", 1), ("r", -1)):
    rotate_bone(f"upperarm_{s}", Vector((0, 1, 0)), 40 * sign)    # arms down
    rotate_bone(f"upperarm_{s}", Vector((1, 0, 0)), -35)           # and forward
    rotate_bone(f"lowerarm_{s}", Vector((1, 0, 0)), -70)           # elbow bend
shoot("posed")
