using UnityEngine;

namespace Panos.City
{
    // Keep IMGUI event-independent formatting out of the repeated Layout, mouse,
    // keyboard and Repaint passes. No time-based refresh or quantization: every
    // changed value still receives precisely its original formatting.
    public sealed class CityTramHudText
    {
        public string Title { get; private set; }
        public string Label { get; private set; }
        public string Button { get; private set; }

        private float speed, limit, distance;
        private int current = -1, node, next, mode;
        private bool reverse, showNotice;
        private string notice;
        private bool active;

        public void Update(TramJourney journey, TramDriver.SpeedMode currentMode, bool newShowNotice, string activeNotice)
        {
            int newNode = journey.SwitchAhead(out float d);
            int nextEdge = newNode < 0 ? -1 : journey.map.Next(newNode);
            int i = journey.Current;
            float edgeLimit = journey.map.edges[i].limit;
            float kmh = journey.speed * 3.6f;
            int m = (int)currentMode;
            bool r = journey.reverse;
            if (active && speed.Equals(kmh) && limit.Equals(edgeLimit) && current == i &&
                node == newNode && distance.Equals(d) && next == nextEdge && mode == m &&
                reverse == r && showNotice == newShowNotice && notice == activeNotice) return;
            active = true;
            speed = kmh; limit = edgeLimit; current = i; node = newNode; distance = d;
            next = nextEdge; mode = m; reverse = r; showNotice = newShowNotice; notice = activeNotice;
            string route = node < 0 ? "Нет стрелки в пределах 250 м" : $"Стрелка через {distance:F0} м   →   путь {next+1}";
            Title = "ТРАМВАЙ   /   " + (reverse ? "РЕВЕРС" : "ВПЕРЁД") +
                (m != 80 ? $"   •   ТЕСТ {m}" : "   •   80 КМ/Ч");
            Label = $"{speed:F1} км/ч     Рекомендация {limit:F0}     Путь {current+1}\n" +
                (showNotice ? notice : route) + "\nW тяга   S тормоз   Пробел экстренно   R реверс\nA / D стрелка   C камера   T выйти   F 80 / 300 / 1000\nПКМ вращение камеры   Колесо масштаб   Home сброс";
            Button = $"Режим {(m == 80 ? 300 : m == 300 ? 1000 : 80)} (F)";
        }
    }
}
