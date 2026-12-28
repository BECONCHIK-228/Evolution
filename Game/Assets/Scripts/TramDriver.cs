using System;
using UnityEngine;

namespace Panos.City
{
    public sealed class TramDriver : MonoBehaviour
    {
        public const string PlayKey = "Panos.City.TramTest";
        bool initialized;
        int entryFrame;
        Camera view;
        CityFlight flight;
        CityThirdPerson walker;
        bool flying, walking, cabin;
        Vector3 oldPosition;
        Quaternion oldRotation;
        CursorLockMode oldCursor;
        TramNetwork source;
        TramVisual rails;
        GameObject vehicle;
        TramCar car;
        public TramJourney Journey { get; private set; }
        string message;
        float until;

        public void Setup(Camera camera, TramNetwork network)
        {
            view = camera;
            source = network;
            rails = new TramVisual(network);
        }

        public bool Enter(int index)
        {
            if (Journey != null || index < 0 || index >= source.edges.Count) return false;
            var map = Instantiate(source);
            try { Journey = new TramJourney(map, index); }
            catch (ArgumentException error) { Destroy(map); Notice(error.Message); return false; }
            oldPosition = view.transform.position; oldRotation = view.transform.rotation;
            flight = view.GetComponent<CityFlight>();
            entryFrame = Time.frameCount;
            walker = FindFirstObjectByType<CityThirdPerson>();
            flying = flight && flight.enabled;
            walking = walker && walker.enabled;
            oldCursor = Cursor.lockState;
            if (flying) flight.enabled = false;
            if (walking) walker.gameObject.SetActive(false);
            Cursor.lockState = CursorLockMode.None;
            vehicle = new GameObject("Испытательный трамвай");
            car = new TramCar(rails, vehicle.transform);
            car.Pose(Journey);
            Follow();
            return true;
        }

        public void Leave()
        {
            if (Journey == null) return;
            Destroy(Journey.map);
            Journey = null;
            Destroy(vehicle);
            if (view) view.transform.SetPositionAndRotation(oldPosition, oldRotation);
            if (flying && flight) flight.enabled = true;
            if (walking && walker) walker.gameObject.SetActive(true);
            Cursor.lockState = oldCursor;
        }

        void Notice(string text) { message = text; until = Time.unscaledTime + 3; }

        void Update()
        {
            if (!view || !source) return;
            // The editor creates its pedestrian after Start, on EnteredPlayMode.
            if (!initialized)
            {
                initialized = true;
#if UNITY_EDITOR
                int index=UnityEditor.SessionState.GetInt(PlayKey,-1);
                UnityEditor.SessionState.EraseInt(PlayKey);
                if(index>=0)Enter(index);
#endif
            }
            if (Input.GetKeyDown(KeyCode.T))
            {
                if (Journey == null) Enter(source.start);
                else Leave();
                return;
            }
            if (Journey == null) return;
            if (Input.GetKeyDown(KeyCode.C)) cabin = !cabin;
            if (Input.GetKeyDown(KeyCode.R))
            {
                if (Journey.speed < .02f) Journey.reverse = !Journey.reverse;
                else Notice("Остановитесь для реверса");
            }
            if (Input.GetKeyDown(KeyCode.A) || Input.GetKeyDown(KeyCode.D))
            {
                int node = Journey.SwitchAhead(out _);
                if (Journey.reverse) Notice("Реверс по пройденному пути");
                else if (node < 0) Notice("Нет стрелки в пределах 250 м");
                else if (!Journey.Choose(node, Input.GetKeyDown(KeyCode.D))) Notice("Стрелка занята");
            }
            for (float left = Mathf.Min(Time.deltaTime, .2f); left > 0; left -= .02f)
                Journey.Tick(Mathf.Min(.02f, left), Input.GetKey(KeyCode.W), Input.GetKey(KeyCode.S), Input.GetKey(KeyCode.Space));
            car.Pose(Journey);
        }

        void Follow()
        {
            var body = car.body;
            float sign = Journey.reverse ? -1 : 1;
            if (cabin && sign > 0)
                view.transform.SetPositionAndRotation(body.TransformPoint(-.43f, 2.1f, 5.25f), body.rotation);
            else
            {
                var point = body.TransformPoint(3.35f, 6.3f, -sign * 13);
                view.transform.SetPositionAndRotation(point, Quaternion.LookRotation(body.TransformPoint(0, 1.3f, sign * 4) - point));
            }
        }

        void LateUpdate()
        {
            if (Journey != null)
            {
                if (Time.frameCount == entryFrame && !walker && FindFirstObjectByType<CityThirdPerson>() is CityThirdPerson late)
                {
                    walker = late;
                    walking = walker.enabled;
                    oldPosition = view.transform.position;
                    oldRotation = view.transform.rotation;
                    flying = false;
                    oldCursor = Cursor.lockState;
                    walker.gameObject.SetActive(false);
                    Cursor.lockState = CursorLockMode.None;
                }
                Follow();
            }
            if (view) rails?.Draw(view);
        }

        void OnGUI()
        {
            if (!source || !view) return;
            float scale = Mathf.Clamp(Screen.width / 1600f, .85f, 2);
            var matrix = GUI.matrix;
            GUI.matrix = Matrix4x4.Scale(new Vector3(scale, scale, 1));
            try { DrawControls(); }
            finally { GUI.matrix = matrix; }
        }

        void DrawControls()
        {
            if (Journey == null)
            {
                GUI.Box(new Rect(12, 12, 340, 26), Time.unscaledTime < until ? message : "T   •   Управлять трамваем");
                return;
            }
            int node = Journey.SwitchAhead(out float d);
            string route = node < 0 ? "Нет стрелки в пределах 250 м" : $"Стрелка через {d:F0} м   →   путь {Journey.map.Next(node) + 1}";
            var edge = Journey.map.edges[Journey.Current];
            GUI.Box(new Rect(14, 14, 415, 118), "ТРАМВАЙ    /    " + (Journey.reverse ? "РЕВЕРС" : "ВПЕРЁД"));
            GUI.Label(new Rect(28, 38, 390, 95),
                $"{Journey.speed * 3.6f:F1} км/ч     Рекомендация {edge.limit:F0}     Путь {Journey.Current + 1}\n" +
                (Time.unscaledTime < until ? message : route) + "\nW тяга   S тормоз   Пробел экстренно   R реверс\nA / D стрелка   C камера   T выйти");
        }

        void OnDestroy()
        {
            Leave();
            rails?.Dispose();
        }
    }
}
