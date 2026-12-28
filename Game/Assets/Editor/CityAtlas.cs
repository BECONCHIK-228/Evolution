using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;
using Panos.City;

namespace Panos.CityEditor
{
    internal sealed class CityAtlas : EditorWindow
    {
        private const string Root = "Assets/Editor/Atlas/";
        private static string Key => "Kemerovo.Favorites." + Application.dataPath;
        private Texture2D map, satellite;
        private string query = "", label = "";
        private bool borders = true;
        private Vector2 selected, origin, size, scroll;
        private readonly List<(string name, Vector2[] points)> districts = new();
        private readonly List<(string name, string search, Vector2 point)> addresses = new();
        private readonly List<(string name, Vector2 point)> results = new();
        [Serializable] private class Place { public string name; public Vector2 point; public string note; }
        [Serializable] private class Places { public List<Place> items = new(); }
        private Places favorites;
        private string note = "";

        [MenuItem("pAnos/Кемерово/Карта города")]
        internal static void Open()
        {
            var window = GetWindow<CityAtlas>("Карта Кемерова");
            window.minSize = new Vector2(640, 510);
            window.Show();
        }

        private static float Number(string s) => float.Parse(s, CultureInfo.InvariantCulture);
        private static string Normalize(string s) =>
            Regex.Replace(s.ToLowerInvariant().Replace('ё', 'е').Replace(",", " ").Replace("ул.", " "), @"\s+", " ").Trim();

        // The source contains numbered street names as well as compound house numbers (e.g. 2А к1).
        // A numeric token before a street name is not a request for a house with that number.
        private static readonly Regex HouseAtEnd = new(
            @"(?:^| )(?<house>(?:ст\.?|/)?[0-9][0-9а-яa-z]*(?:[/-][0-9][0-9а-яa-z]*)*(?: (?:к(?:орп(?:ус)?\.?)?|с(?:тр(?:оение)?\.?)?) ?[0-9][0-9а-яa-z]*| лит(?:ера)?\.? ?[0-9а-яa-z]+| [а-яa-z])*)$",
            RegexOptions.CultureInvariant);

        private static bool ContainsWord(string text, string word)
        {
            for (int start = 0; start < text.Length;)
            {
                int i = text.IndexOf(word, start, StringComparison.Ordinal);
                if (i < 0) return false;
                int end = i + word.Length;
                if ((i == 0 || text[i - 1] == ' ') && (end == text.Length || text[end] == ' '))
                    return true;
                start = end;
            }
            return false;
        }

        private void OnEnable()
        {
            map = AssetDatabase.LoadAssetAtPath<Texture2D>(Root + "Overview.png");
            if (!map) return;
            var bounds = File.ReadAllText(Root + "Bounds.txt").Split(' ').Select(Number).ToArray();
            origin = new Vector2(bounds[0], bounds[1]);
            size = new Vector2(bounds[2], -bounds[3]);
            addresses.Clear();
            districts.Clear();
            foreach (string line in File.ReadLines(Root + "Addresses.txt"))
            {
                var fields = line.Split('\t');
                addresses.Add((fields[0], Normalize(fields[0]), new Vector2(Number(fields[1]), Number(fields[2]))));
            }
            foreach (string line in File.ReadLines(Root + "Districts.txt"))
            {
                var fields = line.Split('\t');
                var ring = fields[1].Split(' ').Select(pair => pair.Split(',')).Select(p => new Vector2(Number(p[0]), Number(p[1]))).ToArray();
                districts.Add((fields[0], ring));
            }
            favorites = JsonUtility.FromJson<Places>(EditorPrefs.GetString(Key, "{}")) ?? new Places();
            if (SceneView.lastActiveSceneView)
            {
                var p = SceneView.lastActiveSceneView.pivot;
                selected = new Vector2(p.x, p.z);
            }
            Search();
        }

        private void Search()
        {
            results.Clear();
            string term = Normalize(query);
            if (term.Length == 0) return;
            var house = HouseAtEnd.Match(term);
            string suffix = house.Success ? " " + house.Groups["house"].Value : null;
            var parts = (house.Success ? term.Substring(0, house.Index) : term)
                .Split(new[] { ' ' }, StringSplitOptions.RemoveEmptyEntries);

            // Never let partial or ambiguous matches crowd a verbatim address out of the result limit.
            foreach (var entry in addresses)
            {
                if (entry.search != term) continue;
                results.Add((entry.name, entry.point));
                if (results.Count >= 30) return;
            }
            foreach (var entry in addresses)
            {
                if (entry.search == term) continue;
                string street = entry.search;
                if (suffix != null)
                {
                    if (!street.EndsWith(suffix, StringComparison.Ordinal)) continue;
                    street = street.Substring(0, street.Length - suffix.Length);
                }
                if (!parts.All(word => char.IsDigit(word[0]) ? ContainsWord(street, word) : street.Contains(word))) continue;
                results.Add((entry.name, entry.point));
                if (results.Count >= 30) break;
            }
        }

