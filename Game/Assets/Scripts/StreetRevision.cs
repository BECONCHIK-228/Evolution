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

        // A brush only creates new IDs. Later edits and erasures use normal changes
        // with parents, so individual plants still participate in history and merges.
        [Serializable]
        private struct Plant
        {
            public string id, kind;
            public Vector3 position, stretch;
            public float yaw, scale;
            public Prop ExpandProp() => new Prop
                { id = id, kind = kind, position = position, stretch = stretch, yaw = yaw, scale = scale };
            public Change Expand() => new Change
            {
                id = id, parents = Array.Empty<string>(), value = ExpandProp()
            };
        }

        [SerializeField] private List<Plant> plants = new();
        public int ChangeCount => changes.Count + plants.Count;

        public Change FindChange(string id)
        {
            var change = changes.Find(c => c.id == id);
            if (change != null) return change;
            foreach (var plant in plants)
                if (plant.id == id) return plant.Expand();
            return null;
        }

        private IEnumerable<Change> Entries()
        {
            foreach (var change in changes) yield return change;
            foreach (var plant in plants) yield return plant.Expand();
        }

        public static StreetRevision Planting(List<Prop> added)
        {
            var revision = CreateInstance<StreetRevision>();
            revision.name = Guid.NewGuid().ToString("N");
            foreach (var p in added)
                revision.plants.Add(new Plant { id = p.id, kind = p.kind, position = p.position,
                    yaw = p.yaw, scale = p.scale, stretch = p.stretch });
            return revision;
        }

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
                saved.Clear();
                var visible = new Dictionary<string, Prop>(source.props.Count);
                foreach (var p in source.props)
                    visible[p.id] = p;
                var all = history.OrderBy(r => r.name, StringComparer.Ordinal).ToList();
                var superseded = new HashSet<(string, string)>();
                target.library = new List<CityOverrides.Entry>(source.library);
                int parentCount = 0, entryCount = 0;
                foreach (var revision in all)
                {
                    entryCount += revision.ChangeCount;
                    foreach (var c in revision.changes) parentCount += c.parents?.Length ?? 0;
                }
                superseded.EnsureCapacity(parentCount);
                foreach (var revision in all)
                {
                    target.library.AddRange(revision.models);
                    foreach (var c in revision.changes)
                        foreach (var parent in c.parents ?? Array.Empty<string>())
                            superseded.Add((c.id, parent));
                }
                // Most old plant IDs are tombstones, but their heads remain necessary
                // for individual history, conflicts, deletion and undo. Allocate exactly
                // one slot initially; growing on genuine conflicting heads is unchanged.
                heads.EnsureCapacity(Mathf.Max(0, entryCount - superseded.Count));
                bool FirstHead(StreetRevision revision, string revisionName, string id)
                {
                    if (superseded.Contains((id, revisionName))) return false;
                    if (heads.TryGetValue(id, out var tips))
                    {
                        tips.Add(revision);
                        return false;
                    }
                    heads.Add(id, new List<StreetRevision>(1) { revision });
                    return true;
                }
                foreach (var revision in all)
                {
                    // Unity's native Object.name getter returns a managed string;
                    // retrieve it once per immutable revision, not once per old ID.
                    string revisionName = revision.name;
                    foreach (var c in revision.changes)
                    {
                        if (!FirstHead(revision, revisionName, c.id)) continue;
                        if (c.deleted) visible.Remove(c.id);
                        else visible[c.id] = c.value;
                    }
                    // Compact plant records can be rejected without allocating a Change
                    // and a Prop for a superseded record or additional parallel head.
                    foreach (var plant in revision.plants)
                        if (FirstHead(revision, revisionName, plant.id))
                            visible[plant.id] = plant.ExpandProp();
                }
                target.props = new List<Prop>(visible.Count);
                foreach (var p in visible.Values)
                {
                    var clone = p.Clone();
                    target.props.Add(clone);
                    saved[clone.id] = JsonUtility.ToJson(clone);
                }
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
                foreach (var c in revision.Entries())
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
