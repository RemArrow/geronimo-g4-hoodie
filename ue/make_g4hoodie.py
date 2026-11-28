# Builds the G4Hoodie plugin content (UEMaps\Geronimo\Mods\G4Hoodie, mount /G4Hoodie):
#   /G4Hoodie/SK_CryeG4Hoodie          skeletal mesh from G4Hoodie\Export\SK_CryeG4Hoodie.glb
#   /G4Hoodie/MI_G4Hoodie_Fabric       material instance for the hoodie section
#   /G4Hoodie/DA_Shirt_CryeG4Hoodie    PLACEHOLDER OutfitItem (gives the plugin's asset registry its entry; the
#                                      cooked package is replaced by a patched copy of the game's DA_Shirt_CryeG4)
# and stand-ins on the game's own paths, which DefaultGame.ini never cooks (they stay imports of the real ones):
#   /Game/Characters/Mannequins/Meshes/SK_Mannequin      skeleton (the one the import makes, moved here)
#   /Game/Characters/Shirts/CryeG4/MI_CryeG4Shirt        material instance (slot 0)
#   (slot 1, the hoodie, is /G4Hoodie/MI_G4Hoodie_Fabric: OURS, cooked - the key of the hoodie fabric slice 107 in the
#    patched DA_MaterialData_Characters; no parent, it is never drawn itself, only looked up when the outfit merges)
#   /Game/Gameplay/Customization/OutfitItem              Blueprint : PrimaryDataAsset (class OutfitItem_C)
# UnrealEditor-Cmd <uproject> -ExecutePythonScript=<this> ; results go to UEMaps\make_g4hoodie.txt
import unreal

OUT = r"E:\Geronimo MODS\UEMaps\make_g4hoodie.txt"
GLB = r"E:\Geronimo MODS\G4Hoodie\Export\SK_CryeG4Hoodie.glb"
EAL = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
lines = []
def out(s):
    lines.append(str(s))
    with open(OUT, "w", encoding="utf-8") as f: f.write("\n".join(lines) + "\n")

SKEL = "/Game/Characters/Mannequins/Meshes/SK_Mannequin"
MIS = ["/Game/Characters/Shirts/CryeG4/MI_CryeG4Shirt", "/G4Hoodie/MI_G4Hoodie_Fabric"]
OUTFIT = "/Game/Gameplay/Customization/OutfitItem"
MESH = "/G4Hoodie/SK_CryeG4Hoodie"
DA = "/G4Hoodie/DA_Shirt_CryeG4Hoodie"

# ---- fresh start
for p in [SKEL, OUTFIT] + MIS:
    if EAL.does_asset_exist(p): EAL.delete_asset(p)
for p in EAL.list_assets("/G4Hoodie", recursive=True, include_folder=False):
    EAL.delete_asset(p.split(".")[0])
out("cleared")

# ---- import the glb (skeletal, no materials/textures/physics/animation)
pipeline = unreal.InterchangeGenericAssetsPipeline()
def setp(obj, name, val):
    try: obj.set_editor_property(name, val); out(f"  set {name}={val}")
    except Exception as e: out(f"  skip {name}: {e}")
mp = pipeline.get_editor_property("mesh_pipeline")
setp(mp, "import_static_meshes", False)
setp(mp, "import_skeletal_meshes", True)
setp(mp, "import_morph_targets", False)
setp(mp, "create_physics_asset", False)
setp(mp, "build_nanite", False)
ap = pipeline.get_editor_property("animation_pipeline")
setp(ap, "import_animations", False)
matp = pipeline.get_editor_property("material_pipeline")
setp(matp, "import_materials", False)
setp(matp.get_editor_property("texture_pipeline"), "import_textures", False)
cm = pipeline.get_editor_property("common_meshes_properties")
setp(cm, "recompute_normals", False)
setp(cm, "recompute_tangents", False)
params = unreal.ImportAssetParameters()
params.is_automated = True
params.override_pipelines.append(unreal.SoftObjectPath(pipeline.get_path_name()))
src = unreal.InterchangeManager.create_source_data(GLB)
unreal.InterchangeManager.get_interchange_manager_scripted().import_asset("/G4Hoodie", src, params)