        private void Jump(Vector2 point, string name)
        {
            var view = SceneView.lastActiveSceneView ?? GetWindow<SceneView>();
            selected = point;
            label = name;
            note = "";
            var target = new Vector3(point.x, 0, point.y);
            view.LookAtDirect(target, Quaternion.Euler(78, 0, 0), 110);
            var city = FindFirstObjectByType<CityWorld>();
            if (city && !Application.isPlaying) city.ShowArea(target, 2);
            view.Repaint();
            Repaint();
        }

        private void OnGUI()
        {
            if (!map) { GUILayout.Label("Нет данных карты."); return; }
            var rect = new Rect(10, 10, position.width - 304, position.height - 40);
            float scale = Mathf.Min(rect.width / size.x, rect.height / -size.y);
            var center = rect.center;
            rect.size = new Vector2(size.x, -size.y) * scale;
            rect.center = center;
            GUI.DrawTexture(rect, satellite ? satellite : map, ScaleMode.StretchToFill);
            Vector2 ScreenPoint(Vector2 p) => rect.position + Vector2.Scale(p - origin, new Vector2(scale, -scale));
            if (Event.current.type == EventType.Repaint)
            {
                Handles.BeginGUI();
                using (new Handles.DrawingScope(new Color(1, .82f, .42f, .85f)))
                {
                    if (borders)
                        foreach (var district in districts)
                            Handles.DrawAAPolyLine(2, district.points.Select(p => (Vector3)ScreenPoint(p)).ToArray());
                    foreach (var place in favorites.items) Handles.DrawSolidDisc(ScreenPoint(place.point), Vector3.forward, 3);
                    Handles.color = Color.cyan;
                    Handles.DrawWireDisc(ScreenPoint(selected), Vector3.forward, 7);
                }
                Handles.EndGUI();
            }
            if (Event.current.type == EventType.MouseDown && Event.current.button == 0 && rect.Contains(Event.current.mousePosition))
            {
                Jump(origin + Vector2.Scale(Event.current.mousePosition - rect.position, new Vector2(1 / scale, -1 / scale)), "");
                Event.current.Use();
            }
            GUI.Label(new Rect(10, position.height - 25, position.width - 300, 22), "© OpenStreetMap contributors · Клик по карте — перейти в Scene", EditorStyles.miniLabel);
            GUILayout.BeginArea(new Rect(position.width - 280, 8, 270, position.height - 16));
            scroll = EditorGUILayout.BeginScrollView(scroll);
            GUILayout.Label("Поиск по адресу", EditorStyles.boldLabel);
            EditorGUI.BeginChangeCheck();
            query = EditorGUILayout.TextField(query, EditorStyles.toolbarSearchField);
            if (EditorGUI.EndChangeCheck()) Search();
            if (query.Length > 0 && results.Count == 0) GUILayout.Label("Адрес не найден");
            foreach (var result in results)
                if (GUILayout.Button(result.name, EditorStyles.wordWrappedLabel)) Jump(result.point, result.name);
            GUILayout.Space(8);
            borders = EditorGUILayout.ToggleLeft("Границы районов", borders);
            foreach (var district in districts)
                if (GUILayout.Button(district.name))
                {
                    var p = district.points.Aggregate(Vector2.zero, (a, b) => a + b) / district.points.Length;
                    Jump(p, district.name);
                }
            GUILayout.Space(12);
            GUILayout.Label("Избранное", EditorStyles.boldLabel);
            label = EditorGUILayout.TextField("Место", label);
            note = EditorGUILayout.TextArea(note, GUILayout.Height(40));
            if (GUILayout.Button("Добавить точку"))
            {
                favorites.items.Add(new Place { name = string.IsNullOrWhiteSpace(label) ? selected.ToString("F0") : label, point = selected, note = note });
                EditorPrefs.SetString(Key, JsonUtility.ToJson(favorites));
            }
            foreach (var place in favorites.items.ToArray())
            {
                using var row = new EditorGUILayout.HorizontalScope();
                if (GUILayout.Button(new GUIContent(place.name, place.note))) { Jump(place.point, place.name); note = place.note; }
                if (GUILayout.Button("×", GUILayout.Width(23)))
                {
                    favorites.items.Remove(place);
                    EditorPrefs.SetString(Key, JsonUtility.ToJson(favorites));
                }
            }
            GUILayout.Space(12);
            GUILayout.Label("Подложка всей карты", EditorStyles.boldLabel);
            satellite = (Texture2D)EditorGUILayout.ObjectField(satellite, typeof(Texture2D), false);
            GUILayout.Label("Геопривязка в метрах от начала города. Верхний левый угол " + origin.ToString("F0") + ", нижний правый " + (origin + size).ToString("F0") + ". Север сверху.", EditorStyles.wordWrappedMiniLabel);
            EditorGUILayout.EndScrollView();
            GUILayout.EndArea();
        }
    }
}
