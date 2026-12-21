# G4 Hoodie (Crye G4 top, sleeves cut, hoodie under)

A new shirt for Geronimo's kit station: a Crye G4 combat shirt with the sleeves cut off just above the elbow,
worn over a black hoodie. The hood is down and bunched behind the neck, and the hoodie sleeves run to the wrist.

- Find it under **Shirts** as "Crye G4 – Cut + Hoodie".
- Every colour and camo option the G4 has (Multicam, Black, Khaki...) colours the G4. The hoodie always stays black.
- Nothing in the game is replaced; the stock shirts are unchanged.

**Install:** needs GML 2.4 or newer. Use GML Manager (Browse or Forge tab), or close the game and extract
`G4Hoodie-<version>.zip` into `...\GERONIMO\Geronimo\Binaries\Win64`. To remove it, delete
`GML\plugins\G4Hoodie`.

**Good to know:**
- A 376 MB download, about 1.1 GB installed. The hoodie's fabric is a new layer in the game's shared outfit textures, and the game
  only accepts whole copies of those files.
- Because of that, a game update that changes the outfit textures needs a rebuilt G4 Hoodie. Until then the
  hoodie may draw with the wrong texture.
- Multiplayer: every player needs the mod to see the shirt.
- Made from the game's own Crye G4 and PCU L5 models and textures.

The rest of this README is how it's built: Blender fit pass, UE 5.7 cook, retoc packaging.

## How it's built

Look: Crye G4 combat shirt with the sleeves cut off (frayed edge), worn over a black
hoodie. The hood is down and bunched behind the neck, and the black hoodie sleeves run to the wrist.

## Source meshes (exported from the game)

`Source/GameMeshes/.../Shirts/*.glb`, written by `Utils\UAssetParser meshexport <outDir> gltf <objectPath>...`.

| Mesh | Role |
|---|---|
| `CryeG4/SK_CryeG4Shirt` | top layer (sleeves to be cut) |
| `PCU_L5/SK_PCU_L5_HoodDown` | hoodie layer (hood down, full sleeves) |
| `PCU_L5/SK_PCU_L5_HoodUp` | reference / possible hood-up variant |
| `CryeG3/SK_CryeG3Shirt_Cut` | the devs' own cut-sleeve shirt: cut is just above the elbow, hem cropped |
| `CryeG3/SK_CryeG3Shirt` | reference |

All of them use the skeleton `/Game/Characters/Mannequins/Meshes/SK_Mannequin` (161 joints) and have a
single material slot. G4 slot `MI_CryeG4Shirt`, PCU slot `MI_PCUL5`.

## Working file

`Source/G4Hoodie_work.blend` is built by `blender -b --python tools/make_work_blend.py`:
- Collection **Work** holds `SK_Mannequin` (armature), `Hoodie_PCU_HoodDown` and `G4_Top`, both skinned to that one rig.
- Collection **Reference** (hidden) holds `Ref_G3_Cut` and `Ref_PCU_HoodUp`.

`tools/preview.py` renders front/back PNGs of any .glb to `Source/Previews`.

## Fit pass (done 2026-11-27)

With both layers at their original size, the PCU is the bulkier garment and pokes through the G4 almost
everywhere (`Source/Previews/combo_*.png`). `tools/fit.py` fixes it and writes `Source/G4Hoodie_fit.blend`:

```
blender -b Source/G4Hoodie_work.blend --python tools/fit.py [-- CUT COLLAR_Z NECK_R NECK_R_BACK]
```

1. **G4 sleeves:** sliced by a plane at `CUT` = 0.50 along the shoulder→elbow axis (mid-bicep), with a 12 mm
   hem turned inward so the open edge has thickness.
2. **Hoodie trim:** keeps the sleeves from 0.12 (in arm length) above the cut down to the wrist, plus the hood:
   above z 1.45 within 0.12 m of the neck in front and 0.17 m behind. Everything else, including the kangaroo
   pocket, the hem and the yoke, is deleted. Small loose islands are removed too.
3. **Overlap:** above `COLLAR_Z` (1.47) the hood is pushed out over the G4 collar and shoulders (the hood lies
   on top, as in the photos). Below it the G4 is pushed out over the hoodie, mainly where the sleeves go up
   inside the cut. Clearance is 6 mm and the push is smoothed.

