#!/bin/bash
# Rebuilds the G4Hoodie plugin content from scratch: wipes the plugin's assets and the /Game stand-ins on disk
# (the editor can't delete them cleanly once they reference each other), then runs make_g4hoodie.py.
cd "E:/Geronimo MODS/UEMaps"
G=Geronimo
rm -rf "$G/Mods/G4Hoodie/Content/"* \
       "$G/Content/Characters/Mannequins/Meshes/SK_Mannequin.uasset" \
       "$G/Content/Characters/Shirts/CryeG4/MI_CryeG4Shirt.uasset" \
       "$G/Content/Characters/Shirts/PCU_L5/MI_PCU_L5.uasset" \
       "$G/Content/Characters/Helmets/FastSF/MI_SuperHC_Padding.uasset" \
       "$G/Content/Gameplay/Customization/OutfitItem.uasset"
ED="/c/Program Files/Epic Games/UE_5.7/Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
"$ED" "E:/Geronimo MODS/UEMaps/Geronimo/Geronimo.uproject" -ExecutePythonScript="E:/Geronimo MODS/UEMaps/scripts/make_g4hoodie.py" \
  -unattended -nosplash -stdout -NoLogTimes > make_g4hoodie.log 2>&1
cat make_g4hoodie.txt
grep -E "Error|Traceback" make_g4hoodie.log | head -10
