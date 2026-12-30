from pathlib import Path
import bpy
root=Path(__file__).resolve().parents[3]
atlas=root/'Game/Assets/City/Buildings/South12/South12_Atlas.png'
for f in sorted((root/'editable').glob('House_*.blend')):
 bpy.ops.wm.open_mainfile(filepath=str(f))
 image=next(i for i in bpy.data.images if i.name.startswith('South12_Atlas'))
 if image.packed_file:image.unpack(method='REMOVE')
 image.filepath=str(atlas);image.reload();image.pack()
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(f),compress=True)
