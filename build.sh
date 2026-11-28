#!/bin/bash
# Builds the G4Hoodie content plugin into G4Hoodie\Mods\G4Hoodie from Export\SK_CryeG4Hoodie.glb.
#   1. UEMaps editor: import the mesh (+ LODs), stand-ins on game paths (never cooked), placeholder item
#   2. DLC cook "G4Hoodie" (commandlet) and UAT stage -> pak (the plugin's AssetRegistry.bin) + utoc/ucas
#   3. retoc to-legacy of the staged container WITH the game's containers beside it (so the mesh's imports of
#      game assets keep their names), the placeholder item replaced by the game's DA_Shirt_CryeG4 patched to
#      /G4Hoodie/DA_Shirt_CryeG4Hoodie (UAssetParser dapatch), retoc to-zen -> the final utoc/ucas
#   4. assemble Mods\G4Hoodie (uplugin + UAT pak + retoc container) and verify it (UAssetParser modcheck)
# Needs: UE 5.7, the UEMaps project, retoc, UAssetParser built. Refuses while the game runs (step 3 borrows its Paks).
set -e
export MSYS_NO_PATHCONV=1
ROOT="E:/Geronimo MODS"
HERE="$ROOT/G4Hoodie"
UEM="$ROOT/UEMaps"
PLUG="$UEM/Geronimo/Mods/G4Hoodie"
COOKED="$PLUG/Saved/Cooked/Windows/Geronimo/Mods/G4Hoodie/Content"
STAGED="$PLUG/Saved/StagedBuilds/Windows/Geronimo/Mods/G4Hoodie"
GP="C:/Program Files (x86)/Steam/steamapps/common/GERONIMO/Geronimo/Content/Paks"
ED="/c/Program Files/Epic Games/UE_5.7/Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
RETOC="$ROOT/Utils/retoc/retoc.exe"
PARSER="$ROOT/Utils/UAssetParser/bin/Debug/net10.0/UAssetParser.exe"
cd "$HERE"
if powershell.exe -NoProfile -Command "if (Get-Process -Name Geronimo* -ErrorAction SilentlyContinue) { exit 0 } else { exit 1 }"; then echo "the game is running - stop it first"; exit 1; fi

echo "=== 1. editor import"
bash "$UEM/scripts/make_g4hoodie.sh" | grep -E "^(RESULT|regenerate|imported|DONE)|Error|Traceback"
grep -q "^DONE" "$UEM/make_g4hoodie.txt" || { echo "editor script failed"; exit 1; }

echo "=== 2. cook + stage"
rm -rf "$PLUG/Saved"
"$ED" "$UEM/Geronimo/Geronimo.uproject" -run=cook -targetplatform=Windows -unversioned -DLCName=G4Hoodie -BasedOnReleaseVersion=1 \
  -unattended -stdout -NoLogTimes > "$UEM/cook_g4hoodie.log" 2>&1 || { echo "cook failed (UEMaps/cook_g4hoodie.log)"; exit 1; }
ls "$COOKED"
[ "$(ls "$COOKED" | grep -c uasset)" = 3 ] || { echo "expected exactly 3 cooked packages (mesh, fabric MI, item)"; exit 1; }
powershell.exe -NoProfile -Command "& 'C:\Program Files\Epic Games\UE_5.7\Engine\Build\BatchFiles\RunUAT.bat' BuildCookRun '-project=E:\Geronimo MODS\UEMaps\Geronimo\Geronimo.uproject' -platform=Win64 -clientconfig=Shipping -skipbuild -skipcook -stage -pak -iostore '-dlcname=G4Hoodie' '-basedonreleaseversion=1' -unattended -nop4 -utf8output *> '$UEM/stage_g4hoodie.log'; exit \$LASTEXITCODE" \
  || { echo "stage failed (UEMaps/stage_g4hoodie.log)"; exit 1; }

