using System;
using System.Linq;
using System.Collections.Generic;
using Panos.City;
using UnityEditor;
using UnityEngine;
using Profile = Panos.City.CityOverrides.RoadProfile;

namespace Panos.CityEditor
{
    internal sealed partial class CityEditorWindow
    {
        private readonly List<Vector3> roadPath = new();
        private Profile newProfile = new Profile();
        private bool walkOnly, showLanes;

        private bool roadExtras, sketchExtras;
        private int roadTool;
        private float bendRadius = 45;
        private bool fineRoad;

        private static float RoadNumber(string label, float value, float min, float max)
        {
            float result = EditorGUILayout.DelayedFloatField(label, value);
            return float.IsFinite(result) ? Mathf.Clamp(result, min, max) : value;
        }

        private void RoadToolbar()
        {
            using var box = new EditorGUILayout.VerticalScope(EditorStyles.helpBox);
            using var disabled = new EditorGUI.DisabledScope(roadDrag != null);
            roadTool = GUILayout.Toolbar(roadTool, new[] { "Изгиб", "Точка", "Оси XYZ" }, GUILayout.Height(24));
            if (roadTool == 0) bendRadius = EditorGUILayout.Slider("Радиус, м", bendRadius, 5, 200);
            if (roadTool != 2) fineRoad = EditorGUILayout.Toggle("Точно  ×0,1", fineRoad);
            GUILayout.Label(roadTool == 2 ? "Выбери точку и тяни за стрелку. Esc отменяет." :
                roadTool == 0 ? "Тяни полотно между точками. Shift — в 10 раз точнее, Esc — отмена." :
                "Тяни точку по земле. Shift — точнее, Esc — отмена.", EditorStyles.wordWrappedMiniLabel);
            GUILayout.Label("Двойной клик по дороге добавляет точку.", EditorStyles.wordWrappedMiniLabel);
            if (GUI.changed) SceneView.RepaintAll();
        }

        private static Profile RoadSettings(Profile profile, ref bool extras, bool editing, float curbLength=0, float curbFrom=.25f, float curbTo=.50f)
        {
            var next = new Profile
            {
                avenue = profile.avenue, measuredBed = profile.measuredBed, verge = profile.verge, carriageway = profile.carriageway,
                guardrail = profile.guardrail,
                lanes = profile.avenue ? profile.lanes : Mathf.Clamp(EditorGUILayout.DelayedIntField("Полосы", profile.lanes), 1, 8),
                oneWay = !profile.avenue && EditorGUILayout.Toggle("Односторонняя", profile.oneWay),
                left = RoadNumber("Левый тротуар, м", profile.left, 0, 8),
                right = RoadNumber("Правый тротуар, м", profile.right, 0, 8),
                smooth = EditorGUILayout.Toggle("Скруглять углы", profile.smooth),
                markings = EditorGUILayout.Toggle("Разметка", profile.markings),
                dashed = profile.dashed,
                curbs = profile.curbs, lamps = profile.lamps, fences = profile.fences,
                leftCurb=profile.leftCurb,rightCurb=profile.rightCurb,
                curbRanges=profile.curbRanges==null?null:(CityOverrides.CurbRange[])profile.curbRanges.Clone(),
                crossing = profile.crossing, signal = profile.signal, sign = profile.sign,
                parking = profile.parking, stop = profile.stop, crossingAt = profile.crossingAt
            };
            void ModelOptions()
            {
                next.dashed = EditorGUILayout.Toggle("Прерывистая линия", profile.dashed);
                if (profile.Boulevard) next.guardrail = EditorGUILayout.Toggle("Отбойник", profile.guardrail);
            }
            if (!editing) ModelOptions();
            bool changed = GUI.changed;
            extras = EditorGUILayout.Foldout(extras, "Обустройство и остановки", true);
            GUI.changed = changed;
            if (!extras) return next;
            if (editing) ModelOptions();
            next.curbs = EditorGUILayout.Toggle("Обычные бордюры", profile.curbs);
            CurbSettings(next,editing,curbLength,curbFrom,curbTo);
            next.lamps = EditorGUILayout.Toggle("Фонари", profile.lamps);
            next.fences = EditorGUILayout.Toggle("Ограждения", profile.fences);
            next.crossing = EditorGUILayout.Toggle("Зебра", profile.crossing);
            next.signal = EditorGUILayout.Toggle("Светофор", profile.signal);
            next.sign = EditorGUILayout.Toggle("Дорожный знак", profile.sign);
            next.parking = EditorGUILayout.Toggle("Карман парковки", profile.parking);
            next.stop = EditorGUILayout.Toggle("Остановка", profile.stop);
            if (next.crossing || next.signal || next.sign || next.parking || next.stop)
                next.crossingAt = RoadNumber("Положение на оси", profile.crossingAt, .01f, .99f);
            return next;
        }

        // Sample only the affected interval. Distances are measured along the
        // original road so a nearby hairpin cannot pull the other side along.
        private sealed class RoadDrag
        {
            public readonly CityChunk.Road preview;
            public readonly int anchor;
            public readonly Vector3[] source;
            private readonly float[] weights;
            public Vector3 last, delta;
            public int control;
            public SceneView view;

            // A press on the pavement uses a temporary anchor. Only a completed
            // drag writes it back, so selection and Escape leave the axis intact.
            public static RoadDrag OnSpan(CityChunk.Road road, Vector3 local, float radius)
            {
                var points = road.Points;
                ProjectRoad(local, points, out int i, out var nearest);
                if (i < 1) return null;
                if (Vector3.Distance(nearest, points[i-1]) < .5f) return new RoadDrag(road, i-1, radius);
                if (Vector3.Distance(nearest, points[i]) < .5f) return new RoadDrag(road, i, radius);
                var axis = new Vector3[points.Length+1];
                Array.Copy(points, axis, i);
                axis[i] = nearest;
                Array.Copy(points, i, axis, i+1, points.Length-i);
                return new RoadDrag(road, i, radius, axis);
            }

            public void Follow(Vector3 current, bool fine)
            {
                // Scale only the new movement when Shift changes mid-drag.
                Move(delta + (current-last) * (fine ? .1f : 1f));
                last = current;
            }

