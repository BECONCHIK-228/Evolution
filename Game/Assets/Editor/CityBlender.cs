using System;
using System.Diagnostics;
using System.IO;
using System.Globalization;
using System.Linq;
using System.Threading.Tasks;
using Panos.City;
using UnityEditor;
using UnityEngine;

namespace Panos.CityEditor
{
    internal static partial class CityBlender
    {
        private const string BlenderPreference = "Panos.Kemerovo.BlenderExecutable";
        private static string Root => Path.GetFullPath(Path.Combine(Application.dataPath, "../.."));
        private static string Folder(string id) => Path.Combine(Root, "work", "Blender", "House_" + id);
        internal static long SavedAt(string id)
        {
            string path = Path.Combine(Folder(id), "House.blend");
            return File.Exists(path) ? File.GetLastWriteTimeUtc(path).Ticks : 0;
        }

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

        public static void Open(CityChunk.House house, float mapHeight)
        {
            Launch(CreateDraft(house), mapHeight);
        }

        public static void OpenProp(CityOverrides.Prop prop, GameObject model = null) => Launch(PropDraft(prop,model));

        internal static string PropKey(CityOverrides.Prop prop)
        {
            // Keep each base model in its own draft. Local revisions continue using their original .blend.
            string source = string.IsNullOrEmpty(prop.variant) ? prop.kind : prop.variant;
            string key = "prop-" + prop.id + "-" + source.Replace('/', '-');
            if (string.IsNullOrEmpty(prop.variant)) return key;
            return EditorPrefs.GetString("Panos.Draft."+Application.dataPath+prop.id+prop.variant,key);
        }

        internal static void RememberDraft(string id,string variant,string key) =>
            EditorPrefs.SetString("Panos.Draft."+Application.dataPath+id+variant,key);

        internal static string PropDraft(CityOverrides.Prop prop, GameObject model = null)
        {
            string folder = Folder(PropKey(prop));
            Directory.CreateDirectory(folder);
            string blend = Path.Combine(folder, "House.blend");
            if (!File.Exists(blend))
            {
                string source = string.IsNullOrEmpty(prop.variant) ? (CityRoadKit.IsProp(prop.kind) ? prop.kind : "Street/" + prop.kind) : "StreetVariants/" + prop.variant;
                var prefab = model ? model : Resources.Load<GameObject>(source);
                string path = AssetDatabase.GetAssetPath(prefab);
                if (prefab && !path.EndsWith(".fbx",StringComparison.OrdinalIgnoreCase))
                {
                    WriteGeometry(prefab, folder);
                    Run(Executable(),folder,"--factory-startup","geometry");
                    return blend;
                }
                if (!File.Exists(path)) throw new FileNotFoundException("Модель объекта не найдена.");
                var start = StartInfo(Executable(), folder, "--factory-startup", "prop");
                start.ArgumentList.Add(Path.GetFullPath(path));
                Run(start);
            }
            return blend;
        }

        public static string ApplyProp(CityOverrides.Prop prop)
        {
            var id = PropKey(prop);
            var folder = Folder(id);
            var stamp = SavedAt(id);
            if (stamp == 0) throw new FileNotFoundException("Сначала открой объект в Blender.");
            Run(Executable(), folder, Path.Combine(folder, "House.blend"), "export");
            // Each saved revision is independent so undo and existing duplicates keep their meshes.
            string variant = prop.id + "-" + Guid.NewGuid().ToString("N");
            Import(id, stamp, Path.Combine(folder, "House.fbx"), variant);
            RememberDraft(prop.id,variant,id);
            return variant;
        }

        internal static ProcessStartInfo LaunchInfo(string blend, float mapHeight)
        {
            var process = new ProcessStartInfo { FileName = Executable(), UseShellExecute = false };
            process.ArgumentList.Add(blend);
            // Run after loading the saved file. Only a user save should trigger the Unity watcher.
            if (float.IsFinite(mapHeight) && mapHeight > 0)
            {
                process.ArgumentList.Add("--python");
                process.ArgumentList.Add(Path.Combine(Root, "Tools", "City", "blender_house.py"));
                process.ArgumentList.Add("--");
                process.ArgumentList.Add("height");
                process.ArgumentList.Add(Path.GetDirectoryName(blend));
                process.ArgumentList.Add(mapHeight.ToString("R", CultureInfo.InvariantCulture));
            }
            return process;
        }

        private static void Launch(string blend, float mapHeight = 0)
        {
            Process.Start(LaunchInfo(blend, mapHeight))?.Dispose();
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
            long stamp = SavedAt(id);
            Run(Executable(), folder, blend, "export");
            return Import(id, stamp, Path.Combine(folder, "House.fbx"));
        }

        internal static Task ExportAsync(string id, string output)
        {
            var folder = Folder(id);
            var start = StartInfo(Executable(), folder, Path.Combine(folder, "House.blend"), "export");
            start.ArgumentList.Add(output);
            return Task.Run(() => Run(start));
        }

        internal static GameObject Import(string id, long stamp, string generated, string variant = null)
        {
            if (SavedAt(id) != stamp)
                throw new IOException("Файл изменился во время импорта. Повтори команду.");
            string parent = variant == null ? "Assets/City" : "Assets/Resources";
            string folder = variant == null ? "Buildings" : "StreetVariants";
            if (!AssetDatabase.IsValidFolder(parent + "/" + folder)) AssetDatabase.CreateFolder(parent, folder);
            string target = $"{parent}/{folder}/{variant ?? "House_" + id}.fbx";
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
                importer.addCollider = variant == null;
                if (variant != null)
                {
                    foreach (var material in AssetDatabase.LoadAllAssetsAtPath(target).OfType<Material>())
                    {
                        if (!material.name.StartsWith("City_", StringComparison.Ordinal)) continue;
                        var shared = AssetDatabase.LoadAssetAtPath<Material>("Assets/City/StreetColors/" + material.name + ".mat");
                        if (shared) importer.AddRemap(new AssetImporter.SourceAssetIdentifier(material), shared);
                    }
                }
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

        private static ProcessStartInfo StartInfo(string blender, string folder, string load, string mode)
        {
            var start = new ProcessStartInfo
            {
                FileName = blender, UseShellExecute = false, RedirectStandardOutput = true, RedirectStandardError = true
            };
            foreach (string value in new[] { "-b", "--disable-autoexec", load, "--python-exit-code", "1", "--python",
                Path.Combine(Root, "Tools", "City", "blender_house.py"), "--", mode, folder })
                start.ArgumentList.Add(value);
            return start;
        }

        private static void Run(string blender, string folder, string load, string mode) =>
            Run(StartInfo(blender, folder, load, mode));

        private static void Run(ProcessStartInfo start)
        {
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
