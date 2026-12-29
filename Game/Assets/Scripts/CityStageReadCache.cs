using System;
using UnityEngine;
#if UNITY_EDITOR
using UnityEditor;
#endif

namespace Panos.City
{
    public sealed partial class CityChunk
    {
        // Four selected RDS4 assets covering (0,1)/(0,0). Retain validated managed arrays,
        // never Mesh, Material, Collider, Road, Transform or a chunk. A replaced
        // TextAsset or changed importer dependency hash invalidates its single
        // entry; the per-stage eligibility checks still run with live edits.
        private sealed class StageReadCacheEntry
        {
            internal TextAsset asset;
            internal StagePart[] parts;
#if UNITY_EDITOR
            internal string path;
            internal Hash128 version;
#endif
        }
        private static StageReadCacheEntry quarter8183ReadCache, tsimlyanskayaReadCache,
            minersNorthReadCache,minersSouthReadCache;
        private static StagePart[] ReadHeavyStage(TextAsset asset, ref StageReadCacheEntry cache)
        {
#if UNITY_EDITOR
            string path=AssetDatabase.GetAssetPath(asset);
            // No asset identity/version for an in-memory or transient TextAsset.
            if(string.IsNullOrEmpty(path))return ReadStage(asset);
            var version=AssetDatabase.GetAssetDependencyHash(path);
            if(!version.isValid){cache=null;return ReadStage(asset);}
            if(cache!=null && cache.asset==asset && cache.path==path&&cache.version==version)
                return cache.parts;
#else
            if(cache!=null&&cache.asset==asset)return cache.parts;
#endif
            // Do not keep a stale valid entry if the replacement is malformed.
            cache=null;
            var parts=ReadStage(asset);
            cache=new StageReadCacheEntry{asset=asset,parts=parts
#if UNITY_EDITOR
                ,path=path,version=version
#endif
            };
            return parts;
        }
        // Miners eligibility must verify the exact two preceding source payloads.
        // In Play those Resources assets are immutable; in Editor the importer
        // dependency hash guards any reimport even if the native ID is reused.
        // Cache exactly one digest per named predecessor, not all project assets.
        private sealed class StageDigestCacheEntry
        {
            internal TextAsset asset;
            internal string digest;
#if UNITY_EDITOR
            internal string path;
            internal Hash128 version;
#endif
        }
        private static StageDigestCacheEntry radugaPredecessorDigest,tsimlyanskayaPredecessorDigest;
        private static string StageDigest(TextAsset asset)
        {
            using var sha=System.Security.Cryptography.SHA256.Create();
            return BitConverter.ToString(sha.ComputeHash(asset.bytes)).Replace("-","").ToLowerInvariant();
        }
        private static string ReadExactStageDigest(TextAsset asset,ref StageDigestCacheEntry cache)
        {
#if UNITY_EDITOR
            string path=AssetDatabase.GetAssetPath(asset);
            if(string.IsNullOrEmpty(path))return StageDigest(asset);
            var version=AssetDatabase.GetAssetDependencyHash(path);
            if(!version.isValid){cache=null;return StageDigest(asset);}
            if(cache!=null&&cache.asset==asset&&cache.path==path&&cache.version==version)
                return cache.digest;
#else
            if(cache!=null&&cache.asset==asset)return cache.digest;
#endif
            cache=null;
            string digest=StageDigest(asset);
            cache=new StageDigestCacheEntry{asset=asset,digest=digest
#if UNITY_EDITOR
                ,path=path,version=version
#endif
            };
            return digest;
        }
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ClearHeavyStageReadCache()
        {
            quarter8183ReadCache=null;
            tsimlyanskayaReadCache=null;
            minersNorthReadCache=null;minersSouthReadCache=null;
            radugaPredecessorDigest=null;tsimlyanskayaPredecessorDigest=null;
        }
#if UNITY_EDITOR
        [InitializeOnLoadMethod]
        private static void RegisterStageReadCacheLifecycle()
        {
            AssemblyReloadEvents.beforeAssemblyReload-=ClearHeavyStageReadCache;
            AssemblyReloadEvents.beforeAssemblyReload+=ClearHeavyStageReadCache;
            EditorApplication.playModeStateChanged-=ClearHeavyStageOnPlayChange;
            EditorApplication.playModeStateChanged+=ClearHeavyStageOnPlayChange;
        }
        private static void ClearHeavyStageOnPlayChange(PlayModeStateChange state)
        {
            if(state==PlayModeStateChange.ExitingEditMode||state==PlayModeStateChange.ExitingPlayMode)
                ClearHeavyStageReadCache();
        }

        // Quarter photo clipping changes the triangle list of several Tsimlyanskaya
        // surfaces. Keep the original triangle index for road ownership, plus the
        // exact new displayed corners. A per-chunk delegate resolves only the
        // triangle selected by the editor; no static reference to this chunk.
        private delegate bool ClippedStagePicker(int triangle,out Road road,out Vector3[] corners);
        private readonly System.Collections.Generic.Dictionary<Collider,ClippedStagePicker> quarterStageClips=new();
#endif
    }
}
