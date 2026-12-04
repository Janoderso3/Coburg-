using Godot;
using System;
using System.Collections.Generic;

namespace BauSandbox;

/// <summary>Karte: Geländeerzeugung, Kulisse, Standorte der Maschinen und Anlagen.</summary>
public class MapDef
{
    public string id, title, desc;
    public Func<float, float, SoilGen> gen;
    public Action<World> scenery;
    /// <summary>Maschine → (x, z, Gierwinkel in Grad). Alle Maschinen stehen auf jeder Karte.</summary>
    public Dictionary<string, Vector3> spawns = new();
    public Vector2 crane, concretePlant, asphaltPlant;
    public Rect2 yard;
    public Rect2? dep;
    public Vector3 menuCam = new(78, 30, 0);   // Radius, Höhe, Startwinkel

    public static readonly List<MapDef> All = new()
    {
        new MapDef
        {
            id = "baustelle", title = "Baustelle", desc = "Wohngebiet am Ortsrand: Aushub, Erdhaufen, Deponie, Betonwerk, alte Häuser zum Abreißen und Fertighaus-Bau mit dem Kran.",
            gen = World.GenBaustelle, scenery = w => w.SceneryBaustelle(),
            crane = Layout.Crane, concretePlant = Layout.Plant, asphaltPlant = new Vector2(-38.5f, 52f), yard = Layout.Yard, dep = Layout.Dep,
            spawns = new()
            {
                ["Bagger"] = new(8, 16, 40), ["Radlader"] = new(16, 0, 180), ["Raupe"] = new(-18, -12, -100), ["Kipper"] = new(4, 31, -130),
                ["Mischer"] = new(-36, Layout.RoadZ, 90), ["Birne"] = new(8, -26, 90), ["Hammer"] = new(-2, 52, 90), ["Fräse"] = new(12, 54, 90),
                ["Fertiger"] = new(28, 53, 90), ["Walze"] = new(-16, 53, 90), ["Kipper2"] = new(32, 6, 0), ["Sprinter"] = new(57, Layout.RoadZ + 1.2f, -90),
            },
        },
        new MapDef
        {
            id = "autobahn", title = "Autobahn-Baustelle", desc = "Grundhafte Erneuerung einer Richtungsfahrbahn: alte Decke abfräsen oder aufbrechen, Schlaglöcher flicken, neuen Asphalt einbauen und walzen – der Verkehr läuft daneben weiter.",
            gen = World.GenAutobahn, scenery = w => w.SceneryAutobahn(),
            crane = new Vector2(34, 50), concretePlant = new Vector2(-24, 52), asphaltPlant = new Vector2(-44, 51.5f), yard = new Rect2(40, 28, 16, 11), dep = World.DepAutobahn,
            menuCam = new(70, 26, 2.2f),
            spawns = new()
            {
                ["Fräse"] = new(-40, 9, 90), ["Kipper"] = new(-30, 9.5f, 90), ["Kipper2"] = new(-8, 30, 90), ["Fertiger"] = new(26, 9, -90),
                ["Walze"] = new(40, 9, -90), ["Hammer"] = new(6, 31, 180), ["Bagger"] = new(16, 31, 180), ["Radlader"] = new(-16, 31, 180),
                ["Raupe"] = new(26, 31, 180), ["Mischer"] = new(-24, 42, 90), ["Birne"] = new(0, 47, 90), ["Sprinter"] = new(-58, 18.2f, 90),
            },
        },
        new MapDef
        {
            id = "natur", title = "Natur-Sandbox", desc = "Hügel, Wald, Teich und Feldweg – keine Vorgaben. Graben, schieben, Wege bauen, asphaltieren: mach, was du willst.",
            gen = World.GenNatur, scenery = w => w.SceneryNatur(),
            crane = new Vector2(-40, 28), concretePlant = new Vector2(-22, 54), asphaltPlant = new Vector2(-44, 51), yard = new Rect2(-34, 16, 14, 10), dep = null,
            menuCam = new(74, 30, 4.0f),
            spawns = new()
            {
                ["Bagger"] = new(10, 30, 180), ["Hammer"] = new(18, 30, 180), ["Radlader"] = new(26, 30, 180), ["Raupe"] = new(34, 30, 180),
                ["Kipper"] = new(-6, 46, 90), ["Kipper2"] = new(4, 52, 90), ["Mischer"] = new(-10, 58, 90), ["Fräse"] = new(18, 46, 90),
                ["Fertiger"] = new(30, 46, 90), ["Walze"] = new(40, 52, 90), ["Birne"] = new(-4, 30, 180), ["Sprinter"] = new(57, 41.5f, -90),
            },
        },
    };

    public static MapDef Get(string id) => All.Find(m => m.id == id) ?? All[0];
}
