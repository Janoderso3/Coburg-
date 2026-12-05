using Godot;
using System;
using System.Collections.Generic;

namespace BauSandbox;

/// <summary>Spielstand (Sterne, Bestzeiten, Optionen) in user://spielstand.cfg.</summary>
public static class Save
{
    static ConfigFile cfg;
    const string Path = "user://spielstand.cfg";
    static ConfigFile C { get { if (cfg == null) { cfg = new ConfigFile(); cfg.Load(Path); } return cfg; } }
    public static int GetInt(string k, int d = 0) => (int)C.GetValue("spiel", k, d);
    public static float GetFloat(string k, float d = 0) => (float)C.GetValue("spiel", k, d);
    public static void Set(string k, Variant v) { C.SetValue("spiel", k, v); }
    public static void Flush() => C.Save(Path);
}

/// <summary>Laufender Missionszustand.</summary>
public class MissionRun
{
    public Mission m;
    public float time, progress;
    public string status = "";
    public bool done, failed;
    public int stars, penalties;
    public readonly List<string> penaltyNotes = new();
    public float startDisposedSoil, startDisposedRubble;
    public ConstructionSite site;
    public Node3D marker;
    public void Penalty(string why) { penalties++; penaltyNotes.Add(why); Hud.Toast("Abzug: " + why, ToastKind.Warn); }
}

public class Mission
{
    public string id, title, brief, tip;
    public string map = "baustelle";
    public string[] vehicles;
    public bool house, garage, sandbox;
    public float threeStar, twoStar; // Sekunden
    public Action<World, MissionRun> setup, check;

    public int BestStars => Save.GetInt("stars_" + id);
    public float BestTime => Save.GetFloat("time_" + id);

    static Vector3 C(Rect2 r) { var c = r.GetCenter(); return new Vector3(c.X, 0, c.Y); }
    static Vector3 PlotPos => new(Layout.Plot.X, 0, Layout.Plot.Y);

    static void PrepareGaragePlot(World w, MissionRun r)
    {
        var p = PlotPos;
        var st = w.soil.StatsRect(p, 2.2f, 3.7f, 0);
        w.soil.LevelRect(p, 2.3f, 3.8f, 0, st.mean, 3);
        r.site = new ConstructionSite(w.buildings, "garage", p, 0);
    }

