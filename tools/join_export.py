# Joins the fitted layers into one mesh and exports it for UE.
#   Source/G4Hoodie_fit.blend -> Source/G4Hoodie_joined.blend + Export/SK_CryeG4Hoodie_blender.glb
# Section 0 = G4 (material MI_CryeG4Shirt), section 1 = hoodie (MI_SuperHC_Padding, see below): game material instances,
# so each part keeps reading its existing texture-array slices. UV0 is the only real UV set (1-7 are zero
# filler in the game meshes); vertex colour is all white, so it is not exported.
# Blender re-orients bones on glTF import; run tools/rebind.js on the result to restore the game's bind pose.
# blender -b Source/G4Hoodie_fit.blend --python tools/join_export.py
import bpy, os

root = os.path.abspath(os.path.join(os.path.dirname(bpy.data.filepath), ".."))
rig = bpy.data.objects["SK_Mannequin"]
g4 = bpy.data.objects["G4_Top"]
hd = bpy.data.objects["Hoodie_PCU_HoodDown"]

for o in [o for o in bpy.data.objects if o.name.startswith("Ref_")]:
    bpy.data.objects.remove(o)

def only_material(obj, name):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    obj.data.materials.clear()
    obj.data.materials.append(m)
    for p in obj.data.polygons: p.material_index = 0
only_material(g4, "MI_CryeG4Shirt")
# The hoodie stays black whatever kit colour is picked: the game picks colour/camo per MESH, so both sections
# would share it. Instead the hoodie has its own slice of the outfit texture arrays (slice 107, added by build.sh:
# the PCU's own textures with the base colour darkened to black cotton and an all-black, never-tinted ID mask),
# reached through its own material instance /G4Hoodie/MI_G4Hoodie_Fabric. It keeps the PCU's UVs.
only_material(hd, "MI_G4Hoodie_Fabric")

# keep only UV0 (named alike on both, so join merges them) and drop the white vertex colour
for o in (g4, hd):
    uvs = o.data.uv_layers
    first = uvs[0].name
    for uv in list(uvs)[1:]: uvs.remove(uv)
    uvs[0].name = "UVMap"
    for a in [a for a in o.data.color_attributes]: o.data.color_attributes.remove(a)

with bpy.context.temp_override(active_object=g4, selected_editable_objects=[g4, hd], object=g4):
    bpy.ops.object.join()
mesh = g4
mesh.name = mesh.data.name = "SK_CryeG4Hoodie"
rig.name = "SK_CryeG4Hoodie.ao"   # same armature-node naming as the game exports

# remove vertex groups nothing is weighted to (bones still come from the armature)
used = {g.group for v in mesh.data.vertices for g in v.groups if g.weight > 0}
for vg in [vg for vg in mesh.vertex_groups if vg.index not in used]:
    mesh.vertex_groups.remove(vg)

counts = [0, 0]
for p in mesh.data.polygons: counts[p.material_index] += 1
print("JOINED", mesh.name, "verts", len(mesh.data.vertices), "faces/section", counts,
      "slots", [m.name for m in mesh.data.materials], "groups", len(mesh.vertex_groups))

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(root, "Source", "G4Hoodie_joined.blend"))

out = os.path.join(root, "Export", "SK_CryeG4Hoodie_blender.glb")
os.makedirs(os.path.dirname(out), exist_ok=True)
for o in bpy.data.objects: o.select_set(o in (mesh, rig))
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True,
                          export_skins=True, export_animations=False, export_morph=False,
                          export_texcoords=True, export_normals=True, export_tangents=True,
                          export_vertex_color='NONE', export_materials='EXPORT',
                          export_yup=True, export_apply=False)
print("EXPORTED", out)
