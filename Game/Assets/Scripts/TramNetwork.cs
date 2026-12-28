using System;
using System.Collections.Generic;
using UnityEngine;

namespace Panos.City
{
    // One directed track per edge. A crossing without a common node is not a switch.
    public sealed class TramNetwork : ScriptableObject
    {
        public const string Resource = "Kemerovo/TramNetwork";
        public const float Gauge = 1.524f;
        public enum Bed { Asphalt, Concrete, Ballast, Grass, Depot, Separate }
        [Serializable]
        public sealed class Node
        {
            public Vector3 point;
            public bool second;
        }
        [Serializable]
        public sealed class Edge
        {
            public int a, b;
            public Vector3 from, to; // control vectors relative to the endpoints
            public Bed bed;
            public float limit = 40, width = .07f, groove = .035f, spacing = .65f, rust = .55f;
            public bool Raised => bed is Bed.Ballast or Bed.Separate;
            public float RailHeight => Raised ? .23f : .034f;
            public Edge Copy() => (Edge)MemberwiseClone();
        }

        public List<Node> nodes = new();
        public List<Edge> edges = new();
        public int start;

        public int AddPoint(Vector3 p)
        {
            nodes.Add(new Node { point = p });
            return nodes.Count - 1;
        }

        public int Connect(int a, int b, Edge settings)
        {
            if (a == b || Out(a, true) >= 0 || Vector3.Distance(nodes[a].point, nodes[b].point) < .1f)
                throw new ArgumentException("Нужны разные точки и свободный выход.");
            var edge = settings.Copy();
            edge.a = a;
            edge.b = b;
            edge.from = (nodes[b].point - nodes[a].point) / 3;
            edge.to = -edge.from;
            edges.Add(edge);
            return edges.Count - 1;
        }

        public int Out(int node, bool second = false)
        {
            for (int i = 0; i < edges.Count; i++)
                if (edges[i].a == node)
                {
                    if (!second) return i;
                    second = false;
                }
            return -1;
        }

        public int Next(int node)
        {
            int branch = nodes[node].second ? Out(node, true) : -1;
            return branch >= 0 ? branch : Out(node);
        }

        public Vector3 Point(Edge e, float t)
        {
            var a = nodes[e.a].point;
            var b = nodes[e.b].point;
            float u = 1 - t;
            return u * u * u * a + 3 * u * u * t * (a + e.from) + 3 * u * t * t * (b + e.to) + t * t * t * b;
        }

        // De Casteljau split preserves the original curve and the original edge's index.
        public int Split(int index, float t)
        {
            var e = edges[index];
            var a = nodes[e.a].point;
            var b = nodes[e.b].point;
            var p = Point(e, t);
            if (t <= 0 || t >= 1 || Vector3.Distance(p, a) < .1f || Vector3.Distance(p, b) < .1f)
                throw new ArgumentException("Слишком близко к концу участка.");
            var middle = Vector3.Lerp(a + e.from, b + e.to, t);
            var tail = e.Copy();
            tail.a = e.b = AddPoint(p);
            tail.from = Vector3.Lerp(middle, b + e.to * (1 - t), t) - p;
            tail.to *= 1 - t;
            e.from *= t;
            e.to = Vector3.Lerp(a + e.from, middle, t) - p;
            edges.Add(tail);
            return e.b;
        }

        public int Branch(int node, float radius, float degrees, Edge settings)
        {
            int main = Out(node);
            if (main < 0 || Out(node, true) >= 0) throw new ArgumentException("Стрелке нужен один выход.");
            var forward = Vector3.ProjectOnPlane(edges[main].from, Vector3.up).normalized;
            var right = Vector3.Cross(Vector3.up, forward);
            float angle = degrees * Mathf.Deg2Rad;
            var end = nodes[node].point + radius * (forward * Mathf.Abs(Mathf.Sin(angle)) +
                right * Mathf.Sign(angle) * (1 - Mathf.Cos(angle)));
            int index = Connect(node, AddPoint(end), settings);
            float arm = 4f / 3 * radius * Mathf.Tan(Mathf.Abs(angle) * .25f);
            edges[index].from = forward * arm;
            edges[index].to = -(Quaternion.Euler(0, degrees, 0) * forward) * arm;
            return index;
        }

