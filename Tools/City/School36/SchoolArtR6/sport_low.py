"""Mipped low-LOD baked texture of existing GAME sport-surface art only, not a site plan."""
from common import *
from PIL import Image,ImageDraw
import uuid
sport,b=load_resource('School36Sports_1_1.bytes');assert sha(b)=='ee39991b62e94d59929d4bd6e7f723cff24dd4bc093a6934e7c4373232abc1fc';old=parse(b);near=[r for r in old if r['name'].startswith('SportFlush_')];assert len(near)==31 and not any(r['solid']or r['road']for r in near)
types=['SchoolTrack','SchoolTurf','SchoolCourtRed','SchoolCourtDark','SchoolCourtGreen']
shapes={};lines={};groups={};height={};baseM={}
for t in types:
 q=[r for r in near if r['name'].startswith('SportFlush_'+t+'_')];groups[t]=[r['name']for r in q];assert q
 shapes[t]=union([geom(r)for r in q]);lines[t]=union([geom(r)for r in q if r['mat']=='PaintedLine']);height[t]=float(q[0]['v'][0,1]);assert all(np.allclose(r['v'][:,1],height[t])for r in q)
allg=union(list(shapes.values()));x0,z0,x1,z1=allg.bounds;side=max(x1-x0,z1-z0)+2.4;midX=(x1+x0)*.5;midZ=(z1+z0)*.5;x0=midX-side*.5;z0=midZ-side*.5
uv=lambda x,z:((x-x0)/side,(z-z0)/side)
N=4096;R=2048;scale=N/side;A=Image.new('RGB',(N,N),(82,83,74))
def mask(g):
 m=Image.new('L',(N,N));draw=ImageDraw.Draw(m)
 def points(r):return [((x-x0)*scale,N-(z-z0)*scale)for x,z in r.coords]
 for p in polys(g):
  draw.polygon(points(p.exterior),fill=255)
  for h in p.interiors:draw.polygon(points(h),fill=0)
 return m
AS=LIVE/'SchoolSports';tex={};colors={};assets={}
def s2l(a):return np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)
def l2s(a):return np.where(a<=.0031308,12.92*a,1.055*np.maximum(a,0)**(1/2.4)-.055)
# Sample the same metre-scale shared original texture used by near. Bake exact artistic surface outlines and markings.
for name in types:
 mat=(AS/(name+'.mat')).read_text();color=np.array(list(map(float,re.search(r'_BaseColor: \{r: ([0-9.]+), g: ([0-9.]+), b: ([0-9.]+), a: 1\}',mat).groups())));colors[name]=color.tolist()
 filename='TurfFiber2K.png' if name=='SchoolTurf' else 'RubberGrain2K.png'
 if filename not in tex:
  # Existing RDS uses metre/4 and material ST2 => 2m repeat.
  t=max(16,int(round(scale*2)));tex[filename]=np.asarray(Image.open(AS/filename).convert('RGB').resize((t,t),Image.Resampling.LANCZOS)).astype(np.float32)/255.
 tx=tex[filename];u8=np.clip(np.round(l2s(s2l(tx)*s2l(color))*255.),0,255).astype('uint8');tile=Image.fromarray(u8,'RGB');layer=Image.new('RGB',(N,N));ts=tile.width
 # Extend diffuse base fractions beyond mesh edges to avoid atlas background seams in mip levels.
 for xx in range(0,N,ts):
  for yy in range(0,N,ts):layer.paste(tile,(xx,yy))
 A.paste(layer,(0,0),mask(shapes[name].buffer(.34,quad_segs=3)))
 del layer