            public RoadDrag(CityChunk.Road road, int index, float radius, Vector3[] axis = null)
            {
                var points = axis ?? road.Points;
                var distances = new float[points.Length];
                for (int i = 1; i < points.Length; i++)
                    distances[i] = distances[i-1] + Vector3.Distance(points[i-1], points[i]);
                float center = distances[index];
                float left = Mathf.Min(radius, center);
                float right = Mathf.Min(radius, distances[^1] - center);
                var samples = new List<Vector3>();
                var influence = new List<float>();
                void Add(Vector3 p, float distance, bool selected)
                {
                    float reach = distance < 0 ? left : right;
                    samples.Add(p);
                    influence.Add(selected ? 1 : reach <= 0 ? 0 :
                        .5f + .5f * Mathf.Cos(Mathf.PI * Mathf.Clamp01(Mathf.Abs(distance) / reach)));
                }
                for (int i = 0; i < points.Length; i++)
                {
                    float end = distances[i] - center;
                    if (i > 0 && radius > 0)
                    {
                        float start = distances[i-1] - center;
                        float lo = Mathf.Max(start, -left), hi = Mathf.Min(end, right);
                        if (hi > lo)
                        {
                            float step = Mathf.Clamp((end <= 0 ? left : right) / 10, 1, 5);
                            int count = Mathf.Max(1, Mathf.RoundToInt((hi - lo) / step));
                            for (int j = 0; j <= count; j++)
                            {
                                float d = Mathf.Lerp(lo, hi, (float)j / count);
                                if (d - start < .5f || end - d < .5f) continue;
                                Add(Vector3.Lerp(points[i-1], points[i], (d-start)/(end-start)), d, false);
                            }
                        }
                    }
                    if (i == index) anchor = samples.Count;
                    Add(points[i], end, i == index);
                }
                source = samples.ToArray();
                weights = influence.ToArray();
                preview = new CityChunk.Road { Id = road.Id, Width = road.Width, Kind = road.Kind,
                    Profile = road.Profile, Points = (Vector3[])source.Clone() };
            }

            public void DrawInfluence(Vector3 origin)
            {
                using var scope = new Handles.DrawingScope(Color.white);
                for (int i = 1; i < weights.Length; i++)
                {
                    float weight = (weights[i-1] + weights[i]) * .5f;
                    if (weight <= 0) continue;
                    Handles.color = Color.Lerp(new Color(.2f,.92f,1f), new Color(1,.72f,.13f), weight);
                    Handles.DrawLine(origin + preview.Points[i-1], origin + preview.Points[i], 4);
                }
            }

            public void Move(Vector3 offset)
            {
                delta = offset;
                for (int i = 0; i < source.Length; i++) preview.Points[i] = source[i] + offset * weights[i];
            }
        }

        private RoadDrag roadDrag;
        private Vector2? roadClick;
        private static readonly Vector3 RoadLift = Vector3.up * .15f;

        private void CancelRoadDrag()
        {
            if (roadDrag == null) return;
            if (roadDrag.control == GUIUtility.hotControl) GUIUtility.hotControl = 0;
            roadDrag = null;
            SceneView.RepaintAll();
            Repaint();
        }

        private static float ProjectRoad(Vector3 point, Vector3[] path, out int segment, out Vector3 nearest)
        {
            float best = float.PositiveInfinity;
            segment = -1;
            nearest = default;
            for (int i = 1; i < path.Length; i++)
            {
                var v = path[i] - path[i-1];
                var diff = point - path[i-1];
                float length = v.x*v.x + v.z*v.z;
                if (length < .000001f) continue;
                float t = Mathf.Clamp01((diff.x*v.x + diff.z*v.z) / length);
                var p = path[i-1] + t*v;
                float d = (p.x-point.x)*(p.x-point.x) + (p.z-point.z)*(p.z-point.z);
                if (d >= best) continue;
                best = d;
                nearest = p;
                segment = i;
            }
            return Mathf.Sqrt(best);
        }

        private void PickRoad(Vector3 point, Event e, SceneView view, int control)
        {
            var hits = new List<(float score, CityChunk chunk, CityChunk.Road road)>();
            var tile = world.CellAt(point);
            foreach (var chunk in world.LoadedChunks)
            {
                if (Mathf.Abs(chunk.Cell.x-tile.x) > 1 || Mathf.Abs(chunk.Cell.y-tile.y) > 1) continue;
                var local = chunk.transform.InverseTransformPoint(world.transform.TransformPoint(point));
                if (local.x < -32 || local.x > 1056 || local.z < -32 || local.z > 1056) continue;
                foreach (var road in chunk.Roads)
                {
                    float distance = ProjectRoad(local, road.Route, out _, out _);
                    float half = Mathf.Max(.5f, road.Width * .5f);
                    if (distance > half + (road.Kind == 0 ? 1 : 3)) continue;
                    hits.Add((distance / half, chunk, road));
                }
            }
            if (hits.Count == 0) { roadId = null; node = -1; roadClick = null; return; }
            hits.Sort((a,b) => a.score.CompareTo(b.score));
            int current = hits.FindIndex(h => h.chunk.Cell == cell && h.road.Id == roadId);
            bool repeat = roadClick.HasValue && (roadClick.Value-e.mousePosition).sqrMagnitude < 16;
            int pick = repeat && current >= 0 ? (current+1) % hits.Count : 0;
            if (e.clickCount == 2 && repeat && current >= 0) pick = current;
            var hit = hits[pick];
            roadClick = e.mousePosition;
            cell = hit.chunk.Cell;
            roadId = hit.road.Id;
            node = -1;
            scroll = Vector2.zero;
            var cursor = world.transform.TransformPoint(point);
            var p = hit.chunk.transform.InverseTransformPoint(cursor);
            if (e.clickCount != 2 || !repeat)
            {
                if (roadTool != 0 || hit.score > 1f) return;
                roadDrag = RoadDrag.OnSpan(hit.road, p, bendRadius);
                if (roadDrag == null) return;
                roadDrag.view = view;
                roadDrag.last = cursor;
                GUIUtility.hotControl = roadDrag.control = control;
                return;
            }
            var points = hit.road.Points;
            ProjectRoad(p, points, out int i, out var nearest);
            if (i < 1) return;
            if (Vector3.Distance(nearest, points[i-1]) < .5f) { node = i-1; return; }
            if (Vector3.Distance(nearest, points[i]) < .5f) { node = i; return; }
            var updated = new List<Vector3>(points);
            updated.Insert(i, nearest);
            node = i;
            ChangeRoad(hit.road, hit.road.Width, updated.ToArray());
        }

        private static void DrawRoadPreview(CityChunk.Road road, Vector3 origin, bool lanes)
        {
            var route = road.Route;
            var line = new Vector3[route.Length];
            var left = new Vector3[line.Length];
            var right = new Vector3[line.Length];
            for (int i = 0; i < line.Length; i++)
            {
                var tangent = route[Math.Min(i+1, line.Length-1)] - route[Math.Max(0,i-1)];
                var side = Vector3.Cross(tangent, Vector3.up).normalized * (.5f * road.Width);
                line[i] = origin + route[i];
                left[i] = line[i] + side;
                right[i] = line[i] - side;
            }
            using var scope = new Handles.DrawingScope(new Color(.2f,.92f,1f));
            Handles.DrawAAPolyLine(3, line);
            Handles.color = new Color(.3f,.9f,1f,.72f);
            Handles.DrawAAPolyLine(2, left);
            Handles.DrawAAPolyLine(2, right);
            if (road.Profile?.avenue == true)
            {
                Handles.color = new Color(.93f, 1, .77f, .93f);
                var rail = new Vector3[line.Length];
                foreach (float d in new[] { -2f, -.48f, .48f, 2f })
                {
                    for (int i = 0; i < line.Length; i++)
                        rail[i] = line[i] + (left[i]-right[i]) * (d / road.Width);
                    Handles.DrawAAPolyLine(2, rail);
                }
            }
            if (!lanes) return;
            for (int lane = 0; lane < road.LaneCount; lane++)
            {
                var path = road.LaneRoute(lane);
                for (int j = 0; j < path.Length; j++) path[j] += origin;
                Handles.DrawAAPolyLine(2, path);
                int mid = path.Length / 2;
                if (mid == 0) continue;
                var direction = path[mid] - path[mid-1];
                if (direction.sqrMagnitude > .0001f)
                    Handles.ArrowHandleCap(0, path[mid] - direction * .5f, Quaternion.LookRotation(direction), 2, EventType.Repaint);
            }
        }

