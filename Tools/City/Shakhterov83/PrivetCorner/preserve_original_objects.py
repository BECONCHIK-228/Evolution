# Preserve base source objects exactly, despite Blender platform-level floating
# round-off on regenerated rods/fonts. Only the named corner changes.
BASE=Path(os.environ.get('S83_BASE_BLEND',W/'base.blend'))
assert BASE.is_file()
with bpy.data.libraries.load(str(BASE),link=False) as (source,dest):dest.objects=list(source.objects)
loaded=list(dest.objects);baseMeshes={};baseMats=set();baseDatas=[]
for ob in loaded:
 if not ob or ob.type!='MESH':continue
 me=ob.data;baseDatas.append(me)
 for m in me.materials:baseMats.add(m)
 baseMeshes[ob.name]={'v':[tuple(q.co)for q in me.vertices],'f':[list(q.vertices)for q in me.polygons],'uv':[[tuple(me.uv_layers.active.data[j].uv)for j in q.loop_indices]for q in me.polygons]}
for ob in loaded:
 if ob:bpy.data.objects.remove(ob,do_unlink=True)
for me in baseDatas:
 if me.users==0:bpy.data.meshes.remove(me)
# Remove orphan copied mats only, not the live generated Mats registry.
for m in baseMats:
 if m not in Mats.values() and m.users==0:bpy.data.materials.remove(m)
import struct
from collections import defaultdict,deque
def float32(x):return struct.unpack('<f',struct.pack('<f',float(x)))[0]
def coord(v):return tuple(round(float32(x),4)for x in v)
def fkey(B,f):return tuple(sorted(coord(B['v'][i])for i in f))
def filtered_mixed(old,new,expected_new_add=0):
 # Match regenerated subset faces to exact old face geometry, preserving old
 # winding, UVs and vertex values. Remaining only new threshold six faces.
 by=defaultdict(deque)
 for i,f in enumerate(old['f']):by[fkey(old,f)].append(i)
 oldset=set();newids=[]
 for i,f in enumerate(new['f']):
  key=fkey(new,f)
  if by[key]:oldset.add(by[key].popleft())
  else:newids.append(i)
 assert len(newids)==expected_new_add,('unexpected mixed subgroup changes',new.get('group'),len(newids),expected_new_add)
 v=[];faces=[];uv=[];maps={}
 for B,ids,tag in [(old,sorted(oldset),'old'),(new,newids,'new')]:
  for i in ids:
   f=B['f'][i];nf=[]
   for j in f:
    k=(tag,j)
    if k not in maps:maps[k]=len(v);v.append(B['v'][j])
    nf.append(maps[k])
   faces.append(nf);uv.append(B['uv'][i])
 return dict(v=v,f=faces,uv=uv)
restored=0;mixed=[]
for name,b in batches.items():
 bn=b['group'] if '_Collision' in b['group'] else name
 old=baseMeshes.get(bn)
 if old is None:continue
 if name.startswith('Privet_'):continue
 if name.startswith(('north-outer-6-balconies__','Avenue_Balcony_05__')) or bn=='EntrySteps_Collision':
  result=filtered_mixed(old,b,6 if bn=='EntrySteps_Collision' else 0);b.update(result);mixed.append((name,len(result['f'])))
 elif name=='RetailEmblems__signWhite':
  # The discarded old Siberian zig-zags occurred at the end of this exact batch.
  nv,nf=len(b['v']),len(b['f']);assert all(max(f)<nv for f in old['f'][:nf]);b.update(v=old['v'][:nv],f=old['f'][:nf],uv=old['uv'][:nf]);mixed.append((name,len(b['f'])))
 else:
  assert (len(old['v']),len(old['f']))==(len(b['v']),len(b['f'])),('unintended object count change',name)
  b.update(old);restored+=1
 # For preserved preexisting labels, mathematically reflect each original
 # vertex range about its exact facade-centered tangent only in export.
 # New curved label keeps its nonlinear alternate mapping generated separately.
 for r in labelInfos.get(name,[]):
  c=Vector(r['center']);u=Vector(r['axis']).normalized();alt=[]
  for v in b['v'][r['start']:r['start']+r['count']]:
   q=Vector(v);alt.append(tuple(q-2*(q-c).dot(u)*u))
  r['vertices']=alt
print('BASE EXACT RESTORED',restored,'mixed subset groups',mixed,flush=True)