    public static readonly List<Mission> All = new()
    {
        new Mission
        {
            id = "m1", title = "1  Erster Aushub", vehicles = new[] { "Bagger" },
            brief = "Hebe in der markierten Fläche 8 m³ Boden aus und setze ihn daneben ab.",
            tip = "Löffel offen ansetzen, Stiel heranziehen und dabei einkippen. Vor dem Schwenken den Löffel aufrecht halten.",
            threeStar = 180, twoStar = 360,
            setup = (w, r) => { r.marker = w.Marker(Layout.DigZone, "Aushubflaeche"); },
            check = (w, r) =>
            {
                var z = Layout.DigZone;
                float v = w.soil.ExcavatedRect(C(z), z.Size.X / 2, z.Size.Y / 2, 0, 3f);
                r.progress = v / 8f; r.status = $"Aushub {U.Fmt(v)} / 8 m³";
                r.done = v >= 8f;
            },
        },
        new Mission
        {
            id = "m2", title = "2  Lkw beladen", vehicles = new[] { "Bagger", "Kipper" },
            brief = "Belade den Kipper mit 9 m³ Erde vom Erdhaufen. Nichts daneben schütten!",
            tip = "Mit dem Kipper neben den Bagger fahren, mit F aussteigen, zum Bagger laufen und mit E einsteigen. Löffel über der Mulde ausleeren.",
            threeStar = 240, twoStar = 420,
            setup = (w, r) => { },
            check = (w, r) =>
            {
                float c = w.truck.cargo;
                r.progress = c / 9f; r.status = $"Ladung {U.Fmt(c)} / 9 m³";
                r.done = c >= 9f;
            },
        },
        new Mission
        {
            id = "m3", title = "3  Ab zur Deponie", vehicles = new[] { "Radlader", "Kipper", "Bagger" },
            brief = "Fahre 20 m³ vom Erdhaufen zur Deponie (Mulde hinten rechts) und kippe dort ab.",
            tip = "Mit dem Radlader in den Haufen fahren, ankippen, anheben und über der Kippermulde auskippen. In der Deponie die Mulde heben.",
            threeStar = 600, twoStar = 900,
            setup = (w, r) => { r.startDisposedSoil = w.Disposed(SoilMat.Soil); },
            check = (w, r) =>
            {
                float d = w.Disposed(SoilMat.Soil) - r.startDisposedSoil;
                r.progress = d / 20f; r.status = $"Abgefahren {U.Fmt(d)} / 20 m³";
                r.done = d >= 20f;
            },
        },
        new Mission
        {
            id = "m4", title = "4  Planum herstellen", vehicles = new[] { "Raupe" },
            brief = "Ebne den Bauplatz für die Fertiggarage ein: Höhenabweichung höchstens ±15 cm.",
            tip = "Schild nur wenig absenken, langsam schieben, überschüssige Erde seitlich wegdrücken. Rückwärts mit Schild glätten.",
            threeStar = 180, twoStar = 360,
            setup = (w, r) => { r.site = new ConstructionSite(w.buildings, "garage", PlotPos, 0); },
            check = (w, r) =>
            {
                r.progress = U.Clamp01(1f - (r.site.dev - 0.15f) / 1.2f);
                r.status = $"Abweichung ±{U.Fmt(r.site.dev, 2)} m";
                r.done = r.site.stage != "planum";
            },
        },
        new Mission
        {
            id = "m5", title = "5  Bodenplatte betonieren", vehicles = new[] { "Mischer" },
            brief = "Betoniere die Bodenplatte der Garage. Der Bauplatz ist schon eingeebnet und eingeschalt.",
            tip = "Rückwärts mit dem Heck an die Schalung fahren, Schurre über die Platte schwenken und Beton ablassen.",
            threeStar = 150, twoStar = 300,
            setup = PrepareGaragePlot,
            check = (w, r) =>
            {
                r.progress = r.site.stage == "beton" ? r.site.poured / r.site.need : r.site.stage == "planum" ? 0 : 1f;
                r.status = $"Beton {U.Fmt(r.site.poured)} / {U.Fmt(r.site.need)} m³";
                r.done = r.site.stage != "planum" && r.site.stage != "beton";
            },
        },
        new Mission
        {
            id = "m6", title = "6  Fertiggarage montieren", vehicles = new[] { "Kran" },
            brief = "Hebe die Fertigteile vom Lagerplatz mit dem Turmdrehkran in die grünen Positionen.",
            tip = "Sanft anfahren und abbremsen, sonst pendelt die Last. Teil knapp über der Bodenplatte zur Ruhe kommen lassen, dann absenken.",
            threeStar = 480, twoStar = 840,
            setup = (w, r) => { PrepareGaragePlot(w, r); r.site.poured = r.site.need; r.site.cureTime = 3f; },
            check = (w, r) =>
            {
                var s = r.site;
                r.progress = s.stage == "montage" ? s.placed.Count / (float)s.defs.Count : s.stage == "fertig" ? 1 : 0;
                r.status = s.stage == "montage" ? $"Montiert {s.placed.Count} / {s.defs.Count}" : s.stage == "haerten" ? $"Beton härtet ({Mathf.CeilToInt(s.cure)} s)" : s.stage == "fertig" ? "fertig" : s.Status().detail;
                if (s.lostElements > r.penalties) r.Penalty("Fertigteil zerbrochen");
                r.done = s.stage == "fertig";
            },
        },
        new Mission
        {
            id = "m7", title = "7  Abriss Ziegelgarage", vehicles = new[] { "Bagger", "Radlader", "Kipper" },
            brief = "Reiße die alte Garage ab und fahre mindestens 12 m³ Bauschutt zur Deponie.",
            tip = "Von oben nach unten abtragen: erst die Decke, dann die Wände. Schutt mit Bagger oder Radlader auf den Kipper laden.",
            garage = true, threeStar = 600, twoStar = 1000,
            setup = (w, r) => { r.startDisposedRubble = w.Disposed(SoilMat.Rubble); },
            check = (w, r) =>
            {
                var b = w.oldGarage;
                float down = 1f - b.alive / (float)b.total;
                float d = w.Disposed(SoilMat.Rubble) - r.startDisposedRubble;
                r.progress = MathF.Min(1f, down) * 0.5f + U.Clamp01(d / 12f) * 0.5f;
                r.status = $"Abgerissen {Mathf.RoundToInt(down * 100)} % · Schutt {U.Fmt(d)} / 12 m³";
                r.done = b.demolished && d >= 12f;
            },
        },
        new Mission
        {
            id = "m8", title = "8  Abrissbirne", vehicles = new[] { "Birne" },
            brief = "Bringe das alte Fachwerkhaus mit der Abrissbirne zum Einsturz.",
            tip = "Oberwagen hin und her drehen, um die Birne aufzuschaukeln. Erst das Obergeschoss, dann tragende Wände treffen.",
            house = true, threeStar = 300, twoStar = 600,
            setup = (w, r) => { },
            check = (w, r) =>
            {
                var b = w.oldHouse;
                float down = 1f - b.alive / (float)b.total;
                r.progress = U.Clamp01(down / 0.96f);
                r.status = $"Abgerissen {Mathf.RoundToInt(down * 100)} %";
                r.done = b.demolished;
            },
        },
        new Mission
        {
            id = "m9", title = "9  Baugrube", vehicles = new[] { "Bagger", "Kipper", "Radlader" },
            brief = "Hebe eine Baugrube aus: Fläche 8 × 8 m, 1,2 m tief (mindestens 70 m³). Abraum zur Deponie.",
            tip = "Steile Wände brechen nach einiger Zeit ab! Schräg abböschen und nicht zu nah an die Kante fahren.",
            threeStar = 1200, twoStar = 1800,
            setup = (w, r) => { r.marker = w.Marker(Layout.PitZone, "Baugrube"); },
            check = (w, r) =>
            {
                var z = Layout.PitZone;
                float v = w.soil.ExcavatedRect(C(z), z.Size.X / 2, z.Size.Y / 2, 0, 1.3f);
                r.progress = v / 70f; r.status = $"Aushub {U.Fmt(v)} / 70 m³";
                r.done = v >= 70f;
            },
        },
        new Mission
        {
            id = "m10", title = "10  Einfamilienhaus", vehicles = new[] { "Raupe", "Bagger", "Mischer", "Kran", "Kipper" },
            brief = "Baue ein komplettes Fertighaus: Planum, zwei Ladungen Beton für die Bodenplatte, 10 Fertigteile montieren.",
            tip = "Der Fahrmischer fasst 9 m³ – für 14 m³ musst du einmal zum Betonwerk (oben links) nachladen.",
            threeStar = 1800, twoStar = 2700,
            setup = (w, r) => { r.site = new ConstructionSite(w.buildings, "house", PlotPos, 0); },
            check = (w, r) =>
            {
                var s = r.site;
                var st = s.Status();
                float stageP = s.stage == "planum" ? 0 : s.stage == "beton" ? 0.2f : s.stage == "haerten" ? 0.4f : s.stage == "montage" ? 0.45f + 0.55f * s.placed.Count / s.defs.Count : 1f;
                r.progress = stageP; r.status = st.title + " – " + st.detail;
                if (s.lostElements > r.penalties) r.Penalty("Fertigteil zerbrochen");
                r.done = s.stage == "fertig";
            },
        },
        // ---------------- Autobahn ----------------
        new Mission
        {
            id = "a1", map = "autobahn", title = "1  Decke abfräsen", vehicles = new[] { "Fräse", "Kipper" },
            brief = "Fräse auf der gesperrten Fahrbahn mindestens 120 m² der alten Asphaltdecke ab. Das Fräsgut läuft über das Förderband auf den Kipper.",
            tip = "Walze absenken (I/K), langsam fahren. Kipper vor die Fräse stellen und das Band (J/L) über die Mulde schwenken. Ist der Kipper voll, zur Deponie fahren.",
            threeStar = 600, twoStar = 1000,
            setup = (w, r) => { r.marker = w.Marker(World.AbZone, "Arbeitsbereich"); },
            check = (w, r) =>
            {
                var z = World.AbZone;
                float a = w.soil.MilledArea(C(z), z.Size.X / 2, z.Size.Y / 2);
                r.progress = a / 120f; r.status = $"Gefräst {U.Fmt(a, 0)} / 120 m² · Kipper {U.Fmt(w.truck.cargo)} m³";
                r.done = a >= 120f;
            },
        },
        new Mission
        {
            id = "a2", map = "autobahn", title = "2  Schlaglöcher flicken", vehicles = new[] { "Sprinter" },
            brief = "Flicke die vier markierten Schlaglöcher: Kaltasphalt einfüllen und mit der Rüttelplatte verdichten.",
            tip = "Am Heck des Sprinters mit E Werkzeug holen. Kaltasphalt mit Linksklick ins Loch schütten – etwas überfüllen, beim Verdichten sackt er ein. Dann mit der Rüttelplatte darüber, bis alles fest ist. Q legt das Werkzeug ab.",
            threeStar = 420, twoStar = 720,
            setup = (w, r) =>
            {
                var root = new Node3D { Name = "Schlagloecher" };
                w.AddChild(root);
                foreach (var h in World.AbHoles) w.Marker(new Rect2(h.X - 1.1f, h.Y - 1.1f, 2.2f, 2.2f), "Loch", 0.06f).Reparent(root);
                r.marker = root;
            },
            check = (w, r) =>
            {
                int ok = 0;
                foreach (var h in World.AbHoles)
                {
                    float d = w.soil.HoleDepth(new Vector3(h.X, 0, h.Y), h.Z, out bool hot);
                    if (d < 0.025f && !hot) ok++;
                }
                r.progress = ok / 4f; r.status = $"Geflickt {ok} / 4";
                r.done = ok >= 4;
            },
        },
        new Mission
        {
            id = "a3", map = "autobahn", title = "3  Neue Deckschicht", vehicles = new[] { "Fertiger", "Kipper", "Walze" },
            brief = "Baue mindestens 100 m² neuen Asphalt ein und walze ihn: Mischgut an der Mischanlage holen, in den Fertiger kippen, einbauen, verdichten.",
            tip = "Kipper unter das Verladesilo der Mischanlage stellen und warten. Rückwärts an den Kübel des Fertigers, Mulde heben. Fertiger: E schaltet Einbau, I/K Bohlendicke. Danach mit der Walze (Vibration E) darüberfahren.",
            threeStar = 900, twoStar = 1500,
            setup = (w, r) => { r.marker = w.Marker(World.AbZone, "Arbeitsbereich"); },
            check = (w, r) =>
            {
                var z = World.AbZone;
                w.soil.PaveStats(C(z), z.Size.X / 2, z.Size.Y / 2, out _, out _, out float fresh, out _);
                float a = fresh * SoilTerrain.Area;
                r.progress = a / 100f; r.status = $"Neue Decke verdichtet {U.Fmt(a, 0)} / 100 m² · Fertiger-Kübel {U.Fmt(w.paver.hopper)} m³";
                r.done = a >= 100f;
            },
        },
        new Mission
        {
            id = "free_ab", map = "autobahn", title = "Freies Spiel", vehicles = new[] { "Sprinter" },
            brief = "Gesperrte Autobahn-Fahrbahn mit allen Maschinen: fräsen, aufbrechen, flicken, neu asphaltieren. Keine Zeitwertung.",
            tip = "Zu Fuß: E Werkzeug/Einsteigen, F Aussteigen, C Ego-/Schulterkamera.",
            sandbox = true,
            setup = (w, r) => { },
            check = (w, r) =>
            {
                var z = World.AbZone;
                float m = w.soil.MilledArea(C(z), z.Size.X / 2, z.Size.Y / 2);
                w.soil.PaveStats(C(z), z.Size.X / 2, z.Size.Y / 2, out _, out float broken, out float fresh, out _);
                r.status = $"Gefräst {U.Fmt(m, 0)} m² · Aufgebrochen {U.Fmt(broken * SoilTerrain.Area, 0)} m² · Neue Decke {U.Fmt(fresh * SoilTerrain.Area, 0)} m²";
            },
        },
        new Mission
        {
            id = "free_natur", map = "natur", title = "Freies Spiel", vehicles = new[] { "Bagger", "Radlader" },
            brief = "Natur pur: Hügel, Wald, Fluss, Bach und Teich – nur Bagger und Radlader. Alles lässt sich kaputt machen: Bäume umschieben, Findlinge rollen, Ufer abgraben.",
            tip = "Bäume fallen, wenn man sie lange genug schiebt, mit dem Löffel umdrückt oder untergräbt. Tab = Maschine wechseln.",
            sandbox = true,
            setup = (w, r) => { },
            check = (w, r) => { r.status = $"Bäume umgelegt: {NatureTree.Felled} · Erde gelöst: {U.Fmt(w.soil.movedVolume, 0)} m³"; },
        },
        new Mission
        {
            id = "free", title = "Freies Spiel", vehicles = new[] { "Sprinter" },
            brief = "Alle Maschinen, ein Bauplatz für ein Einfamilienhaus, Altbau und Garage zum Abreißen. Keine Zeitwertung.",
            tip = "Zu Fuß: E Werkzeug/Einsteigen, F Aussteigen, C Ego-/Schulterkamera.",
            house = true, garage = true, sandbox = true,
            setup = (w, r) => { r.site = new ConstructionSite(w.buildings, "house", PlotPos, 0); },
            check = (w, r) =>
            {
                var s = r.site;
                if (s != null && s.stage != "fertig") { var st = s.Status(); r.status = st.title + " – " + st.detail; r.progress = st.prog; }
                else r.status = $"Gebaut: {w.buildings.builtCount} · Abgerissen: {w.buildings.demolishedCount} · Deponie: {U.Fmt(w.soil.TotalDisposed(SoilMat.Soil, SoilMat.Rubble, SoilMat.Gravel, SoilMat.Concrete))} m³";
            },
        },
    };

    public bool Unlocked
    {
        get
        {
            if (sandbox || Save.GetInt("unlock_all") == 1) return true;
            var prev = Previous;
            return prev == null || prev.BestStars > 0;
        }
    }

    /// <summary>Vorige Mission derselben Karte (ohne freies Spiel).</summary>
    public Mission Previous { get { Mission p = null; foreach (var m in All) { if (m == this) return p; if (m.map == map && !m.sandbox) p = m; } return null; } }
    public Mission Next { get { bool found = false; foreach (var m in All) { if (found && m.map == map && !m.sandbox) return m; if (m == this) found = true; } return null; } }
    public static Mission Free(string map) => All.Find(m => m.sandbox && m.map == map) ?? All.Find(m => m.sandbox);

    public int Stars(MissionRun r)
    {
        int s = r.time <= threeStar ? 3 : r.time <= twoStar ? 2 : 1;
        return Math.Max(1, s - r.penalties);
    }

    public void SaveResult(MissionRun r)
    {
        if (r.stars > BestStars) Save.Set("stars_" + id, r.stars);
        if (BestTime <= 0 || r.time < BestTime) Save.Set("time_" + id, r.time);
        Save.Flush();
    }
}
