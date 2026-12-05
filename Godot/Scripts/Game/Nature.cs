using Godot;
using System;
using System.Collections.Generic;

namespace BauSandbox;

/// <summary>
/// Zerstörbarer Baum: steht fest, bis er umgeschoben, mit dem Löffel umgedrückt oder untergraben wird.
/// Dann kippt er als Physikkörper um (Wurzelteller reißt aus) und lässt sich wegschieben.
/// </summary>
public partial class NatureTree : Node3D
{
    public static readonly List<NatureTree> All = new();
    public static int Felled;

    float height, trunkR, size, damage, checkT, baseGround;
    bool conifer, down, landed;
    Vector3 pushDir;
    StaticBody3D standBody;
    Node3D visual;
    RigidBody3D log;
    static PhysicsShapeQueryParameters3D q;
    static ulong lastToast;

    public bool IsDown => down;

    public static NatureTree Create(Node3D parent, Vector3 basePos, float s, bool conifer, int seed)
    {
        var t = new NatureTree { Name = "Baum", size = s, conifer = conifer };
        parent.AddChild(t);
        t.Position = basePos;
        t.visual = new Node3D { Name = "Gestalt" };
        t.AddChild(t.visual);
        var tk = new TreeKit(seed);
        t.height = conifer ? tk.Conifer(Vector3.Zero, s) : tk.Deciduous(Vector3.Zero, s);
        tk.Build(t.visual);
        t.trunkR = (conifer ? 0.3f : 0.28f) * s;
        t.standBody = new StaticBody3D { Name = "Stamm", CollisionLayer = Layers.Building, CollisionMask = 0 };
        t.standBody.AddChild(new CollisionShape3D { Shape = new CylinderShape3D { Radius = t.trunkR * 1.15f, Height = 6f }, Position = new Vector3(0, 3f, 0) });
        t.AddChild(t.standBody);
        t.baseGround = basePos.Y + 0.1f;
        t.checkT = U.Rand(0, 0.2f);
        All.Add(t);
        return t;
    }

    public override void _ExitTree() { All.Remove(this); }

    /// <summary>Löffel/Schaufel trifft Bäume (aus SoilTool).</summary>
    public static void ToolHit(Vector3 p, float r, Vector3 vel, float dt)
    {
        float sp = vel.Length();
        if (sp < 0.15f) return;
        foreach (var t in All)
        {
            if (t.down) continue;
            var b = t.GlobalPosition;
            float dx = p.X - b.X, dz = p.Z - b.Z;
            float rr = r + t.trunkR;
            if (dx * dx + dz * dz > rr * rr) continue;
            if (p.Y < b.Y - 0.6f || p.Y > b.Y + t.height * 0.8f) continue;
            // höher am Stamm = größerer Hebel
            float lever = 0.6f + U.Clamp01((p.Y - b.Y) / 3f) * 1.2f;
            t.damage += dt * (0.8f + sp * 1.6f) * lever;
            var dir = new Vector3(vel.X, 0, vel.Z);
            if (dir.LengthSquared() < 1e-4f) dir = new Vector3(-dx, 0, -dz);
            t.pushDir = dir.Normalized();
            if (t.damage > t.Strength) t.Fall(t.pushDir, false);
        }
    }

    float Strength => 1.6f + size * size * 2.4f;

    public override void _PhysicsProcess(double delta)
    {
        float dt = (float)delta;
        if (down) { if (!landed) CheckLanded(); return; }
        checkT -= dt;
        if (checkT > 0) return;
        float step = 0.15f;
        checkT = step;
        var T = SoilTerrain.I;
        var w = World.I;
        if (T == null || w == null) return;
        var b = GlobalPosition;
        // 1) untergraben: Boden unter dem Wurzelteller weg
        float g = T.Height(b.X, b.Z);
        float lowest = g; Vector3 lowDir = Vector3.Zero; float ringSum = 0;
        for (int i = 0; i < 6; i++)
        {
            float a = i * MathF.Tau / 6f;
            var d = new Vector3(MathF.Cos(a), 0, MathF.Sin(a));
            float hh = T.Height(b.X + d.X * 1.0f, b.Z + d.Z * 1.0f);
            ringSum += hh;
            if (hh < lowest) { lowest = hh; lowDir = d; }
        }
        float ring = ringSum / 6f;
        if (baseGround - g > 0.45f || baseGround - ring > 0.55f || (baseGround - lowest > 0.9f && lowDir != Vector3.Zero))
        {
            Fall(lowDir == Vector3.Zero ? new Vector3(1, 0, 0) : lowDir, true);
            return;
        }
        // 2) Maschinen drücken gegen den Stamm
        bool near = false;
        foreach (var v in w.vehicles)
            if (v != null && v.GlobalPosition.DistanceSquaredTo(b) < 15f * 15f) { near = true; break; }
        if (!near) { damage = MathF.Max(0, damage - step * 0.2f); return; }
        q ??= new PhysicsShapeQueryParameters3D { Shape = new CylinderShape3D(), CollisionMask = Layers.Vehicle | Layers.Tool };
        var cyl = (CylinderShape3D)q.Shape;
        cyl.Radius = trunkR + 0.3f; cyl.Height = 3.2f;
        q.Transform = new Transform3D(Basis.Identity, b + Vector3.Up * 1.7f);
        var hits = GetWorld3D().DirectSpaceState.IntersectShape(q, 8);
        bool pushed = false;
        foreach (var h in hits)
        {
            var veh = FindVehicle(h["collider"].AsGodotObject() as Node);
            if (veh == null) continue;
            pushed = true;
            var away = b - veh.GlobalPosition; away.Y = 0;
            if (away.LengthSquared() > 1e-4f) pushDir = away.Normalized();
            float shove = 0.6f + veh.engineLoad * 1.6f + veh.LinearVelocity.Length() * 0.8f;
            damage += step * shove;
        }
        if (!pushed) damage = MathF.Max(0, damage - step * 0.2f);
        if (damage > Strength) Fall(pushDir == Vector3.Zero ? new Vector3(0, 0, 1) : pushDir, false);
    }

