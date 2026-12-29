using System;
using UnityEngine;
using Panos.City;

namespace Panos.CityEditor
{
    internal sealed partial class CityEditorWindow
    {
        public static void VerifyTram()
        {
            void Check(bool ok, string name)
            {
                if (!ok) throw new InvalidOperationException("Трамвай: " + name);
            }
            var map = CreateInstance<TramNetwork>();
            try
            {
                var profile = new TramNetwork.Edge();
                var points = new[] { new Vector3(990, .1f, 400), new Vector3(1090, .1f, 400) };
                map.Lay(points, 0, profile);
                var join = map.Split(0, .5f);
                int fork = map.Branch(join, 30, 45, profile);
                var source = map.edges[fork].b;
                var origin = map.nodes[source].point;
                var tangent = -map.edges[fork].to.normalized;
                map.Lay(new[] { origin, origin + tangent * 60 }, 0, profile, source);
                Check(map.Next(join) == 1, "прямое направление");
                var run = new TramJourney(map, 0);
                Check(Math.Abs(run.curves[fork].radius - 30) < 2, "радиус");
                Check(run.SwitchAhead(out float distance) == join && Mathf.Abs(distance - 37) < .01f, "расстояние");
                Check(run.Choose(join, true) && map.Next(join) == fork, "вправо");
                run.Advance(44);
                Check(run.Current == fork && run.Locked(join) && !run.Choose(join, false), "блокировка");
                Check(Mathf.Abs(run.Behind(13).z - 400) < .01f && run.Behind(0).z < 400, "две тележки");
                run.Advance(40);
                Check(!run.Locked(join) && run.Current == 3, "продолжение");
                run.Advance(-60);
                Check(run.Current == 0 && run.Choose(join, false) && map.Next(join) == 1, "реверс");
                run.Advance(200);
                Check(run.Current == 1 && run.Remaining < .001f, "тупик");
                run.Advance(-300);
                Check(Mathf.Abs(run.nose - 13) < .001f, "упор при реверсе");
                for (int i = 0; i < 100; i++) run.Tick(.02f, true, false, false);
                Check(run.speed > 2 && run.speed < 2.4f, "тяга");
                for (int i = 0; i < 100; i++) run.Tick(.02f, false, false, true);
                Check(run.speed == 0, "тормоз");
                var original = map.Point(map.edges[fork], .7f);
                map.Split(fork, .4f);
                Check(Vector3.Distance(original, map.Point(map.edges[^1], .5f)) < .001f, "разрез кривой");
                int other = map.Lay(points, 3.4f, profile);
                Check(Mathf.Abs(Vector3.Distance(points[0], map.nodes[map.edges[other].a].point) - 3.4f) < .001f, "смещение");
                foreach (TramNetwork.Bed bed in Enum.GetValues(typeof(TramNetwork.Bed)))
                {
                    map.edges[0].bed = bed;
                    var paths = map.Bake();
                    var end = paths[0].At(paths[0].Length) + Vector3.up * map.edges[0].RailHeight;
                    var start = paths[1].At(0) + Vector3.up * map.edges[1].RailHeight;
                    Check(Vector3.Distance(end, start) < .0001f, "стык " + bed);
                    using var preview = new TramVisual(map);
                }
                // Exercise both edit gestures with the same shared array as Scene view.
                foreach (int node in new[] { -1, join })
                {
                    var curves = map.Bake();
                    var untouched = curves[other];
                    using var preview = new TramVisual(map, curves);
                    preview.BeginDrag(0, node);
                    for (int step = 0; step < 12; step++)
                    {
                        if (node < 0) map.edges[0].to += Vector3.forward * .1f;
                        else map.nodes[node].point += Vector3.right * .1f;
                        preview.UpdateDrag();
                    }
                    Check(curves[other] == untouched, "неизменённый соседний путь");
                    var rebuilt = map.Bake();
                    for (int i = 0; i < curves.Length; i++)
                    {
                        Check(curves[i].points.Length == rebuilt[i].points.Length, "дискретизация изгиба");
                        for (int j = 0; j < curves[i].points.Length; j++)
                            Check(curves[i].points[j] == rebuilt[i].points[j], "форма после перетаскивания");
                    }
                }
                Debug.Log("TRAM_PASS: пути, смещение, 6 покрытий, стрелка, тележки, блокировка, реверс, тупик и тормоз.");
            }
            finally { DestroyImmediate(map); }
        }
    }
}
