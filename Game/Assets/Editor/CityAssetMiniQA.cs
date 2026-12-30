#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using Panos.City;
using UnityEditor;
using UnityEngine;

namespace Panos.CityEditor
{
    public static class CityAssetMiniQA
    {
        const string Menu = "pAnos/Кемерово/QA/";
        static readonly string[] Entries = { "250541773824", "234748896256", "191090310144", "101244542976" };

        [MenuItem(Menu + "Модели домов и входы")]
        public static void Run()
        {
            var edits = AssetDatabase.LoadAssetAtPath<CityOverrides>("Assets/City/ManualEdits.asset");
            if (!edits) throw new InvalidDataException("Missing ManualEdits.asset");
            var roots = new HashSet<GameObject>();
            int entries = 0;
            foreach (var b in edits.buildings)
            {
                if (b == null || b.deleted || !b.model) continue;
                roots.Add(b.model);
                // Keep in sync with CityRedDistrictYards.AttachRedEntry.
                if (!Entries.Contains(b.id)) continue;
                var entry = Resources.Load<GameObject>("Kemerovo/RedDistrict/Entry_" + b.id);
                if (entry && entry.TryGetComponent<RedDistrictEntrance>(out var link) && link.hostModel == b.model)
                {
                    if (roots.Add(entry)) entries++;
                }
                else Debug.LogWarning("[MiniQA] skipped missing or mismatched entry " + b.id);
            }
            Debug.Log($"[MiniQA] bound entries={entries}");
            Inspect(roots);
        }

        [MenuItem(Menu + "Выбранные модели и иерархии")]
        public static void Selected() => Inspect(Selection.gameObjects);

        static string Location(Component c)
        {
            var parts = new Stack<string>();
            for (var t = c.transform; t; t = t.parent)
                parts.Push($"{t.name.Replace("%", "%25").Replace("/", "%2F")}[{t.GetSiblingIndex()}]");
            return string.Join("/", parts) + $"::{c.GetType().Name}[{Array.IndexOf(c.GetComponents<Component>(), c)}]";
        }

        sealed class Map
        {
            public string path, hash, info;
            public bool readable;
            public readonly SortedSet<string> models = new(StringComparer.Ordinal);
            public override string ToString() => $"{path} {info} RW={readable} <- {string.Join(", ", models)}";
        }

        static Map Read(Texture2D tex)
        {
            string path = AssetDatabase.GetAssetPath(tex);
            var importer = AssetImporter.GetAtPath(path) as TextureImporter;
            int w = tex.width, h = tex.height;
            if (importer) importer.GetSourceTextureWidthAndHeight(out w, out h);
            if (Math.Max(w, h) < 4096 && Math.Max(tex.width, tex.height) < 4096) return null;
            var map = new Map {
                path = path, readable = importer ? importer.isReadable : tex.isReadable,
                info = $"{w}x{h}->{tex.width}x{tex.height} {tex.format}"
            };
            if (importer && path.StartsWith("Assets/", StringComparison.Ordinal))
            {
                map.info += $" {importer.textureType} sRGB={importer.sRGBTexture}";
                try
                {
                    using var sha = SHA256.Create();
                    using var file = File.OpenRead(path);
                    map.hash = BitConverter.ToString(sha.ComputeHash(file)).Replace("-", "");
                }
                catch (Exception e) when (e is IOException || e is UnauthorizedAccessException)
                {
                    Debug.LogWarning($"[MiniQA] incomplete hash: {path} {e.Message}");
                }
            }
            else map.path += "#" + tex.name + " (source hash unavailable)";
            return map;
        }

        // Accept already assembled roots too, without opening scenes or spawning objects.
        public static int Inspect(IEnumerable<GameObject> roots)
        {
            var owners = new Dictionary<Renderer, (LODGroup group, string slot)>();
            var maps = new Dictionary<Texture2D, Map>();
            var groups = new HashSet<LODGroup>();
            int count = 0, errors = 0;
            foreach (var root in roots.Where(o => o).Distinct())
            {
                count++;
                string model = AssetDatabase.GetAssetPath(root);
                if (string.IsNullOrEmpty(model)) model = root.scene.path + "/" + Location(root.transform);
                foreach (var group in root.GetComponentsInChildren<LODGroup>(true))
                {
                    if (!groups.Add(group)) continue;
                    var levels = group.GetLODs();
                    for (int i = 0; i < levels.Length; i++)
                    {
                        var seen = new Dictionary<Renderer, string>();
                        var renderers = levels[i].renderers;
                        for (int j = 0; j < renderers.Length; j++)
                        {
                            var r = renderers[j];
                            if (!r) continue;
                            string slot = $"{model} | {Location(group)} LOD{i}[{j}]";
                            string code;
                            if (seen.TryGetValue(r, out var first)) code = "DUP_SLOT";
                            else
                            {
                                seen.Add(r, slot);
                                if (!owners.TryGetValue(r, out var owner))
                                {
                                    owners.Add(r, (group, slot));
                                    continue;
                                }
                                if (owner.group == group) continue;
                                first = owner.slot;
                                code = "MULTI_GROUP";
                            }
                            errors++;
                            Debug.LogError($"[MiniQA:{code}] {Location(r)} | {first} <> {slot}", r);
                        }
                    }
                }

                foreach (var mat in root.GetComponentsInChildren<Renderer>(true)
                    .SelectMany(r => r.sharedMaterials).Where(m => m).Distinct())
                foreach (var key in mat.GetTexturePropertyNames())
                {
                    if (!(mat.GetTexture(key) is Texture2D tex) || !AssetDatabase.Contains(tex)) continue;
                    if (!maps.TryGetValue(tex, out var map)) maps.Add(tex, map = Read(tex));
                    map?.models.Add(model);
                }
            }
            if (count == 0) throw new InvalidOperationException("MiniQA: no model roots");
            Debug.Log($"[MiniQA:LOD] roots={count} groups={groups.Count} conflicts={errors}");
            var large = maps.Values.Where(m => m != null).OrderBy(m => m.path, StringComparer.Ordinal).ToList();
            var copies = large.Where(m => m.hash != null).GroupBy(m => m.hash)
                .Where(g => g.Select(m => m.path).Distinct().Count() > 1).ToList();
            Debug.Log($"[MiniQA:4K] textures={large.Count} shared={large.Count(m => m.models.Count > 1)} " +
                $"RW={large.Count(m => m.readable)} copySets={copies.Count} unhashed={large.Count(m => m.hash == null)}");
            foreach (var map in large)
            {
                if (map.readable) Debug.LogWarning("[MiniQA:RW] " + map);
                if (map.models.Count > 1) Debug.Log("[MiniQA:SHARED] " + map);
            }
            foreach (var set in copies)
                Debug.LogWarning($"[MiniQA:COPY?] SHA256={set.Key}\n" + string.Join("\n", set.Select(m => m.ToString())));
            return errors;
        }
    }
}
#endif
