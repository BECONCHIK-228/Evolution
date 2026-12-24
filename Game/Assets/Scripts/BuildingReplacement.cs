using System;
using System.Collections.Generic;
using UnityEngine;
namespace Panos
{
    public sealed class BuildingReplacement : ScriptableObject
    {
        [Serializable] public sealed class TileCut { public int tile; public int[] triangles; }
        public Vector3 origin;
        public Vector3 offset;
        public Vector3 Position => origin+offset;
        public string displayName;
        public GameObject model;
        public List<TileCut> cuts=new List<TileCut>();
        public static Dictionary<int,HashSet<int>> Cuts()
        {
            var result=new Dictionary<int,HashSet<int>>();
            foreach(var edit in Resources.LoadAll<BuildingReplacement>("BuildingEdits"))
                if(edit.model) foreach(var cut in edit.cuts)
                {
                    if(!result.TryGetValue(cut.tile,out var set)) result[cut.tile]=set=new HashSet<int>();
                    foreach(int i in cut.triangles)set.Add(i);
                }
            return result;
        }
        public static int[] Filter(int[] indices,HashSet<int> cut)
        {
            if(cut==null || cut.Count==0)return indices;
            var output=new List<int>();
            for(int i=0;i<indices.Length;i+=3) if(!cut.Contains(i/3))
            {output.Add(indices[i]);output.Add(indices[i+1]);output.Add(indices[i+2]);}
            return output.ToArray();
        }
        public static void SpawnAll(Transform parent)
        {
            foreach(var edit in Resources.LoadAll<BuildingReplacement>("BuildingEdits"))
                if(edit.model) Instantiate(edit.model,edit.Position,Quaternion.identity,parent);
        }
    }
}