`tools/render_combo.py -- <prefix>` renders tan G4 over black hoodie in the rest pose and a rifle-ready pose
(arms down/forward, elbows bent): front, back, left and top. The final pass is `Source/Previews/fit6_*`.

Still to do on the mesh:
- The G4 upper-arm pocket/flap is cut through and shows a crumpled patch on the front of the sleeve stub. Tidy it
  by hand or delete the flap.
- The frayed edge in the photos is a texture job. The hem currently uses the G4's own UVs.
- LODs: only LOD0 exists. Make LOD1-3 with Decimate, or let UE generate them.
## Export (done 2026-11-27)

`Export/SK_CryeG4Hoodie.glb` is the mesh for UE: 6,746 verts and 161 joints (the full SK_Mannequin skeleton).
- Section 0 = `MI_CryeG4Shirt`, 3,281 tris (G4). Section 1 = `MI_SuperHC_Padding`, 8,086 tris (hoodie, see
  "Hoodie colour" below). Both are the game's own material instances
  (`/Game/Characters/Shirts/CryeG4/MI_CryeG4Shirt`, `/Game/Characters/Helmets/FastSF/MI_SuperHC_Padding`).
- UV0 only. In the game meshes UV1-7 are all zero and the vertex colour is all white, so both are dropped. The
  texture-array slice comes from the material instance, not the mesh.

Pipeline, each step rerunnable:
```
blender -b Source/G4Hoodie_work.blend --python tools/fit.py           # -> Source/G4Hoodie_fit.blend
blender -b Source/G4Hoodie_fit.blend  --python tools/join_export.py   # -> Source/G4Hoodie_joined.blend, Export/SK_CryeG4Hoodie_blender.glb
node tools/rebind.js Export/SK_CryeG4Hoodie_blender.glb Source/GameMeshes/Geronimo/Content/Characters/Shirts/CryeG4/SK_CryeG4Shirt.glb Export/SK_CryeG4Hoodie.glb
blender -b --python tools/verify_export.py -- Export/SK_CryeG4Hoodie.glb Source/GameMeshes/Geronimo/Content/Characters/Shirts/PCU_L5/SK_PCU_L5_HoodDown.glb MI_PCU_L5 Source/Previews/export_posed.png
```

**Bind pose:** outfits follow the body bone for bone, so the mesh's reference pose has to equal the game's.
`rebind.js` copies the game's joint transforms and inverse bind matrices over by bone name. This leaves the mesh
unchanged, because jointWorld x IBM stays the identity at bind. Blender's own export already matched to within
float noise (≤0.05°, 0 mm), so this step is a guarantee, not a fix.

**Verified:** `verify_export.py` poses our export and the game's PCU HoodDown the same way (arms, spine, head) and
compares the 3,633 hoodie vertices the fit pass left alone. Median 0.001 mm apart (they moved up to 58 cm in that
pose), so the weights and bones are intact.

Still to do on the mesh: the cut pocket flap, the frayed-edge texture and LODs (see the fit pass section).

## Hoodie colour: always black (fixed 2026-11-27)

How the kit gets its colours:
- The merged outfit draws every piece with one array material. Each section's material instance picks a slice of
  the Diffuse/IDMap/Normal/ORM arrays (`DA_MaterialData_Characters.Materials`, MI → slice; 99 entries, table in
  `Source/material_slices.tsv`).
- The colour option and camo are chosen **per mesh** (`ColorIDs`/`CamoIDs` keyed by `USkeletalMesh`), so both
  sections of one mesh always share them.
- The ID mask splits that option: **red = camo tile × TileA** (Multicam's TileA is white), **green = TileB,
  blue = TileC** (flat tints), and **black = untinted** base colour. That's why the G4's blue torso panels are flat
  tan in Multicam while its red sleeves are camo. The PCU and the T-shirt (`RED_ID`) are all red, so they always
  take the camo.

**Current fix: the hoodie's own fabric slice (2026-11-27, second VR round).** The hoodie section uses
`/G4Hoodie/MI_G4Hoodie_Fabric`, which maps to a **new slice 107** of all four outfit arrays:
- **Source:** the PCU's own slice 84 (`UAssetParser hoodieslice`). The base colour is desaturated and scaled to a mean
  of 0.18 sRGB (black cotton; seams, stitching and weave kept). The ID mask is all black (never tinted). Normal and
  ORM are the PCU's own.
- The hoodie keeps the PCU's UVs.
- **Shipped as an override container**, `Paks/zzz_G4Hoodie_P` (1.09 GB), which GML mounts from
  `plugins\G4Hoodie\Paks`. It holds:
  - the game's `Diffuse`/`IDMap`/`Normal`/`ORM` arrays with slice 107 appended (`texarray add`, which now also does
    BC5 for Normal);
  - `DA_MaterialData_Characters` with the extra entry `MI_G4Hoodie_Fabric → 107` (`matdata add`, 99 → 100 entries).