        private void RoadScene(SceneView view, Ray ray)
        {
            var e = Event.current;
            int id = GUIUtility.GetControlID(FocusType.Passive);
            if (e.type == EventType.Layout) HandleUtility.AddDefaultControl(id);
            if (roadDrag != null && !roadDrag.view) CancelRoadDrag();
            if (roadDrag != null && roadDrag.view != view) return;
            var chunk = world.LoadedChunk(cell);
            var road = chunk?.Roads.Find(r => r.Id == roadId);
            if (road == null || node >= road.Points.Length) node = -1;
            if (roadDrag != null && (road == null || road.Id != roadDrag.preview.Id || e.type == EventType.Ignore ||
                e.rawType != EventType.MouseUp && GUIUtility.hotControl != roadDrag.control ||
                e.type == EventType.KeyDown && e.keyCode == KeyCode.Escape))
            {
                CancelRoadDrag();
                if (e.type == EventType.KeyDown) e.Use();
                return;
            }
            var origin = chunk ? chunk.transform.position + RoadLift : Vector3.zero;
            bool release = e.rawType == EventType.MouseUp && e.button == 0;
            if (roadTool == 2 && node >= 0)
            {
                var start = origin + road.Points[node];
                EditorGUI.BeginChangeCheck();
                var moved = Handles.PositionHandle(start + (roadDrag?.delta ?? Vector3.zero), Quaternion.identity);
                if (EditorGUI.EndChangeCheck())
                {
                    roadDrag ??= new RoadDrag(road, node, 0) { control = GUIUtility.hotControl, view = view };
                    roadDrag.Move(moved - start);
                    view.Repaint();
                }
            }
            if (roadDrag != null && release)
            {
                var drag = roadDrag;
                CancelRoadDrag();
                if (drag.delta.sqrMagnitude > .000001f)
                {
                    roadClick = null;
                    node = drag.anchor;
                    ChangeRoad(road, road.Width, drag.preview.Points);
                }
                if (e.type != EventType.Used) e.Use();
                return;
            }
            if (roadDrag != null && roadTool != 2 && e.type == EventType.MouseDrag)
            {
                var plane = new Plane(Vector3.up, roadDrag.last);
                if (plane.Raycast(ray, out float distance))
                {
                    roadDrag.Follow(ray.GetPoint(distance), fineRoad || e.shift);
                    view.Repaint();
                }
                e.Use();
                return;
            }
            bool click = e.type == EventType.MouseDown && e.button == 0 && GUIUtility.hotControl == 0;
            if (!click && e.type != EventType.Repaint) return;
            var shown = roadDrag?.preview ?? road;
            int selected = roadDrag?.anchor ?? node;
            int hover = -1;
            float best = 11 * 11;
            if (shown != null)
            {
                if (!click)
                {
                    DrawRoadPreview(shown, origin, showLanes);
                    if (roadTool == 0) roadDrag?.DrawInfluence(origin);
                }
                using var scope = new Handles.DrawingScope(Color.white);
                for (int i = 0; i < shown.Points.Length; i++)
                {
                    if (roadDrag != null && i != selected) continue;
                    var pos = origin + shown.Points[i];
                    var gui = HandleUtility.WorldToGUIPointWithDepth(pos);
                    if (gui.z <= 0) continue;
                    if (click)
                    {
                        float d = ((Vector2)gui-e.mousePosition).sqrMagnitude;
                        if (d < best) { best = d; hover = i; }
                        continue;
                    }
                    if (i == selected && roadTool == 2) continue;
                    Handles.color = i == selected ? new Color(1,.72f,.13f) : Color.white;
                    Handles.DotHandleCap(0, pos, Quaternion.identity,
                        HandleUtility.GetHandleSize(pos) * (i == selected ? .085f : .055f), EventType.Repaint);
                    if (roadDrag != null)
                    {
                        string fine = roadTool != 2 && (fineRoad || e.shift) ? "  ×0,1" : "";
                        Handles.Label(pos + Vector3.up * .5f, $"  {roadDrag.delta.magnitude:F3} м{fine}");
                    }
                }
            }
            if (!click) return;
            if (hover >= 0)
            {
                node = hover;
                var plane = new Plane(Vector3.up, origin + road.Points[node]);
                if (roadTool != 2 && plane.Raycast(ray, out float t))
                {
                    GUIUtility.hotControl = id;
                    roadDrag = new RoadDrag(road, node, roadTool == 0 ? bendRadius : 0)
                        { control = id, view = view, last = ray.GetPoint(t) };
                }
            }
            else
            {
                // Pick the pavement plane even if a lamp, a tram wire or a separate
                // detail mesh owns the first physics hit under the cursor.
                var surface = new Plane(world.transform.up, world.transform.TransformPoint(
                    Vector3.up * (CityChunk.GroundHeight + .075f)));
                if (surface.Raycast(ray, out float distance))
                    PickRoad(world.transform.InverseTransformPoint(ray.GetPoint(distance)), e, view, id);
            }
            e.Use();
            view.Repaint();
            Repaint();
        }

        // RoadKit pieces can be placed as street objects or standalone scene
        // prefabs. Read their transformed surface, including handmade offsets.
        private readonly Collider[] deckHits = new Collider[256];

        private IEnumerable<(CityChunk chunk, CityChunk.Road road)> NearbyDecks(Vector3 cursor)
        {
            int count = Physics.OverlapSphereNonAlloc(world.transform.TransformPoint(cursor), 6f, deckHits,
                Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore);
            for (int i = 0; i < count; i++)
            {
                if (deckHits[i] is not BoxCollider box || box.name != "Поверхность") continue;
                var parent = box.transform.parent;
                if (!parent) continue;
                string kind = parent.name.Replace("(Clone)", "");
                if (PrefabUtility.IsPartOfPrefabInstance(parent))
                {
                    var prefab = PrefabUtility.GetCorrespondingObjectFromSource(parent);
                    if (prefab) kind = prefab.name;
                }
                int lanes = kind switch
                {
                    "Road2" => 2, "Road3" => 3, "RoadLane" or "Driveway" => 1,
                    "Sidewalk" => 0, _ => -1
                };
                if (lanes < 0 || (lanes == 0) != walkOnly) continue;
                var owner = world.LoadedChunk(world.CellAt(cursor));
                if (!owner) continue;
                var surface = owner.transform.worldToLocalMatrix * box.transform.localToWorldMatrix;
                var top = surface.MultiplyPoint3x4(box.center + Vector3.up * (.5f * box.size.y));
                top.y -= lanes == 0 ? .04f : .075f;
                var half = surface.MultiplyVector(Vector3.forward * (.5f * box.size.z));
                yield return (owner, new CityChunk.Road
                {
                    Id = "deck-" + box.GetInstanceID(), Kind = lanes == 0 ? (byte)0 : (byte)2,
                    Points = new[] { top-half, top+half },
                    Width = surface.MultiplyVector(Vector3.right * box.size.x).magnitude,
                    Profile = new Profile { lanes = Mathf.Max(1, lanes), left = 0, right = 0,
                        markings = lanes > 1, dashed = true }
                });
            }
        }

