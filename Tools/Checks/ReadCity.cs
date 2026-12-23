// Compile together with Game/Assets/Scripts/DistrictData.cs using Mono or .NET.
using System;
using System.IO;
using Panos;

static class ReadCity
{
    static int tiles, solids, triangles;
    static void Check(int x,int z,bool solid,byte[] buf,int[] idx)
    {
        tiles++;
        if(solid) solids++;
        triangles+=idx.Length/3;
        for(int p=0;p<buf.Length;p+=CityReader.Stride)
        {
            for(int j=0;j<24;j+=4)
            {
                if(j==12) continue;
                float f=BitConverter.ToSingle(buf,p+j);
                if(float.IsNaN(f)||float.IsInfinity(f)||Math.Abs(f)>7500) throw new Exception("Invalid vertex");
            }
        }
    }

    static void Reject(byte[] data)
    {
        try { CityReader.Read(data, (x,z,s,b,t)=>{}); }
        catch(InvalidDataException){return;}
        throw new Exception("Corrupt data accepted");
    }

    static void Main(string[] args)
    {
        var data=File.ReadAllBytes(args[0]);
        CityReader.Read(data,Check);
        if(tiles==0 || solids==0 || triangles<10000) throw new Exception("Empty map");
        Console.WriteLine("{0} meshes, {1} colliders, {2} triangles",tiles,solids,triangles);
        var before=data[0];data[0]=0;Reject(data);data[0]=before;
        Array.Resize(ref data,data.Length-1);Reject(data);
        Array.Resize(ref data,data.Length+2);Reject(data);
        Console.WriteLine("OK: bad header, EOF and extra data rejected.");
    }
}
