# Checks an exported glb against the game's own mesh: imports both, applies the same pose to each rig, and
# measures how far our deformed vertices land from the game mesh's deformed vertices, for vertices that sat
# within 0.5 mm of each other at rest (the parts the fit pass left alone). Also renders the posed export.
# blender -b --python tools/verify_export.py -- <ours.glb> <game.glb> <material slot to compare> <out.png>
import bpy, sys, math, os
from mathutils import Vector, Matrix
from mathutils.kdtree import KDTree

ours_path, game_path, slot, png = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)

def load(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(path))
    new = [o for o in bpy.data.objects if o not in before]
    for o in [o for o in new if o.type == 'MESH' and o.name.startswith('Icosphere')]:
        new.remove(o); bpy.data.objects.remove(o)
    return next(o for o in new if o.type == 'ARMATURE'), next(o for o in new if o.type == 'MESH')

def rotate_bone(rig, name, axis, deg):
    pb = rig.pose.bones[name]
    bpy.context.view_layer.update()
    head = rig.matrix_world @ pb.head
    R = Matrix.Translation(head) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-head)
    pb.matrix = rig.matrix_world.inverted() @ R @ rig.matrix_world @ pb.matrix
    bpy.context.view_layer.update()

def pose(rig):
    for s, sign in (("l", 1), ("r", -1)):
        rotate_bone(rig, f"upperarm_{s}", Vector((0, 1, 0)), 40 * sign)
        rotate_bone(rig, f"upperarm_{s}", Vector((1, 0, 0)), -35)
        rotate_bone(rig, f"lowerarm_{s}", Vector((1, 0, 0)), -70)
    rotate_bone(rig, "spine_03", Vector((1, 0, 0)), -15)
    rotate_bone(rig, "head", Vector((0, 0, 1)), 30)

def deformed(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    return [obj.matrix_world @ v.co for v in ev.data.vertices]

rig_o, ours = load(ours_path)
rig_g, game = load(game_path)
slot_idx = [m.name for m in ours.data.materials].index(slot)
our_verts = {i for p in ours.data.polygons if p.material_index == slot_idx for i in p.vertices}

rest_o, rest_g = deformed(ours), deformed(game)
kd = KDTree(len(rest_g))
for i, co in enumerate(rest_g): kd.insert(co, i)
kd.balance()
pairs = []
for i in our_verts:
    co, j, d = kd.find(rest_o[i])
    if d < 0.0005: pairs.append((i, j))

pose(rig_o); pose(rig_g)
pos_o, pos_g = deformed(ours), deformed(game)
errs = sorted((pos_o[i] - pos_g[j]).length for i, j in pairs)
moved = sorted((pos_g[j] - rest_g[j]).length for _, j in pairs)
print(f"VERIFY {slot}: {len(pairs)} matched verts of {len(our_verts)}; posed distance vs game: "
      f"median {errs[len(errs)//2]*1000:.3f} mm, max {errs[-1]*1000:.3f} mm "
      f"(the pose moved them median {moved[len(moved)//2]*100:.1f} cm, max {moved[-1]*100:.1f} cm)")
print("VERIFY sections", [m.name for m in ours.data.materials], "verts", len(ours.data.vertices),
      "groups", len(ours.vertex_groups), "bones", len(rig_o.data.bones))

# render the posed export alone
game.hide_render = True
for o in [rig_g]: o.hide_render = True
for m, col in zip(ours.data.materials, ((0.55, 0.45, 0.3, 1), (0.04, 0.04, 0.04, 1))): m.diffuse_color = col
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'MATERIAL'
sc.render.resolution_x = sc.render.resolution_y = 900
w = bpy.data.worlds.new("w"); w.color = (0.25, 0.25, 0.25); sc.world = w
cd = bpy.data.cameras.new("c"); cd.type = 'ORTHO'; cd.ortho_scale = 1.15
cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam
d = Vector((0.6, -1, 0.15)).normalized()
cam.location = Vector((0, 0, 1.27)) + d * 3
cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
sc.render.filepath = os.path.abspath(png)
bpy.ops.render.render(write_still=True)