        public int Lay(IList<Vector3> points, float offset, Edge settings, int source = -1, int target = -1)
        {
            var ids = new List<int>();
            for (int i = 0; i < points.Count; i++)
            {
                var tangent = points[Mathf.Min(i + 1, points.Count - 1)] - points[Mathf.Max(i - 1, 0)];
                var point = points[i] + Vector3.Cross(Vector3.up, tangent).normalized * offset;
                int id = i == 0 ? source : i == points.Count - 1 ? target : -1;
                if (id >= 0) point = nodes[id].point;
                if (ids.Count > 0 && Vector3.Distance(nodes[ids[^1]].point, point) < .15f) continue;
                ids.Add(id >= 0 ? id : AddPoint(point));
            }
            int first = edges.Count;
            for (int i = 1; i < ids.Count; i++)
            {
                int a = ids[i - 1], b = ids[i];
                var edge = edges[Connect(a, b, settings)];
                float arm = edge.from.magnitude;
                if (i > 1) edge.from = (nodes[b].point - nodes[ids[i - 2]].point).normalized * arm;
                else if (source >= 0)
                {
                    var previous = edges.Find(e => e.b == a);
                    if (previous != null) edge.from = -previous.to.normalized * arm;
                }
                if (i + 1 < ids.Count) edge.to = (nodes[a].point - nodes[ids[i + 1]].point).normalized * arm;
                else if (target >= 0 && Out(target) >= 0) edge.to = -edges[Out(target)].from.normalized * arm;
            }
            return first < edges.Count ? first : -1;
        }

        public sealed class Curve
        {
            public readonly Vector3[] points;
            public readonly float[] distances;
            public float Length => distances[^1];
            public float radius = float.PositiveInfinity, grade;
            public Curve(TramNetwork map, Edge e)
            {
                float span = e.from.magnitude + e.to.magnitude +
                    Vector3.Distance(map.nodes[e.a].point + e.from, map.nodes[e.b].point + e.to);
                int n = Mathf.Clamp(Mathf.CeilToInt(span / .8f), 8, 8192);
                points = new Vector3[n + 1];
                distances = new float[n + 1];
                // Both the mesh and the bogies use the same six-metre transition.
                bool RaisedAt(int node) => map.edges.Exists(other => other.Raised && (other.a == node || other.b == node));
                bool riseStart = !e.Raised && RaisedAt(e.a), riseEnd = !e.Raised && RaisedAt(e.b);
                for (int i = 0; i <= n; i++)
                {
                    points[i] = map.Point(e, (float)i / n);
                    if (i > 0) distances[i] = distances[i - 1] + Vector3.Distance(points[i - 1], points[i]);
                }
                for (int i = 0; i <= n; i++)
                {
                    float approach = Mathf.Min(riseStart ? distances[i] : 6f, riseEnd ? distances[n] - distances[i] : 6f);
                    points[i].y += Mathf.SmoothStep(.23f - e.RailHeight, 0, approach / 6f);
                    if (i == 0) continue;
                    var segment = points[i] - points[i - 1];
                    distances[i] = distances[i - 1] + segment.magnitude;
                    grade = Mathf.Max(grade, Mathf.Abs(segment.y) / Mathf.Max(.001f, Vector3.ProjectOnPlane(segment, Vector3.up).magnitude));
                    if (i < 2) continue;
                    float angle = Vector3.Angle(points[i - 1] - points[i - 2], segment) * Mathf.Deg2Rad;
                    if (angle > .001f) radius = Mathf.Min(radius, segment.magnitude / angle);
                }
            }

            public Vector3 At(float metres)
            {
                int i = Array.BinarySearch(distances, metres);
                if (i >= 0) return points[i];
                i = Mathf.Clamp(~i, 1, points.Length - 1);
                return Vector3.Lerp(points[i - 1], points[i], Mathf.InverseLerp(distances[i - 1], distances[i], metres));
            }
            public Vector3 Direction(float s) => (At(s + .25f) - At(s - .25f)).normalized;
        }