        private int sketchControl;
        private SceneView sketchView;
        private Vector3 initialForward;
        private bool snapSketch, reverseSketch, multiPointRoad;
        private float forwardLength = 10, sketchYaw;
        private bool joinEnds = true, straightTram = true;
        private Vector2 joinMouse;
        private (float width, Profile profile, RoadModel model)? previousSketch;
        private CityFinish joinPavement, joinWalk;

        private void ReleaseSketch()
        {
            if (sketchControl != 0 && GUIUtility.hotControl == sketchControl) GUIUtility.hotControl = 0;
            sketchControl = 0;
            sketchView = null;
        }

        private void ResetSketch()
        {
            ReleaseSketch();
            roadPath.Clear();
            if (previousSketch.HasValue)
            {
                (roadWidth, newProfile, roadModel) = previousSketch.Value;
                previousSketch = null;
            }
            joinChoices.Clear();
            joinPavement = joinWalk = default;
            initialForward = Vector3.zero;
            reverseSketch = false;
            SceneView.RepaintAll();
        }

        private void ContinueRoad(CityChunk.Road road, bool start)
        {
            SwitchCityMode(Mode.AddRoad);
            multiPointRoad = true;
            BeginExtension(world.LoadedChunk(cell), road, start);
            roadGallery = false;
            GUIUtility.ExitGUI();
        }

        private void BeginExtension(CityChunk chunk, CityChunk.Road road, bool start)
        {
            var points = road.Points;
            var anchor = start ? points[0] : points[^1];
            var edit = world.Edits.roads.FindLast(r => r.cell == chunk.Cell && r.id == road.Id);
            joinPavement = edit?.pavement ?? default;
            joinWalk = edit?.walk ?? default;
            roadModel = null;
            roadPath.Add(chunk.transform.localPosition + anchor);
            initialForward = EndDirection(road, start);
            roadWidth = road.Width;
            walkOnly = road.Kind == 0;
            newProfile = road.Profile == null ? new Profile { lanes = Mathf.Max(1, road.LaneCount), markings = road.Kind >= 2, left = road.Kind >= 2 ? 1.4f : 0, right = road.Kind >= 2 ? 1.4f : 0 }
                : JsonUtility.FromJson<Profile>(JsonUtility.ToJson(road.Profile));
            reverseSketch = start;
            newProfile.crossing = newProfile.signal = newProfile.sign = newProfile.stop = newProfile.parking = false;
            // Local overrides belong to the selected old road only; the two base
            // curb styles, like its sidewalks, continue into the new road.
            newProfile.curbRanges=null;
        }

        private readonly List<(CityChunk chunk, CityChunk.Road road, bool start)> joinChoices = new();

        private static Vector3 EndDirection(CityChunk.Road road, bool start)
        {
            var points = road.Points;
            var tip = start ? points[0] : points[^1];
            for (int i = 1; i < points.Length; i++)
            {
                var d = tip - (start ? points[i] : points[points.Length-1-i]);
                if (d.x*d.x + d.z*d.z > .0001f) return d.normalized;
            }
            return Vector3.zero;
        }

        private (CityChunk chunk, CityChunk.Road road, bool start) NearbyEnd(Vector3 cursor)
        {
            joinChoices.Clear();
            (CityChunk chunk, CityChunk.Road road, bool start) best = default;
            float score = float.PositiveInfinity;
            void Consider(CityChunk chunk, CityChunk.Road road, bool start, Vector3 local)
            {
                if ((road.Kind == 0) != walkOnly || road.Points.Length < 2) return;
                // A tram template must never turn into a single carriageway when
                // the pointer is closer to its axis than to the median.
                if (!walkOnly && (road.Profile?.avenue == true) != newProfile.avenue) return;
                var d = local - (start ? road.Points[0] : road.Points[^1]);
                d.y = 0;
                float half = road.Width * .5f + .8f;
                if (d.sqrMagnitude > half*half + 25) return;
                var axis = EndDirection(road, start);
                if (axis == Vector3.zero) return;
                axis.y = 0;
                float along = Vector3.Dot(d, axis.normalized);
                if (Mathf.Abs(along) > 5 || d.sqrMagnitude - along*along > half*half) return;
                joinChoices.Add((chunk, road, start));
                float rank = d.sqrMagnitude;
                if (newProfile.avenue && road.Profile?.lanes != newProfile.lanes) rank += 1;
                if (rank >= score) return;
                score = rank;
                best = (chunk, road, start);
            }
            foreach (var chunk in world.LoadedChunks)
            {
                var local = cursor - chunk.transform.localPosition;
                // Detailed meshes can extend beyond their owner's 1024 m tile.
                foreach (var end in chunk.SurfaceEnds) Consider(chunk, end.road, end.start, local);
            }
            foreach (var deck in NearbyDecks(cursor))
            {
                var local = cursor - deck.chunk.transform.localPosition;
                Consider(deck.chunk, deck.road, true, local);
                Consider(deck.chunk, deck.road, false, local);
            }
            return best;
        }

        // At a tile seam or junction several ends can occupy the same position.
        // Resolve once the gesture has a direction, before applying Shift.
        private void ResolveJoin(Vector3 target)
        {
            if (joinChoices.Count < 2 || roadPath.Count == 0) return;
            var motion = target - roadPath[0];
            motion.y = 0;
            if (motion.sqrMagnitude < 1) return;
            var direction = motion.normalized;
            float best = Vector3.Dot(initialForward, direction) + .002f;
            int index = -1;
            for (int i = 0; i < joinChoices.Count; i++)
            {
                var end = joinChoices[i];
                if (!end.chunk) continue;
                var tip = end.chunk.transform.localPosition + (end.start ? end.road.Points[0] : end.road.Points[^1]);
                if ((tip-roadPath[0]).sqrMagnitude > .25f) continue;
                float alignment = Vector3.Dot(EndDirection(end.road, end.start), direction);
                if (alignment <= best) continue;
                best = alignment;
                index = i;
            }
            if (index < 0) return;
            var selected = joinChoices[index];
            roadPath.Clear();
            BeginExtension(selected.chunk, selected.road, selected.start);
        }