- **Checked in game:** the map has 100 entries with ours → 107. The array memory sizes match 108 slices exactly
  (e.g. Diffuse 151,322,624 = 108 × 1,401,135 at the streamed 1024 mip). The hoodie's base colour reads 7–9/255
  linear, which is the slice's 0.18 sRGB. The felt would read about 1/255.
- **Costs:** 1.09 GB, and the override must be rebuilt whenever a game update changes those arrays or
  `DA_MaterialData_Characters` (`build.sh` step 5 refuses if the slice count isn't 107).

*Superseded first fix (felt):* `MI_SuperHC_Padding` (slice 99, all-untinted black felt), with every hoodie UV squeezed
×0.026 into one felt window (u 0.7402 / v 0.6152, found with `slicescan` / `uvwindow`). It worked but looked flat in VR.

## Fit v2 (second VR round, 2026-11-27)

What the user's VR clip pointed out, and what `tools/fit.py` now does:
- **"What is that stitching?" / "why can I see skin there?" at the shoulders:** gaps, not stitching. The game meshes
  have split vertices along UV seams, and the old push moved the two copies differently, so the shoulder seams opened
  onto the body's skin. Every move is now a pure function of position (or computed per welded group), so seams stay shut.
- **Skin at the neck and sleeve openings:** the hoodie torso is kept and tucked 18 mm under the G4 (each covered
  vertex goes to the nearest G4 surface point, 18 mm inside). It takes the G4's skin weights (Data Transfer, nearest
  face interpolated, 4 influences) so it bends with the G4 instead of poking through. It is trimmed 3 cm above the G4 hem.
- **Hood:**
  - The back was good and stays (zone: 0.12 m round the neck in front, 0.17 m behind, above z 1.47).
  - A 2 cm ring is cut between the hood and the tucked torso **behind the neck**, so the hood ends there in a free edge
    lying on the G4. In front the fabric stays continuous.
- **Third VR round ("his neck is pretty exposed"):** removing the front rim had left the throat bare. The rim is back.
  A hoodie vertex is now tucked only when G4 fabric lies along its normal (ray out or in, 8 cm, normals averaged over
  split seam copies). Vertices in the G4's openings (collar V, neckline) get their displacement filled in from their
  tucked neighbours, so the hoodie shows recessed there instead of bulging through. `tools/render_neck.py` is a
  close-up with a skin-coloured stand-in neck, so any gap shows. A 12 mm hood gap was tried; it spread a jagged black
  V over the chest, so it stays at 6 mm.
- **"This should go to like here":** sleeve cut moved from 0.50 to 0.80 of shoulder→elbow (just above the elbow).
  This also cuts below the shoulder pocket, so there's no more crumpled pocket remnant at the stub.
- The G4 itself is no longer pushed out at all, so the stubs keep their real shape (no bulk).

**Camo on the G4:** verified in game: Multicam, Black and Khaki all apply to the G4 while the hoodie stays black.
If camo still won't apply in the kit station, it's a menu issue to look into.

## Open questions
## Kit station: no hook needed (checked 2026-11-27)

`BP_GameInstance.GetItems()` builds the menu lists from the Asset Registry, not from a hard-coded list (no
package references `DA_Shirt_CryeG4` by name). For outfits it calls
`GetAssetsByClass(/Game/Gameplay/Customization/OutfitItem.OutfitItem_C)`, casts each result to `OutfitItem_C`,
and adds it to `OutfitItems[item.Category]` (a `TMap<category, OutfitItemList{Items}>`). The kit station reads
that map. It's the same path that made the RD704 mod plugin's gun appear with no code, and the current build's
`BP_GameInstance` still has `GetAssetsByClass` and `OutfitItems` in its name table. (The bytecode was read from
the September legacy copy in `Work\legacy_gi`.)

