using System;
using System.IO;
using System.Text;

namespace Panos
{
    [Serializable]
    public sealed class PointOfInterest
    {
        public string name;
        public bool small;
        public float x, z, yaw, lift;
    }

    [Serializable]
    public sealed class DistrictData
    {
        public PointOfInterest[] spawns, stops, lamps;
        public float[] extent, heights;
        public int step;
        public int[] patches;
        public float[] offsets;
        const int Div=6;
        float Offset(int id,int a,int b)
        {
            if(a==0 || b==0 || a==Div || b==Div)return 0;
            return offsets[(id*(Div-1)+b-1)*(Div-1)+a-1];
        }

        // The same SW-NE split as the baked ground, including the outermost edges.
        public float Height(float x,float z)
        {
            int nx=(int)((extent[2]-extent[0])/step)+1;
            int nz=(int)((extent[3]-extent[1])/step)+1;
            float u=Math.Max(0,Math.Min(nx-1,(x-extent[0])/step));
            float v=Math.Max(0,Math.Min(nz-1,(z-extent[1])/step));
            int i=Math.Min(nx-2,(int)u), j=Math.Min(nz-2,(int)v);
            u-=i; v-=j;
            int k=j*nx+i;
            float h=heights[k]*(1-Math.Max(u,v))+heights[k+nx+1]*Math.Min(u,v)
                +Math.Abs(u-v)*heights[k+(u>v?1:nx)];
            int id=patches[j*(nx-1)+i];
            if(id<0)return h;
            u*=Div; v*=Div;
            int a=Math.Min((int)u,Div-1), b=Math.Min((int)v,Div-1);
            u-=a; v-=b;
            return h+Offset(id,a,b)*(1-Math.Max(u,v))+Offset(id,a+1,b+1)*Math.Min(u,v)
                +Math.Abs(u-v)*(u>v?Offset(id,a+1,b):Offset(id,a,b+1));
        }
        public string source, timestamp;
    }

    // PE01 little-endian. Keep this layer independent of Unity for headless checks.
    public static class CityReader
    {
        public const int Stride = 24;
        public delegate void LoadTile(int x, int z, bool solid, byte[] vertices, int[] indices);
        public static void Read(byte[] data, LoadTile load)
        {
            using (var stream = new MemoryStream(data, false))
            using (var r = new BinaryReader(stream))
            {
                if (Encoding.ASCII.GetString(r.ReadBytes(4)) != "PE01" || r.ReadInt32() != 300)
                    throw new InvalidDataException("Unknown map version.");
                int count = r.ReadInt32();
                if (count < 1 || count > 10000) throw new InvalidDataException("Tile count.");
                for (int tile = 0; tile < count; tile++)
                {
                    int x = r.ReadInt32(), z = r.ReadInt32(), type = r.ReadInt32();
                    int nv = r.ReadInt32(), ni = r.ReadInt32();
                    if (type < 0 || type > 1 || nv < 3 || nv > 2000000 ||
                        ni < 3 || ni % 3 != 0 || ni > 10000000 ||
                        stream.Length - stream.Position < nv * Stride + ni * 4L)
                        throw new InvalidDataException("Corrupt tile " + tile);
                    var vertices = r.ReadBytes(nv * Stride);
                    var indices = new int[ni];
                    Buffer.BlockCopy(data, (int)stream.Position, indices, 0, ni * 4);
                    stream.Position += ni * 4;
                    foreach (int i in indices)
                        if (i < 0 || i >= nv) throw new InvalidDataException("Bad vertex index.");
                    load(x, z, type == 1, vertices, indices);
                }
                if (stream.Position != stream.Length) throw new InvalidDataException("Unexpected map data.");
            }
        }
    }
}
