using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEditor;
using Panos.City;
using Prop = Panos.City.CityOverrides.Prop;

namespace Panos.CityEditor
{
    internal sealed partial class CityEditorWindow
    {
        private float Rand() => (float)random.NextDouble();
        private void Scatter(Vector3 center)
        {
            if (propKind == null)
                return;
            if (lastPlant.HasValue && Vector3.Distance(lastPlant.Value, center) < vegetationRadius * .4f)
                return;
            var pool = Catalog.Where(Matches).Where(x => !onlyStars || Star(x.kind)).ToArray();
            using var collisionScope = avoid ? new PlantColliderScope(this) : null;
            if (!avoid) Physics.SyncTransforms();
            int count = Mathf.Max(1, Mathf.RoundToInt(Mathf.PI * vegetationRadius * vegetationRadius * density));
            var nearby = world.Street.props.Where(p => (p.position - center).sqrMagnitude < Mathf.Pow(vegetationRadius + clearance, 2)).ToList();
            for (int i = 0; i < count; i++)
            {
                float angle = Rand() * 2 * Mathf.PI;
                var point = center + new Vector3(Mathf.Cos(angle), 0, Mathf.Sin(angle)) * Mathf.Sqrt(Rand()) * vegetationRadius;
                if (!world.LoadedChunk(world.CellAt(point)) || nearby.Any(p => (point - p.position).sqrMagnitude < clearance * clearance))
                    continue;
                if (avoid && !TryPlant(ref point))
                    continue;
                if (!avoid)
                    point = OnSurface(point);
                string kind = randomKind && pool.Length > 0 ? pool[random.Next(pool.Length)].kind : propKind;
                var item = new Prop { kind = PickWeighted(kind), position = point, layer = activeLayer, scale = Mathf.Clamp(stampScale * (1 + (Rand() - .5f) * scatter), .1f, 10), yaw = Rand() * 360 };
                if (CityRoadKit.IsProp(item.kind))
                {
                    item.elevation = DefaultElevation(item.kind);
                    item.position = OnSurface(point, item.kind) + Vector3.up * item.elevation;
                }
                BeginProps("Кисть объектов");
                AddProp(item);
                nearby.Add(item);
            }
            lastPlant = center;
        }

        private void StartLineEdit(Prop anchor)
        {
            ResetPropTool();
            editingLine = anchor.group;
            tool = anchor.lineTool;
            propKind = anchor.kind;
            stampScale = anchor.scale;
            activeLayer = anchor.layer;
            spacing = Mathf.Max(.5f, anchor.interval * anchor.scale);
            sag = anchor.sag * anchor.scale;
            cableHeight = anchor.poleHeight * anchor.scale;
            foreach (var local in anchor.path)
            {
                var point = anchor.position + anchor.Rotation * Vector3.Scale(local, anchor.Size);
                point.y = 0;
                sketch.Add(point);
            }
            var tangent = sketch[1] - sketch[0];
            stampYaw = anchor.yaw - Mathf.Atan2(-tangent.z, tangent.x) * Mathf.Rad2Deg;
            SceneView.RepaintAll();
        }

