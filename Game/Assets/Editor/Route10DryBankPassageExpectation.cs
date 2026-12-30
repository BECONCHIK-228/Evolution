using UnityEngine;
namespace Panos.CityEditor
{
    // Frozen reference derived from the two mapped layer-0 underpasses.
    // The dry-bank expectation is independent of the runtime terrain renderer.
    internal static class Route10DryBankPassageExpectation
    {
        static readonly Vector3[][] Axes={
            new Vector3[]{
                new(-1983.3939f,-88.00000f,-2292.9172f),
                new(-1977.1553f,-76.75608f,-2283.5628f),
                new(-1973.2222f,-68.20577f,-2275.9708f),
                new(-1971.1292f,-58.82978f,-2266.8314f),
                new(-1971.9575f,-48.66587f,-2256.7013f),
                new(-1985.9257f,-26.94704f,-2240.0701f),
                new(-2024.2261f,17.93566f,-2216.6706f),
                new(-2029.9234f,24.52836f,-2213.3533f),
                new(-2041.6278f,36.33171f,-2211.8282f),
                new(-2052.3142f,47.15124f,-2213.5203f),
                new(-2088.3495f,88.00000f,-2194.2829f),
            },
            new Vector3[]{
                new(-1832.3017f,-88.00000f,-1711.0300f),
                new(-1829.8979f,-75.44172f,-1723.3561f),
                new(-1817.7951f,-48.06420f,-1747.9132f),
                new(-1812.2685f,-34.82210f,-1759.9469f),
                new(-1802.3156f,-20.34016f,-1770.4667f),
                new(-1759.8672f,27.98608f,-1793.5656f),
                new(-1750.3253f,38.04159f,-1796.7382f),
                new(-1727.2389f,62.61789f,-1788.3113f),
                new(-1716.8687f,73.01178f,-1787.6100f),
                new(-1703.3178f,87.14599f,-1791.6286f),
                new(-1702.5692f,88.00000f,-1792.0395f),
            },
        };
        static float Smooth(float u){u=Mathf.Clamp01(u);return u*u*(3-2*u);}
        static float DryCorner(float x,float z)
        {
            float result=0;
            foreach(var axis in Axes)
            {
                float best=float.PositiveInfinity,station=0;
                for(int i=1;i<axis.Length;i++)
                {
                    var a=axis[i-1];var b=axis[i];
                    float dx=b.x-a.x,dz=b.z-a.z,u=Mathf.Clamp01(((x-a.x)*dx+(z-a.z)*dz)/Mathf.Max(.000001f,dx*dx+dz*dz));
                    float rx=x-a.x-u*dx,rz=z-a.z-u*dz,d=rx*rx+rz*rz;
                    if(d<best){best=d;station=Mathf.Lerp(a.y,b.y,u);}
                }
                float distance=Mathf.Sqrt(best),grade=-4.25f*(1-Smooth((Mathf.Abs(station)-24)/64));
                if(grade<-.00001f&&distance<8.5f)
                    result=Mathf.Min(result,(grade-.16f*Mathf.Clamp01(-grade/.4f))*(1-Smooth((distance-3.4f)/5.1f)));
            }
            return result;
        }
        // Only when a dry-bank sample is actually inside the known finite excavation.
        // Mesh rays must equal the independent expected trench profile, not merely be low.
        internal static bool TryExpectedGround(Vector3 p,out float expected)
        {
            int x=Mathf.FloorToInt(p.x),z=Mathf.FloorToInt(p.z);
            float u=p.x-x,v=p.z-z;
            float a=DryCorner(x,z),b=DryCorner(x,z+1),c=DryCorner(x+1,z+1),d=DryCorner(x+1,z);
            expected=v>=u?a+(c-b)*u+(b-a)*v:a+(d-a)*u+(c-d)*v;
            return expected<-.0005f;
        }
    }
}
