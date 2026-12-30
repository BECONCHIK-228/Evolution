using UnityEngine;
using Finish=Panos.City.CityYardPlan.Finish;

namespace Panos.City
{
    /// Shared project assets; never instantiate a material per tile or load unused finishes.
    public static class CityYardFinishes
    {
        const string Folder="Kemerovo/YardFinishes/";
        static readonly string[] Names={"Mineral","Paving","Rose","Tan","Square","Concrete","Asphalt","Worn","Gravel","Dirt","Sand","Rubber","Grass"};
        internal static string Name(Finish finish)=>(uint)finish<(uint)Names.Length?Names[(int)finish]:Names[0];
        internal static Material Load(string name)=>Resources.Load<Material>(Folder+name);
        public static Material Load(Finish finish)=>Load(Name(finish));
#if UNITY_EDITOR
        static Texture2D swatches;
        public static Texture2D PreviewAtlas=>swatches?swatches:(swatches=Resources.Load<Texture2D>(Folder+"Swatches"));
        public static Rect PreviewUV(Finish finish)
        {
            int i=Mathf.Clamp((int)finish,0,Names.Length-1);
            const float edge=.5f/512;
            return new Rect(i%4*.25f+edge,(3-i/4)*.25f+edge,.25f-2*edge,.25f-2*edge);
        }
#endif
    }
}
