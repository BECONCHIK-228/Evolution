using System;
using System.IO;
using System.Reflection;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
using Panos.City;
using SW=System.Diagnostics.Stopwatch;

namespace Panos.CityEditor
{
    // Same exact native heavy-stage test first (cold timing), then isolated
    // real guard calls under the old/new private API, never applying edits.
    public static class CityMinersDigestChecks
    {
        static void Need(bool b,string m){if(!b)throw new InvalidOperationException(m);}
        [Serializable] public sealed class Report
        {
            public bool cached;public double coldMs;public double[] repeatMs;
            public int digestChecks,invalidations;
        }
        static double Elapsed(long t)=>(SW.GetTimestamp()-t)*1000.0/SW.Frequency;
        static string Hash(byte[] bytes){using var sha=SHA256.Create();return BitConverter.ToString(sha.ComputeHash(bytes)).Replace("-","").ToLowerInvariant();}
        public static void Run()
        {
            var args=Environment.GetCommandLineArgs();int arg=Array.IndexOf(args,"-panosMinersDigestOutput");
            Need(arg>=0,"-panosMinersDigestOutput <json>");
            CityHeavyStageCacheChecks.Run();
            var method=typeof(CityChunk).GetMethod("ExactMinersAsset",BindingFlags.Static|BindingFlags.NonPublic);
            Need(method!=null,"Missing exact guard");
            bool cached=method.GetParameters().Length==3;
            var a=Resources.Load<TextAsset>("Kemerovo/RadugaSouthStage");
            var b=Resources.Load<TextAsset>("Kemerovo/TsimlyanskayaStage");
            Need(a&&b,"Missing predecessor assets");
            var p=cached?new object[]{a,"5d7413466014d1eefee814e1b360d1d944cf9cc8a0e4d62f935a8c1ad5e27e2e",null}:
                new object[]{a,"5d7413466014d1eefee814e1b360d1d944cf9cc8a0e4d62f935a8c1ad5e27e2e"};
            var q=cached?new object[]{b,"79823a1aaba507f5e7d20eedf39ca10902851f9fa11007b61166a3b5189b34b5",null}:
                new object[]{b,"79823a1aaba507f5e7d20eedf39ca10902851f9fa11007b61166a3b5189b34b5"};
            var r=new Report{cached=cached,repeatMs=new double[15]};
            double Pair()
            {
                long t=SW.GetTimestamp();
                Need((bool)method.Invoke(null,p)&&(bool)method.Invoke(null,q),"Exact SHA guard changed");
                return Elapsed(t);
            }
            r.coldMs=Pair();
            for(int i=0;i<r.repeatMs.Length;i++)r.repeatMs[i]=Pair();
            r.digestChecks=32;
            string expected=(string)p[1];p[1]=new string('0',64);
            Need(!(bool)method.Invoke(null,p),"Cache bypassed supplied expected digest");
            p[1]=expected;Need((bool)method.Invoke(null,p),"Original digest no longer accepted");r.digestChecks+=2;
            if(cached)
            {
                const string path="Assets/__PanosMinersShaTest.bytes";
                Need(!File.Exists(path),"Unsafe test existing path");
                object[] temporary=new object[3];
                TextAsset Import(byte[] data)
                {
                    File.WriteAllBytes(path,data);
                    AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
                    return AssetDatabase.LoadAssetAtPath<TextAsset>(path);
                }
                try
                {
                    byte[] first=new byte[]{3,4,5,6};
                    temporary[0]=Import(first);temporary[1]=Hash(first);
                    Need((bool)method.Invoke(null,temporary),"Initial imported SHA wrong");r.invalidations++;
                    byte[] changed=new byte[]{3,4,5,7};
                    temporary[0]=Import(changed);
                    Need(!(bool)method.Invoke(null,temporary),"Old SHA accepted after reimport");r.invalidations++;
                    temporary[1]=Hash(changed);
                    Need((bool)method.Invoke(null,temporary),"New SHA rejected after reimport");r.invalidations++;
                    temporary[0]=Import(first);
                    Need(!(bool)method.Invoke(null,temporary),"Stale changed SHA accepted");r.invalidations++;
                }
                finally{AssetDatabase.DeleteAsset(path);}
            }
            File.WriteAllText(args[arg+1],JsonUtility.ToJson(r,true));
            Debug.Log($"MINERS_DIGEST_NATIVE_PASS cached={cached} checks={r.digestChecks} invalidations={r.invalidations} cold={r.coldMs:F3}ms");
        }
    }
}
