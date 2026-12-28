// Native terrain geometry for the Tom: © OpenStreetMap contributors (ODbL).
// The flat game datum and the approximate river grade are not surveyed heights.
using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using UnityEngine;
using UnityEngine.Rendering;

namespace Panos.City
{
    public sealed partial class CityChunk
    {
        public const float TomWaterLevel = -6.40f;
        public const float TomRiverBed = -9.50f;
        // TOM1 stores a stable, source-derived normalized bank shape at a reference depth.
        // Scale only negative terrain vertices; shore topology and exact tile seams are retained.
        const float TomStoredBed = -5.50f;
        const string TomTerrainResource = "Kemerovo/TomRiverTerrain";
        static TextAsset tomTerrainAsset;
        static Dictionary<Vector2Int, TomTile> tomTiles;
        static byte[] tomPacked;
        sealed class TomTile
        {
            public int WaterCount, LeafCount, MaskOffset, LeafOffset;
        }
        static Dictionary<Vector2Int, TomTile> LoadTomTerrain()
        {
            var asset=Resources.Load<TextAsset>(TomTerrainResource);
            if (tomTiles!=null && tomTerrainAsset==asset) return tomTiles;
            tomTerrainAsset=asset;
            tomTiles=new Dictionary<Vector2Int,TomTile>();
            if(!asset)return tomTiles;
            try
            {
                using var zipped=new MemoryStream(asset.bytes,false);
                using var gzip=new GZipStream(zipped,CompressionMode.Decompress);
                using var data=new MemoryStream();
                gzip.CopyTo(data);
                tomPacked=data.ToArray();
                using var stream=new MemoryStream(tomPacked,false);
                using var br=new BinaryReader(stream);
                if (br.ReadUInt32()!=0x314d4f54) throw new InvalidDataException("Invalid Tom terrain resource");
                int n=br.ReadInt32();
                if (n<0 || n>10000) throw new InvalidDataException("Invalid Tom terrain tile count");
                for(int i=0;i<n;i++)
                {
                    var cell=new Vector2Int(br.ReadInt32(),br.ReadInt32());
                    int water=br.ReadInt32(), leaves=br.ReadInt32();
                    if(water < 0 || water > 100000 || leaves < 1 || leaves > 262144) throw new InvalidDataException("Invalid Tom terrain tile");
                    int mask=(int)stream.Position;
                    stream.Position+=(water+7)/8;
                    int start=(int)stream.Position;
                    stream.Position+=(long)leaves*14;
                    if(stream.Position>stream.Length) throw new InvalidDataException("Truncated Tom terrain resource");
                    tomTiles.Add(cell,new TomTile {WaterCount=water,LeafCount=leaves,MaskOffset=mask,LeafOffset=start});
                }
                if(stream.Position!=stream.Length) throw new InvalidDataException("Unexpected river terrain bytes");
            }
            catch(Exception e)
            {
                Debug.LogError("Рельеф Томи: "+e.Message);
                tomTiles.Clear();
                tomPacked=null;
            }
            return tomTiles;
        }
        static ushort TomU16(int at) => (ushort)(tomPacked[at] | tomPacked[at+1]<<8);
        static float TomHeight(int at) => unchecked((short)TomU16(at)) * .01f * (TomRiverBed / TomStoredBed);
        static bool TomIsActive() => LoadTomTerrain().Count>0;
        void BuildTerrainAndWater(BinaryReader reader, Material[] materials, PhysicsMaterial[] physics, bool collision)
        {
            int waterTriangles=reader.ReadInt32();
            var terrain=LoadTomTerrain();
            bool active=terrain.TryGetValue(Cell,out var tile)&&tile.WaterCount==waterTriangles;
            if(active) BuildTomGround(tile,materials,physics,collision);
            else
            {
                // Preserve the original mesh and behavior on every non-Tom tile.
                var ground=new MeshBuffer();
                const int groundDivisions=4;
                const float step=(float)CityData.CellSize/groundDivisions;
                for(int z=0;z<groundDivisions;z++)
                for(int x=0;x<groundDivisions;x++)
                {
                    var p=new Vector3(x*step,GroundHeight,z*step);
                    ground.Quad(p,p+Vector3.forward*step,p+new Vector3(step,0,step),p+Vector3.right*step,true);
                }
                AddMesh("Рельеф",ground,materials[0],collision,physics[0]);
            }
            var water=new MeshBuffer();
            var tom=new MeshBuffer();
            for(int i=0;i<waterTriangles;i++)
            {
                bool lower=active&&(tomPacked[tile.MaskOffset+(i>>3)]&(1<<(i&7)))!=0;
                // The native water outlines, islands and tile clipping are retained. The highest
                // part of the continuous bank naturally hides the outer bank of the water plane.
                float h=lower?TomWaterLevel:.02f;
                (lower?tom:water).Triangle(OnPlane(ReadPoint(reader),h),OnPlane(ReadPoint(reader),h),OnPlane(ReadPoint(reader),h),true);
            }
            AddMesh("Вода",water,materials[1],false);
            AddMesh("Томь · вода",tom,materials[1],false);
            if(active)BuildTomCrossingSupports(materials,physics,collision);
        }
        void BuildTomGround(TomTile tile,Material[] materials,PhysicsMaterial[] physics,bool collision)
        {
            // Indexed vertices, not one duplicate vertex per triangle. Coarse blocks are emitted
            // only in areas proven level, and the 2 m bank grid agrees at every chunk boundary.
            var vertices=new List<Vector3>(tile.LeafCount*2);
            var uv=new List<Vector2>(tile.LeafCount*2);
            var indexes=new Dictionary<int,int>(tile.LeafCount*2);
            var grass=new List<int>(tile.LeafCount*4);
            var soil=new List<int>(tile.LeafCount*2);
            bool sand=materials.Length>8 && materials[8];
            int Point(int x,int z,float h)
            {
                int key=x+z*(CityData.CellSize+1);
                if(indexes.TryGetValue(key,out int index)) return index;
                index=vertices.Count;indexes.Add(key,index);
                vertices.Add(new Vector3(x,h,z));uv.Add(new Vector2(x*.2f,z*.2f));
                return index;
            }
            for(int i=0;i<tile.LeafCount;i++)
            {
                int at=tile.LeafOffset+i*14;
                int x=TomU16(at),z=TomU16(at+2),step=TomU16(at+4);
                float y0=TomHeight(at+6),y1=TomHeight(at+8),y2=TomHeight(at+10),y3=TomHeight(at+12);
                int a=Point(x,z,y0),b=Point(x,z+step,y1),c=Point(x+step,z+step,y2),d=Point(x+step,z,y3);
                // The exposed slope becomes locally earthy, using the existing dirt material;
                // dry city terrain retains its original grass and underwater terrain its solid collider.
                var q=sand && (y0+y1+y2)/3f<-.45f?soil:grass;
                q.Add(a);q.Add(b);q.Add(c);
                q=sand && (y0+y2+y3)/3f<-.45f?soil:grass;
                q.Add(a);q.Add(c);q.Add(d);
            }
            var mesh=new Mesh {name="Рельеф",indexFormat=vertices.Count>65535?IndexFormat.UInt32:IndexFormat.UInt16};
            mesh.SetVertices(vertices);mesh.SetUVs(0,uv);
            mesh.subMeshCount=sand?2:1;
            mesh.SetTriangles(grass,0);if(sand)mesh.SetTriangles(soil,1);
            mesh.RecalculateNormals();
            ownedMeshes.Add(mesh);
            var child=new GameObject("Рельеф"){hideFlags=HideFlags.DontSave|HideFlags.NotEditable};
            child.transform.SetParent(transform,false);
            child.AddComponent<MeshFilter>().sharedMesh=mesh;
            var renderer=child.AddComponent<MeshRenderer>();
            renderer.sharedMaterials=sand?new[]{materials[0],materials[8]}:new[]{materials[0]};
            renderer.SetPropertyBlock(MaterialProperties(materials[0]),0);
            if(sand)renderer.SetPropertyBlock(MaterialProperties(materials[8]),1);
            if(collision)
            {
                var collider=child.AddComponent<MeshCollider>();
                collider.sharedMesh=mesh;
                collider.sharedMaterial=physics!=null&&physics.Length>0?physics[0]:null;
            }
        }
    }
}