        // A short straight lead makes the first cross-section coincide with the
        // old one, including both pavement edges. Fit a tangent arc to the cursor.
        private static Vector3[] ExtensionPath(Vector3[] points, Vector3 forward, float width)
        {
            if (points.Length < 2 || forward == Vector3.zero) return points;
            var start = points[0];
            var delta = points[1] - start;
            var axis = new Vector3(forward.x, 0, forward.z).normalized;
            var side = Vector3.Cross(axis, Vector3.up);
            float along = Vector3.Dot(delta, axis), across = Vector3.Dot(delta, side);
            if (along < .99f || axis == Vector3.zero) return null;
            float lead = Mathf.Min(.75f, along * .2f);
            float x = along - lead;
            if (Mathf.Abs(across) < .003f && Mathf.Abs(delta.y) < .001f && Mathf.Abs(forward.y) < .0001f)
                return points;
            float angle = 2 * Mathf.Atan2(across, x);
            float radius = Mathf.Abs(across) < .001f ? float.PositiveInfinity : (x*x + across*across)/(2*Mathf.Abs(across));
            if (radius < width * .55f || Mathf.Abs(angle) > Mathf.PI * .55f) return null;
            var path = new List<Vector3> { start };
            var entry = start + forward * (lead / Mathf.Max(.001f, Vector3.Dot(forward, axis)));
            path.Add(entry);
            if (!float.IsInfinity(radius))
            {
                int count = Mathf.Clamp(Mathf.CeilToInt(Mathf.Abs(angle) * Mathf.Rad2Deg / 2), 2, 96);
                for (int i = 1; i < count; i++)
                {
                    float t = (float)i / count, a = angle * t;
                    float halfSin = Mathf.Sin(a * .5f);
                    var p = entry + (axis * Mathf.Sin(a) + side * (2 * halfSin * halfSin)) * (Mathf.Sign(angle) * radius);
                    p.y = Mathf.Lerp(entry.y, points[1].y, t);
                    path.Add(p);
                }
            }
            for (int i = 1; i < points.Length; i++) path.Add(points[i]);
            return path.ToArray();
        }

        private Vector3 SketchForward => roadPath.Count > 1
            ? (roadPath[^1] - roadPath[^2]).normalized : initialForward;

        private sealed class RoadModel
        {
            public readonly string title;
            public readonly float width;
            public readonly int group;
            public readonly Profile profile;

            public RoadModel(int group, string title, float width, int lanes, float walk = 0, bool dashed = false, bool avenue = false, bool single = false)
            {
                this.group = group;
                this.title = title;
                this.width = width;
                if (lanes == 0) return;
                profile = new Profile
                {
                    left = single ? 0 : walk, right = walk, lanes = lanes, oneWay = single || lanes == 1,
                    markings = lanes > 1, dashed = dashed, avenue = avenue,
                    carriageway = single, guardrail = single || (avenue && lanes == 4),
                    curbs = avenue || single, lamps = avenue || single, verge = avenue || single ? 2.2f : 0
                };
            }
        }

        private static readonly string[] RoadGroups = { "Проспекты", "Улицы", "Проезды", "Дорожки" };
        private static readonly RoadModel[] RoadModels =
        {
            new(0, "Шахтёров · Радуга", 23, 4, 3.2f, true, true),
            new(0, "Шахтёров · школа", 26.9f, 6, 3.2f, true, true),
            new(0, "Шахтёров · 1 полотно", 9, 2, 3.2f, true, single: true),
            new(0, "Шахтёров · 3 полосы", 10.95f, 3, 3.2f, true, single: true),
            new(0, "Магистраль", 11, 2, 1.4f),
            new(0, "Автомагистраль", 13, 4, 0, true),
            new(1, "Жилая улица", 5.5f, 2, 1.4f),
            new(1, "Городская улица", 6, 2, 1.4f),
            new(1, "Районная улица", 7, 2, 1.4f),
            new(1, "Главная улица", 8, 2, 1.4f),
            new(1, "Широкая улица", 9, 2, 1.4f),
            new(1, "Одна полоса", 3.65f, 1),
            new(1, "Две полосы", 9, 2, 0, true),
            new(1, "Три полосы", 10.95f, 3, 0, true),
            new(1, "Четыре полосы", 14.6f, 4, 0, true),
            new(1, "Пять полос", 18.25f, 5, 0, true),
            new(1, "Шесть полос", 21.9f, 6, 0, true),
            new(1, "Семь полос", 25.55f, 7, 0, true),
            new(1, "Восемь полос", 29.2f, 8, 0, true),
            new(2, "Въезд", 6, 1), new(2, "Во дворе", 4.5f, 1),
            new(2, "Проезд", 4, 1), new(2, "Служебный", 3.5f, 1),
            new(2, "Колея", 3.2f, 1), new(2, "Узкий проезд", 2, 1),
            new(2, "Узкая полоса", .7f, 1),
            new(3, "Тротуар", 3.2f, 0), new(3, "Пешеходная", 1.8f, 0),
            new(3, "Тропа", 1, 0), new(3, "Узкая дорожка", 1.5f, 0),
            new(3, "Дорожка", 2, 0), new(3, "Аллея", 3, 0),
            new(3, "Променад", 10, 0), new(3, "Бульвар", 20, 0)
        };

        private int roadGroup;
        private RoadModel roadModel = RoadModels.First(m => m.group == 1 && m.width == 6);
        private bool roadGallery = true, roadOptions;
        private readonly Dictionary<RoadModel, Texture2D> roadIcons = new();
        private PreviewRenderUtility roadStudio;
        private GameObject roadSample;
        private string sampleKey;
        private Vector2 sampleAngles = new(48, -32);


        private void ClearRoadSamples()
        {
            foreach (var icon in roadIcons.Values) if (icon) DestroyImmediate(icon);
            roadIcons.Clear();
            if (roadSample) DestroyImmediate(roadSample);
            roadStudio?.Cleanup();
            roadStudio = null;
            sampleKey = null;
        }

        private GameObject CreateRoadSample(float width, Profile profile)
        {
            roadStudio ??= new PreviewRenderUtility();
            var root = new GameObject("Образец дороги") { hideFlags = HideFlags.HideAndDontSave };
            roadStudio.AddSingleGO(root);
            try
            {
                float length = Mathf.Clamp(width * 1.45f, 8, 42);
                world.BuildRoadSample(root.AddComponent<CityChunk>(), new CityChunk.Road
                {
                    Id = "preview", Width = width, Kind = profile == null ? (byte)0 : (byte)2,
                    Profile = profile, Points = new[] { Vector3.zero, Vector3.forward * length }
                });
                return root;
            }
            catch { DestroyImmediate(root); throw; }
        }

        private void FrameRoad(GameObject root, Vector2 angles, float aspect)
        {
            var rotation = Quaternion.Euler(angles.x, angles.y, 0);
            var sampleBounds = MeshBounds(root.GetComponentsInChildren<MeshFilter>(), Matrix4x4.Rotate(Quaternion.Inverse(rotation)));
            var camera = roadStudio.camera;
            camera.orthographic = true;
            camera.orthographicSize = Mathf.Max(.1f, Mathf.Max(sampleBounds.extents.x / aspect, sampleBounds.extents.y)) * 1.09f;
            camera.transform.SetPositionAndRotation(rotation * (sampleBounds.center - Vector3.forward * (sampleBounds.extents.z + 2)), rotation);
            camera.nearClipPlane = .05f;
            camera.farClipPlane = sampleBounds.size.z + 4;
            camera.clearFlags = CameraClearFlags.SolidColor;
            camera.backgroundColor = new Color(.16f, .18f, .21f);
            roadStudio.lights[0].transform.rotation = Quaternion.Euler(52, -25, 0);
            roadStudio.lights[0].intensity = 1.35f;
            roadStudio.lights[1].intensity = .55f;
            roadStudio.Render(true);
        }

