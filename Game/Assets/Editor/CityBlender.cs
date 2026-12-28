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
        private static string DraftFolder(string id)
        {
            var root = Folder(id);
            var pointer = Path.Combine(root, "active-draft.txt");
            if (File.Exists(pointer) && Guid.TryParseExact(File.ReadAllText(pointer).Trim(), "N", out var revision))
                return Path.Combine(root, "revisions", revision.ToString("N"));
            return root;
        }

        private static bool Mirrored(string id, CityOverrides.Building edit) =>
            edit != null && edit.model && (edit.blenderModel || edit.model.name == $"House_{id}");

        private static string ModelStamp(GameObject model, bool mirrored)
        {
            if (!model) return "base";
            string path = AssetDatabase.GetAssetPath(model);
            if (string.IsNullOrEmpty(path)) throw new InvalidDataException("Модель дома не сохранена в проекте.");
            return path + "\n" + AssetDatabase.GetAssetDependencyHash(path) + "\n" + mirrored;
        }

        private static bool Matches(string folder, GameObject model, bool mirrored)
        {
            if (!File.Exists(Path.Combine(folder, "House.blend"))) return false;
            var stampFile = Path.Combine(folder, "model-source.txt");
            if (File.Exists(stampFile)) return File.ReadAllText(stampFile) == ModelStamp(model, mirrored);
            // Legacy local drafts can be retained if their last exported FBX is byte-for-byte the model on the map.
            if (!model) return File.Exists(Path.Combine(folder, "source.json"));
            var exported = Path.Combine(folder, "House.fbx");
            string asset = AssetDatabase.GetAssetPath(model);
            if (!mirrored || !File.Exists(exported) || !File.Exists(asset) || new FileInfo(exported).Length != new FileInfo(asset).Length) return false;
            using var sha = System.Security.Cryptography.SHA256.Create();
            using var a = File.OpenRead(exported);
            using var b = File.OpenRead(asset);
            return sha.ComputeHash(a).SequenceEqual(sha.ComputeHash(b));
        }

        internal static bool DraftMatches(string id, CityOverrides.Building edit) =>
            Matches(DraftFolder(id), edit?.model, Mirrored(id, edit));

        internal static bool DraftMirrored(string id)
        {
            var stampFile = Path.Combine(DraftFolder(id), "model-source.txt");
            return !File.Exists(stampFile) || !File.ReadAllText(stampFile).EndsWith("\nFalse", StringComparison.Ordinal);
        }
        internal static long SavedAt(string id)
        {
            string path = Path.Combine(DraftFolder(id), "House.blend");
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

        public static void Open(CityChunk.House house, float mapHeight, CityOverrides.Building edit = null)
        {
            Launch(CreateDraft(house, edit), mapHeight);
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

        internal static string CreateDraft(CityChunk.House house, CityOverrides.Building edit = null)
        {
            string root = Folder(house.Id);
            string folder = DraftFolder(house.Id);
            var model = edit?.model;
            bool mirrored = Mirrored(house.Id, edit);
            string stamp = ModelStamp(model, mirrored);
            if (Matches(folder, model, mirrored))
            {
                File.WriteAllText(Path.Combine(folder, "model-source.txt"), stamp);
                return Path.Combine(folder, "House.blend");
            }
            // A stale local draft may contain unsaved-to-Unity work. Never replace or move it.
            // Use a new revision folder; the old Blender window can save its own file safely.
            bool legacyEmpty = !Directory.Exists(root) || !Directory.EnumerateFileSystemEntries(root).Any();
            string revision = legacyEmpty ? null : Guid.NewGuid().ToString("N");
            folder = revision == null ? root : Path.Combine(root, "revisions", revision);
            Directory.CreateDirectory(folder);
            string blend = Path.Combine(folder, "House.blend");
            if (model)
            {
                string path = AssetDatabase.GetAssetPath(model);
                if (path.EndsWith(".fbx", StringComparison.OrdinalIgnoreCase) && File.Exists(path))
                {
                    var start = StartInfo(Executable(), folder, "--factory-startup", "house-model");
                    start.ArgumentList.Add(Path.GetFullPath(path));
                    Run(start);
                }
                else
                {
                    WriteGeometry(model, folder);
                    var start = StartInfo(Executable(), folder, "--factory-startup", "geometry");
                    Run(start);
                }
            }
            else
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
            if (!File.Exists(blend)) throw new IOException("Blender не создал черновик дома.");
            File.WriteAllText(Path.Combine(folder, "model-source.txt"), stamp);
            if (revision != null) File.WriteAllText(Path.Combine(root, "active-draft.txt"), revision);
            return blend;
        }

        public static GameObject Apply(string id)
        {
            string folder = DraftFolder(id);
            string blend = Path.Combine(folder, "House.blend");
            if (!File.Exists(blend)) throw new FileNotFoundException("Сначала открой дом в Blender.");
            long stamp = SavedAt(id);
            Run(Executable(), folder, blend, "export");
            return Import(id, stamp, Path.Combine(folder, "House.fbx"));
        }

        internal static Task ExportAsync(string id, string output)
        {
            var folder = DraftFolder(id);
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
            // Shared models already use their authored Unity orientation; do not mirror them on import.
            // A distinct native filename keeps the historical House_<id> mirroring fallback unambiguous.
            bool mirrored = variant == null && DraftMirrored(id);
            string target = $"{parent}/{folder}/{variant ?? ("House_" + id + (mirrored ? "" : "_native"))}.fbx";
            if (!File.Exists(generated) || new FileInfo(generated).Length < 100)
                throw new InvalidDataException("Blender не создал модель.");

            string previous = target + ".bak";
            var stampFile = Path.Combine(DraftFolder(id), "model-source.txt");
            string sourcePath = variant == null && File.Exists(stampFile) ? File.ReadLines(stampFile).FirstOrDefault() : null;
            var sourceImporter = !string.IsNullOrEmpty(sourcePath) && sourcePath != "base" && sourcePath != target ? AssetImporter.GetAtPath(sourcePath) as ModelImporter : null;
            var remaps = sourceImporter?.GetExternalObjectMap();
            if (File.Exists(target)) File.Copy(target, previous, true);
            try
            {
                File.Copy(generated, target, true);
                AssetDatabase.ImportAsset(target, ImportAssetOptions.ForceSynchronousImport);
                var importer = AssetImporter.GetAtPath(target) as ModelImporter;
                if (importer == null) throw new InvalidDataException("Unity не распознала модель Blender.");
                importer.addCollider = variant == null;
                if (sourceImporter)
                {
                    importer.bakeAxisConversion = sourceImporter.bakeAxisConversion;
                    importer.globalScale = sourceImporter.globalScale;
                }
                if (remaps != null)
                    foreach (var remap in remaps)
                        if (remap.Value is Material) importer.AddRemap(remap.Key, remap.Value);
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
                if (variant == null) File.WriteAllText(stampFile, ModelStamp(prefab, mirrored));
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
