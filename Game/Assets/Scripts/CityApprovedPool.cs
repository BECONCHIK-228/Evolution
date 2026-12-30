using System;
using UnityEngine;

namespace Panos.City
{
    /// Shared catalogue IDs, not references to Unity objects: only selected or
    /// actually placed models are resolved by the existing Resources pipeline.
    public static class CityApprovedPool
    {
        public const string Section = "Пул · утверждённые";
        public const string LegacySection = "Архив · прежняя зелень";
        public readonly struct Entry
        {
            public readonly string Kind, Title;
            public readonly float Height, Radius, Step;
            public readonly bool Tree;
            public bool Plant => Step == 0;
            public Entry(string kind, string title, float height, float radius, bool tree, float step=0)
            { Kind=kind; Title=title; Height=height; Radius=radius; Tree=tree; Step=step; }
        }
        // Keep identifiers stable; never use an existing legacy ID for a different source.
        public static readonly Entry[] Entries = {
            new("Park4K_PineYoung","4K · Сосна 4 м",4,1.53f,true),
            new("Park4K_PineTall","4K · Сосна 6 м",6.1f,1.92f,true),
            new("Park4K_Leafy","4K · Лиственное 4,5 м",4.5f,1.72f,true),
            new("Park4K_LeafyWide","4K · Лиственное 5 м",5,2,true),
            new("Park4K_Shrub","4K · Куст 0,82 м",.82f,.69f,false),
            new("Park4K_Hedge","4K · Изгородь 0,54 м",.54f,.67f,false),
            new("Park4K_HedgeBurgundy","4K · Бордовая изгородь",.54f,.67f,false),
            new("ParkWalkGravel","Парк · Минеральная дорожка",.075f,1,false,4),
            new("ParkWalkPaving","Парк · Брусчатка трёх цветов",.097f,1.16f,false,4.64f),
            new("ParkWalkPavingPale","Парк · Светлая брусчатка",.097f,1.16f,false,4.64f),
        };
        public static bool TryEntry(string kind,out Entry entry)
        {
            foreach(var e in Entries) if(e.Kind==kind){entry=e;return true;}
            entry=default;return false;
        }
        public static bool Plant(string kind) => TryEntry(kind,out var e) && e.Plant;
        public static bool Tree(string kind) => TryEntry(kind,out var e) && e.Tree;
        public static bool Coverage(string kind) => TryEntry(kind,out var e) && !e.Plant;
        public static bool Contains(string kind) => TryEntry(kind,out _);
    }
}