        private Texture2D RoadIcon(RoadModel model)
        {
            if (roadIcons.TryGetValue(model, out var cached)) return cached;
            if (roadSample) roadSample.SetActive(false);
            GameObject root = null;
            try
            {
                root = CreateRoadSample(model.width, model.profile);
                roadStudio.BeginStaticPreview(new Rect(0, 0, 192, 160));
                FrameRoad(root, new Vector2(54, -32), 1.2f);
                var icon = roadStudio.EndStaticPreview();
                icon.hideFlags = HideFlags.HideAndDontSave;
                return roadIcons[model] = icon;
            }
            finally
            {
                if (root) DestroyImmediate(root);
                if (roadSample) roadSample.SetActive(true);
            }
        }

        private void RoadViewer()
        {
            var rect = EditorGUILayout.GetControlRect(false, 154);
            int id = GUIUtility.GetControlID(FocusType.Passive, rect);
            var e = Event.current;
            EditorGUIUtility.AddCursorRect(rect, MouseCursor.Pan);
            if (e.type == EventType.MouseDown && rect.Contains(e.mousePosition) && e.button == 0)
            {
                GUIUtility.hotControl = id;
                e.Use();
            }
            if (GUIUtility.hotControl == id && e.type == EventType.MouseDrag)
            {
                sampleAngles.y -= e.delta.x;
                sampleAngles.x = Mathf.Clamp(sampleAngles.x + e.delta.y, 10, 90);
                e.Use();
                Repaint();
            }
            if (GUIUtility.hotControl == id && e.rawType == EventType.MouseUp) GUIUtility.hotControl = 0;
            if (e.type != EventType.Repaint || rect.width < 1) return;
            string key = roadWidth.ToString("R") + "/" + (walkOnly ? "walk" : JsonUtility.ToJson(newProfile));
            if (!roadSample || sampleKey != key)
            {
                if (roadSample) DestroyImmediate(roadSample);
                roadSample = CreateRoadSample(roadWidth, walkOnly ? null : newProfile);
                sampleKey = key;
            }
            roadStudio.BeginPreview(rect, GUIStyle.none);
            FrameRoad(roadSample, sampleAngles, rect.width / rect.height);
            GUI.DrawTexture(rect, roadStudio.EndPreview(), ScaleMode.StretchToFill, false);
        }

        private static string RoadInfo(float width, Profile profile)
        {
            string lanes = profile == null ? "Пешком" : profile.avenue
                ? $"{profile.lanes / 2}+{profile.lanes / 2} · трамвай" : $"{profile.lanes} пол.";
            return $"{lanes} · {width:0.##} м";
        }

        private void DrawRoadModels()
        {
            using var panel = new EditorGUILayout.VerticalScope(EditorStyles.helpBox);
            GUILayout.Label(roadModel?.title ?? "Свой профиль", EditorStyles.boldLabel);
            GUILayout.Label(RoadInfo(roadWidth, walkOnly ? null : newProfile) + "   ·   ЛКМ — вращать", EditorStyles.miniLabel);
            RoadViewer();
            roadGallery = EditorGUILayout.Foldout(roadGallery, "Выбор модели дороги", true);
            if (!roadGallery) return;
            roadGroup = GUILayout.SelectionGrid(roadGroup, RoadGroups, position.width < 370 ? 2 : 4);
            var models = RoadModels.Where(m => m.group == roadGroup).ToArray();
            int cols = Mathf.Clamp((int)((position.width - 24) / 116), 1, 4);
            var title = new GUIStyle(EditorStyles.miniBoldLabel) { alignment = TextAnchor.MiddleCenter };
            var info = new GUIStyle(EditorStyles.miniLabel) { alignment = TextAnchor.MiddleCenter };
            title.normal.textColor = info.normal.textColor = EditorStyles.label.normal.textColor;
            int generated = 0;
            for (int i = 0; i < models.Length; i += cols)
            {
                var row = EditorGUILayout.GetControlRect(false, 132);
                for (int j = i; j < Mathf.Min(i + cols, models.Length); j++)
                {
                    var model = models[j];
                    float w = row.width / cols;
                    var rect = new Rect(row.x + (j-i) * w, row.y, w-2, row.height);
                    if (GUI.Toggle(rect, roadModel == model, GUIContent.none, "Button") && roadModel != model)
                    {
                        roadModel = model;
                        roadWidth = model.width;
                        walkOnly = model.profile == null;
                        newProfile = walkOnly ? new Profile() : JsonUtility.FromJson<Profile>(JsonUtility.ToJson(model.profile));
                        Repaint();
                        SceneView.RepaintAll();
                    }
                    if (Event.current.type != EventType.Repaint) continue;
                    if (roadIcons.ContainsKey(model) || generated++ < 2)
                        GUI.DrawTexture(new Rect(rect.x+3, rect.y+3, rect.width-6, 89), RoadIcon(model), ScaleMode.ScaleToFit);
                    else Repaint();
                    GUI.Label(new Rect(rect.x, rect.y+92, rect.width, 19), model.title, title);
                    GUI.Label(new Rect(rect.x, rect.y+109, rect.width, 18), RoadInfo(model.width, model.profile), info);
                    if (roadModel == model) EditorGUI.DrawRect(new Rect(rect.x+3, rect.yMax-4, rect.width-6, 2), Color.cyan);
                }
            }
        }

        private void NewRoadPanel()
        {
            bool byPoints = GUILayout.Toolbar(multiPointRoad ? 1 : 0, new[] { "Протянуть", "По точкам" }) == 1;
            if (byPoints != multiPointRoad)
            {
                ResetSketch();
                multiPointRoad = byPoints;
            }
            GUILayout.Label(multiPointRoad
                ? "Ставь точки. Shift — прямо, Backspace — убрать точку, Enter — построить, Esc — сбросить."
                : "Зажми ЛКМ в начале дороги и отпусти в конце. Esc отменяет протяжку.",
                EditorStyles.wordWrappedLabel);
            if (multiPointRoad && roadPath.Count == 0 && !string.IsNullOrEmpty(roadId) &&
                world.LoadedChunk(cell)?.Roads.Find(r => r.Id == roadId) is CityChunk.Road selected &&
                (walkOnly || !newProfile.avenue || selected.Profile?.avenue == true))
            {
                using var box = new EditorGUILayout.VerticalScope(EditorStyles.helpBox);
                GUILayout.Label($"Продолжить дорогу  ·  {selected.Id}", EditorStyles.boldLabel);
                using var row = new EditorGUILayout.HorizontalScope();
                if (GUILayout.Button("От начала")) ContinueRoad(selected, true);
                if (GUILayout.Button("От конца")) ContinueRoad(selected, false);
            }
            if (!multiPointRoad || (!walkOnly && newProfile.avenue))
            {
                joinEnds = EditorGUILayout.ToggleLeft("Продолжать от торца дороги", joinEnds);
                if (joinEnds && !walkOnly && newProfile.avenue)
                    straightTram = GUILayout.Toolbar(straightTram ? 0 : 1, new[] { "Прямо", "Дуга" }) == 0;
                if (joinEnds) GUILayout.Label(!walkOnly && newProfile.avenue
                    ? (straightTram ? "От конца путей тяни вдоль улицы. Мышь задаёт только длину."
                        : "Тяни от зелёного торца. Shift фиксирует прямую.")
                    : "Зелёный торец — продолжение. Shift — прямо.", EditorStyles.wordWrappedMiniLabel);
            }
            DrawRoadModels();
            if (multiPointRoad) DrawRoadDraft();
            snapSketch = EditorGUILayout.Toggle("Привязка до 3 м", snapSketch);
            roadOptions = EditorGUILayout.Foldout(roadOptions, "Настройки модели", true);
            if (!roadOptions) return;
            EditorGUI.BeginChangeCheck();
            walkOnly = EditorGUILayout.Toggle("Пешеходная дорожка", walkOnly);
            roadWidth = EditorGUILayout.Slider("Ширина, м", roadWidth, walkOnly ? .7f : newProfile.MinimumWidth, 32);
            if (!walkOnly) newProfile = RoadSettings(newProfile, ref sketchExtras, editing: false);
            if (EditorGUI.EndChangeCheck()) roadModel = null;
            if (GUI.changed) SceneView.RepaintAll();
        }