echo "=== 3. retoc round trip with the patched item"
rm -rf build/legacy build/zen_out
cp "$STAGED/Content/Paks/Windows/G4HoodieGeronimo-Windows.utoc" "$STAGED/Content/Paks/Windows/G4HoodieGeronimo-Windows.ucas" "$GP/"
"$RETOC" to-legacy --no-shaders --version UE5_7 -f G4Hoodie "$GP" build/legacy | tail -1 || true
rm -f "$GP/G4HoodieGeronimo-Windows.utoc" "$GP/G4HoodieGeronimo-Windows.ucas"
L=build/legacy/Geronimo/Mods/G4Hoodie/Content
[ -f "$L/SK_CryeG4Hoodie.uasset" ] || { echo "to-legacy produced no mesh"; exit 1; }
"$PARSER" dapatch "$HERE/Source/GameDA/Geronimo/Content/Characters/Data/DA_Shirt_CryeG4.uasset" "$L/DA_Shirt_CryeG4Hoodie.uasset" \
  /G4Hoodie/DA_Shirt_CryeG4Hoodie /Game/Characters/Shirts/CryeG4/SK_CryeG4Shirt /G4Hoodie/SK_CryeG4Hoodie - "Cut + Hoodie" | tail -1
mkdir -p build/zen_out
"$RETOC" to-zen --version UE5_7 build/legacy build/zen_out/G4HoodieGeronimo-Windows.utoc | tail -1 || true
[ -s build/zen_out/G4HoodieGeronimo-Windows.utoc ] || { echo "to-zen failed"; exit 1; }

echo "=== 4. assemble + verify"
rm -rf Mods; mkdir -p Mods/G4Hoodie/Content/Paks/Windows
cp "$STAGED/G4Hoodie.uplugin" Mods/G4Hoodie/
cp "$STAGED/Content/Paks/Windows/G4HoodieGeronimo-Windows.pak" Mods/G4Hoodie/Content/Paks/Windows/
cp build/zen_out/G4HoodieGeronimo-Windows.utoc build/zen_out/G4HoodieGeronimo-Windows.ucas Mods/G4Hoodie/Content/Paks/Windows/
"$PARSER" modcheck "$HERE/Mods" "Geronimo/Mods/G4Hoodie/Content/DA_Shirt_CryeG4Hoodie.DA_Shirt_CryeG4Hoodie" \
  "Geronimo/Content/Characters/Shirts/CryeG4/SK_CryeG4Shirt.SK_CryeG4Shirt" 2>&1 | grep -vE "^\[|raw |game skeleton"

echo "=== 5. fabric slice override (arrays + material data)"
FAB=${FABRIC_MEAN:-0.18}
A=build/arrays/Geronimo/Content/Characters/Common
SRC="E:/Geronimo_Kit_Textures/Outfit arrays (what the outfit material reads)"
[ -f Source/GameDA/Geronimo/Content/Characters/Common/DA_MaterialData_Characters.uasset ] || 
  "$RETOC" to-legacy --no-shaders --version UE5_7 -f "Characters/Common/DA_MaterialData_Characters" "$GP" Source/GameDA | tail -1
for a in Diffuse IDMap Normal ORM; do
  [ -f "$A/$a.uasset" ] || "$RETOC" to-legacy --no-shaders --version UE5_7 -f "Characters/Common/$a." "$GP" build/arrays | tail -1
done
"$PARSER" hoodieslice "$SRC" 84 Source/FabricSlice "$FAB" | tail -1
rm -rf build/override_stage build/override_zen
for spec in "Diffuse PF_DXT5 diffuse" "IDMap PF_DXT5 idmap" "Normal PF_BC5 normal" "ORM PF_DXT1 orm"; do
  set -- $spec
  "$PARSER" texarray add "$A/$1.uasset" $2 107 build/override_stage "Source/FabricSlice/$3.png" | grep -E "read back|expected|Exception"
done
"$PARSER" matdata add Source/GameDA/Geronimo/Content/Characters/Common/DA_MaterialData_Characters.uasset build/override_stage /G4Hoodie/MI_G4Hoodie_Fabric 107 | tail -1
mkdir -p build/override_zen
"$RETOC" to-zen --version UE5_7 build/override_stage build/override_zen/zzz_G4Hoodie_P.utoc | tail -1 || true
[ -s build/override_zen/zzz_G4Hoodie_P.utoc ] || { echo "override to-zen failed"; exit 1; }
rm -rf Paks; mkdir -p Paks; cp build/override_zen/zzz_G4Hoodie_P.* Paks/
ls -la Paks