        private void BuildLine()
        {
            if (sketch.Count < 2 || (tool == 4 && propKind == null))
                return;
            var batch = new List<Prop>();
            string group = Guid.NewGuid().ToString("N");
            if (tool == 5)
            {
                bool pipe = propKind == "Pipe";
                foreach (var pos in sketch)
                    if (!pipe)
                        batch.Add(new Prop { kind = "Pole", position = pos, stretch = new(1, cableHeight / 7.6f, 1), group = group });
                for (int i = 1; i < sketch.Count; i++)
                {
                    var a = sketch[i - 1];
                    var b = sketch[i];
                    int n = pipe ? 1 : Mathf.Clamp(Mathf.CeilToInt(Vector3.Distance(a, b) / 3), 6, 48);
                    Vector3 At(float t) => Vector3.Lerp(a, b, t) + Vector3.up * (cableHeight - (pipe ? 0 : 4 * Mathf.Min(sag, cableHeight * .9f) * t * (1 - t)));
                    for (int j = 0; j < n; j++)
                    {
                        var start = At((float)j / n);
                        var v = At((float)(j + 1) / n) - start;
                        if (v.sqrMagnitude < .00001f)
                            continue;
                        var r = Quaternion.FromToRotation(Vector3.up, v.normalized).eulerAngles;
                        float width = pipe ? .36f : .048f;
                        batch.Add(new Prop
                        {
                            kind = pipe ? "Pipe" : "Cable",
                            position = start,
                            elevation = start.y,
                            group = group,
                            stretch = new Vector3(width, v.magnitude + .01f, width),
                            yaw = r.y,
                            tilt = r.x,
                            roll = r.z
                        });
                    }
                }
            }
            else
            {
                float remaining = 0;
                for (int i = 1; i < sketch.Count; i++)
                {
                    var p = sketch[i - 1];
                    var q = sketch[i];
                    var a = (q - sketch[Math.Max(0, i - 2)]) * .5f;
                    var b = (sketch[Math.Min(i + 1, sketch.Count - 1)] - p) * .5f;
                    var start = p;
                    for (int j = 1; j <= 32; j++)
                    {
                        float t = j / 32f;
                        var end = Vector3.Lerp(p, q, t * t * (3 - 2 * t)) + t * (1 - t) * ((1 - t) * a - t * b);
                        var delta = end - start;
                        float length = delta.magnitude;
                        for (; remaining <= length && length > .0001f; remaining += spacing)
                        {
                            if (batch.Count >= 2000)
                            {
                                ShowNotification(new GUIContent("Увеличь интервал"));
                                return;
                            }
                            batch.Add(new Prop
                            {
                                kind = propKind,
                                group = group,
                                position = OnSurface(start + delta.normalized * remaining, propKind) + Vector3.up * DefaultElevation(propKind),
                                elevation = DefaultElevation(propKind),
                                scale = stampScale,
                                yaw = stampYaw + LineYaw(propKind, delta)
                            });
                        }
                        remaining -= length;
                        start = end;
                    }
                }
            }
            if (batch.Count == 0 || batch.Any(p => !world.HasCell(world.CellAt(p.position))))
                return;
            for (int i = 0; i < batch.Count; i++)
            {
                batch[i].lineId = group;
                batch[i].lineIndex = i;
            }
            var anchor = batch[0];
            anchor.lineTool = tool;
            anchor.interval = spacing / anchor.scale;
            anchor.sag = sag / anchor.scale;
            anchor.poleHeight = cableHeight / anchor.scale;
            var size = anchor.Size;
            anchor.path = sketch.Select(point => Vector3.Scale(Quaternion.Inverse(anchor.Rotation) * (point - anchor.position),
                new Vector3(1 / size.x, 1 / size.y, 1 / size.z))).ToArray();
            if (!string.IsNullOrEmpty(editingLine))
            {
                var previous = world.Street.props.Where(p => p.group == editingLine).OrderBy(p => p.lineIndex).ToList();
                if (previous.Count == 0 || previous.Any(p => p.lineId != editingLine || p.locked || !CanPick(p) || !string.IsNullOrEmpty(p.variant)))
                {
                    ShowNotification(new GUIContent("Проверь группу, блокировки и модели Blender."));
                    return;
                }
                for (int i = 0; i < Math.Min(previous.Count, batch.Count); i++)
                    batch[i].id = previous[i].id;
                BeginProps("Изменить линию");
                foreach (var p in previous)
                    dirtyCells.Add(world.CellAt(p.position));
                world.Street.props.RemoveAll(p => p.group == editingLine);
            }
            PlaceBatch(batch);
            ResetPropTool();
        }

        private void BuildArea(Vector3 a, Vector3 b)
        {
            var min = Vector3.Min(a, b);
            var extent = Vector3.Max(a, b) - min;
            if (extent.x > 200 || extent.z > 200 || extent.x < 3 || extent.z < 5)
            {
                ShowNotification(new GUIContent("Площадка от 3 × 5 до 200 × 200 м"));
                return;
            }
            var batch = new List<Prop>();
            using var collisionScope = new PlantColliderScope(this);
            void Put(string kind, float x, float z, float yaw = 0, float w = 1, float d = 1)
            {
                var point = min + new Vector3(x, 0, z);
                if (!TryPlant(ref point))
                    return;
                batch.Add(new Prop { position = point, kind = kind, yaw = yaw, stretch = new Vector3(w, 1, d) });
            }
            if (tool == 6)
            {
                for (float z = 2.5f; z <= extent.z - 2.5f; z += 10.5f)
                {
                    float pitch = bayWidth / Mathf.Cos(bayAngle * Mathf.Deg2Rad);
                    float pad = 2.5f * Mathf.Abs(Mathf.Sin(bayAngle * Mathf.Deg2Rad));
                    for (float x = .1f + pad; x <= extent.x - pad; x += pitch)
                    {
                        Put("Stripe", x, z, bayAngle, .1f, 5);
                        if (x + pitch <= extent.x - pad && Rand() < fill)
                            Put(new[] { "Taxi", "Hatch", "Sedan" }[random.Next(3)], x + pitch / 2, z, bayAngle + (Rand() < .5f ? 0 : 180));
                    }
                }
            }
            else
            {
                var pools = new[]{"Bench Swing Birch Bin Lamp Slide Sandbox","Planter Lamp Swing Bench Bollard Gym","Bush Grass Birch Oak",
                    "TimberFence Planter Box Birch","Gym Bench Bin Lamp Slide","Garage" };
                var pool = pools[yardType].Split(' ');
                float step = yardType == 5 ? 4 : yardType == 2 ? 3 : 6;
                for (float x = step / 2; x < extent.x - 1; x += step)
                    for (float z = step / 2; z < extent.z - 1; z += step)
                        Put(pool[random.Next(pool.Length)], x, z, yardType == 5 ? 0 : random.Next(4) * 90);
            }
            collisionScope.Dispose();
            PlaceBatch(batch);
        }
    }
}
