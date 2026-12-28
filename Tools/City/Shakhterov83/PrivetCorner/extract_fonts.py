import bpy
from pathlib import Path
W=Path(__file__).resolve().parent
for f in bpy.data.fonts:
    if f.packed_file:
        (W/Path(f.filepath).name).write_bytes(f.packed_file.data)
