using System;
using System.IO;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Panos.Editor
{
    public static class WindowsProject
    {
        private const string ScenePath = "Assets/Scenes/Rudnichny.unity";
        private const string PipelinePath = "Assets/SummerURP.asset";
        private const string RendererPath = "Assets/SummerRenderer.asset";
        private const string MaterialPath = "Assets/Resources/Character.mat";

        [InitializeOnLoadMethod]
        private static void AfterImport()
        {
            EditorApplication.delayCall += () =>
            {
                if (EditorApplication.isPlayingOrWillChangePlaymode || Application.isBatchMode) return;
                Prepare();
            };
        }

        public static void CheckPlayMode()
        {
            CheckDistrict();
            EditorSceneManager.OpenScene(ScenePath);
            EditorApplication.delayCall += () => EditorApplication.EnterPlaymode();
        }

        [MenuItem("pAnos/Prepare Windows project")]
        public static void Prepare()
        {
            var pipeline = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(PipelinePath);
            if (!pipeline)
            {
                var renderer = AssetDatabase.LoadAssetAtPath<UniversalRendererData>(RendererPath);
                if (!renderer)
                {
                    renderer = ScriptableObject.CreateInstance<UniversalRendererData>();
                    AssetDatabase.CreateAsset(renderer, RendererPath);
                }
                pipeline = UniversalRenderPipelineAsset.Create(renderer);
                pipeline.msaaSampleCount = 2;
                pipeline.shadowDistance = 115;
                AssetDatabase.CreateAsset(pipeline, PipelinePath);
            }
            if (GraphicsSettings.defaultRenderPipeline != pipeline) GraphicsSettings.defaultRenderPipeline = pipeline;
            if (QualitySettings.renderPipeline != pipeline) QualitySettings.renderPipeline = pipeline;
            if (!AssetDatabase.LoadAssetAtPath<Material>(MaterialPath))
            {
                var shader = Shader.Find("Universal Render Pipeline/Lit");
                if (!shader) throw new InvalidOperationException("Install URP 17.3 first.");
                AssetDatabase.CreateAsset(new Material(shader), MaterialPath);
            }
            PlayerSettings.productName = "pAnos evolution";
            PlayerSettings.companyName = "pAnos";
            PlayerSettings.bundleVersion = "0.0.2";
            PlayerSettings.fullScreenMode = FullScreenMode.FullScreenWindow;
            var scene = AssetDatabase.LoadAssetAtPath<SceneAsset>(ScenePath);
            if (!scene) throw new FileNotFoundException(ScenePath);
            EditorSceneManager.playModeStartScene = scene;
            AssetDatabase.SaveAssets();
        }

        [MenuItem("pAnos/Check district")]
        public static void CheckDistrict()
        {
            Prepare();
            var shader = Resources.Load<Shader>("Summer");
            if (!shader || ShaderUtil.ShaderHasError(shader))
                throw new InvalidDataException("Summer shader is missing or has import errors.");
            if (!Resources.Load<Texture2D>("Atlas") || !Resources.Load<Material>("Character"))
                throw new InvalidDataException("Missing map or character material.");
            var district = JsonUtility.FromJson<DistrictData>(Resources.Load<TextAsset>("District").text);
            if (district.spawns.Length != 6 || district.extent.Length != 4)
                throw new InvalidDataException("Check the district metadata.");
            int triangles = 0;
            CityReader.Read(Resources.Load<TextAsset>("Rudnichny").bytes, (x,z,solid,v,t) => triangles += t.Length / 3);
            if (triangles == 0) throw new InvalidDataException("No district geometry.");
            Debug.Log($"Rudnichny check OK, {triangles} triangles.");
        }

        [MenuItem("pAnos/Build Windows x64")]
        public static void Build()
        {
            CheckDistrict();
            const BuildTarget target = BuildTarget.StandaloneWindows64;
            if (!BuildPipeline.IsBuildTargetSupported(BuildTargetGroup.Standalone, target))
                throw new InvalidOperationException("Install Windows Build Support (Mono) for this editor.");
            var folder = Path.GetFullPath(Path.Combine(Application.dataPath,"../../Builds/Windows"));
            Directory.CreateDirectory(folder);
            var report = BuildPipeline.BuildPlayer(new BuildPlayerOptions {
                scenes = new [] { ScenePath },
                locationPathName = Path.Combine(folder,"pAnosEvolution.exe"),
                target = target, options = BuildOptions.None
            });
            if (report.summary.result != BuildResult.Succeeded)
                throw new Exception("Windows build failed: " + report.summary.result);
            Debug.Log("Windows build ready: " + folder);
        }
    }
}
