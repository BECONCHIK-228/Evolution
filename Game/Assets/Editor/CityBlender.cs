using System;
using System.Diagnostics;
using System.IO;
using System.Linq;
using Panos.City;
using UnityEditor;
using UnityEngine;

namespace Panos.CityEditor
{
    internal static class CityBlender
    {
        private const string BlenderPreference = "Panos.Kemerovo.BlenderExecutable";
        private static string Root => Path.GetFullPath(Path.Combine(Application.dataPath, "../.."));
        private static string Folder(string id) => Path.Combine(Root, "work", "Blender", "House_" + id);

        [Serializable]
        private sealed class Ring
        {
            public Vector2[] vertices;
        }

        [Serializable]
        private sealed class Source
        {
            public float height;
            public Ring[] rings;
            public Vector2[] roof;
        }

        public static void Open(CityChunk.House house)
        {
            string blend = CreateDraft(house);
            var process = new ProcessStartInfo { FileName = Executable(), UseShellExecute = false };
            process.ArgumentList.Add(blend);
            Process.Start(process)?.Dispose();
        }

        internal static string CreateDraft(CityChunk.House house)
        {
            string folder = Folder(house.Id);
            Directory.CreateDirectory(folder);
            string blend = Path.Combine(folder, "House.blend");
            if (!File.Exists(blend))
            {
                var source = new Source
                {
                    height = house.Height,
                    rings = house.Rings.Select(vertices => new Ring { vertices = vertices }).ToArray(),
                    roof = house.Roof
                };
                File.WriteAllText(Path.Combine(folder, "source.json"), JsonUtility.ToJson(source));
                Run(Executable(), folder, "--factory-startup", "create");
            }
            return blend;
        }

        public static GameObject Apply(string id)
        {
            string folder = Folder(id);
            string blend = Path.Combine(folder, "House.blend");
            if (!File.Exists(blend)) throw new FileNotFoundException("Сначала открой дом в Blender.");
            var stamp = File.GetLastWriteTimeUtc(blend);
            Run(Executable(), folder, blend, "export");
            if (File.GetLastWriteTimeUtc(blend) != stamp)
                throw new IOException("Файл изменился во время импорта. Повтори команду.");
            const string modelFolder = "Assets/City/Buildings";
            if (!AssetDatabase.IsValidFolder(modelFolder)) AssetDatabase.CreateFolder("Assets/City", "Buildings");
            string target = $"{modelFolder}/House_{id}.fbx";
            string generated = Path.Combine(folder, "House.fbx");
            if (!File.Exists(generated) || new FileInfo(generated).Length < 100)
                throw new InvalidDataException("Blender не создал модель.");

            string previous = target + ".bak";
            if (File.Exists(target)) File.Copy(target, previous, true);
            try
            {
                File.Copy(generated, target, true);
                AssetDatabase.ImportAsset(target, ImportAssetOptions.ForceSynchronousImport);
                var importer = AssetImporter.GetAtPath(target) as ModelImporter;
                if (importer == null) throw new InvalidDataException("Unity не распознала модель Blender.");
                importer.addCollider = true;
                importer.importCameras = false;
                importer.importLights = false;
                importer.SaveAndReimport();
                var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(target);
                if (!prefab || !prefab.GetComponentInChildren<MeshFilter>())
                    throw new InvalidDataException("В импортированной модели нет геометрии.");
                return prefab;
            }
            catch
            {
                if (File.Exists(previous))
                {
                    File.Copy(previous, target, true);
                    AssetDatabase.ImportAsset(target, ImportAssetOptions.ForceSynchronousImport);
                }
                else AssetDatabase.DeleteAsset(target);
                throw;
            }
            finally
            {
                if (File.Exists(previous)) File.Delete(previous);
            }
        }

        private static void Run(string blender, string folder, string load, string mode)
        {
            var start = new ProcessStartInfo
            {
                FileName = blender, UseShellExecute = false, RedirectStandardOutput = true, RedirectStandardError = true
            };
            foreach (string value in new[] { "-b", load, "--python-exit-code", "1", "--python",
                Path.Combine(Root, "Tools", "City", "blender_house.py"), "--", mode, folder })
                start.ArgumentList.Add(value);
            using var process = Process.Start(start) ?? throw new IOException("Blender не запустился.");
            var output = process.StandardOutput.ReadToEndAsync();
            var errors = process.StandardError.ReadToEndAsync();
            if (!process.WaitForExit(90000))
            {
                process.Kill();
                throw new IOException("Blender не завершил обмен за 90 секунд.");
            }
            if (process.ExitCode != 0) throw new IOException($"Blender завершился с ошибкой.\n{output.Result}\n{errors.Result}");
        }

        private static string Executable()
        {
            string configured = EditorPrefs.GetString(BlenderPreference);
            if (File.Exists(configured)) return configured;
            string common = Application.platform == RuntimePlatform.OSXEditor
                ? "/Applications/Blender.app/Contents/MacOS/Blender"
                : Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles), "Blender Foundation", "Blender", "blender.exe");
            if (File.Exists(common)) return common;
            string path = EditorUtility.OpenFilePanel("Исполняемый файл Blender", "", "");
            if (!File.Exists(path)) throw new FileNotFoundException("Укажи исполняемый файл Blender.");
            EditorPrefs.SetString(BlenderPreference, path);
            return path;
        }
    }
}