So the mod is a content plugin, `Geronimo\Mods\G4Hoodie`, synced by GML like the RD704. It holds:
- `SK_CryeG4Hoodie` (+ physics asset) on `/Game/Characters/Mannequins/Meshes/SK_Mannequin`. Section 0 uses
  `MI_CryeG4Shirt`, section 1 uses `MI_PCUL5` (the game's existing material instances, referenced, not copied).
- `DA_Shirt_CryeG4Hoodie`: an `OutfitItem_C` copied from `DA_Shirt_CryeG4` (same `Category` = shirts, same
  `Colors`) with the new mesh. A different `Category` would put it in another tab.
- The cooked plugin's own AssetRegistry.bin, which UE writes on cook. Without it the class scan won't find the item.

Still to check in game: the tile icon (it probably needs its own texture), how a saved outfit with this shirt
loads when the mod is missing, and multiplayer (every player needs the mod to see it).

## Cooked plugin (built and tested in game 2026-11-27)

`bash build.sh` builds `Mods/G4Hoodie` (uplugin + `Content/Paks/Windows/G4HoodieGeronimo-Windows.{pak,utoc,ucas}`)
from `Export/SK_CryeG4Hoodie.glb`:
1. **Editor** (`UEMaps/scripts/make_g4hoodie.sh` → `make_g4hoodie.py`, plugin `UEMaps/Geronimo/Mods/G4Hoodie`):
   - Interchange imports the glb with no materials, physics asset or animation.
   - `regenerate_lod` builds LOD1-3.
   - The import's skeleton is renamed onto `/Game/Characters/Mannequins/Meshes/SK_Mannequin`.
   - Stand-in material instances go on the game's paths, plus a stand-in `OutfitItem` Blueprint (a `PrimaryDataAsset`).
   - A placeholder `DA_Shirt_CryeG4Hoodie` is created.
   - `DefaultGame.ini` never cooks `/Game/Characters` or `/Game/Gameplay`, so the stand-ins never ship. They stay
     imports that resolve to the game's real assets.
2. **Cook and stage:** DLC "G4Hoodie" based on release 1 cooks exactly 2 packages. UAT's `.pak` holds only the
   plugin's `AssetRegistry.bin`, which lists the item as `OutfitItem_C`.
3. **Real item:** the game's `DA_Shirt_CryeG4` (extracted with retoc, `Source/GameDA`) is patched by
   `UAssetParser dapatch`: new package path, Mesh → `/G4Hoodie/SK_CryeG4Hoodie`, subtitle "Cut + Hoodie". Its
   properties stay byte for byte in the game's own layout.
4. **Container:** retoc rebuilds the `.utoc`/`.ucas` from the staged mesh (round-tripped through legacy) plus the
   patched item. `UAssetParser modcheck` then verifies the result against the game's paks.

**In game** (`tests/run_test.ps1` with `tests/G4HoodieDev`, saves/configs/plugins snapshotted and hash-restored):
- `BP_GameInstance.OutfitItems` lists the item in category 0 (shirts), next to the 16 stock shirts.
- `SetOutfitItem` puts it on the player and it renders (`build/shots`).
- Custom Camo adds its camos to it by itself.
- **Not seen yet:** in VR, the kit-station tile, a respawn/save round trip, or multiplayer.

Traps found:
- **1-LOD outfit meshes never render.** The gear manager merges every worn piece with the game's native
  `GVRFunctionLibrary::CombineSkeletalMeshes`. A 1-LOD shirt was listed and "worn" but missing from the body
  (bare arms). 98 of the 101 character meshes have 4 LODs; with LOD1-3 generated, it renders.
- **UAT can't stage a UAssetAPI-written package:** "Assertion failed: Header.Len != 0" in UnrealNames. So the
  patched item goes in through retoc instead.
- **retoc can't read UE 5.7's own cooked legacy files** ("failed to fill whole buffer"). The mesh has to round-trip
  through `to-legacy` of the staged container.
- **That `to-legacy` must run with the game's containers in the same folder.** On its own, the mesh's imports of
  game assets lose their names and resolve to nothing. `build.sh` copies the staged container into the game's
  `Paks` root for the extraction (game closed) and removes it straight after.
- **Git Bash rewrites `/Game/...` arguments into Windows paths.** Use `MSYS_NO_PATHCONV=1`.
- **The player's outfit components hold a merged runtime mesh**, never the item's own mesh, so "does a component
  draw SK_CryeG4Hoodie" is always no. Check with captures instead.

## License

The code in this repository is under the [MIT License](LICENSE). Anything that comes from the game itself, such as its meshes and textures, is not covered.
