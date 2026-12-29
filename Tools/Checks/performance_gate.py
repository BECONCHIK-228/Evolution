#!/usr/bin/env python3
"""Compare native Unity inventory on identical scope/quality and paired CPU samples."""
import argparse,json,statistics,sys

SCOPE_FIELDS=("name","unity","platform","gpu","quality","lodBias","shadowDistance","renderScale",
              "x","z","range","cells")
COUNTERS=("residentTriangles","nearTriangles","farTriangles","nearVertices","farVertices",
          "renderers","nearRenderers","farRenderers","shadowRenderers","propertyBlockRenderers",
          "rigidbodyCount","meshColliders","collisionTriangles","convexMeshColliders","boxColliders",
          "capsuleColliders","sphereColliders","terrainColliders","otherColliders","triggers")
TOTALS=("residentTriangles","nearTriangles","farTriangles","uniqueMaterials","materialSlots",
        "meshColliders","convexMeshColliders","bodyCount","textureImporterCount")
TRACKS=("allCoarseTriangles","nearWindowFineTriangles","nearWindowCoarseTriangles",
        "allCoarseMeshes","nearWindowFineMeshes","nearWindowCoarseMeshes","materials","materialSlots")
def load(path):
    with open(path,encoding="utf-8") as f:return json.load(f)
def compare(a,b,allowed):
    failures=[];deltas=[];used=set()
    def metric(key,x,y):
        if x==y:return
        delta=y-x; reason=allowed.get(key)
        deltas.append({"metric":key,"baseline":x,"candidate":y,"delta":delta,
                       "approval":reason or ""})
        if delta>0:
            if reason:used.add(key)
            else:failures.append(f"{key}: {x} → {y} (+{delta}); justification missing")
    if a["schema"]!=b["schema"]:raise ValueError("inventory schema differs")
    aaa={r["name"]:r for r in a["scopes"]};bbb={r["name"]:r for r in b["scopes"]}
    if aaa.keys()!=bbb.keys():raise ValueError("inventory scopes differ")
    for scope,x in aaa.items():
        y=bbb[scope]
        for field in SCOPE_FIELDS:
            if x[field]!=y[field]:raise ValueError(f"{scope}: incompatible {field}")
        for key in TOTALS:metric(f"{scope}.total.{key}",x[key],y[key])
        xx={c["name"]:c for c in x["categories"]};yy={c["name"]:c for c in y["categories"]}
        if xx.keys()!=yy.keys():raise ValueError(f"{scope}: categories differ")
        for cat,m in xx.items():
            n=yy[cat]
            for key in COUNTERS:metric(f"{scope}.{cat}.{key}",m[key],n[key])
        for key in TRACKS:metric(f"{scope}.tram.{key}",x["tram"][key],y["tram"][key])
        # These are informative; byte estimates and material property blocks alone
        # are not a measured submission count, so do not impose absolute budgets.
        for key in ("textureMemoryEstimate","nestedLodRendererCount","instancingEnabledSlots",
                    "duplicateInstanceKeySlots","repeatedMaterialNameInstances","textureWarnings"):
            if x[key]!=y[key]:
                deltas.append({"metric":f"{scope}.informational.{key}","baseline":x[key],"candidate":y[key]})
    for key in allowed.keys()-used:
        failures.append("unused/non-matching explicit approval: "+key)
    return failures,deltas

def cpu_comparison(p):
    rows=p["samples"];fail=[];observations=[]
    for test in sorted(set(r["test"] for r in rows)):
        samples={r["mode"]:r for r in rows if r["test"]==test}
        if samples.keys()!=set(("A1","A2","B1","B2")):raise ValueError(test+" incomplete A/B/B/A")
        a=[samples["A1"]["p95Microseconds"],samples["A2"]["p95Microseconds"]]
        b=[samples["B1"]["p95Microseconds"],samples["B2"]["p95Microseconds"]]
        # Both candidate blocks must exceed the slower baseline plus its observed
        # repeat spread (at least a 5% timing noise allowance) to flag regression.
        high=max(a)+max(max(a)-min(a),statistics.median(a)*.05)
        if min(b)>high:fail.append(f"{test} p95 {b}us > noise-adjusted baseline {high:.3f}us")
        item={"test":test,"baselineP95Us":a,"candidateP95Us":b,
              "noiseAdjustedCeilingUs":high,"pairedP95Ratio":statistics.median(b)/statistics.median(a)}
        if p.get("gcThreadCounterVerified",False):
            ga=[samples["A1"]["bytesPerCall"],samples["A2"]["bytesPerCall"]]
            gb=[samples["B1"]["bytesPerCall"],samples["B2"]["bytesPerCall"]]
            if min(gb)>max(ga)+max(ga)-min(ga):
                fail.append(f"{test} managed allocation/call regression: {ga}→{gb}")
            item.update(gcMeasured=True,baselineBytesPerCall=ga,candidateBytesPerCall=gb)
        else:
            item.update(gcMeasured=False,gcNote="Mono counter failed allocation sentinel; use player ProfilerRecorder")
        if p.get("gcMarkerVerified",False):
            alloc={r["mode"]:r for r in p.get("gcAllocEvents",[]) if r["test"]==test and r["valid"]}
            if alloc.keys()!=set(("A1","A2","B1","B2")):raise ValueError(test+" incomplete verified GC marker A/B/B/A")
            ga=[alloc[k]["events"]/alloc[k]["calls"] for k in ("A1","A2")]
            gb=[alloc[k]["events"]/alloc[k]["calls"] for k in ("B1","B2")]
            if min(gb)>max(ga)+max(ga)-min(ga):
                fail.append(f"{test} allocation-event regression: {ga}→{gb}")
            item.update(gcEventCountMeasured=True,baselineGCAllocEventsPerCall=ga,candidateGCAllocEventsPerCall=gb,
                        gcMarkerNote="GC.Alloc positive and negative controls passed; events only, not bytes")
        else:item["gcEventCountMeasured"]=False
        observations.append(item)
    return fail,observations

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline",required=True);parser.add_argument("--candidate",required=True)
    parser.add_argument("--cpu-abba");parser.add_argument("--allow-growth",action="append",default=[],
        metavar="EXACT_SCOPE.CATEGORY.METRIC=REASON",help="Owner-reviewed specific content growth, not a blanket waiver")
    parser.add_argument("--output",required=True);args=parser.parse_args()
    allowed={}
    for rule in args.allow_growth:
        key,sep,reason=rule.partition("=")
        if not sep or not reason.strip() or "*" in key or key in allowed:parser.error("--allow-growth requires one concrete key=reason")
        allowed[key]=reason
    f,d=compare(load(args.baseline),load(args.candidate),allowed)
    cpu=[]
    if args.cpu_abba:
        cf,cpu=cpu_comparison(load(args.cpu_abba));f+=cf
    report={"status":"FAIL" if f else "PASS","violations":f,"inventoryChanges":d,"cpu":cpu,
            "note":"Not an FPS test; visual/physical regression tests and Windows player needed."}
    with open(args.output,"w",encoding="utf-8") as out:json.dump(report,out,ensure_ascii=False,indent=2)
    print(f"PERFORMANCE_GATE_{report['status']} {len(d)} changes; {len(f)} violations")
    for v in f:print(v)
    return 1 if f else 0
if __name__=="__main__":sys.exit(main())