    static VehicleBase FindVehicle(Node n)
    {
        while (n != null) { if (n is VehicleBase v) return v; n = n.GetParent(); }
        return null;
    }

    void Fall(Vector3 dir, bool undermined)
    {
        if (down) return;
        down = true;
        Felled++;
        var T = SoilTerrain.I;
        var b = GlobalPosition;
        // Wurzelteller reißt aus: Loch auf der Druckseite, Erde rieselt
        if (T != null && !undermined)
        {
            float g = T.Height(b.X, b.Z);
            var r = T.CutSegment(b - dir * 0.5f, b + dir * 0.2f, g - 0.35f * size, 0.55f + 0.2f * size, 1.2f);
            if (r.vol > 0) T.Deposit(b.X - dir.X * 1.1f, b.Z - dir.Z * 1.1f, r.vol, SoilMat.Soil, 0.55f);
        }
        standBody.QueueFree();
        standBody = null;
        // umfallender Stamm als Physikkörper
        log = new RigidBody3D
        {
            Name = "Baumstamm",
            CollisionLayer = Layers.Debris,
            CollisionMask = Layers.Terrain | Layers.Vehicle | Layers.Building | Layers.Debris | Layers.Tool | Layers.Element,
            Mass = (conifer ? 700f : 550f) * size * size,
            LinearDamp = 0.15f, AngularDamp = 0.6f,
            CenterOfMassMode = RigidBody3D.CenterOfMassModeEnum.Custom,
            CenterOfMass = new Vector3(0, height * 0.4f, 0),
            PhysicsMaterialOverride = new PhysicsMaterial { Friction = 0.9f, Bounce = 0.05f },
        };
        log.AddChild(new CollisionShape3D { Shape = new CylinderShape3D { Radius = trunkR, Height = height * 0.92f }, Position = new Vector3(0, height * 0.47f, 0) });
        float cr = (conifer ? 1.1f : 1.7f) * size;
        log.AddChild(new CollisionShape3D { Shape = new SphereShape3D { Radius = cr }, Position = new Vector3(0, height * (conifer ? 0.55f : 0.72f), 0) });
        GetParent().AddChild(log);
        log.GlobalTransform = GlobalTransform;
        RemoveChild(visual);
        log.AddChild(visual);
        visual.Position = Vector3.Zero;
        var axis = Vector3.Up.Cross(dir).Normalized();
        log.AngularVelocity = axis * 0.45f;
        log.ApplyImpulse(dir * log.Mass * 0.6f, Vector3.Up * height * 0.8f);
        SoundFX.I?.Play("crash", b + Vector3.Up * 2f, 0.7f, 0.2f);
        SoilFX.I?.Dust(b, 3, SoilFX.DustColor(SoilMat.Soil), 1.1f);
        if (Time.GetTicksMsec() - lastToast > 8000) { lastToast = Time.GetTicksMsec(); Hud.Toast(undermined ? "Baum untergraben – er kippt um!" : "Baum fällt!"); }
    }

    void CheckLanded()
    {
        if (log == null || !IsInstanceValid(log)) { landed = true; return; }
        var up = log.GlobalBasis.Y;
        if (up.Y < 0.45f)
        {
            landed = true;
            var top = log.GlobalPosition + up * height * 0.7f;
            SoundFX.I?.Play("thud", top, 1f, 0.1f);
            SoilFX.I?.Dust(top, 4, new Color(0.45f, 0.42f, 0.33f), 1.4f);
        }
    }
}

/// <summary>Findling: schwerer Stein, der sich mit Radlader oder Bagger schieben lässt.</summary>
public partial class Boulder : RigidBody3D
{
    public static Boulder Create(Node3D parent, Vector3 pos, float r, int seed)
    {
        var mesh = SoilFX.RockMesh(seed, 0.35f);
        var b = new Boulder
        {
            Name = "Findling",
            CollisionLayer = Layers.Debris,
            CollisionMask = Layers.Terrain | Layers.Vehicle | Layers.Building | Layers.Debris | Layers.Tool | Layers.Element,
            PhysicsMaterialOverride = new PhysicsMaterial { Friction = 0.95f, Bounce = 0.02f },
            AngularDamp = 1.2f, LinearDamp = 0.2f,
        };
        var sc = new Vector3(r * 2f, r * 1.4f, r * 1.8f);
        b.AddChild(new MeshInstance3D { Mesh = mesh, Scale = sc, MaterialOverride = Mats.Get("rubble_chunk") });
        // konvexe Hülle aus dem Felsnetz (Skalierung in die Punkte eingerechnet)
        var pts = new List<Vector3>();
        var arr = mesh.SurfaceGetArrays(0);
        foreach (var v in arr[(int)Mesh.ArrayType.Vertex].AsVector3Array()) pts.Add(v * sc * 0.96f);
        b.AddChild(new CollisionShape3D { Shape = new ConvexPolygonShape3D { Points = pts.ToArray() } });
        float vol = 4f / 3f * MathF.PI * sc.X * sc.Y * sc.Z / 8f * 0.75f;
        b.Mass = vol * 2600f;
        parent.AddChild(b);
        b.GlobalPosition = pos + Vector3.Up * sc.Y * 0.32f;
        b.Rotation = new Vector3(0, seed * 1.7f, 0);
        return b;
    }
}
