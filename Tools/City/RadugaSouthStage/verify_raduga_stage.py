import struct,sys,math,pathlib
f=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else "RadugaSouthStage.bytes").open("rb")
magic,version,count=struct.unpack("<4sII",f.read(12));assert magic==b"RDS4" and version==1
def s():return f.read(struct.unpack("<H",f.read(2))[0]).decode()
samples=[(x,-t)for t in [.5,6,25,40,76,110,149.5,150.5,166,208,233,242.5] for x in [-9.37,-4.87,4.87,9.37]]
hits={p:set() for p in samples}
totalv=totali=0;names=[]
for i in range(count):
 name,mat,house=s(),s(),s();solid,road=struct.unpack("<BB",f.read(2));nv,ni=struct.unpack("<II",f.read(8))
 assert nv>=3 and ni>=3 and ni%3==0
 vs=list(struct.iter_unpack("<5f",f.read(nv*20)));ix=list(struct.unpack("<"+"I"*ni,f.read(ni*4)))
 assert all(j<nv for j in ix) and all(math.isfinite(x)for p in vs for x in p)
 totalv+=nv;totali+=ni;names.append(name)
 assert not house and "street_trees" not in name and "parked_cars" not in name and "house_" not in name
 if name.startswith(("college_entry_","east_shop_parking_","east_walk_","east_verge_","east_stop_plaza_","median_slabs_")):
  for a,b,c in zip(ix[::3],ix[1::3],ix[2::3]):
   pa,pb,pc=vs[a],vs[b],vs[c];det=(pb[2]-pa[2])*(pc[0]-pa[0])-(pb[0]-pa[0])*(pc[2]-pa[2]);assert det>0,(name,det)
 if name.startswith("road_"):
  for a,b,c in zip(ix[::3],ix[1::3],ix[2::3]):
   pa,pb,pc=vs[a],vs[b],vs[c];det=(pb[2]-pa[2])*(pc[0]-pa[0])-(pb[0]-pa[0])*(pc[2]-pa[2]);assert det>0,(name,det)
   for sample in samples:
    x,z=sample
    def side(p,q):return (q[0]-p[0])*(z-p[2])-(q[2]-p[2])*(x-p[0])
    signs=[side(pa,pb),side(pb,pc),side(pc,pa)]
    if max(signs)<1e-6 or min(signs)>-1e-6:hits[sample].add(name)
assert all(len(n)==1 for n in hits.values()),hits
assert not f.read()
for prefix in ["road_east","road_west","four_continuous_rails","bus_shelter","rounded_driveway_curbs","west_parking_apron","east_walk","east_stop_plaza"]:
 assert any(n.startswith(prefix) for n in names),prefix
print(f"RADUGA_STAGE_STATIC_PASS: {count} groups, {totalv} vertices, {totali//3} triangles, {len(samples)}/{len(samples)} road sample rays, no trees, cars or new buildings.")
