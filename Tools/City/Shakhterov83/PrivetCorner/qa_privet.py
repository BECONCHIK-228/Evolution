import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import intersect_point_tri_2d
W=Path(__file__).parent.resolve()
key=sys.argv[sys.argv.index('--')+1]; p=json.loads((W/f'house-{key}-placement.json').read_text())
raw=json.loads((W/'snap/raw'/f"House_{p['id']}-source.json").read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(W/'stage'/p['fbxPath']),use_custom_normals=True)
S=bpy.context.scene
colliders={};objects=[o for o in S.objects if o.type=='MESH']
vcount=0;tri=0;mat=set();mins=[math.inf]*3;maxs=[-math.inf]*3
for o in objects:
    M=o.matrix_world; vs=[M@v.co for v in o.data.vertices]
    assert all(math.isfinite(c)for v in vs for c in v),o.name
    assert o.data.uv_layers.active is not None, o.name
    assert all(math.isfinite(c) for x in o.data.uv_layers.active.data for c in x.uv),o.name
    assert all(len(p.vertices)>=3 for p in o.data.polygons),o.name
    o.data.calc_loop_triangles()
    vcount+=len(vs);tri+=len(o.data.loop_triangles)
    for v in vs:
        vals=[v.x,-v.y,v.z]
        for j,c in enumerate(vals):mins[j]=min(mins[j],c);maxs[j]=max(maxs[j],c)
    if '_Collision' in o.name or any(m.name.endswith('_collision') for m in o.data.materials):
        print('COLLIDER',o.name)
        colliders[o.name.split('.')[0]]=BVHTree.FromPolygons(vs,[list(f.vertices)for f in o.data.polygons],all_triangles=False)
    else:
        mat|={x.name for x in o.data.materials}
expected={x['name'] for x in p['materials']}
assert mat==expected,(mat-expected,expected-mat)
assert len(objects)==p['stats']['fbxMeshes'],len(objects)
assert set(colliders)==set(p['stats']['colliders']),set(colliders)
# Independent geometric samples on exact source triangular footprint, using actual FBX
# collision geometry reimported, not the in-memory builder shapes.
ring=[Vector((x['x'],x['y']))for x in raw['rings'][0]['vertices']]
roofraw=[Vector((x['x'],x['y']))for x in raw['roof']]
Fstart=ring[6]if key=='83' else ring[1]
Fend=ring[10]if key=='83'else ring[2]
U=(Fend-Fstart).normalized();V=Vector((-U.y,U.x))
roofTop=lambda q: (17.47 if (q-Fstart).dot(V)<14.58 else 14.81) if key=='83' else 14.79
ray=lambda b,q: b.ray_cast(Vector((q.x,-q.y,30)),Vector((0,0,-1)),40)[0]
count=0
# barycentric interior points, deterministic 8 samples per source triangle.
for i in range(0,len(roofraw),3):
    a,b,c=roofraw[i:i+3]
    for alpha,beta in [(0.12,.12),(.23,.17),(.35,.25),(.11,.71),(.40,.41),(.68,.16),(.3,.4),(.05,.4)]:
        q=a*alpha+b*beta+c*(1-alpha-beta)
        h=roofTop(q);r=ray(colliders['HouseRoof_Collision'],q)
        assert r is not None and abs(r.z-h)<.004,(q,r,h)
        count+=1
# Exact peripheral exterior wall ray samples, excluding roof-height uncertainty.
wallN=0
for a,b in zip(ring,ring[1:]+ring[:1]):
    u=(b-a).normalized();v=Vector((-u.y,u.x));L=(b-a).length
    for t in (.13,.37,.63,.87):
        q=a+u*(L*t)-v*.8
        o=Vector((q.x,-q.y,2.1));dv=Vector((v.x,-v.y,0))
        result=colliders['HouseWall_Collision'].ray_cast(o,dv,1.7)
        assert result[0] is not None and abs(result[3]-.818)<.10,(a,b,t,result)
        wallN+=1
# Every predeclared entrance threshold must collide at its very top and toe and point at actual footprint.
stepCount=0;rampCount=0
pivot=Vector((raw['pivot']['x'],raw['pivot']['z']))
for e in p['entryThresholds']:
    q=Vector(e['doorWorld'])-pivot; toe=Vector(e['centreWorld'])-pivot
    towards=(toe-q).normalized()
    if e.get('flatThreshold'):continue
    r=ray(colliders['EntrySteps_Collision'],q+towards*.23)
    assert r is not None and abs(r.z-e['top'])<.003,(e,r)
    r=ray(colliders['EntrySteps_Collision'],toe-towards*.05)
    assert r is not None and .04<r.z<e['top'],(e,r)
    stepCount+=1
    if e.get('ramp'):
        rr=e['ramp'];a,b,c,d=map(lambda x:Vector(x)-pivot,rr['polygon'])
        for t in (.12,.4,.7,.9):
            c0=(a+b)*.5*(1-t)+(c+d)*.5*t
            h=.08*(1-t)+rr['top']*t; r=ray(colliders['EntryRamp_Collision'],c0)
            assert r is not None and abs(r.z-h)<.004,(e,t,r,h)
            rampCount+=1
# Exact native-coordinate contract; reimported final FBX BVHs, actual first hit.
extra=json.loads((W/'privet-physics-probes.json').read_text());resultRows=[]
for probe in extra['rays']:
    x,y,z=probe['origin'];dx,dy,dz=probe['direction'];o=Vector((x-pivot.x,-(z-pivot.y),y));d=Vector((dx,-dz,dy)).normalized();hits=[]
    for name,bvh in colliders.items():
        loc,normal,idx,dist=bvh.ray_cast(o,d,3.0)
        if loc is not None:hits.append((dist,name,loc,normal))
    hits.sort(key=lambda q:q[0]);assert hits,(probe,'no collider');dist,name,loc,n=hits[0];assert name==probe['mesh'] and abs(dist-probe['distance'])<probe['tolerance'],(probe,[(a,b,list(c))for a,b,c,_ in hits]);assert n.dot(d)<-.5,(probe,name,list(n),list(d))
    resultRows.append(dict(label=probe['label'],mesh=name,distance=dist,height=loc.z,normalDot=n.dot(d)))
(W/'privet-offline-directed-qa.json').write_text(json.dumps({'status':'PASS','rays':resultRows},indent=2));print('EXACT PRIVET FIRST HITS',len(resultRows),flush=True)
stats={'address':key,'FBXmeshes':len(objects),'vertices':vcount,'triangles':tri,'materials':len(mat),'collisionMeshes':len(colliders),'boundsRaw':list(zip(mins,maxs)),'roofRays':count,'wallRays':wallN,'entryRays':stepCount*2,'rampRays':rampCount,'status':'PASS'}
print('HOUSE_OFFLINE_QA',json.dumps(stats,ensure_ascii=False))
(W/f'qa-house-{key}.json').write_text(json.dumps(stats,indent=2))
