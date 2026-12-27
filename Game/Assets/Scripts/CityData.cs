using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using UnityEngine;

namespace Panos.City
{
    internal sealed class CityData
    {
        public const int CellSize = 1024;
        public const int TerrainSteps = 32;

        private readonly byte[] bytes;
        private readonly Dictionary<Vector2Int, (int offset, int length)> tiles = new();

        public IEnumerable<Vector2Int> Tiles => tiles.Keys;
        public int TileCount => tiles.Count;

        public bool HasTile(Vector2Int cell) => tiles.ContainsKey(cell);

        public CityData(TextAsset asset)
        {
            if (!asset) throw new InvalidDataException("Нет файла данных Кемерова.");
            bytes = asset.bytes;
            using var reader = new BinaryReader(new MemoryStream(bytes, false));
            if (Encoding.ASCII.GetString(reader.ReadBytes(4)) != "KMC1")
                throw new InvalidDataException("Неизвестный формат карты.");
            int count = reader.ReadInt32();
            if (count < 1 || count > 10000) throw new InvalidDataException("Некорректное число участков.");
            long previousEnd = 8L + count * 16;
            for (int i = 0; i < count; i++)
            {
                var cell = new Vector2Int(reader.ReadInt32(), reader.ReadInt32());
                int offset = reader.ReadInt32();
                int length = reader.ReadInt32();
                if (offset != previousEnd || length <= 0 || (long)offset + length > bytes.Length)
                    throw new InvalidDataException($"Некорректная запись участка {cell}.");
                tiles.Add(cell, (offset, length));
                previousEnd = (long)offset + length;
            }
            if (previousEnd != bytes.Length) throw new InvalidDataException("Лишние данные в карте.");
        }

        public BinaryReader Open(Vector2Int cell)
        {
            return tiles.TryGetValue(cell, out var tile)
                ? new BinaryReader(new MemoryStream(bytes, tile.offset, tile.length, false))
                : null;
        }

        public static Vector2Int CellAt(Vector3 position) =>
            new(Mathf.FloorToInt(position.x / CellSize), Mathf.FloorToInt(position.z / CellSize));

        public static Vector3 Origin(Vector2Int cell) => new(cell.x * CellSize, 0, cell.y * CellSize);
    }
}