        private void DrawRoadDraft()
        {
            if (roadPath.Count > 0)
            {
                GUILayout.Label($"Точек  {roadPath.Count}     Длина  {roadPath.Zip(roadPath.Skip(1), Vector3.Distance).Sum():0.0} м", EditorStyles.boldLabel);
                var direction = SketchForward;
                bool firstPiece = direction == Vector3.zero;
                if (firstPiece)
                {
                    sketchYaw = EditorGUILayout.Slider("Угол, °", sketchYaw, -180, 180);
                    direction = Quaternion.Euler(0, sketchYaw, 0) * Vector3.forward;
                }
                forwardLength = RoadNumber("Вперёд, м", forwardLength, 1, 1000);
                if (GUILayout.Button(firstPiece ? "Поставить участок" : "Продлить прямо"))
                {
                    var end = roadPath[^1] + direction * forwardLength;
                    if (world.HasCell(world.CellAt(end))) roadPath.Add(end);
                    else ShowNotification(new GUIContent("Дорога выходит за карту."));
                    SceneView.RepaintAll();
                }
            }
            using (new EditorGUILayout.HorizontalScope())
            {
                using (new EditorGUI.DisabledScope(roadPath.Count < 2))
                    if (GUILayout.Button("Построить", GUILayout.Height(26))) { CommitRoad(); GUIUtility.ExitGUI(); }
                if (GUILayout.Button("Сбросить", GUILayout.Height(26))) ResetSketch();
            }
        }

        private Vector3 SnapRoad(Vector3 point)
        {
            float best = 3;
            var target = point;
            foreach (var chunk in world.LoadedChunks)
            {
                var origin = chunk.transform.localPosition;
                var local = point - origin;
                if (local.x < -3 || local.x > 1027 || local.z < -3 || local.z > 1027) continue;
                foreach (var road in chunk.Roads)
                {
                    float distance = ProjectRoad(local, road.Route, out _, out var nearest);
                    if (distance >= best) continue;
                    if (!walkOnly && newProfile.avenue && road.Profile?.avenue != true) continue;
                    target = origin + nearest;
                    best = distance;
                }
            }
            return target;
        }

        private void CancelStroke()
        {
            if (multiPointRoad) ReleaseSketch();
            else ResetSketch();
        }

        private void RoadSketch(SceneView view, Ray ray)
        {
            var e = Event.current;
            int control = GUIUtility.GetControlID(FocusType.Passive);
            if (sketchControl != 0 && !sketchView) CancelStroke();
            if (sketchView && sketchView != view) return;
            if (e.type == EventType.Layout) HandleUtility.AddDefaultControl(control);
            if (sketchControl != 0 && (e.type == EventType.Ignore || GUIUtility.hotControl != sketchControl))
                CancelStroke();
            if (e.type == EventType.KeyDown && e.keyCode is KeyCode.Return or KeyCode.Escape or KeyCode.Backspace)
            {
                ReleaseSketch();
                if (e.keyCode == KeyCode.Return) CommitRoad();
                else if (e.keyCode == KeyCode.Escape || roadPath.Count <= 1) ResetSketch();
                else roadPath.RemoveAt(roadPath.Count - 1);
                e.Use();
                view.Repaint();
                Repaint();
                return;
            }
            bool release = sketchControl != 0 && e.rawType == EventType.MouseUp && e.button == 0;
            if (release) ReleaseSketch();
            if (e.type == EventType.MouseMove || e.type == EventType.MouseDrag) view.Repaint();
            if (!release && e.type != EventType.MouseDown && e.type != EventType.Repaint) return;
            var p = GroundUnder(ray);
            if (!p.HasValue)
            {
                if (release && !multiPointRoad) ResetSketch();
                return;
            }
            var target = p.Value;
            if (previousSketch.HasValue && roadPath.Count == 1 && (e.mousePosition - joinMouse).sqrMagnitude >= 4) ResolveJoin(target);
            var join = (!multiPointRoad || (!walkOnly && newProfile.avenue)) && joinEnds && roadPath.Count == 0 ? NearbyEnd(target) : default;
            bool locked = roadPath.Count > 0 && SketchForward != Vector3.zero &&
                (e.shift || (straightTram && !walkOnly && newProfile.avenue && initialForward != Vector3.zero));
            if (join.road != null)
                target = join.chunk.transform.localPosition + (join.start ? join.road.Points[0] : join.road.Points[^1]);
            else if (locked)
            {
                var dir = SketchForward;
                target = roadPath[^1] + dir * Mathf.Max(0, Vector3.Dot(target - roadPath[^1], dir));
            }
            else if (snapSketch && initialForward == Vector3.zero) target = SnapRoad(target);
            if (!multiPointRoad && initialForward == Vector3.zero && join.road == null) target.y = CityChunk.GroundHeight;
            bool valid = world.HasCell(world.CellAt(target));
            bool extend = valid && roadPath.Count > 0 && Vector3.Distance(target, roadPath[^1]) >= 1;
            if (previousSketch.HasValue && (e.mousePosition - joinMouse).sqrMagnitude < 4) extend = false;
            var path = ExtensionPath(extend ? roadPath.Append(target).ToArray() : roadPath.ToArray(), initialForward, roadWidth);
            if (e.type == EventType.Repaint)
            {
                using var scope = new Handles.DrawingScope(valid && path != null ? Color.cyan : Color.red);
                if (join.road != null)
                {
                    var edge = Vector3.Cross(EndDirection(join.road, join.start), Vector3.up).normalized * (.5f * join.road.Width);
                    Handles.color = Color.green;
                    Handles.DrawAAPolyLine(5, target + RoadLift - edge, target + RoadLift + edge);
                    if (join.road.Profile?.avenue == true)
                    {
                        var dir = EndDirection(join.road, join.start);
                        foreach (float rail in new[] { -2f, -.48f, .48f, 2f })
                        {
                            var at = target + RoadLift + edge.normalized * rail;
                            Handles.DrawAAPolyLine(3, at - dir, at + dir * 2);
                        }
                        Handles.Label(target + RoadLift, $"  По рельсам · {join.road.Width:0.##} м");
                    }
                    else Handles.Label(target + RoadLift, $"  Продолжить · {join.road.Width:0.##} м");
                }
                if (path == null)
                {
                    Handles.Label(target + RoadLift, "  Протяни дальше вперёд для плавного поворота");
                    return;
                }
                Handles.DrawWireDisc(target + RoadLift, Vector3.up, .35f);
                if (path.Length >= 2)
                    DrawRoadPreview(new CityChunk.Road { Points = path, Width = roadWidth,
                        Kind = walkOnly ? (byte)0 : (byte)2, Profile = walkOnly ? null : newProfile }, RoadLift, false);
                if (!multiPointRoad && extend)
                {
                    Handles.color = new Color(.15f, .8f, 1, .22f);
                    for (int i = 1; i < path.Length; i++)
                    {
                        var a = path[i-1] + RoadLift;
                        var b = path[i] + RoadLift;
                        var side = Vector3.Cross(b - a, Vector3.up).normalized * (.5f * roadWidth);
                        Handles.DrawAAConvexPolygon(a - side, a + side, b + side, b - side);
                    }
                    Handles.color = Color.cyan;
                }
                if (multiPointRoad && roadPath.Count == 1 && initialForward == Vector3.zero)
                {
                    var start = roadPath[0] + RoadLift;
                    var end = start + Quaternion.Euler(0, sketchYaw, 0) * Vector3.forward * forwardLength;
                    Handles.color = Color.yellow;
                    Handles.DrawDottedLine(start, end, 5);
                    Handles.Label(end, $"  {forwardLength:0.0} м");
                    Handles.color = Color.cyan;
                }
                if (extend)
                {
                    string prefix = locked ? "Прямо · " : "";
                    Handles.Label(target + RoadLift, $"  {prefix}{Vector3.Distance(target, roadPath[^1]):0.0} м");
                }
                return;
            }
            if (release)
            {
                if (extend && path == null)
                {
                    ShowNotification(new GUIContent("Протяни дальше вперёд для плавного поворота"));
                    if (!multiPointRoad) ResetSketch();
                    e.Use();
                    view.Repaint();
                    return;
                }
                if (extend) roadPath.Add(target);
                if (!multiPointRoad)
                {
                    if (extend) CommitRoad();
                    else if (!valid) ShowNotification(new GUIContent("За границей карты"));
                    else ShowNotification(new GUIContent("Протяни дорогу минимум на 1 м"));
                    if (roadPath.Count > 0) ResetSketch();
                }
            }
            else
            {
                if (e.button != 0 || GUIUtility.hotControl != 0 || HandleUtility.nearestControl != control) return;
                if (!valid) return;
                if (join.road != null)
                {
                    previousSketch = (roadWidth, newProfile, roadModel);
                    joinMouse = e.mousePosition;
                    BeginExtension(join.chunk, join.road, join.start);
                }
                else if (roadPath.Count == 0) roadPath.Add(target);
                sketchView = view;
                GUIUtility.hotControl = sketchControl = control;
            }
            e.Use();
            view.Repaint();
            Repaint();
        }