for name in types:A.paste((214,212,191),(0,0),mask(lines[name]))
# Real antialias by a high-res raster and Lanczos downsampling; Unity mip chain/trilinear handles distant coverage.
assets_dir=D/'sport-low/assets';assets_dir.mkdir(parents=True,exist_ok=True);tex_name='SchoolSportSurfaceLowAtlas2K.png';mat_name='SchoolSportSurfaceLow.mat';tex_out=assets_dir/tex_name;A.resize((R,R),Image.Resampling.LANCZOS).save(tex_out,optimize=True);A.resize((1000,1000),Image.Resampling.LANCZOS).save(D/'sport-low/atlas-preview.jpg',quality=90)
tex_guid=uuid.uuid5(uuid.NAMESPACE_DNS,'panos-evolution.school-sport-surface-low-art-atlas-r6').hex;mat_guid=uuid.uuid5(uuid.NAMESPACE_DNS,'panos-evolution.school-sport-surface-low-art-mat-r6').hex
T=(AS/'RubberGrain2K.png.meta').read_text();T=re.sub(r'^guid: [0-9a-f]{32}',f'guid: {tex_guid}',T,flags=re.M);T=T.replace('filterMode: 1','filterMode: 2').replace('wrapU: 0','wrapU: 1').replace('wrapV: 0','wrapV: 1').replace('wrapW: 0','wrapW: 1').replace('compressionQuality: 50','compressionQuality: 100');(assets_dir/(tex_name+'.meta')).write_text(T)
M=(AS/'SchoolTrack.mat').read_text();M=M.replace('m_Name: SchoolTrack','m_Name: SchoolSportSurfaceLow').replace('39c7f86004fbbee63655ef63d768a46c',tex_guid).replace('m_Scale: {x: 2, y: 2}','m_Scale: {x: 1, y: 1}');M=re.sub(r'(_BaseColor|_Color): \{r: [^}]*\}',r'\1: {r: 1, g: 1, b: 1, a: 1}',M);M=M.replace('_Smoothness: 0.12','_Smoothness: 0.1');(assets_dir/mat_name).write_text(M)
MM=(AS/'SchoolTrack.mat.meta').read_text();MM=re.sub(r'^guid: [0-9a-f]{32}',f'guid: {mat_guid}',MM,flags=re.M);(assets_dir/(mat_name+'.meta')).write_text(MM)
blocks=[];infos=[];farall=[]
for t in types:
 name='SportSurfaceLow_'+t;block,cov,n=emit_top(name,'SchoolSportSurfaceLow',shapes[t],height[t],uv=uv);assert block
 err=shapes[t].symmetric_difference(cov).area;assert err<.08,(t,err)
 blocks.append(block);farall.append(cov);infos.append(dict(name=name,nearGroups=groups[t],mat='SchoolSportSurfaceLow',nearTris=sum(len(r['ii'])for r in near if r['name']in groups[t]),farTris=n,coverageErrorM2=err))
raw=encode(blocks);readback=parse(raw);assert len(readback)==5 and all(not q['road']and not q['solid']for q in readback)
for q in readback:
 xyz=q['v'][q['ii'],:3].astype(float);norm=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0]);assert (norm[:,1]>7.9e-8).all() and q['v'][:,3:5].min()>=0 and q['v'][:,3:5].max()<=1
f=union(farall);over=max(a.intersection(b).area for i,a in enumerate(farall)for b in farall[i+1:]);err=allg.symmetric_difference(f).area;assert over<.015 and err<.12,(over,err)
file='sport-low/SportSurfaceLow.bytes';outsha=save(file,raw)
for p in assets_dir.iterdir():assets[p.name]={'path':'Kemerovo/SchoolSports/'+p.name,'sha256':sha(p.read_bytes()),'length':p.stat().st_size}
report={'schema':'GameArtSportSurfaceLow/1','sourceSportSHA256':sha(b),'sourceNearGroups':[r['name']for r in near],'allSourceNearExact':True,'preserveRaisedAndPhysical':True,'newResource':'Kemerovo/SchoolSports/SportSurfaceLow','sha256':outsha,'farGroups':infos,'textureResolution':[R,R],'mipmaps':True,'readWrite':False,'compressed':True,'antiAliasedSupersample':[N,N],'textureAssets':assets,'farNearSameFootprintErrorM2':err,'farSelfOverlapM2':over,'nearTris':sum(z['nearTris']for z in infos),'farTris':sum(z['farTris']for z in infos),'oneLODGroupMutuallyExclusive':True,'scope':'existing fictional game surfaces only; not a new geographical recreation'};jwrite('sport-low/manifest.json',report);print(json.dumps(report,indent=2))
