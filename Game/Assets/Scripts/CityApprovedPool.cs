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
            new("Park4K_PineSlim","4K · Сосна стройная",5.1f,1.24f,true),
            new("Park4K_PineBroad","4K · Сосна широкая",5.6f,2.13f,true),
            new("Park4K_PineSmall","4K · Сосна молодая",2.8f,1.05f,true),
            new("Park4K_LeafyHigh","4K · Лиственное 6,4 м",6.4f,2.12f,true),
            new("Park4K_LeafySmall","4K · Лиственное 3,2 м",3.2f,1.21f,true),
            new("Park4K_LeafyRound","4K · Округлая крона",4.2f,2.22f,true),
            new("Park4K_ShrubWide","4K · Куст широкий",.74f,1.07f,false),
            new("Park4K_ShrubTall","4K · Куст высокий",1.44f,.88f,false),
            new("Park4K_ShrubLow","4K · Куст низкий",.45f,.51f,false),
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
