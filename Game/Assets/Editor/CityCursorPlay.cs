using System;
using Panos.City;
using UnityEditor;
using UnityEngine;

namespace Panos.CityEditor
{
    [InitializeOnLoad]
    internal static class CityCursorPlay
    {
        private const string PositionKey = "Panos.City.CursorPlay.Position";
        private const string HeadingKey = "Panos.City.CursorPlay.Heading";
        private const string ValidKey = "Panos.City.CursorPlay.Valid";
        private const string EnabledKey = "Panos.City.CursorPlay.Enabled";
        private static Vector3 position;
        private static float heading;
        private static bool valid, pinned;
        private static CityWorld cachedWorld;

        [Serializable] private struct Point { public Vector3 value; }

        static CityCursorPlay()
        {
            valid = SessionState.GetBool(ValidKey, false);
            if (valid) position = JsonUtility.FromJson<Point>(SessionState.GetString(PositionKey, "{}")).value;
            heading = SessionState.GetFloat(HeadingKey, 0);
            SceneView.duringSceneGui += SceneGui;
            EditorApplication.playModeStateChanged += PlayChanged;
        }

        [MenuItem("pAnos/Кемерово/Персонаж со старта курсора")]
        private static void Toggle()
        {
            SessionState.SetBool(EnabledKey, !Enabled);
            SceneView.RepaintAll();
        }

        [MenuItem("pAnos/Кемерово/Персонаж со старта курсора", true)]
        private static bool ToggleCheck()
        {
            Menu.SetChecked("pAnos/Кемерово/Персонаж со старта курсора", Enabled);
            return true;
        }

        [MenuItem("pAnos/Кемерово/Закрепить последнюю точку старта")]
        private static void Pin()
        {
            if (!valid) return;
            pinned = !pinned;
            SceneView.RepaintAll();
        }

        [MenuItem("pAnos/Кемерово/Закрепить последнюю точку старта", true)]
        private static bool CanPin()
        {
            Menu.SetChecked("pAnos/Кемерово/Закрепить последнюю точку старта", pinned);
            return valid;
        }

        private static bool Enabled => SessionState.GetBool(EnabledKey, true);

        private static void SceneGui(SceneView view)
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode || !Enabled || CityGroundClearWindow.CapturesScene) return;
            if (!cachedWorld) cachedWorld = UnityEngine.Object.FindFirstObjectByType<CityWorld>();
            var world = cachedWorld;
            if (!world) return;
            view.wantsMouseMove = true;
            var e = Event.current;
            if (e.type == EventType.KeyDown && e.shift && e.keyCode == KeyCode.P && valid)
            {
                pinned = !pinned;
                e.Use();
                view.Repaint();
                return;
            }
            if (!pinned && EditorWindow.mouseOverWindow == view &&
                (e.type == EventType.MouseMove || e.type == EventType.MouseDown || e.type == EventType.MouseDrag))
            {
                var ray = HandleUtility.GUIPointToWorldRay(e.mousePosition);
                var plane = new Plane(Vector3.up, Vector3.zero);
                if (plane.Raycast(ray, out float distance) && distance < 10000)
                {
                    var p = ray.GetPoint(distance);
                    if (world.HasCell(world.CellAt(p)))
                    {
                        position = p;
                        heading = view.rotation.eulerAngles.y;
                        valid = true;
                    }
                    else valid = false;
                }
                else valid = false;
                if (e.type == EventType.MouseMove) view.Repaint();
            }
            if (valid && e.type == EventType.Repaint && (pinned || EditorWindow.mouseOverWindow == view))
            {
                Handles.color = new Color(.2f, .9f, 1f, .9f);
                Handles.DrawWireDisc(position + Vector3.up * .12f, Vector3.up, .65f);
            }
        }

        private static bool TryViewCenter(out Vector3 point, out float yaw)
        {
            point = default;
            yaw = 0;
            var view = SceneView.lastActiveSceneView;
            var world = UnityEngine.Object.FindFirstObjectByType<CityWorld>();
            if (!view || !view.camera || !world) return false;
            yaw = view.rotation.eulerAngles.y;
            var ray = view.camera.ViewportPointToRay(new Vector3(.5f, .5f, 0));
            var plane = new Plane(Vector3.up, Vector3.zero);
            if (plane.Raycast(ray, out float distance) && distance < 10000)
            {
                point = ray.GetPoint(distance);
                if (world.HasCell(world.CellAt(point))) return true;
            }
            point = view.pivot;
            point.y = 0;
            if (world.HasCell(world.CellAt(point))) return true;
            point = new Vector3(700, 0, 1450);
            return world.HasCell(world.CellAt(point));
        }

        private static void FocusGameView()
        {
            if (Application.isBatchMode || !EditorApplication.isPlaying) return;
            var type = typeof(UnityEditor.Editor).Assembly.GetType("UnityEditor.GameView");
            if (type != null)
            {
                var window = EditorWindow.GetWindow(type);
                window.Show();
                window.Focus();
            }
        }

        private static void PlayChanged(PlayModeStateChange state)
        {
            if (state == PlayModeStateChange.EnteredEditMode) { pinned = false; valid = false; }
            if (state == PlayModeStateChange.ExitingEditMode)
            {
                if (!valid && Enabled) valid = TryViewCenter(out position, out heading);
                SessionState.SetBool(ValidKey, valid && Enabled);
                SessionState.SetString(PositionKey, JsonUtility.ToJson(new Point { value = position }));
                SessionState.SetFloat(HeadingKey, heading);
            }
            if (state != PlayModeStateChange.EnteredPlayMode || !SessionState.GetBool(ValidKey, false) || !Enabled) return;
            var world = UnityEngine.Object.FindFirstObjectByType<CityWorld>();
            var camera = Camera.main;
            if (!world || !camera) return;
            var p = JsonUtility.FromJson<Point>(SessionState.GetString(PositionKey, "{}")).value;
            if (!world.HasCell(world.CellAt(p))) return;
            var flight = camera.GetComponent<CityFlight>();
            if (flight) flight.enabled = false;
            world.ShowArea(p, 2);
            Physics.SyncTransforms();
            // The city uses a common ground plane. Prefer its terrain over roofs.
            float y = 0;
            foreach (var hit in Physics.RaycastAll(p + Vector3.up * 1000, Vector3.down, 1100))
                if (world.IsSoil(hit.collider)) { y = hit.point.y; break; }
            var player = new GameObject("Илья · главный герой");
            player.transform.position = new Vector3(p.x, y + .06f, p.z);
            var controller = player.AddComponent<CityThirdPerson>();
            controller.Initialize(camera, SessionState.GetFloat(HeadingKey, 0));
            controller.CaptureMouse();
            EditorApplication.delayCall += FocusGameView;
        }
    }
}
