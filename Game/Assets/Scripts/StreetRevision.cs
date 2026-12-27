using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using Prop = Panos.City.CityOverrides.Prop;

namespace Panos.City
{
    // One immutable asset per gesture. Edits to unrelated IDs never share a file.
    public sealed class StreetRevision : ScriptableObject
    {
        public string author;
        public long created;
        public List<Change> changes = new();
        public List<CityOverrides.Entry> models = new();

        [Serializable]
        public class Change
        {
            public string id;
            public string[] parents;
            public bool deleted;
            public Prop value;
        }

        public sealed class Index
        {
            public readonly Dictionary<string, List<StreetRevision>> heads = new();
            private readonly Dictionary<string, string> saved = new();

            public IEnumerable<string> Conflicts => heads.Where(pair => pair.Value.Count > 1).Select(pair => pair.Key);

            public void Load(CityOverrides source, CityOverrides target, IEnumerable<StreetRevision> history)
            {
                heads.Clear();
                var original = new Dictionary<string, Prop>();
                saved.Clear();
                foreach (var p in source.props)
                    original[p.id] = p;
                var all = history.OrderBy(r => r.name, StringComparer.Ordinal).ToList();
                var superseded = new HashSet<(string, string)>();
                target.library = new List<CityOverrides.Entry>(source.library);
                foreach (var revision in all)
                {
                    target.library.AddRange(revision.models);
                    foreach (var c in revision.changes)
                        foreach (var parent in c.parents ?? Array.Empty<string>())
                            superseded.Add((c.id, parent));
                }
                var visible = new Dictionary<string, Prop>(original);
                foreach (var revision in all)
                    foreach (var c in revision.changes)
                    {
                        if (superseded.Contains((c.id, revision.name)))
                            continue;
                        if (!heads.TryGetValue(c.id, out var tips))
                            heads[c.id] = tips = new();
                        tips.Add(revision);
                        if (tips.Count > 1)
                            continue;
                        if (c.deleted)
                            visible.Remove(c.id);
                        else
                            visible[c.id] = c.value;
                    }
                target.props = visible.Values.Select(p => p.Clone()).ToList();
                foreach (var p in target.props)
                    saved[p.id] = JsonUtility.ToJson(p);
            }

            public StreetRevision Diff(CityOverrides target, string resolve = null)
            {
                var revision = CreateInstance<StreetRevision>();
                revision.name = Guid.NewGuid().ToString("N");
                var current = target.props.ToDictionary(p => p.id);
                foreach (var id in current.Keys.Union(saved.Keys).Union(resolve == null ? Array.Empty<string>() : new[] { resolve }))
                {
                    current.TryGetValue(id, out var p);
                    if (id != resolve && p != null && saved.TryGetValue(id, out var json) && json == JsonUtility.ToJson(p))
                        continue;
                    heads.TryGetValue(id, out var tips);
                    if (tips?.Count > 1 && id != resolve)
                        continue;
                    revision.changes.Add(new Change
                    {
                        id = id,
                        value = p?.Clone(),
                        deleted = p == null,
                        parents = tips?.Select(r => r.name).ToArray() ?? Array.Empty<string>()
                    });
                }
                return revision;
            }

            public void Accept(StreetRevision revision)
            {
                foreach (var c in revision.changes)
                {
                    heads[c.id] = new() { revision };
                    if (c.deleted)
                        saved.Remove(c.id);
                    else
                        saved[c.id] = JsonUtility.ToJson(c.value);
                }
            }
        }
    }
}