        public Curve[] Bake() => edges.ConvertAll(e => new Curve(this, e)).ToArray();
    }

    // The front chooses the next edge once. The rear follows that exact route, including in reverse.
    public sealed class TramJourney
    {
        public const float Length = 13;
        public readonly TramNetwork map;
        public readonly TramNetwork.Curve[] curves;
        readonly List<int> trail = new();
        public float nose, speed;
        public int Current => trail[^1];
        public int Ahead => map.edges[Current].b;
        public float Remaining => curves[Current].Length - nose;
        public bool reverse;
        public float LastMove { get; private set; }

        public TramJourney(TramNetwork network, int start)
        {
            map = network;
            curves = map.Bake();
            trail.Add(start);
            Advance(Length);
            if (Available() < Length - .001f) throw new ArgumentException("От старта нужно не менее 13 м непрерывного пути.");
        }

        float Available()
        {
            float sum = nose;
            for (int i = trail.Count - 2; i >= 0 && sum < Length + 1; i--) sum += curves[trail[i]].Length;
            return sum;
        }

        public Vector3 Behind(float back)
        {
            float s = nose - back;
            int i = trail.Count - 1;
            while (s < 0 && i > 0) s += curves[trail[--i]].Length;
            int index = trail[i];

            return curves[index].At(s) + Vector3.up * map.edges[index].RailHeight;
        }

        public bool Locked(int node)
        {
            float d = nose;
            for (int i = trail.Count - 1; i >= 0 && d <= Length + .5f; i--)
            {
                if (map.edges[trail[i]].a == node) return true;
                if (i > 0) d += curves[trail[i - 1]].Length;
            }
            return false;
        }

        public int SwitchAhead(out float distance)
        {
            int node = Ahead;
            distance = Remaining;
            for (int i = 0; i < map.edges.Count && distance <= 250; i++)
            {
                if (map.Out(node, true) >= 0) return node;
                int next = map.Out(node);
                if (next < 0) break;
                distance += curves[next].Length;
                node = map.edges[next].b;
            }
            return -1;
        }

        public bool Choose(int node, bool right)
        {
            if (node < 0 || Locked(node)) return false;
            int first = map.Out(node), second = map.Out(node, true);
            if (second < 0) return false;
            var dir = curves[first].Direction(0);
            float side = Vector3.Dot(Vector3.Cross(Vector3.up, dir), curves[second].At(6) - curves[first].At(6));
            map.nodes[node].second = right == (side >= 0);
            return true;
        }

        public void Advance(float delta)
        {
            LastMove = 0;
            if (delta < 0)
            {
                float left = -delta;
                while (left > 0)
                {
                    float step = Mathf.Min(Mathf.Min(left, nose), Mathf.Max(0, Available() - Length));
                    nose -= step;
                    LastMove -= step;
                    left -= step;
                    if (nose <= .00001f && trail.Count > 1)
                    {
                        trail.RemoveAt(trail.Count - 1);
                        nose = curves[Current].Length;
                    }
                    else if (step < .00001f) break;
                }
            }
            else
            {
                int guard = 0;
                while (delta > 0 && guard++ <= map.edges.Count + 1)
                {
                    float step = Mathf.Min(delta, Remaining);
                    nose += step;
                    LastMove += step;
                    delta -= step;
                    if (delta <= 0) break;
                    int next = map.Next(Ahead);
                    if (next < 0) break;
                    trail.Add(next);
                    nose = 0;
                }
            }
        }

        public void Tick(float dt, bool throttle, bool brake, bool emergency)
        {
            float slope = (Behind(0).y - Behind(Length).y) / Length;
            float sign = reverse ? -1 : 1;
            float accel = emergency ? -3.2f : brake ? -1.5f : (throttle ? 1.12f : -.07f) - speed * .008f - 9.81f * slope * sign;
            speed = Mathf.Clamp(speed + accel * dt, 0, 22.22f);
            float delta = sign * speed * dt;
            Advance(delta);
            if (Mathf.Abs(LastMove - delta) > .0001f) speed = 0;
        }
    }
}
