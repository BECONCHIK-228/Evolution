using System;
using System.Linq;
using UnityEditor.SceneManagement;
using UnityEngine;
using Panos.City;
using Layer=Panos.City.CityGroundClearance.Layer;
using Stamp=Panos.City.CityGroundClearance.Stamp;

namespace Panos.CityEditor
{
    internal static class CityGroundModuleChecks
    {
        public static void Check()
        {
            if(!Application.isBatchMode)throw new InvalidOperationException("Run in disposable batch project.");
            void Require(bool ok,string detail){if(!ok)throw new InvalidOperationException("GroundModule: "+detail);}
            EditorSceneManager.OpenScene(CityProject.ScenePath);
            var city=UnityEngine.Object.FindFirstObjectByType<CityWorld>();
            var centre=new Vector3(3000,0,3564);
            city.ShowArea(centre,1);
            try
            {
                var chunk=city.LoadedChunk(city.CellAt(centre));
                foreach(var kind in new[]{"ParkWalkPaving","RoadKit/Sidewalk"})
                {
                    bool pavers=kind=="ParkWalkPaving";
                    var pt=pavers?centre:centre+Vector3.forward*6;
                    var module=chunk.SpawnProp(new CityOverrides.Prop{id=kind,kind=kind,scale=1,position=pt-(pavers?Vector3.zero:Vector3.forward*2.5f)});
                    var reference=module.GetComponentsInChildren<BoxCollider>().Single(b=>b.enabled);
                    var material=reference.sharedMaterial;
                    float Sample(float x,bool before=false)
                    {
                        Physics.SyncTransforms();
                        foreach(var h in Physics.RaycastAll(pt+Vector3.right*x+Vector3.up*2,Vector3.down,3))
                            if(h.collider.transform.IsChildOf(module))
                            {
                                Require(h.collider.sharedMaterial==material,"friction "+kind);
                                if(!before)Require(h.collider is MeshCollider,"remnant primitive "+kind);
                                return h.point.y;
                            }
                        return float.NaN;
                    }
                    var y=Sample(1.13f,true);
                    Require(!float.IsNaN(y)&&!float.IsNaN(Sample(0,true)),"initial solid");
                    void Cut(float x,Layer layer)
                    {
                        city.ApplyGroundClearanceAppend(new[]{new Stamp{center=new Vector2(pt.x+x,pt.z),square=true,radius=.25f,layers=layer}});
                        Physics.SyncTransforms();
                    }
                    Cut(0,Layer.Markings);
                    Require(Mathf.Abs(Sample(1.13f,true)-y)<.00015f&&reference.enabled,"wrong-layer cut");
                    Cut(0,Layer.Walks);
                    Require(float.IsNaN(Sample(0)),"first hole");
                    Require(Mathf.Abs(Sample(1.13f)-y)<.00015f,"seam changed collider elevation outside first hole");
                    Cut(-.8f,Layer.Walks);
                    Require(float.IsNaN(Sample(0))&&float.IsNaN(Sample(-.8f)),"second hole");
                    Require(Mathf.Abs(Sample(1.13f)-y)<.00015f,"seam changed collider elevation outside second hole");
                    Require(module.GetComponentsInChildren<MeshCollider>().Count(c=>c.enabled)==1,"one physical mesh");
                    if(pavers)
                    {
                        var c=module.GetComponentsInChildren<MeshCollider>().Single(x=>x.enabled);
                        Require(c.sharedMesh.subMeshCount==1&&c.sharedMesh.triangles.Length<400,"must not cook paver artwork");
                    }
                }
                Debug.Log("CITY_GROUND_MODULE_PASS approved paver and RoadKit, original level on grout, partial/repeat cut, layer isolation, light hull, physics material");
            }
            finally{city.Clear();}
        }
    }
}
