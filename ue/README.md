Copies of the UEMaps editor scripts `build.sh` runs from `E:\Geronimo MODS\UEMaps\scripts` (the UE 5.7 cook
project, kept in the main tree). `make_g4hoodie.sh` wipes the plugin content and the `/Game` stand-ins, then runs
`make_g4hoodie.py` in the editor: mesh import + LODs, stand-ins on game paths (never cooked, see the main README),
the hoodie fabric material instance and the placeholder item.