assets = [EAL.find_asset_data(p) for p in EAL.list_assets("/G4Hoodie", recursive=True, include_folder=False)]
for a in assets: out(f"imported {a.package_name} ({a.asset_class_path.asset_name})")
mesh_ad = next(a for a in assets if str(a.asset_class_path.asset_name) == "SkeletalMesh")
skel_ad = next(a for a in assets if str(a.asset_class_path.asset_name) == "Skeleton")
for a in assets:   # anything else the import made (physics asset, materials) must go
    if str(a.asset_class_path.asset_name) not in ("SkeletalMesh", "Skeleton"):
        EAL.delete_asset(str(a.package_name)); out(f"deleted extra {a.package_name}")
if str(mesh_ad.package_name) != MESH:
    EAL.rename_asset(str(mesh_ad.package_name), MESH)
EAL.rename_asset(str(skel_ad.package_name), SKEL)   # rename fixes the mesh's reference

# ---- stand-in material instances, then the slots
mesh = EAL.load_asset(MESH)
mis = []
for p in MIS:
    path, name = p.rsplit("/", 1)
    mis.append(tools.create_asset(name, path, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew()))
mats = mesh.get_editor_property("materials")
out(f"slots before: {[str(m.get_editor_property('material_slot_name')) for m in mats]}")
for i in range(len(mats)):
    m = mats[i]   # a copy: edit it, then write it back by index
    m.set_editor_property("material_interface", mis[i])
    m.set_editor_property("material_slot_name", MIS[i].rsplit("/", 1)[1])
    mats[i] = m
mesh.set_editor_property("materials", mats)
try: mesh.set_editor_property("physics_asset", None)
except Exception as e: out(f"physics_asset: {e}")

# ---- LOD1-3: every outfit piece the game merges has 4 LODs (skscan); a 1-LOD shirt never showed in game.
sme = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
ok = sme.regenerate_lod(mesh, 4, False, False)
out(f"regenerate_lod 4 -> {ok}, LODs now {mesh.get_lod_num() if hasattr(mesh, 'get_lod_num') else '?'}")

# ---- stand-in OutfitItem class and the placeholder item
f = unreal.BlueprintFactory()
f.set_editor_property("parent_class", unreal.PrimaryDataAsset)
bp = tools.create_asset("OutfitItem", OUTFIT.rsplit("/", 1)[0], unreal.Blueprint, f)
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
cls = unreal.BlueprintEditorLibrary.generated_class(bp)
out(f"stand-in class {cls.get_path_name()}")
daf = unreal.DataAssetFactory()
daf.set_editor_property("data_asset_class", cls)
da = tools.create_asset(DA.rsplit("/", 1)[1], "/G4Hoodie", None, daf)
out(f"placeholder item {da.get_path_name()} class {da.get_class().get_path_name()}")

EAL.save_directory("/G4Hoodie", only_if_is_dirty=False, recursive=True)
for p in [SKEL, OUTFIT] + MIS: EAL.save_asset(p, only_if_is_dirty=False)
# drop the redirectors the renames left
reg = unreal.AssetRegistryHelpers.get_asset_registry()
for a in reg.get_assets_by_path("/G4Hoodie", recursive=True):
    if str(a.asset_class_path.asset_name) == "ObjectRedirector":
        EAL.delete_asset(str(a.package_name)); out(f"deleted redirector {a.package_name}")

mesh = EAL.load_asset(MESH)
skel = mesh.get_editor_property("skeleton")
out(f"RESULT mesh {mesh.get_path_name()} skeleton {skel.get_path_name() if skel else None}")
out(f"RESULT slots {[(str(m.get_editor_property('material_slot_name')), m.get_editor_property('material_interface').get_path_name()) for m in mesh.get_editor_property('materials')]}")
b = mesh.get_bounds()
out(f"RESULT bounds origin {b.origin} extent {b.box_extent}")
out(f"RESULT skeleton bones {len(skel.get_editor_property('bone_tree')) if skel else None}")
out("RESULT files " + ", ".join(sorted(EAL.list_assets('/G4Hoodie', recursive=True, include_folder=False))))
out("DONE")
