"""Replacement of only the bronze casting in existing FriendshipPark batches.
Execute once after park_details.py has populated 'Memorial'. Place accompanying
memorial_cast.json in Tools/City/FriendshipPark. All original plinth, plaque,
collision, path and orientation geometry are retained; only cast material replaced.
"""
import json as _memorial_json
from pathlib import Path as _MemorialPath

def _replace_memorial_bronze():
    _f=_MemorialPath("Tools/City/FriendshipPark/memorial_cast.json")
    if not _f.is_file():
        raise FileNotFoundError("New memorial cast mesh not found: "+str(_f))
    _j=_memorial_json.loads(_f.read_text())
    _r=_j["report"]
    assert _r["nonmanifold_edges"]==0 and _r["near_zero_faces"]==0
    assert len(_j["faces"])==_r["triangles"]==21900
    assert len(_j["verts"])==_r["vertices"]==10930
    _v,_f0,_m,_uv=batches["Memorial"]
    _k=[i for i,c in enumerate(_m) if not c.startswith("bronze")]
    _used=sorted({n for i in _k for n in _f0[i]})
    _remap={old:new for new,old in enumerate(_used)}
    batches["Memorial"]=( [_v[i] for i in _used],
        [tuple(_remap[n] for n in _f0[i]) for i in _k],
        [_m[i] for i in _k], [_uv[i] for i in _k])
    # s→v and t→u swaps planar handedness, reverse winding.
    _xyz=[(hub[0]+t,hub[1]+s,z) for s,t,z in _j["verts"]]
    _tri=[tuple(reversed(f)) for f in _j["faces"]]
    add("bronzeMemorial",_xyz,_tri,part="Memorial")
    print("Memorial new sculpt:",len(_xyz),"vertices",len(_tri),"triangles, retained",len(_k),"nonbronze original faces",flush=True)
_replace_memorial_bronze()
