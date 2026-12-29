"""Generate shared tiling tangent-space normal maps from authored procedural albedo.
Blender -b -t 2 -P Tools/City/aurora4_14_normals.py
"""
from pathlib import Path
import bpy,numpy as np
root=Path(__file__).resolve().parents[2]/'Game/Assets/City/Buildings/AuroraShared'
for key,strength in [('brick',3.2),('plaster',.42),('asphalt',.58),('pavers',2.2),('roof',.65)]:
    src=bpy.data.images.load(str(root/(key+'.png')),check_existing=True)
    w,h=src.size;v=np.array(src.pixels[:],dtype=np.float32).reshape(h,w,4)[:,:,0]
    dx=(np.roll(v,-1,axis=1)-np.roll(v,1,axis=1))*strength
    dy=(np.roll(v,-1,axis=0)-np.roll(v,1,axis=0))*strength
    normals=np.stack([-dx,-dy,np.ones_like(v)],axis=2);normals/=np.linalg.norm(normals,axis=2,keepdims=True)
    rgba=np.ones((h,w,4),dtype=np.float32);rgba[:,:,:3]=normals*.5+.5
    img=bpy.data.images.new(key+'_normal',w,h);img.colorspace_settings.name='Non-Color'
    img.pixels.foreach_set(rgba.ravel());img.filepath_raw=str(root/(key+'_normal.png'));img.file_format='PNG';img.save()
    print(img.filepath_raw,flush=True)
