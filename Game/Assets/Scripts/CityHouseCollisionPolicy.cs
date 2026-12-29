using System.Collections.Generic;
using UnityEngine;

namespace Panos.City
{
    // Generator-certified legacy STATIC FACADE groups only. Four exact FBX
    // roots, 30 identified collider nodes, sibling indices and triangle counts.
    // All malls, mixed/unknown site, ground, road, rail, parking and props stay on.
    // No prefix inference; future dedicated hulls require an explicit review.
    internal static class CityHouseCollisionPolicy
    {
        private static readonly Dictionary<string,(string root,Dictionary<string,(int sibling,int triangles,int vertices,int submeshes)> meshes)> Houses=new()
        {
            ["191090321408"]=("Shakhterov68",new()
            {
                ["S68_Avenue"]=(0,40320,80640,8),
                ["S68_BowTowers"]=(5,28260,53640,6),
                ["S68_Courtyard"]=(6,43224,86448,8),
                ["S68_EndWalls"]=(7,12888,25776,8),
                ["S68_Lettering"]=(30,46180,47556,10),
            }),
            ["89918213120"]=("Shakhterov68A",new()
            {
                ["S68A_CourtyardWall"]=(2,34128,68256,13),
                ["S68A_ExteriorGlazing_1"]=(14,5116,10176,12),
                ["S68A_ExteriorGlazing_2"]=(15,5092,10128,12),
                ["S68A_ExteriorGlazing_3"]=(16,5140,10224,12),
                ["S68A_ExteriorGlazing_4"]=(17,5116,10176,12),
                ["S68A_ExteriorGlazing_5"]=(18,5140,10224,12),
                ["S68A_ExteriorWall"]=(20,34668,69336,13),
                ["S68A_FlatGlazing_1"]=(21,1848,3696,7),
                ["S68A_FlatGlazing_2"]=(22,1848,3696,7),
                ["S68A_FlatGlazing_3"]=(23,1848,3696,7),
                ["S68A_FlatGlazing_4"]=(24,1848,3696,7),
                ["S68A_FlatGlazing_5"]=(25,1848,3696,7),
                ["S68A_Lettering"]=(26,3972,4136,3),
                ["S68A_Stairwell_1"]=(40,5392,10440,10),
                ["S68A_Stairwell_2"]=(41,5392,10440,10),
                ["S68A_Stairwell_3"]=(42,5392,10440,10),
                ["S68A_Stairwell_4"]=(43,5392,10440,10),
                ["S68A_Stairwell_5"]=(44,5392,10440,10),
            }),
            ["89918229504"]=("Shakhterov97",new()
            {
                ["S97_Avenue"]=(0,25204,49736,13),
                ["S97_Lettering"]=(4,47804,48924,5),
                ["S97_Shell"]=(8,1488,2868,4),
            }),
            ["89918258176"]=("Shakhterov95",new()
            {
                ["S95_Avenue"]=(0,24004,47376,13),
                ["S95_Courtyard"]=(1,33476,66488,11),
                ["S95_Lettering"]=(3,74184,75429,9),
                ["S95_Shell"]=(5,1488,2976,5),
            }),
        };
        internal static bool HasHouse(string id,GameObject prefab)=>id!=null&&prefab&&Houses.TryGetValue(id,out var profile)&&prefab.name==profile.root;
        internal static bool Admits(string id,Transform model,MeshCollider collider)
        {
            if(!collider||!model||!Houses.TryGetValue(id,out var profile)||
                model.name!=profile.root+"(Clone)"||collider.transform.parent!=model||
                collider.convex||collider.cookingOptions!=(MeshColliderCookingOptions)30)return false;
            var mesh=collider.sharedMesh;
            if(!mesh||collider.name!=mesh.name||!profile.meshes.TryGetValue(mesh.name,out var slot)||
                collider.transform.GetSiblingIndex()!=slot.sibling||mesh.vertexCount!=slot.vertices||mesh.subMeshCount!=slot.submeshes||
                !collider.TryGetComponent<MeshFilter>(out var filter)||filter.sharedMesh!=mesh)return false;
            ulong indices=0;
            for(int i=0;i<mesh.subMeshCount;i++)
            {
                if(mesh.GetTopology(i)!=MeshTopology.Triangles)return false;
                indices+=mesh.GetIndexCount(i);
            }
            return indices==(ulong)slot.triangles*3;
        }
    }
}
