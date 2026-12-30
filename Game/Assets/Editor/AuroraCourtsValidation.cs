using System;
using System.Collections.Generic;
using System.Linq;
using Panos.City;
using UnityEngine;
namespace Panos.CityEditor
{
    // Called after a CityWorld.ShowArea covering the Aurora block, without loading a second scene.
    public static class AuroraCourtsValidation
    {
        static readonly Vector3[] Entry={
            new Vector3(836.1653f,0,1756.0472f),
            new Vector3(837.2481f,0,1761.9539f),
            new Vector3(840.2476f,0,1766.0469f),
            new Vector3(826.7588f,0,1777.1811f),
            new Vector3(816.9821f,0,1774.6368f),
            new Vector3(801.9858f,0,1782.3224f),
            new Vector3(746.4403f,0,1828.7348f),
            new Vector3(732.0206f,0,1836.3351f),
            new Vector3(719.6133f,0,1847.7737f),
            new Vector3(721.3202f,0,1857.3106f),
            new Vector3(872.4230f,0,1888.7641f),
            new Vector3(863.4290f,0,1872.2741f),
            new Vector3(854.4350f,0,1855.7851f),
            new Vector3(869.0840f,0,1920.6931f),
            new Vector3(873.1650f,0,1905.6931f),
            new Vector3(859.6280f,0,1955.4451f),
            new Vector3(864.3110f,0,1938.2331f),
            new Vector3(865.8740f,0,1986.7751f),
            new Vector3(858.2620f,0,1967.3521f),
            new Vector3(895.2150f,0,1909.7381f),
            new Vector3(802.7220f,0,1859.2901f),
            new Vector3(817.8260f,0,1862.9971f),
            new Vector3(803.0210f,0,1888.8441f),
            new Vector3(820.6540f,0,1888.1541f),
            new Vector3(814.8680f,0,1910.0001f),
            new Vector3(829.2150f,0,1903.6871f),
            new Vector3(821.7120f,0,1841.1881f),
            new Vector3(813.7680f,0,1829.3860f),
            new Vector3(863.5290f,0,1833.2070f),
            new Vector3(853.2960f,0,1818.7530f),
            new Vector3(825.6830f,0,1842.5881f),
            new Vector3(735.6700f,0,2010.4401f),
            new Vector3(751.5200f,0,2039.3901f),
            new Vector3(760.1700f,0,2055.1702f),
            new Vector3(772.9200f,0,2057.8402f),
            new Vector3(793.1000f,0,2046.8002f),
            new Vector3(814.1500f,0,2035.2801f),
            new Vector3(834.3300f,0,2024.2401f),
            new Vector3(804.9400f,0,1963.5301f),
            new Vector3(783.8900f,0,1975.0501f),
            new Vector3(762.8400f,0,1986.5701f),
            new Vector3(741.7800f,0,1998.0901f),
            new Vector3(772.3700f,0,2075.4602f),
            new Vector3(744.6300f,0,2032.1501f),
            new Vector3(660.0199f,0,1898.6301f),
            new Vector3(654.0199f,0,1864.0201f),
            new Vector3(671.1699f,0,1846.7401f)
        };
        static readonly Vector3[] Roads={
            new Vector3(801.1860f,0,1755.3357f),
            new Vector3(788.8059f,0,1764.0863f),
            new Vector3(784.4733f,0,1779.8546f),
            new Vector3(813.4818f,0,1799.4471f),
            new Vector3(826.6399f,0,1801.0674f),
            new Vector3(809.8954f,0,1827.7332f),
            new Vector3(798.4010f,0,1864.7429f),
            new Vector3(792.2397f,0,1881.3272f),
            new Vector3(805.0014f,0,1906.2500f),
            new Vector3(821.7338f,0,1937.0076f),
            new Vector3(830.5553f,0,1953.7253f),
            new Vector3(796.8111f,0,1972.0857f),
            new Vector3(749.1647f,0,2006.3614f),
            new Vector3(763.1950f,0,2034.0047f),
            new Vector3(772.1495f,0,2050.5427f),
            new Vector3(842.2636f,0,2048.8236f),
            new Vector3(778.3793f,0,2082.4815f),
            new Vector3(729.9456f,0,2008.2660f),
            new Vector3(723.7126f,0,2011.4519f),
            new Vector3(717.5204f,0,2014.7181f),
            new Vector3(711.3191f,0,2017.9665f),
            new Vector3(729.1696f,0,1790.2053f),
            new Vector3(737.0759f,0,1796.0610f),
            new Vector3(676.9337f,0,1819.8575f),
            new Vector3(673.8853f,0,1833.5161f),
            new Vector3(640.1091f,0,1868.8264f),
            new Vector3(851.7769f,0,1846.1749f),
            new Vector3(864.2211f,0,1840.6439f),
            new Vector3(894.5670f,0,1896.6770f),
            new Vector3(902.2182f,0,1926.9973f),
            new Vector3(885.3832f,0,1983.2026f),
            new Vector3(786.5004f,0,1878.8573f)
        };
        static bool Surface(Collider[] candidates,Vector3 p,float expectedY,float tol)
        {
            var ray=new Ray(p+Vector3.up*5,Vector3.down);
            foreach(var c in candidates)if(c.Raycast(ray,out var h,5.25f)&&Mathf.Abs(h.point.y-expectedY)<tol)return true;
            return false;
        }
        public static void Check(CityWorld world)
        {
            var chunks=world.LoadedChunks.Where(c=>c.Cell==new Vector2Int(0,1)||c.Cell==new Vector2Int(0,2)).ToArray();
            if(chunks.Length!=2||chunks.Any(c=>!c.AuroraCourtsActive))throw new InvalidOperationException("Aurora courts inactive in one or both chunks (source guard/resources mismatch).");
            var roots=chunks.Select(c=>c.transform.Find("Авроры · дворы и проезды")).ToArray();
            if(roots.Any(r=>!r))throw new InvalidOperationException("Aurora root absent.");
            var colliders=roots.SelectMany(r=>r.GetComponentsInChildren<MeshCollider>(true)).ToArray();
            var roads=colliders.Where(c=>c.name=="Дорожное полотно").Cast<Collider>().ToArray();
            var walks=colliders.Where(c=>c.name=="Тротуары и дорожки").Cast<Collider>().ToArray();
            var stockWalks=chunks.SelectMany(c=>c.GetComponentsInChildren<MeshCollider>(true))
                .Where(c=>c.name.StartsWith("Тротуар",StringComparison.OrdinalIgnoreCase)&&!roots.Any(r=>c.transform.IsChildOf(r))).ToArray();
            var grass=colliders.Where(c=>c.name=="Ручное покрытие").Cast<Collider>().ToArray();
            var connectors=colliders.Where(c=>c.name=="Тротуары · локальные подходы 91").Cast<Collider>().ToArray();
            if(connectors.Length!=1)throw new InvalidOperationException("91 local approaches missing.");
            if(roads.Length!=2||walks.Length<2||grass.Length!=2)throw new InvalidOperationException("Aurora court surface groups missing.");
            Physics.SyncTransforms();
            foreach(var p in Roads)
                if(!Surface(roads,p,.075f,.007f))throw new InvalidOperationException("Aurora road absent: "+p.ToString("F3"));
            // Check actual connector top at both exact toes, then every 0.2m toward the native sidewalk.
            // No tolerance-based substitute of a distant sidewalk for a missing connector.
            Vector3 At(float s,float d)=>new Vector3(824+s*.452590f-d*.891719f,0,1734+s*.891719f+d*.452590f);
            foreach(var spec in new[]{(s:30.9228922f,from:.84f,to:-.96f,toe:.031f),(s:35.9304201f,from:.016f,to:-1.10f,toe:.157f)})
            {
                var toe=At(spec.s,spec.from);var tail=At(spec.s,spec.to);
                if(!Surface(connectors,toe,spec.toe,.012f)||!Surface(connectors,tail,.198f,.013f))throw new InvalidOperationException("91 connector toe/tail unsupported "+toe);
                if(!stockWalks.Any(c=>c.Raycast(new Ray(tail+Vector3.up*3,Vector3.down),out var h,3.3f)&&Mathf.Abs(h.point.y-.2f)<.012f))throw new InvalidOperationException("91 connector does not meet existing native walkway "+tail);
                int n=Mathf.CeilToInt((spec.from-spec.to)/.18f);float previous=spec.toe;
                for(int k=0;k<=n;k++)
                {
                    var p=At(spec.s,Mathf.Lerp(spec.from,spec.to,k/(float)n));var ray=new Ray(p+Vector3.up*3,Vector3.down);
                    if(!connectors[0].Raycast(ray,out var h,3.25f)||h.point.y<.014f||h.point.y>.215f||Mathf.Abs(h.point.y-previous)>.043f)throw new InvalidOperationException("91 approach discontinuous "+p);previous=h.point.y;
                }
            }
            int connected=0;
            for(int j=0;j<Entry.Length;j++)
            {
                var p=Entry[j];
                // 91 commercial accesses use the existing native sidewalk and the two
                // short height-matched connectors; no wholesale apron overlay.
                bool Hit(Vector3 q)
                {
                    if(j>=3)return Surface(roads,q,.075f,.007f)||Surface(walks,q,.13f,.007f);
                    if(j==1)return Surface(connectors,q,.031f,.016f);
                    if(j==2)return Surface(connectors,q,.157f,.016f);
                    var ray=new Ray(q+Vector3.up*5,Vector3.down);
                    return stockWalks.Any(c=>c.Raycast(ray,out var h,5.25f)&&h.point.y>=.015f&&h.point.y<=.25f);
                }
                bool ok=Hit(p);
                for(int r=1;r<=5&&!ok;r++)for(int i=0;i<16&&!ok;i++){float a=i*Mathf.PI/8;ok=Hit(p+new Vector3(Mathf.Cos(a),0,Mathf.Sin(a))*(r*.25f));}
                if(!ok)throw new InvalidOperationException("Aurora entrance has no level approach: "+p.ToString("F3"));connected++;
            }
            var trees=roots.SelectMany(r=>r.GetComponentsInChildren<LODGroup>(true)).Where(g=>g.name.StartsWith("Дворовое дерево")).ToArray();
            if(trees.Length<55||trees.Length>67)throw new InvalidOperationException("Aurora tree count "+trees.Length);
            foreach(var t in trees)
            {
                if(t.GetLODs().Length!=2)throw new InvalidOperationException("Tree LOD missing.");
                // Decorative crown geometry doesn't block paths; trunk stands over grass.
                var p=t.transform.position;if(!Surface(grass,p,.025f,.012f))throw new InvalidOperationException("Tree root off turf: "+p);
                if(Surface(roads,p,.075f,.007f)||Surface(walks,p,.13f,.007f))throw new InvalidOperationException("Tree on driveway/sidewalk: "+p);
                foreach(var lod in t.GetLODs())foreach(var r in lod.renderers)if(r.sharedMaterial.GetTexture("_BaseMap")!=Resources.Load<Texture2D>(CityCourtCanopy.AtlasResource))throw new InvalidOperationException("Tree material atlas missing.");
            }
            var turf=Resources.Load<Texture2D>("Kemerovo/CourtTurf4K");var foliage=Resources.Load<Texture2D>(CityCourtCanopy.AtlasResource);
            if(!turf||!foliage||turf.width!=4096||foliage.width!=4096||turf.mipmapCount<12||foliage.mipmapCount<12)throw new InvalidOperationException("Aurora 4K texture/mips missing.");
            Debug.Log($"AURORA_COURTS_PASS chunks={chunks.Length} roadProbes={Roads.Length} entryApproaches={connected} trees={trees.Length} stageColliders={colliders.Length} grass4K={turf.width} canopy4K={foliage.width}");
        }
    }
}
