# Close-up of the neck and collar (where the hoodie meets the G4): tan G4 over black hoodie, with a skin-coloured
# stand-in neck so any gap where the body would show is obvious. Front, front three-quarter, back.
# blender -b Source/G4Hoodie_fit.blend --python tools/render_neck.py -- <prefix>
import bpy, bmesh, os, sys
from mathutils import Vector

prefix = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "neck"
root = os.path.abspath(os.path.join(os.path.dirname(bpy.data.filepath), ".."))
sc = bpy.context.scene
for c in bpy.data.collections:
    if c.name == "Reference": c.hide_render = True

def mat(name, col):
    m = bpy.data.materials.new(name); m.diffuse_color = col; return m
for name, col in (("G4_Top", (0.55, 0.45, 0.3, 1)), ("Hoodie_PCU_HoodDown", (0.04, 0.04, 0.04, 1))):
    o = bpy.data.objects[name]; o.data.materials.clear(); o.data.materials.append(mat(name + "_prev", col))

# skin stand-in: a neck/upper-chest cylinder inside the clothes (radius ~6 cm, from the chest to the jaw)
bpy.ops.mesh.primitive_cylinder_add(radius=0.062, depth=0.30, location=(0, 0.005, 1.47), vertices=48)
neck = bpy.context.active_object; neck.scale = (1.0, 0.9, 1.0)
neck.data.materials.append(mat("skin", (0.85, 0.35, 0.25, 1)))

sc.render.engine = 'BLENDER_WORKBENCH'
sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'MATERIAL'
sc.display.shading.show_backface_culling = False
sc.render.resolution_x = sc.render.resolution_y = 800
w = bpy.data.worlds.new("w"); w.color = (0.25, 0.25, 0.25); sc.world = w
cd = bpy.data.cameras.new("c"); cd.type = 'ORTHO'; cd.ortho_scale = 0.42
cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam
target = Vector((0, 0, 1.46))
for view, d in (("front", Vector((0, -1, 0.25))), ("threequarter", Vector((0.7, -0.7, 0.25))), ("back", Vector((0, 1, 0.25)))):
    d = d.normalized()
    cam.location = target + d * 2
    cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(root, "Source", "Previews", f"{prefix}_{view}.png")
    bpy.ops.render.render(write_still=True)
