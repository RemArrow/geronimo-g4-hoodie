# Builds Source/G4Hoodie_work.blend: the PCU L5 HoodDown (hoodie layer) and the Crye G4 shirt (top layer)
# skinned to ONE armature (both meshes use /Game/Characters/Mannequins/Meshes/SK_Mannequin), plus the
# G3 Cut and PCU HoodUp as hidden references.
# blender -b --python tools/make_work_blend.py
import bpy, os

root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
src = os.path.join(root, "Source", "GameMeshes", "Geronimo", "Content", "Characters", "Shirts")

def load(rel):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(src, rel))
    new = [o for o in bpy.data.objects if o not in before]
    for o in [o for o in new if o.type == 'MESH' and o.name.startswith('Icosphere')]:
        new.remove(o); bpy.data.objects.remove(o)  # importer's bone display shape
    return next(o for o in new if o.type == 'ARMATURE'), next(o for o in new if o.type == 'MESH')

bpy.ops.wm.read_factory_settings(use_empty=True)
rig, hoodie = load("PCU_L5/SK_PCU_L5_HoodDown.glb")
rig.name = "SK_Mannequin"
hoodie.name = "Hoodie_PCU_HoodDown"

def coll(name, hide=False):
    c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c)
    c.hide_viewport = c.hide_render = hide
    return c

work, ref = coll("Work"), coll("Reference", hide=True)

def move(o, c):
    for old in list(o.users_collection): old.objects.unlink(o)
    c.objects.link(o)

def rebind(mesh, extra_rig):
    # Same skeleton and bone names, so point the mesh at the shared rig and drop the duplicate.
    mesh.parent = rig
    for m in mesh.modifiers:
        if m.type == 'ARMATURE': m.object = rig
    bpy.data.objects.remove(extra_rig)

for o in (rig, hoodie): move(o, work)
for rel, name, c in (("CryeG4/SK_CryeG4Shirt.glb", "G4_Top", work),
                     ("CryeG3/SK_CryeG3Shirt_Cut.glb", "Ref_G3_Cut", ref),
                     ("PCU_L5/SK_PCU_L5_HoodUp.glb", "Ref_PCU_HoodUp", ref)):
    r, m = load(rel); m.name = name; rebind(m, r); move(m, c)

out = os.path.join(root, "Source", "G4Hoodie_work.blend")
bpy.ops.wm.save_as_mainfile(filepath=out)
print("SAVED", out, [o.name for o in bpy.data.objects])