        private void CommitRoad()
        {
            if (roadPath.Count < 2) return;
            var parts = new List<CityOverrides.Road>();
            var current = new List<Vector3>();
            // Keep the lane direction and the two sidewalks when drawing out of the first node.
            var path = ExtensionPath(roadPath.ToArray(), initialForward, roadWidth);
            if (path == null) { ShowNotification(new GUIContent("Слишком крутой поворот")); return; }
            if (reverseSketch) Array.Reverse(path);
            var tile = world.CellAt(path[0]);
            void FinishPart()
            {
                if (current.Count < 2) return;
                var origin = new Vector3(tile.x * 1024, 0, tile.y * 1024);
                parts.Add(new CityOverrides.Road
                {
                    id = "manual-" + Guid.NewGuid().ToString("N"),
                    cell = tile,
                    width = roadWidth, pavement = joinPavement, walk = joinWalk,
                    points = current.Select(p => p - origin).ToArray(),
                    flatCoordinates = true,
                    footpath = walkOnly,
                    profile = walkOnly ? null : JsonUtility.FromJson<Profile>(JsonUtility.ToJson(newProfile))
                });
                current.Clear();
            }
            for (int i = 1; i < path.Length; i++)
            {
                Vector3 a = path[i - 1], b = path[i];
                var cuts = new SortedSet<float> { 0, 1 };
                void Cut(float start, float end)
                {
                    for (float v = (Mathf.Floor(Mathf.Min(start, end) / 1024) + 1) * 1024; v < Mathf.Max(start, end); v += 1024)
                        cuts.Add((v - start) / (end - start));
                }
                Cut(a.x, b.x);
                Cut(a.z, b.z);
                float from = 0;
                foreach (float t in cuts)
                {
                    if (t == 0) continue;
                    var next = world.CellAt(Vector3.Lerp(a, b, (from + t) * .5f));
                    if (!world.HasCell(next)) { ShowNotification(new GUIContent("Дорога выходит за карту.")); return; }
                    if (next != tile) { FinishPart(); tile = next; }
                    if (current.Count == 0) current.Add(Vector3.Lerp(a, b, from));
                    var end = Vector3.Lerp(a, b, t);
                    var start = current[^1];
                    int steps = Mathf.Max(1, Mathf.CeilToInt(Vector3.Distance(start, end) / 60));
                    for (int j = 1; j <= steps; j++) current.Add(Vector3.Lerp(start, end, (float)j / steps));
                    from = t;
                }
            }
            FinishPart();
            if (parts.Count == 0) return;
            // A crossing or stop belongs to a single position along the whole sketch.
            if (!walkOnly && parts.Count > 1)
            {
                float Length(CityOverrides.Road part) => part.points.Zip(part.points.Skip(1), Vector3.Distance).Sum();
                float remaining = parts.Sum(Length) * newProfile.crossingAt;
                foreach (var part in parts)
                {
                    float length = Length(part);
                    var style = part.profile;
                    if (remaining >= 0 && remaining < length) style.crossingAt = remaining / length;
                    else style.crossing = style.signal = style.sign = style.stop = style.parking = false;
                    remaining -= length;
                }
            }
            Undo.RecordObject(world.Edits, "Построить дорогу");
            world.Edits.roads.AddRange(parts);
            var last = reverseSketch ? parts[0] : parts[^1];
            ResetSketch();
            cell = last.cell;
            roadId = last.id;
            if (multiPointRoad)
            {
                ClearRoadSamples();
                mode = Mode.Road;
                scroll = Vector2.zero;
            }
            node = -1;
            foreach (var other in parts.Select(part => part.cell).Distinct()) if (other != cell) world.Rebuild(other);
            Save(cell);
        }
    }
}
