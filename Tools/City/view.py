"""Insert visible foliage instances into a temporary PE01 stream for the diagnostic renderer."""
import json
from relief import Relief
import struct,sys,math,subprocess
from pathlib import Path
import numpy as np
from PIL import Image
from io import BytesIO
RES=Path(__file__).resolve().parents[2]/'Game/Assets/Resources'
dtype=np.dtype([('pos','<f4',(3,)),('color','u1',(4,)),('uv','<f4',(2,))])
def render(camera,output,width,exe):
    x,y,z,yaw,pitch=camera
    scene=(RES/'Rudnichny.bytes').read_bytes()
    east=(RES/'RudnichnyEast.bytes').read_bytes()
    meta=json.loads((RES/'District.json').read_text(encoding='utf8'))
    terrain=Relief.from_meta(meta)
    models={}
    with (RES/'Grove.bytes').open('rb') as f:
        _,tile,n=struct.unpack('<4sii',f.read(12))
        for _ in range(n):
            key,lod,_,nv,ni=struct.unpack('<iiiii',f.read(20))
            models[key,lod]=np.fromfile(f,dtype=dtype,count=nv),f.read(ni*4)
    ang=math.radians(yaw)
    scratch=Path(output).with_suffix('.preview.bytes')
    with scratch.open('wb') as out:
        out.write(scene)
        out.write(east[12:])
        count=sum(struct.unpack_from('<i',part,8)[0] for part in (scene,east))
        for kind,xx,zz,h,a,s in struct.iter_unpack('<i5f',(RES/'Planting.bytes').read_bytes()[4:]):
            dist=math.hypot(xx-x,zz-z)
            if dist>680 or (xx-x)*math.sin(ang)+(zz-z)*math.cos(ang)<dist*.38-18:continue
            t=math.radians(a)
            verts,idx=models[kind,0 if dist<58 else 1 if dist<182 else 2]
            v=verts.copy()
            v['pos'][:,0]=xx+(verts['pos'][:,0]*math.cos(t)+verts['pos'][:,2]*math.sin(t))*h*s
            v['pos'][:,2]=zz+(verts['pos'][:,2]*math.cos(t)-verts['pos'][:,0]*math.sin(t))*h*s
            v['pos'][:,1]=terrain.height(xx,zz)+verts['pos'][:,1]*h
            out.write(struct.pack('<iiiii',0,0,0,len(v),len(idx)//4))
            out.write(v.tobytes());out.write(idx);count+=1
        out.seek(8);out.write(struct.pack('<i',count))
    raw=subprocess.check_output([exe,str(scratch),*[str(f) for f in camera],str(width*2)])
    im=Image.open(BytesIO(raw)).resize((width,width*9//16),Image.Resampling.LANCZOS)
    im.save(output);scratch.unlink()
if __name__=='__main__':render([float(p) for p in sys.argv[1:6]],sys.argv[6],int(sys.argv[7]),sys.argv[8])
