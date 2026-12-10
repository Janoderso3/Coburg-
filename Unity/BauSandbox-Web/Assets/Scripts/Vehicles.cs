// Baufahrzeuge (Port von vehicles.js): Fahrdynamik, Bodenkontakt, Hydraulik, Löffel/Schaufel, Mulde.
// Gerechnet wird im Browser-Raum (pos, yaw, Ankerpunkte); Transforms werden mit Th.SetPos/SetRot gesetzt.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using UnityEngine;

namespace Bau
{
    // Werkzeug mit Schneidkante (Tieflöffel / Ladeschaufel)
    public class Bucket
    {
        public readonly Vehicle v;
        public readonly Transform group;
        public readonly float cap, width, power, dig;
        public readonly Vector3 tipL, heelL, openL, tipDirL;
        public float hardness, load, cutRate, resist, spillAcc, spillT, clodAcc, lastDepth;
        public int mat = MAT.SOIL;
        public Vector3 tip, heel, vel, openN, tipDir, side;
        public bool hard, blocked;
        Vector3 prevTip; bool hasPrev;
        // Inhalt (Erdhaufen im Löffel)
        readonly Transform content; readonly Material contentMat;
        public readonly Vector3 contentPos, contentR;
        public Vector3 contentScale = Vector3.one;
        public bool contentVisible;
        public readonly BucketFx fx;
        public readonly PourStream stream;
        readonly ToolInfo tool = new ToolInfo();
        static float hardToastT = -99, rockToastT = -99;

        public Bucket(Vehicle vehicle, Transform group, float cap, float width, Vector3 tip, Vector3 heel, Vector3 open, Vector3 tipDir, float power,
            Vector3 contentPos, Vector3 contentR, float chunkR = 0.1f, float dig = 0)
        {
            v = vehicle;
            this.group = group;
            this.cap = cap; this.width = width;
            tipL = tip; heelL = heel; openL = open; tipDirL = tipDir;
            this.power = power;
            this.dig = dig > 0 ? dig : power >= 100 ? 1 : 0.75f; // Reißkraft (Bagger 1, Radlader-Schaufel 0,75)
            this.contentPos = contentPos; this.contentR = contentR;
            contentMat = Mats.Loose(0x5a4030);
            contentMat.SetFloat("_RecvShadow", 0);
            content = Mats.Obj("Inhalt", Geo.Sphere(1, 10, 7).ToMesh("Inhalt"), contentMat, group, true, false).transform;
            content.SetPos(contentPos);
            content.gameObject.SetActive(false);
            // sichtbare Brocken: rollen beim Graben hinein und liegen als Haufen im Löffel
            fx = new BucketFx(this, chunkR);
            stream = new PourStream(vehicle);
        }

        public void ComputePoints(float dt)
        {
            tip = Vehicle.WP(group, tipL);
            heel = Vehicle.WP(group, heelL);
            openN = Vehicle.WD(group, openL);
            tipDir = Vehicle.WD(group, tipDirL);
            side = Vehicle.WD(group, Vector3.right);
            vel = hasPrev && dt > 0 ? (tip - prevTip) / dt : Vector3.zero;
            hasPrev = true;
            prevTip = tip;
        }

        // Löffel trifft auf intakte Asphaltdecke: kommt nicht hinein
        void HardHit(float depth)
        {
            hard = true;
            resist = Mathf.Max(resist, 0.9f);
            if (depth > 0.03f && Time.time - hardToastT > 9)
            {
                hardToastT = Time.time;
                BauUI.Toast("Asphaltdecke ist zu hart für den Löffel – erst mit dem Hammer aufbrechen oder abfräsen.", "warn");
                Fx.Shot("clank", 0.8f, 0.3f);
            }
        }

        // Zähne kratzen über Fels: Klirren, Staub, Hinweis
        void RockHit(float depth)
        {
            if (U.Rand() < 0.25f) Fx.Shot("clank", 0.5f, 0.12f);
            if (U.Rand() < 0.2f) Game.I.effects.Dust(tip.x, tip.y + 0.1f, tip.z, 1, 0xb4b2aa, 0.5f);
            if (depth > 0.05f && Time.time - rockToastT > 12)
            {
                rockToastT = Time.time;
                BauUI.Toast("Fels! Der Löffel kommt nur Stück für Stück voran – ausgebrochenes Gestein ist Schotter.", "warn");
            }
        }

        // Prüft, ob die Bewegung blockiert ist: voller Löffel kann nicht tiefer, max. Eindringtiefe
        public bool WouldBlock()
        {
            var T = Game.I.terrain;
            float depth = T.Height(tip.x, tip.z) - tip.y;
            float prev = lastDepth;
            if (depth <= prev + 0.004f) return false;
            if (hard && depth > 0.03f) return true;
            // Fels: die Zähne dringen kaum ein, der Löffel kratzt an der Oberfläche entlang
            if (hardness >= 3 && depth > prev + 0.0015f && depth > 0.08f) return true;
            if (load >= cap * 1.1f && depth > 0.1f) return true;
            if (depth > 1.3f) return true;
            return false;
        }

        public void Update(float dt)
        {
            var W = Game.I;
            var T = W.terrain;
            cutRate = 0;
            resist = 0;
            hard = false;
            spillT = Mathf.Max(0, spillT - dt);
            float speed = vel.magnitude;
            // 1) Graben / Schürfen
            float g = T.Height(tip.x, tip.z);
            float depth = g - tip.y;
            float hold = HoldFraction();
            float room = Mathf.Max(0, cap * 1.15f * Mathf.Max(0.15f, hold) - load);
            if (depth > 0.01f && speed > 0.03f)
            {
                var vn = vel / speed;
                float into = Vector3.Dot(vn, openN) * 0.75f + Vector3.Dot(vn, tipDir) * 0.5f;
                float hw = width / 2;
                float ax = tip.x - side.x * hw, az = tip.z - side.z * hw;
                float bx = tip.x + side.x * hw, bz = tip.z + side.z * hw;
                float thick = U.Clamp(speed * dt + 0.14f, 0.14f, 0.4f);
                // Bodenschicht an der Schneide: lose Schüttung schneidet sich leicht, Lehm zäh, Fels kaum
                float hd = T.HardAt(tip.x, tip.z, tip.y - 0.05f);
                hardness = hd;
                float eff = U.Clamp(dig / hd, 0.07f, 1.4f);
                if (into > 0.12f && room > 0)
                {
                    float maxV = Mathf.Min(room, 3.5f * cap * dt * U.Clamp(into, 0.2f, 1) * Mathf.Min(1, eff));
                    var r = T.CutSegment(ax, az, bx, bz, tip.y, thick, maxV, Mathf.Min(1, eff));
                    if (r.hard) HardHit(depth);
                    if (r.vol > 0)
                    {
                        if (load < 0.01f || r.vol > load * 0.25f) mat = r.mat;
                        load += r.vol;
                        cutRate = r.vol / dt;
                        fx.OnCut(r.vol, r.mat);
                        if (U.Rand() < 0.15f) W.effects.Dust(tip.x, g, tip.z, 1, hd >= 3 ? 0x9a9a96 : 0x8f7a5c, 0.6f);
                    }
                    resist = U.Clamp(depth * 1.4f * Mathf.Sqrt(hd / dig), 0, hd >= 3 ? 0.95f : 0.85f);
                    if (hd >= 3) RockHit(depth);
                }
                else
                {
                    // seitliches Schieben: Boden wird verdrängt
                    var r = T.CutSegment(ax, az, bx, bz, tip.y, thick, 0.6f * dt * cap * 2, Mathf.Min(1, eff));
                    if (r.hard) HardHit(depth);
                    if (r.vol > 0)
                    {
                        float px = tip.x + vn.x * 0.6f, pz = tip.z + vn.z * 0.6f;
                        T.Deposit(px, pz, r.vol, r.mat, 0.45f);
                        resist = U.Clamp(depth * 1.2f, 0, 0.7f);
                    }
                }
            }
            // Erdbrocken aufnehmen
            // nur eine bewegte Schaufel schöpft Brocken (eine abgestellte, die etwas wackelt, sammelt nichts ein)
            if (room > 0.01f && speed > 0.25f && W.clods != null && W.clods.c.Count > 0)
            {
                var mid = (tip + heel) * 0.5f;
                float got = W.clods.Scoop(mid, width * 0.5f, room, o => fx.Launch(o.x, o.y, o.z, o.r * 0.85f, o.col, o.q));
                if (got > 0) load += got;
            }
            blocked = false;
            // Natur-Karte: Bäume umdrücken, Stämme und Findlinge schieben
            if (W.nature != null)
            {
                tool.tip = tip; tool.heel = heel; tool.vel = vel; tool.width = width;
                if (W.nature.ToolHit(tool, dt)) resist = Mathf.Max(resist, 0.55f);
            }
            // 3) Ausschütten, wenn der Löffel kippt
            float maxHold = cap * 1.15f * hold;
            if (load > maxHold + 0.001f)
            {
                float flow = Mathf.Min(load - maxHold, (0.35f + 1.6f * (1 - hold)) * cap * dt);
                Spill(flow, dt);
            }
            // 4) Darstellung des Inhalts
            float f = U.Clamp(load / cap, 0, 1.15f);
            contentVisible = f > 0.02f;
            if (content.gameObject.activeSelf != contentVisible) content.gameObject.SetActive(contentVisible);
            if (contentVisible)
            {
                float s = Mathf.Pow(f, 1f / 3);
                contentScale = new Vector3(contentR.x * Mathf.Min(1, s * 1.1f), contentR.y * s, contentR.z * Mathf.Min(1, s * 1.05f));
                content.localScale = contentScale;
                Mats.SetColor(contentMat, U.Col(mat >= 0 && mat < MAT.Hex.Length ? MAT.Hex[mat] : 0x5a4030));
                Mats.SetLooseKind(contentMat, mat == MAT.GRAVEL || mat == MAT.MILLINGS);
            }
            fx.Update(dt);
            stream.Update(dt);
        }

        public void CommitDepth() => lastDepth = Game.I.terrain.Height(tip.x, tip.z) - tip.y;

        // Anteil, den der Löffel bei aktueller Neigung halten kann
        public float HoldFraction() => U.Clamp((openN.y + 0.55f) / 0.9f, 0, 1);

        void Spill(float vol, float dt)
        {
            if (vol <= 0) return;
            var W = Game.I;
            load -= vol;
            spillT = 0.6f;
            spillAcc += vol;
            // zusammenhängender Strom über die Schneide, dazu einzelne Krümel
            stream.Emit(tip + openN * 0.1f, side * (width * 0.42f), vel * 0.5f + openN * 0.7f, vol / Mathf.Max(dt, 1e-3f), cap * 1.4f, 0.2f, mat);
            const float chunk = 0.012f;
            while (spillAcc > chunk)
            {
                spillAcc -= chunk;
                float t = (U.Rand() - 0.5f) * width * 0.9f;
                float lipX = tip.x + side.x * t + openN.x * 0.15f;
                float lipY = tip.y + openN.y * 0.1f;
                float lipZ = tip.z + side.z * t + openN.z * 0.15f;
                W.soil.Spawn(lipX, lipY, lipZ, vel.x * 0.5f + openN.x * 0.6f + (U.Rand() - 0.5f) * 0.5f, Mathf.Min(0, vel.y * 0.4f), vel.z * 0.5f + openN.z * 0.6f + (U.Rand() - 0.5f) * 0.5f, chunk, mat, 0.04f + U.Rand() * 0.07f);
            }
            // ein Teil fällt als zusammenhängende Brocken heraus
            clodAcc += vol;
            bool tipped = HoldFraction() < 0.6f;
            if (clodAcc > (tipped ? 0.1f : 0.3f) && mat != MAT.CONCRETE && W.clods != null)
            {
                float cv = clodAcc * (tipped ? 0.55f : 0.3f);
                clodAcc = 0;
                spillAcc -= cv;
                float t = (U.Rand() - 0.5f) * width * 0.6f;
                W.clods.Spawn(tip.x + side.x * t + openN.x * 0.25f, tip.y + openN.y * 0.15f, tip.z + side.z * t + openN.z * 0.25f,
                    vel.x * 0.5f + openN.x * 0.8f, Mathf.Min(0, vel.y * 0.4f), vel.z * 0.5f + openN.z * 0.8f, cv, mat);
            }
            if (U.Rand() < 0.3f) Fx.Shot("soil", 0.8f, 0.2f);
        }

        public void Draw() => fx.Draw();
    }

    // Grundwerte einer Maschine
    public class VOpt
    {
        public string name, shortName, kind = "wheeled";
        public float x, z, yaw, hl, hw, colHL, colHW, colOff, height = 3, maxSpeed, revSpeed, mass, wade;
        public Vector3? exhaust;
        // Motorklang (wie audio in der Browser-Fassung): Leerlauf/Nenndrehzahl, Zylinder, Lautstärke, Tiefe, Turbo
        public float idle = 750, rmax = 2100, vol = 1, deep = 0, turbo = 1;
        public int cyl = 6;
        public string sample = ""; // Name der Motor-Aufnahme auf der Seite (leer: synthetischer Motor)
    }

    public struct Suspension { public float y, vy, sf, vsf, sl, vsl; public bool init; }

    // ---------------- Basisklasse ----------------
    public abstract class Vehicle
    {
        protected const float G = 9.81f;
        public static readonly CultureInfo IC = CultureInfo.InvariantCulture;
        public static string F(float v, int d) => v.ToString("F" + d, IC);
        // Meter mit Komma, auf 5 cm gerundet
        public static string FmtM(float x) => (Mathf.Round(x * 20) / 20).ToString("0.##", IC).Replace('.', ',');
        // lokaler Punkt/Richtung eines Transforms (Browser-Raum) -> Welt (Browser-Raum)
        public static Vector3 WP(Transform g, Vector3 l) => Th.P(g.TransformPoint(Th.P(l)));
        public static Vector3 WP(Transform g, float x, float y, float z) => Th.P(g.TransformPoint(-x, y, z));
        public static Vector3 WD(Transform g, Vector3 d) => Th.P(g.TransformDirection(Th.P(d))).normalized;
        protected static Transform Grp(string n = "Gruppe") => new GameObject(n).transform;
        protected static float[][] P2(params float[] v)
        {
            var r = new float[v.Length / 2][];
            for (int i = 0; i < r.Length; i++) r[i] = new[] { v[i * 2], v[i * 2 + 1] };
            return r;
        }
        protected static float[][] P3(params float[] v)
        {
            var r = new float[v.Length / 3][];
            for (int i = 0; i < r.Length; i++) r[i] = new[] { v[i * 3], v[i * 3 + 1], v[i * 3 + 2] };
            return r;
        }
        // Kotflügel als Bogen aus kurzen Blechstücken (YZ-Ebene um Radmitte cy/cz, Winkel ab vorne nach oben)
        protected static void FenderArc(PartBuilder pb, Material mat, float x, float cy, float cz, float r, float w, float a0, float a1, int n = 6, float t = 0.05f)
        {
            float seg = 2 * r * Mathf.Sin((a1 - a0) / n / 2) + 0.03f;
            for (int i = 0; i < n; i++)
            {
                float a = a0 + (a1 - a0) * (i + 0.5f) / n;
                pb.Box(mat, w, t, seg, x, cy + Mathf.Sin(a) * r, cz + Mathf.Cos(a) * r, Mathf.PI / 2 - a, 0, 0);
            }
        }
        // Bodenschicht nach Härte (für die Anzeige)
        protected static string SoilName(float hd) => hd >= 3 ? "Fels" : hd >= 0.95f ? "Lehm, zäh" : hd >= 0.5f ? "Mutterboden" : "lose Erde";
        protected static string MatName(int m) => m >= 0 && m < MAT.Name.Length ? MAT.Name[m] : "";

        protected readonly Game W;
        public readonly string name, shortName, kind;
        public readonly Transform root;
        public Vector3 pos;
        public float yaw, speed, trackL, trackR, steer, yawRate;
        public float hl, hw, colHL, colHW, colOff, height, maxSpeed, revSpeed, mass;
        public Suspension susp;
        public float rpm, load, hyd;
        public bool engineOn = true;
        public readonly VOpt snd;
        // Geräusch-Zustand für die Seite: Rückfahrwarner und Kettenrasseln
        public virtual bool SoundReverse => false;
        public virtual float SoundTrack => 0;
        // Spielstand: Lage und Richtung (Unterklassen hängen Gelenkstellungen an)
        public virtual void Save(BinaryWriter w) { w.Write(pos.x); w.Write(pos.z); w.Write(yaw); }
        public virtual Action Load(BinaryReader r)
        {
            float x = r.ReadSingle(), z = r.ReadSingle(), y = r.ReadSingle();
            return () => { pos.x = x; pos.z = z; yaw = y; speed = 0; trackL = trackR = 0; susp.init = false; };
        }
        // Wattiefe: so tief darf die Maschine ins Wasser, bevor der Motor Wasser ansaugt
        public float wade, wadeD, floodT, dryT, wadeWarnT;
        public bool drowned;
        readonly List<Vector3> dryPos = new List<Vector3>(); // x, z, yaw
        public bool active;
        public Material beacon;
        float beaconT;
        public Vector3 exhaust, exhaustL;
        public Transform exhaustParent;
        float smokeT;
        public Vector3 up = Vector3.up, fwd = Vector3.forward;
        public float tilt, collidedT, pitchSlope, sinkD, sinkT, mudT, surchT;
        public float wheelbase = 3, accel = 1.8f, steerRate, pivotZ;
        public readonly List<Wheel> wheels = new List<Wheel>();
        public float tireW, shoeW, wheelR;
        public Vector3 cabEye;
        readonly List<float> cp = new List<float>();

        protected Vehicle(VOpt o)
        {
            MATS.Init();
            W = Game.I;
            name = o.name; shortName = o.shortName; kind = o.kind;
            snd = o;
            root = new GameObject(o.name).transform;
            pos = new Vector3(o.x, 0, o.z);
            yaw = o.yaw;
            hl = o.hl; hw = o.hw;
            colHL = o.colHL > 0 ? o.colHL : o.hl;
            colHW = o.colHW > 0 ? o.colHW : o.hw;
            colOff = o.colOff;
            height = o.height;
            maxSpeed = o.maxSpeed;
            revSpeed = o.revSpeed > 0 ? o.revSpeed : o.maxSpeed;
            mass = o.mass;
            wade = o.wade > 0 ? o.wade : kind == "tracked" ? 1.1f : kind == "articulated" ? 0.95f : 0.75f;
            beaconT = U.Rand() * 6;
            exhaustL = o.exhaust ?? new Vector3(0, 3, -1);
        }

        public Vector3 Forward => new Vector3(Mathf.Sin(yaw), 0, Mathf.Cos(yaw));
        protected float GroundAt(float x, float z, float maxY) => W.GroundHeight(x, z, maxY);

        // Bodenkontakt: Höhe, Längs- und Querneigung aus Kontaktpunkten mit Federung
        public virtual void UpdateGround(float dt)
        {
            float c = Mathf.Cos(yaw), s = Mathf.Sin(yaw);
            float fx = s, fz = c, lx = c, lz = -s;
            float maxY = pos.y + 0.7f;
            float Sample(float a, float b)
            {
                // a: vorne(+)/hinten(-), b: links(+)/rechts(-)
                float m = float.NegativeInfinity;
                int n = kind == "tracked" ? 3 : 1;
                for (int i = 0; i < n; i++)
                {
                    float aa = n == 1 ? a : a * (0.35f + 0.65f * (i / (float)(n - 1)));
                    float x = pos.x + fx * aa + lx * b, z = pos.z + fz * aa + lz * b;
                    m = Mathf.Max(m, GroundAt(x, z, maxY));
                }
                return m;
            }
            float FL = Sample(hl, hw), FR = Sample(hl, -hw), RL = Sample(-hl, hw), RR = Sample(-hl, -hw);
            float yT = (FL + FR + RL + RR) / 4;
            float sfT = U.Clamp(((FL + FR) - (RL + RR)) / 2 / (2 * hl), -0.9f, 0.9f);
            float slT = U.Clamp(((FL + RL) - (FR + RR)) / 2 / (2 * hw), -0.9f, 0.9f);
            ref var S = ref susp;
            if (!S.init) { S.y = yT; S.sf = sfT; S.sl = slT; S.init = true; }
            // Feder-Dämpfer
            float k = kind == "tracked" ? 260 : 140, d = kind == "tracked" ? 32 : 18;
            if (S.y < yT)
            {
                // Boden drückt hoch
                S.vy += (k * (yT - S.y) - d * S.vy) * dt;
                if (S.y < yT - 0.25f) { S.y = yT - 0.25f; S.vy = Mathf.Max(S.vy, 0); }
            }
            else
            {
                S.vy -= G * dt;
                S.vy += (k * (yT - S.y) * 0.3f - d * S.vy * 0.3f) * dt;
            }
            S.y += S.vy * dt;
            if (S.y < yT - 0.02f && S.vy < 0) S.vy *= 0.5f;
            S.vsf += (k * 0.8f * (sfT - S.sf) - d * S.vsf) * dt;
            S.vsl += (k * 0.8f * (slT - S.sl) - d * S.vsl) * dt;
            S.sf += S.vsf * dt;
            S.sl += S.vsl * dt;
            pos.y = S.y;
            // Orientierung aus Neigung
            up = (Vector3.up - new Vector3(lx, 0, lz) * S.sl - new Vector3(fx, 0, fz) * S.sf).normalized;
            var f = new Vector3(fx, 0, fz);
            var left = Vector3.Cross(up, f).normalized;
            f = Vector3.Cross(left, up).normalized;
            fwd = f;
            root.SetRot(Quaternion.LookRotation(f, up)); // Spalten (links, oben, vorn) wie makeBasis
            root.SetPos(pos);
            tilt = Mathf.Acos(U.Clamp(up.y, -1, 1));
            pitchSlope = S.sf;
        }

        // Fahrantrieb. throttle/steer: -1..1
        public (float moveF, float moveYaw) Drive(float dt, float throttle, float steerIn, float resist = 0)
        {
            float slope = pitchSlope; // tan Steigung in Fahrtrichtung
            float loadF = mass / (mass + PayloadMass());
            float moveF, moveYaw;
            if (kind == "tracked")
            {
                float tl = throttle + steerIn * 0.75f, tr = throttle - steerIn * 0.75f;
                float mx = Mathf.Max(1, Mathf.Abs(tl), Mathf.Abs(tr));
                tl /= mx; tr /= mx;
                // im Matsch und im Wasser kommen auch Ketten schwerer voran
                float mud = U.Clamp(sinkD / 0.35f, 0, 1);
                float vmax = maxSpeed * (1 - resist * 0.7f) * (1 - 0.5f * mud) * (1 - 0.6f * WaterDrag());
                float acc = 1.1f * dt;
                trackL = U.Approach(trackL, tl * vmax, acc);
                trackR = U.Approach(trackR, tr * vmax, acc);
                // Steigung bremst
                float v = (trackL + trackR) / 2;
                float slip = U.Clamp((Mathf.Abs(slope) - 0.55f) * 2, 0, 1);
                if (slope * v > 0) v *= 1 - U.Clamp(slope * 0.8f, 0, 0.6f);
                if (slip > 0) v -= Mathf.Sign(slope) * slip * 0.8f;
                moveF = v;
                moveYaw = (trackR - trackL) / (hw * 2) * 0.9f;
                speed = v;
            }
            else
            {
                float maxSteer = kind == "articulated" ? 0.7f : 0.6f;
                steer = U.Approach(steer, -steerIn * maxSteer, dt * (steerRate > 0 ? steerRate : kind == "articulated" ? 0.9f : 1.6f));
                float vmax = throttle >= 0 ? maxSpeed : revSpeed;
                // eingesunkene Räder: Rollwiderstand frisst die Kraft, im tiefen Matsch fast festgefahren
                float mud = U.Clamp(sinkD / 0.35f, 0, 1);
                float target = throttle * vmax * (1 - resist * 0.8f) * (1 - 0.82f * mud) * (1 - WaterDrag());
                float engAcc = accel * loadF * (1 - 0.6f * mud);
                float a;
                if (Mathf.Abs(throttle) < 0.05f) a = -Mathf.Sign(speed) * Mathf.Min(Mathf.Abs(speed) / dt, 1.5f);
                else if (Mathf.Sign(target) != Mathf.Sign(speed) && Mathf.Abs(speed) > 0.1f) a = -Mathf.Sign(speed) * 6;
                else a = U.Clamp((target - speed) * 2, -6, engAcc);
                if (speed == 0 && Mathf.Abs(throttle) < 0.05f) a = 0;
                // Grip des Untergrunds begrenzt Antrieb und Bremse (Allrad: ganze Last)
                float mu = W.terrain.GripAt(pos.x, pos.z);
                a = U.Clamp(a, -mu * G * 1.05f, mu * G);
                // Hangabtrieb
                a -= G * Mathf.Sin(Mathf.Atan(slope)) * (Mathf.Abs(throttle) < 0.05f ? 0.15f : 1) * 0.6f;
                // am nassen, steilen Hang rutscht die Maschine trotz Bremse talwärts
                float cs = 1 / Mathf.Sqrt(1 + slope * slope), sn = slope * cs;
                float slideA = G * Mathf.Abs(sn) - mu * G * cs;
                if (slideA > 0) a -= Mathf.Sign(sn) * slideA;
                speed += a * dt;
                if (Mathf.Abs(throttle) < 0.05f && Mathf.Abs(speed) < 0.05f && slideA <= 0) speed = 0;
                moveF = speed;
                if (kind == "articulated") moveYaw = speed * Mathf.Sin(steer) / (wheelbase / 2 * (1 + Mathf.Cos(steer)));
                else moveYaw = speed * Mathf.Tan(steer) / wheelbase;
            }
            ApplyMove(dt, moveF, moveYaw);
            GroundWork(dt, moveF, moveYaw, throttle);
            return (moveF, moveYaw);
        }

        // Bewegung mit Kollisionsprüfung. pivotZ: Längsposition des Lenkdrehpunkts (z. B. Hinterachse)
        protected void ApplyMove(float dt, float moveF, float moveYaw)
        {
            float nyaw = yaw + moveYaw * dt;
            float nx, nz;
            float pz = pivotZ;
            if (pz != 0)
            {
                float mid = yaw + moveYaw * dt * 0.5f;
                float px = pos.x + Mathf.Sin(yaw) * pz + Mathf.Sin(mid) * moveF * dt;
                float pzz = pos.z + Mathf.Cos(yaw) * pz + Mathf.Cos(mid) * moveF * dt;
                nx = px - Mathf.Sin(nyaw) * pz;
                nz = pzz - Mathf.Cos(nyaw) * pz;
            }
            else
            {
                nx = pos.x + Mathf.Sin(nyaw) * moveF * dt;
                nz = pos.z + Mathf.Cos(nyaw) * moveF * dt;
            }
            if (W.VehicleBlocked(this, nx, nz, nyaw))
            {
                if (Mathf.Abs(moveF) > 0.5f) Fx.Shot("thud", Mathf.Min(1, Mathf.Abs(moveF) * 0.3f), 0.4f);
                speed *= -0.15f;
                trackL *= -0.1f;
                trackR *= -0.1f;
                collidedT = 0.3f;
                // nur drehen, falls möglich
                if (!W.VehicleBlocked(this, pos.x, pos.z, nyaw)) yaw = nyaw;
            }
            else { pos.x = nx; pos.z = nz; yaw = nyaw; }
        }

        // Spurrillen, Auflast an Grubenkanten, Einsinken
        protected void GroundWork(float dt, float moveF, float moveYaw, float throttle)
        {
            float sp = Mathf.Abs(moveF) + Mathf.Abs(moveYaw) * hw;
            var T = W.terrain;
            // Auflast: schwere Maschine nahe einer Grubenkante lässt die Wand eher abbrechen
            surchT -= dt;
            if (surchT <= 0)
            {
                surchT = 0.5f;
                T.Surcharge(pos.x, pos.z, Mathf.Max(hl, hw) + 1.0f, 0.05f * (mass + PayloadMass()) / 20);
            }
            if (sp > 0.1f && U.Rand() < 0.5f)
            {
                float c = Mathf.Cos(yaw), s = Mathf.Sin(yaw);
                // Bodendruck: Ketten verteilen die Last, Reifen drücken stärker ein
                float pressure = (kind == "tracked" ? 0.8f : 1.6f) * (mass + PayloadMass()) / 20 * Mathf.Min(2, sp);
                foreach (float b in new[] { hw, -hw })
                    foreach (float a in new[] { hl * 0.8f, -hl * 0.8f })
                    {
                        float x = pos.x + s * a + c * b, z = pos.z + c * a - s * b;
                        T.Compact(x, z, kind == "tracked" ? 0.35f : 0.3f, pressure, dt * 2);
                    }
                if (sp > 1.5f && U.Rand() < 0.15f) W.effects.Dust(pos.x - Mathf.Sin(yaw) * hl, pos.y + 0.2f, pos.z - Mathf.Cos(yaw) * hl, 1, 0xa08d70, 1.0f);
            }
            SinkIn(dt, sp, throttle);
        }

        // Wasserwiderstand: je tiefer die Maschine im Wasser steht, desto langsamer (0..0,8)
        protected float WaterDrag()
        {
            var nat = W.nature;
            if (nat == null) return 0;
            var lv = nat.water.LevelAt(pos.x, pos.z);
            if (lv == null) return 0;
            return U.Clamp((lv.Value - W.terrain.Height(pos.x, pos.z)) / 1.1f, 0, 0.8f);
        }

        // Wasser unter der Maschine messen. Zu tief: der Motor saugt Wasser an und geht aus – dann hilft nur Abschleppen.
        public void WadeUpdate(float dt)
        {
            var nat = W.nature;
            float dep = 0;
            if (nat != null)
            {
                var T = W.terrain;
                float L = Mathf.Max(hl, colHL * 0.8f);
                float fx = Mathf.Sin(yaw) * L, fz = Mathf.Cos(yaw) * L;
                for (int q = -1; q <= 1; q++)
                {
                    float x = pos.x + fx * q, z = pos.z + fz * q;
                    var lv = nat.water.LevelAt(x, z);
                    if (lv == null) continue;
                    float g = q == 0 ? pos.y : Mathf.Max(T.Height(x, z), pos.y - 0.4f);
                    dep = Mathf.Max(dep, lv.Value - g);
                }
            }
            wadeD = U.Damp(wadeD, dep, 5, dt);
            if (drowned) return;
            // trockene Stellen merken (dorthin wird abgeschleppt)
            dryT -= dt;
            if (dep < 0.03f && dryT <= 0)
            {
                dryT = 0.5f;
                if (dryPos.Count == 0 || U.Hypot(dryPos[dryPos.Count - 1].x - pos.x, dryPos[dryPos.Count - 1].y - pos.z) > 1)
                {
                    dryPos.Add(new Vector3(pos.x, pos.z, yaw));
                    if (dryPos.Count > 80) dryPos.RemoveAt(0);
                }
            }
            float lim = wade;
            wadeWarnT -= dt;
            if (active && wadeD > lim * 0.72f && wadeWarnT <= 0)
            {
                wadeWarnT = 7;
                BauUI.Toast($"Achtung: Wasser {FmtM(wadeD)} m tief – {shortName} verträgt höchstens {FmtM(lim)} m!", "warn");
            }
            if (wadeD > lim)
            {
                // unter Last saugt der Motor schneller Wasser
                floodT += dt * (1 + (wadeD - lim) * 5) * (0.7f + rpm);
                if (floodT > 1.2f) Stall();
            }
            else floodT = Mathf.Max(0, floodT - dt * 0.5f);
        }

        void Stall()
        {
            drowned = true;
            engineOn = false;
            speed = 0; trackL = 0; trackR = 0;
            rpm = 0; load = 0;
            Fx.Shot("thud", 0.5f, 0.1f);
            W.effects.Dust(exhaust.x, exhaust.y, exhaust.z, 3, 0xe8eef0, 1.0f);
            if (active) BauUI.Toast($"Motor abgesoffen! Wasser {FmtM(wadeD)} m tief – zu tief für {shortName}. Abschleppen?", "warn");
        }

        // Abschleppen: zurück auf die letzte trockene, freie Stelle; Motor getrocknet
        public bool TowOut()
        {
            var nat = W.nature;
            bool Dry(float x, float z) => nat == null || nat.water.LevelAt(x, z) == null;
            Vector3? p = null;
            for (int i = dryPos.Count - 1; i >= 0 && p == null; i--)
            {
                var q = dryPos[i];
                if (Dry(q.x, q.y) && !W.VehicleBlocked(this, q.x, q.y, q.z)) p = q;
            }
            for (float r = 4; r <= 40 && p == null; r += 2)
                for (int a = 0; a < 16 && p == null; a++)
                {
                    float x = pos.x + Mathf.Cos(a / 16f * 6.283f) * r, z = pos.z + Mathf.Sin(a / 16f * 6.283f) * r;
                    if (W.terrain.Inside(x, z, 4) && Dry(x, z) && !W.VehicleBlocked(this, x, z, yaw)) p = new Vector3(x, z, yaw);
                }
            if (p == null) return false;
            pos.x = p.Value.x; pos.z = p.Value.y; yaw = p.Value.z;
            speed = 0; steer = 0; trackL = 0; trackR = 0;
            susp.init = false;
            drowned = false; engineOn = true; floodT = 0; wadeD = 0;
            BauUI.Toast($"Abgeschleppt – Motor getrocknet, {shortName} läuft wieder.", "info");
            return true;
        }

        // Bodenkontakte in Weltkoordinaten: [x, z, Radius] je Reifen bzw. Kettenabschnitt
        List<float> ContactPoints()
        {
            cp.Clear();
            if (wheels.Count > 0)
            {
                float r = (tireW > 0 ? tireW : 0.5f) * 0.5f;
                foreach (var w in wheels) { var p = w.WorldPos(); cp.Add(p.x); cp.Add(p.z); cp.Add(r); }
            }
            else if (kind == "tracked")
            {
                float c = Mathf.Cos(yaw), s = Mathf.Sin(yaw), r = (shoeW > 0 ? shoeW : 0.6f) * 0.5f;
                foreach (float b in new[] { hw, -hw })
                    foreach (float a in new[] { hl * 0.7f, 0, -hl * 0.7f }) { cp.Add(pos.x + s * a + c * b); cp.Add(pos.z + c * a - s * b); cp.Add(r); }
            }
            return cp;
        }

        // Einsinken: Reifen und Ketten drücken Spurrillen in lose Erde und Matsch
        void SinkIn(float dt, float sp, float throttle)
        {
            bool moving = sp > 0.08f || Mathf.Abs(throttle) > 0.25f;
            sinkT += dt;
            if (!moving && sinkT < 0.5f) return;
            float sdt = Mathf.Min(0.5f, sinkT);
            sinkT = 0;
            var pts = ContactPoints();
            int nc = pts.Count / 3;
            if (nc == 0) return;
            var T = W.terrain;
            float wt = (mass + PayloadMass()) / 20;
            float ld = kind == "tracked" ? 0.42f * wt : wt * (4f / Mathf.Max(4, nc));
            float fx = Mathf.Sin(yaw), fz = Mathf.Cos(yaw);
            float sum = 0;
            for (int q = 0; q < pts.Count; q += 3) sum += T.Sink(pts[q], pts[q + 1], pts[q + 2], ld, sdt, fx, fz, moving);
            sinkD = U.Damp(sinkD, sum / nc, 4, sdt);
            // Matsch spritzt hinter den Rädern hoch
            if (sinkD > 0.07f && Mathf.Abs(throttle) > 0.3f)
            {
                mudT -= sdt;
                if (mudT <= 0)
                {
                    mudT = 0.12f;
                    float back = throttle > 0 ? -1 : 1;
                    for (int q = 0; q < pts.Count; q += 3)
                    {
                        float x = pts[q], z = pts[q + 1];
                        if (((x - pos.x) * fx + (z - pos.z) * fz) * back < 0) continue;
                        W.effects.Dust(x + fx * back * 0.4f, T.Height(x, z) + 0.25f, z + fz * back * 0.4f, 1, 0x4a3626, 0.45f + sinkD);
                    }
                }
            }
        }

        public virtual float PayloadMass() => 0;

        // Motor, Abgas, Rundumleuchte
        protected void UpdateCommon(float dt, float demand)
        {
            rpm = U.Damp(rpm, U.Clamp(demand, 0, 1), 3, dt);
            exhaust = WP(exhaustParent != null ? exhaustParent : root, exhaustL);
            smokeT -= dt;
            if (smokeT <= 0)
            {
                smokeT = 0.12f - rpm * 0.07f;
                W.effects.Smoke(exhaust.x, exhaust.y, exhaust.z, rpm * 0.6f + load * 0.4f, load);
            }
            if (beacon != null)
            {
                beaconT += dt * 6;
                bool on = active && Mathf.Sin(beaconT) > 0.3f;
                Models.SetBeacon(beacon, on ? 2.5f : 0.15f);
            }
            collidedT = Mathf.Max(0, collidedT - dt);
        }

        public Box2 Footprint() => new Box2 { x = pos.x + Mathf.Sin(yaw) * colOff, z = pos.z + Mathf.Cos(yaw) * colOff, hw = colHW, hl = colHL, yaw = yaw };

        public virtual Vector3 CameraTarget() => pos + new Vector3(0, 2, 0);
        public virtual float CameraYaw() => yaw;
        public abstract void Cabin(out Vector3 eye, out Vector3 look);
        public abstract List<(string, string, string, bool)> Hud();
        public abstract Controls GetControls();
        public virtual bool OnButton(string id) => false;
        public abstract void Update(float dt, InputState? inp);
        // je Bild nach der Kamera: Instanzen (Brocken in Löffel und Mulde)
        public virtual void Draw() { }

        protected static Controls Ctl(string[] left, string[] right, params (string, string, string)[] buttons)
        {
            var c = new Controls { left = left, right = right };
            c.buttons.AddRange(buttons);
            return c;
        }
    }

    // ---------------- Kettenbagger (20 t) ----------------
    public class Excavator : Vehicle
    {
        public override void Save(BinaryWriter w) { base.Save(w); w.Write(swing); w.Write(boom); w.Write(stick); w.Write(buck); }
        public override Action Load(BinaryReader r)
        {
            var b = base.Load(r);
            float sw = r.ReadSingle(), bo = r.ReadSingle(), st = r.ReadSingle(), bu = r.ReadSingle();
            return () => { b(); swing = sw; boom = bo; stick = st; buck = bu; };
        }
        public override float SoundTrack => (Mathf.Abs(trackL) + Mathf.Abs(trackR)) / 2;
        public string mode = "work";
        public float swing, swingV, boom = 0.55f, boomV, stick = 1.4f, stickV, buck = 1.2f, buckV;
        Transform upper, boomG, stickG, bucketG;
        Track[] tracks;
        public Bucket bucket;
        float boomLen, stickLen;
        HydCylinder cBoomL, cBoomR, cStick, cBucket;
        static readonly Vector3 aBoomBaseL = new Vector3(0.12f, 0.55f, 1.35f), aBoomBaseR = new Vector3(-0.52f, 0.55f, 1.35f),
            aBoomMidL = new Vector3(0.33f, -0.3f, 2.3f), aBoomMidR = new Vector3(-0.33f, -0.3f, 2.3f),
            aStickBase = new Vector3(0, 1.55f, 2.6f), aStickEnd = new Vector3(0, 0.5f, -0.55f),
            aBucketBase = new Vector3(0, 0.45f, 0.5f), aBucketEnd = new Vector3(0, 0.42f, -0.1f);

        public Excavator(float x, float z, float yaw) : base(new VOpt
        {
            name = "Kettenbagger", shortName = "Bagger", kind = "tracked", x = x, z = z, yaw = yaw, hl = 1.9f, hw = 1.2f, colHL = 2.3f, colHW = 1.5f,
            maxSpeed = 1.5f, mass = 21, height = 3.1f, exhaust = new Vector3(-0.7f, 3.25f, -1.3f), idle = 800, rmax = 2000,
        })
        {
            Build();
        }

        void Build()
        {
            var pb = new PartBuilder();
            Material Y = MATS.yellow, D = MATS.dark, B = MATS.black, S = MATS.steel;
            // Unterwagen: Mittelstück mit Drehkranz, Kettenrahmen mit Lauf- und Tragrollen, Turas hinten, Leitrad vorne
            var under = Grp();
            under.SetParent(root, false);
            pb.RBox(D, 1.9f, 0.55f, 2.3f, 0.14f, 0, 0.62f, 0);
            pb.Box(D, 2.1f, 0.3f, 0.9f, 0, 0.62f, 0);
            pb.Cyl(D, 1.0f, 1.06f, 0.2f, 28, 0, 0.98f, 0);
            pb.Cyl(S, 1.02f, 1.02f, 0.04f, 28, 0, 1.07f, 0);
            foreach (var sx in new[] { -1.2f, 1.2f }) {
                pb.ProfileX(D, P2(-1.6f, 0.22f, 1.6f, 0.22f, 1.78f, 0.42f, 1.55f, 0.66f, -1.55f, 0.66f, -1.78f, 0.42f), 0.34f, sx);
                // Turas (Antriebsrad) mit Zähnen
                pb.CylX(D, 0.33f, 0.44f, 14, sx, 0.42f, -1.85f);
                pb.CylX(S, 0.16f, 0.5f, 10, sx, 0.42f, -1.85f);
                for (int i = 0; i < 11; i++) {
                    var a = (i / 11f) * Mathf.PI * 2;
                    pb.Box(S, 0.16f, 0.1f, 0.1f, sx, 0.42f + Mathf.Sin(a) * 0.36f, -1.85f + Mathf.Cos(a) * 0.36f, -a, 0, 0);
                }
                // Leitrad
                pb.CylX(S, 0.36f, 0.3f, 16, sx, 0.42f, 1.85f);
                pb.CylX(D, 0.38f, 0.12f, 16, sx, 0.42f, 1.85f);
                pb.CylX(D, 0.14f, 0.52f, 8, sx, 0.42f, 1.85f);
                // Laufrollen unten, Tragrollen oben
                for (int i = 0; i < 7; i++) {
                    pb.CylX(S, 0.12f, 0.42f, 10, sx, 0.14f, -1.42f + i * 0.473f);
                    pb.CylX(D, 0.06f, 0.5f, 6, sx, 0.14f, -1.42f + i * 0.473f);
                }
                foreach (var z in new[] { -0.7f, 0.7f }) pb.CylX(S, 0.08f, 0.36f, 8, sx, 0.75f, z);
                // Kettenschutz an der Außenseite
                pb.Box(D, 0.04f, 0.16f, 2.9f, sx + Mathf.Sign(sx) * 0.24f, 0.26f, 0);
            }
            pb.Build(under);
            tracks = new[] { Models.MakeTrack(under, 1.2f, 0.42f, 4.5f, 0.42f, 0.6f), Models.MakeTrack(under, -1.2f, 0.42f, 4.5f, 0.42f, 0.6f) };
            // Oberwagen (dreht sich)
            var upper = (this.upper = Grp());
            upper.SetPos(0, 1.08f, 0);
            upper.SetParent(root, false);
            Material C = MATS.black, CH = MATS.chrome;
            pb.Box(D, 2.7f, 0.22f, 4.15f, 0, 0.11f, -0.45f); // Drehbühne
            // Motorhaube mit runden Kanten, Lüftungsgittern oben und seitlich
            pb.RBox(Y, 2.72f, 0.95f, 1.8f, 0.22f, 0, 0.7f, -1.45f);
            for (int i = 0; i < 8; i++) pb.Box(D, 1.15f, 0.025f, 0.07f, -0.5f, 1.18f, -2.1f + i * 0.13f);
            for (int i = 0; i < 9; i++) pb.Box(D, 0.025f, 0.42f, 0.055f, -1.37f, 0.74f, -2.15f + i * 0.1f);
            pb.Box(D, 0.02f, 0.85f, 0.02f, -1.365f, 0.7f, -0.8f);
            // Gegengewicht: gerundet, unten dunkel abgesetzt, mit Rückleuchten
            pb.ProfileX(Y, P2(-2.05f, 0.26f, -2.42f, 0.3f, -2.62f, 0.5f, -2.7f, 0.92f, -2.62f, 1.2f, -2.38f, 1.33f, -2.05f, 1.33f), 2.82f);
            pb.ProfileX(D, P2(-2.05f, 0.04f, -2.45f, 0.08f, -2.6f, 0.3f, -2.05f, 0.3f), 2.7f);
            foreach (var sx in new[] { -1.05f, 1.05f }) {
                pb.Box(MATS.tail, 0.2f, 0.1f, 0.04f, sx, 0.95f, -2.7f);
                pb.Box(MATS.light, 0.12f, 0.08f, 0.04f, sx * 0.78f, 0.95f, -2.705f);
            }
            // Werkzeugkasten rechts: Türfugen, Griffe, Hydrauliktank, Geländer
            pb.RBox(Y, 1.1f, 0.95f, 1.62f, 0.1f, -0.82f, 0.7f, 0.55f);
            pb.Box(D, 0.02f, 0.84f, 0.02f, -1.375f, 0.7f, 0.5f);
            foreach (var z in new[] { 0.15f, 0.95f }) pb.Box(S, 0.03f, 0.04f, 0.16f, -1.385f, 0.86f, z);
            pb.Box(Y, 0.4f, 0.5f, 0.9f, -0.15f, 0.45f, 1.0f);
            pb.Tube(S, 0.022f, P3(-1.33f, 1.17f, 1.28f, -1.33f, 1.5f, 1.28f, -1.33f, 1.5f, -0.15f, -1.33f, 1.17f, -0.15f));
            pb.Tube(S, 0.022f, P3(-1.33f, 1.17f, -0.75f, -1.33f, 1.45f, -0.75f, -1.33f, 1.45f, -2.0f, -1.33f, 1.17f, -2.0f));
            foreach (var (y, z) in new[] { (0.08f, 1.2f), (0.5f, 1.33f) }) pb.Box(D, 0.32f, 0.04f, 0.24f, -1.15f, y, z); // Trittstufen
            // Auspuff (Chrom) und Vorfilter
            pb.Cyl(CH, 0.06f, 0.07f, 0.68f, 10, -0.7f, 1.5f, -1.3f);
            pb.Cyl(D, 0.075f, 0.075f, 0.04f, 10, -0.7f, 1.84f, -1.3f);
            pb.Cyl(D, 0.1f, 0.1f, 0.28f, 10, -0.15f, 1.3f, -1.0f);
            pb.Cyl(MATS.glass, 0.085f, 0.085f, 0.12f, 10, -0.15f, 1.48f, -1.0f);
            // Kabine (links = +X): Sockel, schwarzer Rahmen, gelbes Dach mit Überstand, Glas rundum
            pb.RBox(Y, 1.0f, 0.3f, 1.8f, 0.07f, 0.82f, 0.36f, 0.55f);
            foreach (var x in new[] { 0.36f, 1.28f }) {
                pb.BeamYZ(C, 0.07f, 0.08f, 0.5f, 1.42f, 2.02f, 1.3f, x);
                pb.Box(C, 0.07f, 1.55f, 0.08f, x, 1.27f, -0.28f);
            }
            pb.Box(C, 0.06f, 1.55f, 0.06f, 1.29f, 1.27f, 0.42f); // Türsäule
            pb.Box(C, 0.94f, 0.08f, 0.08f, 0.82f, 0.55f, 1.42f);
            pb.Box(C, 0.94f, 0.12f, 0.06f, 0.82f, 0.62f, -0.28f);
            pb.RBox(Y, 1.08f, 0.13f, 1.96f, 0.06f, 0.82f, 2.09f, 0.55f);
            pb.Box(C, 1.0f, 0.06f, 0.05f, 0.82f, 2.0f, 1.33f);
            foreach (var x in new[] { 0.5f, 1.14f }) { pb.Box(C, 0.18f, 0.12f, 0.09f, x, 2.08f, 1.55f); pb.Box(MATS.light, 0.14f, 0.08f, 0.02f, x, 2.08f, 1.6f); }
            pb.Box(C, 0.02f, 0.55f, 0.02f, 0.95f, 0.95f, 1.43f, 0, 0, 0.5f); // Wischer
            pb.Box(S, 0.025f, 0.035f, 0.16f, 1.33f, 1.25f, 0.85f); // Türgriff
            pb.Tube(S, 0.02f, P3(1.33f, 0.75f, 1.15f, 1.36f, 0.75f, 1.15f, 1.36f, 1.7f, 1.15f, 1.33f, 1.7f, 1.15f));
            // Spiegel
            pb.Tube(S, 0.015f, P3(-1.3f, 1.17f, 1.3f, -1.32f, 1.62f, 1.36f));
            pb.Box(C, 0.04f, 0.24f, 0.16f, -1.34f, 1.7f, 1.36f);
            pb.Tube(S, 0.015f, P3(1.3f, 1.9f, 1.3f, 1.47f, 1.95f, 1.3f));
            pb.Box(C, 0.04f, 0.22f, 0.15f, 1.5f, 1.85f, 1.3f);
            // Fahrersitz, Konsolen, Joysticks
            pb.RBox(C, 0.5f, 0.18f, 0.5f, 0.05f, 0.82f, 0.68f, 0.25f);
            pb.RBox(C, 0.48f, 0.7f, 0.12f, 0.05f, 0.82f, 1.05f, -0.02f, 0.15f, 0, 0);
            foreach (var x in new[] { 0.5f, 1.14f }) {
                pb.Box(D, 0.14f, 0.35f, 0.55f, x, 0.68f, 0.35f);
                pb.Cyl(C, 0.025f, 0.02f, 0.2f, 6, x, 0.95f, 0.5f);
            }
            // Glas (Front leicht geneigt)
            pb.Box(MATS.glass, 0.86f, 1.46f, 0.02f, 0.82f, 1.27f, 1.36f, -0.08f, 0, 0);
            pb.Box(MATS.glass, 0.02f, 1.45f, 1.6f, 1.3f, 1.28f, 0.56f);
            pb.Box(MATS.glass, 0.02f, 1.45f, 1.6f, 0.34f, 1.28f, 0.56f);
            pb.Box(MATS.glass, 0.86f, 1.2f, 0.02f, 0.82f, 1.38f, -0.3f);
            pb.Build(upper);
            this.beacon = Models.MakeBeacon(upper, 0.82f, 2.16f, 0.0f);
            this.cabEye = new Vector3(0.82f, 1.75f, 0.7f);
            this.exhaustParent = upper;
            this.exhaustL = new Vector3(-0.7f, 1.8f, -1.3f);
            // Ausleger (Monoblock, Bananenform). Drehpunkt
            var boom = (this.boomG = Grp());
            boom.SetPos(-0.2f, 1.05f, 1.05f);
            boom.SetParent(upper, false);
            pb.BeamYZ(Y, 0.55f, 0.62f, 0, 0, 1.25f, 2.9f);
            pb.BeamYZ(Y, 0.5f, 0.55f, 1.25f, 2.9f, 0, 5.7f);
            pb.Box(Y, 0.6f, 0.35f, 0.5f, 0, 1.2f, 2.9f);
            pb.CylX(S, 0.14f, 0.75f, 10, 0, 0, 0);
            pb.CylX(S, 0.12f, 0.62f, 10, 0, 0, 5.7f);
            // Hydraulikschläuche auf dem Ausleger, Arbeitsscheinwerfer
            foreach (var x in new[] { -0.12f, 0.12f }) pb.Tube(B, 0.035f, P3(x, 0.45f, 0.25f, x, 0.62f, 0.55f, x, 1.63f, 2.8f, x, 0.4f, 5.35f, x, 0.3f, 5.75f), 5);
            pb.Box(B, 0.22f, 0.16f, 0.12f, 0.33f, 1.25f, 2.4f);
            pb.Box(MATS.light, 0.17f, 0.11f, 0.02f, 0.33f, 1.25f, 2.47f);
            pb.Box(Y, 0.04f, 0.5f, 1.6f, 0.3f, 0.95f, 2.1f, -0.4f, 0, 0);
            pb.Box(Y, 0.04f, 0.5f, 1.6f, -0.3f, 0.95f, 2.1f, -0.4f, 0, 0);
            pb.Build(boom);
            this.boomLen = 5.7f;
            // Stiel
            var stick = (this.stickG = Grp());
            stick.SetPos(0, 0, 5.7f);
            stick.SetParent(boom, false);
            pb.BeamYZ(Y, 0.42f, 0.48f, 0.25f, -0.6f, 0, 2.95f);
            pb.Box(Y, 0.44f, 0.3f, 0.4f, 0, 0.35f, -0.5f);
            pb.CylX(S, 0.1f, 0.5f, 10, 0, 0, 2.95f);
            foreach (var x in new[] { -0.14f, 0.14f }) pb.Tube(B, 0.03f, P3(x, 0.55f, -0.45f, x, 0.38f, 0.4f, x, 0.3f, 0.6f), 5);
            // Umlenkhebel zum Löffel
            foreach (var x in new[] { -0.2f, 0.2f }) pb.BeamYZ(S, 0.05f, 0.14f, 0.05f, 2.6f, 0.35f, 2.95f, x);
            pb.Build(stick);
            this.stickLen = 2.95f;
            // Löffel
            var bk = (this.bucketG = Grp());
            bk.SetPos(0, 0, 2.95f);
            bk.SetParent(stick, false);
            var bw = 1.1f;
            pb.ProfileX(MATS.yellowDirty, P2(-0.12f, -0.08f, -0.08f, 0.32f, 0.25f, 0.68f, 0.8f, 0.78f, 1.22f, 0.48f, 1.42f, 0.02f, 1.48f, -0.16f, 1.36f, -0.16f, 1.2f, 0.36f, 0.78f, 0.62f, 0.3f, 0.55f, 0.05f, 0.25f, 0.0f, -0.08f), bw);
            foreach (var sx in new[] { -bw / 2f, bw / 2f }) pb.ProfileX(MATS.yellowDirty, P2(-0.15f, -0.1f, -0.1f, 0.35f, 0.25f, 0.7f, 0.8f, 0.8f, 1.25f, 0.5f, 1.48f, -0.18f, 0.6f, -0.12f), 0.04f, sx);
            for (int i = 0; i < 5; i++) pb.Box(MATS.bucketWear, 0.09f, 0.08f, 0.26f, -0.44f + i * 0.22f, -0.2f, 1.58f, 0.5f, 0, 0);
            pb.Box(Y, 0.3f, 0.3f, 0.35f, 0, 0.32f, -0.12f);
            pb.Build(bk);
            // Hydraulikzylinder
            bucket = new Bucket(this, bucketG, 1.0f, bw, new Vector3(0, -0.24f, 1.66f), new Vector3(0, 0.72f, 0.8f),
                new Vector3(0, -1, 0.15f).normalized, new Vector3(0, -0.45f, 1).normalized, 140,
                new Vector3(0, 0.25f, 0.75f), new Vector3(0.5f, 0.42f, 0.6f), 0.1f);
            // Hydraulikzylinder
            cBoomL = new HydCylinder(0.11f, 0.065f, 1.4f); cBoomR = new HydCylinder(0.11f, 0.065f, 1.4f);
            cStick = new HydCylinder(0.12f, 0.07f, 1.6f); cBucket = new HydCylinder(0.1f, 0.06f, 1.2f);
            ApplyJoints();
        }

        void ApplyJoints()
        {
            upper.SetRot(Th.Yaw(swing));
            boomG.SetRot(Th.Euler(-boom, 0, 0));
            stickG.SetRot(Th.Euler(stick, 0, 0));
            bucketG.SetRot(Th.Euler(buck, 0, 0));
        }

        void UpdateCylinders()
        {
            cBoomL.Update(WP(upper, aBoomBaseL), WP(boomG, aBoomMidL));
            cBoomR.Update(WP(upper, aBoomBaseR), WP(boomG, aBoomMidR));
            cStick.Update(WP(boomG, aStickBase), WP(stickG, aStickEnd));
            cBucket.Update(WP(stickG, aBucketBase), WP(bucketG, aBucketEnd));
        }

        public override Controls GetControls()
        {
            bool iso = Game.ISO;
            if (Game.DIG_SIMPLE)
            {
                // Einfach: man bewegt den Löffel selbst, Ausleger und Stiel rechnen sich passend dazu
                var right = new[] { "Löffel hoch", "Löffel runter", "Löffel ein", "Löffel aus" };
                if (mode == "drive") return Ctl(new[] { "Vor", "Zurück", "Links", "Rechts" }, right, ("mode", "Arbeiten", "Modus"));
                return Ctl(new[] { "Löffel vor", "Löffel ran", "Drehen L", "Drehen R" }, right, ("mode", "Fahren", "Modus"));
            }
            var r2 = new[] { iso ? "Ausleger ab" : "Ausleger auf", iso ? "Ausleger auf" : "Ausleger ab", "Löffel ein", "Löffel aus" };
            if (mode == "drive") return Ctl(new[] { "Vor", "Zurück", "Links", "Rechts" }, r2, ("mode", "Arbeiten", "Modus"));
            return Ctl(new[] { "Stiel aus", "Stiel ein", "Drehen L", "Drehen R" }, r2, ("mode", "Fahren", "Modus"));
        }

        public override bool OnButton(string id)
        {
            if (id == "mode")
            {
                mode = mode == "work" ? "drive" : "work";
                BauUI.Toast(mode == "work" ? "Arbeitsmodus: Oberwagen, Ausleger, Stiel, Löffel" : "Fahrmodus: Kettenfahrwerk", "info");
                return true;
            }
            return false;
        }

        // Einfache Steuerung: gewünschte Löffelbewegung (vor/zurück, hoch/runter in m/s) -> Ausleger- und Stielgeschwindigkeit
        (float, float) SimpleArm(float vr, float vy)
        {
            float L1 = boomLen, L2 = stickLen, b = boom, s = stick;
            float a = -L1 * Mathf.Sin(b) - L2 * Mathf.Sin(b - s), bq = L2 * Mathf.Sin(b - s);
            float c = L1 * Mathf.Cos(b) + L2 * Mathf.Cos(b - s), d = -L2 * Mathf.Cos(b - s);
            float det = a * d - bq * c; // = L1·L2·sin(Stielwinkel), im Arbeitsbereich nie 0
            float db = (d * vr - bq * vy) / det, ds = (-c * vr + a * vy) / det;
            float bm = db / 0.42f, sk = ds / 0.62f;
            float m = Mathf.Max(Mathf.Abs(bm), Mathf.Abs(sk));
            if (m > 1) { bm /= m; sk /= m; }
            // am Anschlag nicht seitlich wegrutschen: lieber stehen bleiben
            if ((bm > 0 && b >= 0.99f) || (bm < 0 && b <= -0.61f) || (sk > 0 && s >= 2.59f) || (sk < 0 && s <= 0.51f)) bm = sk = 0;
            return (bm, sk);
        }

        public override void Update(float dt, InputState? inp)
        {
            bool iso = Game.ISO, simple = Game.DIG_SIMPLE;
            float thr = 0, st = 0, sw = 0, sk = 0, bm = 0, bk = 0;
            if (inp != null)
            {
                var i = inp.Value;
                if (mode == "drive") { thr = i.ly; st = i.lx; }
                else { sw = -i.lx; sk = -i.ly; }
                bm = iso ? -i.ry : i.ry;
                bk = -i.rx;
                if (simple) (bm, sk) = SimpleArm(mode == "drive" ? 0 : i.ly * 2.4f, i.ry * 2.2f);
            }
            // Hydraulik: Pumpenförderstrom wird auf die Funktionen aufgeteilt
            float demand = Mathf.Abs(sw) + Mathf.Abs(sk) + Mathf.Abs(bm) + Mathf.Abs(bk) + (Mathf.Abs(thr) + Mathf.Abs(st)) * 0.8f;
            float share = demand > 1.6f ? 1.6f / demand : 1;
            float res = bucket.resist;
            float slow = 1 - res * 0.6f;
            float acc = dt * 3.5f;
            swingV = U.Approach(swingV, sw * 0.75f * share, dt * 0.9f); // Schwenkträgheit
            boomV = U.Approach(boomV, bm * 0.42f * share * slow, acc * 0.5f);
            stickV = U.Approach(stickV, sk * 0.62f * share * slow, acc * 0.6f);
            buckV = U.Approach(buckV, bk * 0.95f * share * slow, acc);
            float p0 = swing, p1 = boom, p2 = stick, p3 = buck;
            swing += swingV * dt;
            boom = U.Clamp(boom + boomV * dt, -0.62f, 1.0f);
            stick = U.Clamp(stick + stickV * dt, 0.5f, 2.6f);
            // Einfach: Löffel behält seinen Winkel zum Boden, wenn der Arm sich bewegt (nur Kippen ändert ihn)
            float keep = simple ? boom - p1 - (stick - p2) : 0;
            buck = U.Clamp(buck + buckV * dt + keep, -0.85f, 2.25f);
            if (boom <= -0.62f || boom >= 1.0f) boomV = 0;
            ApplyJoints();
            // Fahren
            Drive(dt, thr, st, 0);
            UpdateGround(dt);
            bucket.ComputePoints(dt);
            // Blockierung: voller Löffel / max. Grabtiefe
            bool tooDeep = bucket.tip.y < pos.y - 6.6f;
            bucket.Update(dt);
            bool blocked = tooDeep || bucket.blocked || bucket.WouldBlock();
            if (blocked)
            {
                swing = p0; boom = p1; stick = p2; buck = p3;
                swingV *= -0.1f; boomV = 0; stickV = 0; buckV = 0;
                ApplyJoints();
                bucket.ComputePoints(0);
            }
            bucket.CommitDepth();
            UpdateCylinders();
            // Ketten-Animation
            tracks[0].Move(trackL * dt / 0.22f);
            tracks[1].Move(trackR * dt / 0.22f);
            hyd = U.Clamp(demand / 1.6f, 0, 1) + (blocked ? 0.4f : 0);
            load = U.Clamp(res + (blocked ? 0.8f : 0) + hyd * 0.3f, 0, 1);
            UpdateCommon(dt, 0.15f + hyd * 0.8f + load * 0.2f);
        }

        public override Vector3 CameraTarget()
        {
            float a = yaw + swing;
            return new Vector3(pos.x + Mathf.Sin(a) * 2.5f, pos.y + 2.2f, pos.z + Mathf.Cos(a) * 2.5f);
        }
        public override float CameraYaw() => mode == "work" ? yaw + swing : yaw;
        public override void Cabin(out Vector3 eye, out Vector3 look)
        {
            eye = WP(upper, cabEye);
            look = WD(upper, new Vector3(0, -0.25f, 1));
        }
        public override List<(string, string, string, bool)> Hud()
        {
            var b = bucket;
            float depth = b.tip.y - pos.y;
            return new List<(string, string, string, bool)>
            {
                ("Löffel", $"{F(b.load, 2)} / {F(b.cap, 1)} m³", b.spillT > 0 && b.load > 0.02f ? "verliert Material!" : b.load > 0.02f ? MatName(b.mat) : "leer", false),
                ("Schneidkante", $"{(depth >= 0 ? "+" : "")}{F(depth, 2)} m", b.cutRate > 0 || b.resist > 0 ? SoilName(b.hardness) : "zum Planum", false),
                ("Modus", mode == "work" ? "Arbeiten" : "Fahren", $"{F(Mathf.Abs(speed) * 3.6f, 1)} km/h", false),
            };
        }
        public override void Draw() => bucket.Draw();
    }

    // ---------------- Radlader (Knicklenkung) ----------------
    public class WheelLoader : Vehicle
    {
        public override void Save(BinaryWriter w) { base.Save(w); w.Write(lift); w.Write(tiltA); }
        public override Action Load(BinaryReader r)
        {
            var b = base.Load(r);
            float li = r.ReadSingle(), ti = r.ReadSingle();
            return () => { b(); lift = li; tiltA = ti; };
        }
        public override bool SoundReverse => speed < -0.1f;
        public float lift = -0.05f, liftV, tiltA = 0.1f, tiltV;
        Transform rearG, frontG, armG, bucketG;
        public Bucket bucket;
        HydCylinder cLiftL, cLiftR, cTilt, cSteerL, cSteerR;

        public WheelLoader(float x, float z, float yaw) : base(new VOpt
        {
            name = "Radlader", shortName = "Radlader", kind = "articulated", x = x, z = z, yaw = yaw, hl = 1.65f, hw = 1.0f, colHL = 3.15f, colHW = 1.45f, colOff = -0.6f,
            maxSpeed = 8.0f, revSpeed = 4, mass = 17, height = 3.4f, exhaust = new Vector3(-0.45f, 3.0f, -2.6f), idle = 750, rmax = 2200,
        })
        {
            wheelbase = 3.3f;
            accel = 1.6f;
            tireW = 0.6f; // Reifenbreite (Abdruck)
            Build();
        }

        void Build()
        {
            var pb = new PartBuilder();
            Material Y = MATS.yellow, D = MATS.dark, B = MATS.black, S = MATS.steel;
            // Hinterwagen (Ursprung = Knickgelenk): schmale Motorhaube zwischen den Rädern, Kotflügel darüber,
            // gerundetes Heck-Gegengewicht mit Kühlergrill, Kabine mit schwarzem Rahmen
            Material C = MATS.black, CH = MATS.chrome;
            var rear = (this.rearG = Grp());
            rear.SetParent(root, false);
            pb.Box(D, 1.0f, 0.5f, 3.0f, 0, 0.95f, -1.5f);
            pb.ProfileX(Y, P2(-1.45f, 1.0f, -1.45f, 2.2f, -2.9f, 2.18f, -3.2f, 2.08f, -3.3f, 1.9f, -3.3f, 1.0f), 1.36f);
            foreach (var sx in new[] { -0.69f, 0.69f }) for (int i = 0; i < 9; i++) pb.Box(D, 0.02f, 0.5f, 0.05f, sx, 1.75f, -2.05f - i * 0.11f);
            pb.Box(D, 0.02f, 1.05f, 0.02f, 0.685f, 1.6f, -1.85f);
            pb.Box(D, 0.02f, 1.05f, 0.02f, -0.685f, 1.6f, -1.85f);
            pb.ProfileX(Y, P2(-3.2f, 0.72f, -3.2f, 1.95f, -3.5f, 1.9f, -3.72f, 1.62f, -3.78f, 1.05f, -3.62f, 0.72f), 2.2f);
            for (int i = 0; i < 6; i++) pb.Box(D, 1.5f, 0.035f, 0.05f, 0, 1.62f + i * 0.045f, -3.62f - i * 0.025f, 0.6f, 0, 0);
            pb.Box(D, 2.25f, 0.18f, 0.2f, 0, 0.78f, -3.68f);
            foreach (var sx in new[] { -0.85f, 0.85f }) {
                pb.Box(MATS.tail, 0.18f, 0.1f, 0.04f, sx, 1.5f, -3.77f);
                pb.Box(MATS.light, 0.12f, 0.08f, 0.04f, sx * 0.8f, 1.38f, -3.775f);
            }
            // Kotflügel über den Hinterrädern mit Trittfläche
            foreach (var sx in new[] { -1.0f, 1.0f }) FenderArc(pb, Y, sx, 0.8f, -1.65f, 0.95f, 0.72f, 0.2f, Mathf.PI - 0.25f, 7);
            pb.Box(D, 2.1f, 0.06f, 0.9f, 0, 1.73f, -2.85f);
            // Auspuff, Ansaugrohr, Geländer
            pb.Cyl(CH, 0.06f, 0.07f, 0.8f, 10, -0.45f, 2.6f, -2.6f);
            pb.Cyl(D, 0.07f, 0.07f, 0.05f, 10, -0.45f, 3.02f, -2.6f);
            pb.Cyl(D, 0.1f, 0.1f, 0.4f, 10, 0.4f, 2.4f, -2.0f);
            pb.Tube(S, 0.022f, P3(0.68f, 2.2f, -1.6f, 0.68f, 2.5f, -1.6f, 0.68f, 2.5f, -2.9f, 0.68f, 2.18f, -2.9f));
            // Kabine
            pb.RBox(Y, 1.35f, 0.26f, 1.45f, 0.06f, 0, 1.38f, -0.78f);
            foreach (var x in new[] { -0.64f, 0.64f }) {
                pb.BeamYZ(C, 0.07f, 0.08f, 1.5f, -0.02f, 3.1f, -0.14f, x);
                pb.Box(C, 0.07f, 1.6f, 0.08f, x, 2.3f, -1.5f);
            }
            pb.Box(C, 1.3f, 0.08f, 0.08f, 0, 1.55f, -0.03f);
            pb.RBox(Y, 1.48f, 0.14f, 1.65f, 0.06f, 0, 3.17f, -0.8f);
            foreach (var (x, z, d) in new[] { (-0.45f, 0.02f, 1), (0.45f, 0.02f, 1), (-0.45f, -1.62f, -1), (0.45f, -1.62f, -1) }) {
                pb.Box(C, 0.18f, 0.12f, 0.09f, x, 3.16f, z);
                pb.Box(MATS.light, 0.14f, 0.08f, 0.02f, x, 3.16f, z + d * 0.05f);
            }
            pb.Box(MATS.glass, 1.22f, 1.5f, 0.02f, 0, 2.3f, -0.08f, -0.08f, 0, 0);
            pb.Box(MATS.glass, 0.02f, 1.5f, 1.38f, 0.64f, 2.32f, -0.78f);
            pb.Box(MATS.glass, 0.02f, 1.5f, 1.38f, -0.64f, 2.32f, -0.78f);
            pb.Box(MATS.glass, 1.22f, 1.3f, 0.02f, 0, 2.4f, -1.5f);
            pb.RBox(C, 0.5f, 0.16f, 0.5f, 0.05f, 0, 1.75f, -0.95f);
            pb.RBox(C, 0.48f, 0.65f, 0.12f, 0.05f, 0, 2.1f, -1.2f, 0.15f, 0, 0);
            pb.Cyl(C, 0.18f, 0.18f, 0.04f, 14, 0, 2.15f, -0.45f, 0.9f, 0, 0); // Lenkrad
            pb.Box(D, 0.12f, 0.3f, 0.45f, 0.36f, 1.75f, -0.85f);
            pb.Box(C, 0.02f, 0.6f, 0.02f, 0.15f, 2.0f, 0.0f, 0, 0, 0.5f); // Wischer
            // Aufstieg links mit Haltegriff, Spiegel
            for (int i = 0; i < 3; i++) pb.Box(D, 0.36f, 0.04f, 0.22f, 0.9f, 0.55f + i * 0.32f, -0.5f);
            pb.Box(D, 0.04f, 1.1f, 0.04f, 1.06f, 0.9f, -0.5f);
            pb.Tube(S, 0.02f, P3(0.7f, 1.6f, -0.3f, 0.74f, 1.6f, -0.3f, 0.74f, 2.8f, -0.3f, 0.7f, 2.8f, -0.3f));
            foreach (var sx in new[] { -1, 1 }) {
                pb.Tube(S, 0.015f, P3(sx * 0.66f, 2.9f, -0.15f, sx * 0.95f, 2.95f, -0.15f));
                pb.Box(C, 0.04f, 0.24f, 0.16f, sx * 0.98f, 2.82f, -0.15f);
            }
            pb.Build(rear);
            this.beacon = Models.MakeBeacon(rear, 0, 3.24f, -1.2f);
            this.cabEye = new Vector3(0, 2.45f, -0.75f);
            // Vorderwagen: Rahmen, Hubgerüst-Türme, Kotflügel, Scheinwerfer
            var front = (this.frontG = Grp());
            front.SetParent(root, false);
            pb.Box(D, 1.1f, 0.55f, 2.2f, 0, 0.95f, 1.1f);
            pb.Box(D, 1.36f, 0.45f, 0.8f, 0, 1.25f, 0.5f);
            foreach (var sx in new[] { -0.62f, 0.62f }) pb.ProfileX(Y, P2(0.1f, 0.8f, 0.95f, 0.8f, 0.95f, 1.4f, 0.85f, 2.15f, 0.45f, 2.2f, 0.25f, 1.6f), 0.14f, sx);
            pb.CylX(S, 0.12f, 1.6f, 10, 0, 2.0f, 0.65f);
            foreach (var sx in new[] { -1.0f, 1.0f }) FenderArc(pb, D, sx, 0.8f, 1.65f, 0.95f, 0.68f, 0.55f, Mathf.PI - 0.55f, 5);
            foreach (var sx in new[] { -0.55f, 0.55f }) {
                pb.Box(C, 0.2f, 0.15f, 0.12f, sx, 1.62f, 1.1f);
                pb.Box(MATS.light, 0.16f, 0.11f, 0.02f, sx, 1.62f, 1.17f);
            }
            pb.Build(front);
            // Räder
            wheels.Clear();
            var wr = 0.8f;
            foreach (var (g, z) in new[] { (front, 1.65f), (rear, -1.65f) }) {
                foreach (var sx in new[] { -1, 1 }) {
                    var w = Models.MakeWheel(wr, 0.6f, MATS.yellow, 0.55f, 18);
                    w.root.SetPos(sx * 1.0f, wr, z);
                    w.root.SetParent(g, false);
                    this.wheels.Add(w);
                }
            }
            this.wheelR = wr;
            // Hubarm
            var arm = (this.armG = Grp());
            arm.SetPos(0, 2.0f, 0.65f);
            arm.SetParent(front, false);
            foreach (var sx in new[] { -0.62f, 0.62f }) pb.BeamYZ(Y, 0.2f, 0.42f, 0, 0, -0.35f, 2.75f, sx);
            pb.RBox(Y, 1.4f, 0.3f, 0.32f, 0.08f, 0, -0.2f, 1.4f);
            pb.CylX(S, 0.1f, 1.5f, 8, 0, 0, 0);
            pb.CylX(S, 0.08f, 1.5f, 8, 0, -0.35f, 2.75f);
            foreach (var sx in new[] { -0.62f, 0.62f }) pb.Box(D, 0.24f, 0.1f, 0.3f, sx, -0.08f, 1.4f); // Zylinderaugen
            pb.Build(arm);
            // Schaufel
            var bk = (this.bucketG = Grp());
            bk.SetPos(0, -0.35f, 2.75f);
            bk.SetParent(arm, false);
            var bw = 2.7f;
            // Profil: Drehpunkt hinten oben, Öffnung nach vorne (+Z)
            pb.ProfileX(MATS.yellowDirty, P2(0.05f, 0.25f, -0.1f, 0.0f, -0.1f, -0.7f, 0.1f, -1.0f, 0.75f, -1.08f, 1.15f, -1.1f, 1.15f, -1.0f, 0.75f, -0.98f, 0.15f, -0.9f, 0.02f, -0.65f, 0.02f, 0.05f, 0.12f, 0.3f), bw);
            foreach (var sx in new[] { -bw / 2f, bw / 2f }) pb.ProfileX(MATS.yellowDirty, P2(-0.1f, 0.3f, -0.12f, -0.72f, 0.1f, -1.05f, 1.15f, -1.1f, 0.6f, 0.0f), 0.05f, sx);
            pb.Box(MATS.bucketWear, bw, 0.06f, 0.2f, 0, -1.08f, 1.12f);
            pb.Build(bk);
            bucket = new Bucket(this, bucketG, 2.8f, bw, new Vector3(0, -1.08f, 1.2f), new Vector3(0, -0.95f, 0.1f),
                new Vector3(0, 0.55f, 1).normalized, new Vector3(0, -0.05f, 1).normalized, 45,
                new Vector3(0, -0.6f, 0.6f), new Vector3(1.25f, 0.5f, 0.6f), 0.14f);
            cLiftL = new HydCylinder(0.1f, 0.06f, 1.0f); cLiftR = new HydCylinder(0.1f, 0.06f, 1.0f); cTilt = new HydCylinder(0.12f, 0.07f, 1.1f);
            cSteerL = new HydCylinder(0.06f, 0.035f, 0.45f, MATS.dark); cSteerR = new HydCylinder(0.06f, 0.035f, 0.45f, MATS.dark);
            ApplyJoints();
        }

        void ApplyJoints()
        {
            frontG.SetRot(Th.Yaw(steer));
            armG.SetRot(Th.Euler(-lift, 0, 0));
            // Parallelführung: Schaufelwinkel relativ zum Arm ausgleichen
            bucketG.SetRot(Th.Euler(lift - tiltA, 0, 0));
        }

        void UpdateCylinders()
        {
            cLiftL.Update(WP(frontG, 0.62f, 1.0f, 0.2f), WP(armG, 0.62f, -0.3f, 1.4f));
            cLiftR.Update(WP(frontG, -0.62f, 1.0f, 0.2f), WP(armG, -0.62f, -0.3f, 1.4f));
            cTilt.Update(WP(frontG, 0, 1.55f, 0.95f), WP(bucketG, 0, 0.15f, -0.05f));
            cSteerL.Update(WP(rearG, 0.55f, 1.0f, -0.6f), WP(frontG, 0.5f, 1.0f, 0.35f));
            cSteerR.Update(WP(rearG, -0.55f, 1.0f, -0.6f), WP(frontG, -0.5f, 1.0f, 0.35f));
        }

        public override Controls GetControls()
        {
            bool iso = Game.ISO;
            return Ctl(new[] { "Vor", "Zurück", "Lenken L", "Lenken R" }, new[] { iso ? "Senken" : "Heben", iso ? "Heben" : "Senken", "Ankippen", "Auskippen" });
        }

        public override void Update(float dt, InputState? inp)
        {
            bool iso = Game.ISO;
            float thr = 0, st = 0, lf = 0, tl = 0;
            if (inp != null)
            {
                var i = inp.Value;
                thr = i.ly; st = i.lx;
                lf = iso ? -i.ry : i.ry;
                tl = -i.rx;
            }
            float res = bucket.resist;
            liftV = U.Approach(liftV, lf * 0.38f * (1 - res * 0.5f), dt * 1.8f);
            tiltV = U.Approach(tiltV, tl * 0.9f, dt * 4);
            float p0 = lift, p1 = tiltA;
            float px = pos.x, pz = pos.z, pyaw = yaw;
            lift = U.Clamp(lift + liftV * dt, -0.27f, 1.05f);
            tiltA = U.Clamp(tiltA + tiltV * dt, -1.15f, 0.75f);
            Drive(dt, thr, st, res * 0.6f);
            ApplyJoints();
            UpdateGround(dt);
            bucket.ComputePoints(dt);
            bucket.Update(dt);
            bool blocked = bucket.blocked || bucket.WouldBlock();
            if (blocked)
            {
                lift = p0; tiltA = p1;
                liftV = 0; tiltV = 0;
                pos.x = px; pos.z = pz; yaw = pyaw;
                if (speed > 0) speed = 0;
                ApplyJoints();
                UpdateGround(0);
                bucket.ComputePoints(0);
            }
            bucket.CommitDepth();
            UpdateCylinders();
            // Räder drehen
            foreach (var w in wheels) w.SetSpin(w.spinA + speed * dt / wheelR);
            hyd = U.Clamp(Mathf.Abs(lf) + Mathf.Abs(tl) * 0.6f, 0, 1);
            load = U.Clamp(res + (blocked ? 0.6f : 0) + Mathf.Abs(thr) * 0.3f, 0, 1);
            UpdateCommon(dt, 0.12f + Mathf.Abs(thr) * 0.65f + hyd * 0.5f + load * 0.3f);
        }

        public override Vector3 CameraTarget() => new Vector3(pos.x + Mathf.Sin(yaw) * 1.5f, pos.y + 2.0f, pos.z + Mathf.Cos(yaw) * 1.5f);
        public override void Cabin(out Vector3 eye, out Vector3 look)
        {
            eye = WP(rearG, cabEye);
            look = WD(root, new Vector3(0, -0.2f, 1));
        }
        public override List<(string, string, string, bool)> Hud()
        {
            var b = bucket;
            return new List<(string, string, string, bool)>
            {
                ("Schaufel", $"{F(b.load, 2)} / {F(b.cap, 1)} m³", b.spillT > 0 && b.load > 0.02f ? "verliert Material!" : b.load > 0.02f ? MatName(b.mat) : "leer", false),
                ("Tempo", $"{F(Mathf.Abs(speed) * 3.6f, 1)} km/h", speed < -0.1f ? "rückwärts" : "", false),
                ("Hubhöhe", $"{F(b.tip.y - pos.y, 1)} m", "Schneidkante", false),
            };
        }
        public override void Draw() => bucket.Draw();
    }

    // ---------------- Lkw-Fahrgestell ----------------
    public abstract class Truck : Vehicle
    {
        public override bool SoundReverse => speed < -0.1f;
        protected Transform chassis;
        protected readonly List<Wheel> steerWheels = new List<Wheel>();

        protected Truck(VOpt o) : base(o)
        {
            wheelbase = 4.2f;
            accel = 1.9f;
        }
        public static VOpt Defaults(VOpt o)
        {
            if (o.hl == 0) o.hl = 2.6f;
            if (o.hw == 0) o.hw = 1.0f;
            if (o.colHL == 0) o.colHL = 4.3f;
            if (o.colHW == 0) o.colHW = 1.3f;
            if (o.colOff == 0) o.colOff = 0.1f;
            if (o.maxSpeed == 0) o.maxSpeed = 11;
            if (o.revSpeed == 0) o.revSpeed = 3;
            if (o.height == 3) o.height = 3.4f;
            if (o.exhaust == null) o.exhaust = new Vector3(-0.9f, 3.4f, 2.2f);
            return o;
        }

        // Kipper-Fahrerhaus im Stil eines modernen schweren Bau-Lkw (kantiges Tagesfahrerhaus,
        // großer dunkler Grill, Scheinwerfer mit V-Tagfahrlicht, Stahlstoßfänger mit Unterfahrschutz),
        // 8x4: zwei gelenkte Vorderachsen und Tandem hinten. Kein Markenzeichen.
        protected void BuildChassis(Material cabMat, Material accent)
        {
            var pb = new PartBuilder();
            Material D = MATS.dark, B = MATS.black, S = MATS.steel, CM = cabMat, A = accent, CH = MATS.chrome;
            var ch = (this.chassis = Grp());
            ch.SetParent(root, false);
            var AX = new[] { 3.3f, 1.85f, -1.5f, -2.85f };
            // Leiterrahmen mit Querträgern und Achsen
            foreach (var sx in new[] { -0.42f, 0.42f }) pb.Box(D, 0.14f, 0.3f, 8.0f, sx, 0.95f, -0.3f);
            foreach (var z in new[] { 3.9f, 2.6f, 1.1f, -0.3f, -1.5f, -2.85f, -4.1f }) pb.Box(D, 0.84f, 0.18f, 0.12f, 0, 0.95f, z);
            foreach (var z in AX) pb.CylX(D, 0.08f, 2.0f, 6, 0, 0.55f, z);
            foreach (var z in new[] { -1.5f, -2.85f }) pb.Box(D, 0.5f, 0.36f, 0.5f, 0, 0.55f, z); // Differentiale
            // Fahrerhaus: Seitenprofil mit geneigter Frontscheibe, kantig
            float CW = 2.32f, FZ = 4.12f;
            pb.ProfileX(CM, P2(2.2f, 1.28f, FZ, 1.28f, FZ, 2.16f, 4.09f, 2.22f, 3.96f, 3.12f, 3.86f, 3.3f, 2.26f, 3.3f, 2.2f, 3.22f), CW);
            // Dach mit leicht abgesetzter Kappe
            pb.RBox(CM, CW - 0.1f, 0.1f, 1.5f, 0.05f, 0, 3.34f, 3.02f);
            // Blaue Zierlinie rundum (Seiten und Front unter dem Grill)
            foreach (var sx in new[] { -1, 1 }) {
                pb.Box(A, 0.012f, 0.13f, 1.9f, sx * (CW / 2f + 0.006f), 1.56f, 3.17f);
                pb.Box(A, 0.012f, 0.035f, 1.9f, sx * (CW / 2f + 0.006f), 1.7f, 3.17f);
            }
            // Ecken der Front leicht abgerundet (senkrechte Kantenleisten)
            foreach (var sx in new[] { -1, 1 }) pb.Cyl(CM, 0.07f, 0.07f, 0.88f, 8, sx * (CW / 2f - 0.03f), 1.72f, FZ - 0.03f);
            // Sonnenblende über der Scheibe
            pb.Box(D, CW - 0.04f, 0.05f, 0.36f, 0, 3.2f, 4.0f, -0.22f, 0, 0);
            foreach (var x in new[] { -0.75f, -0.25f, 0.25f, 0.75f }) pb.Box(MATS.beacon, 0.14f, 0.06f, 0.07f, x, 3.26f, 4.12f);
            // Grill: große dunkle Fläche mit waagrechten Lamellen und Rahmen
            pb.Box(B, 1.66f, 0.62f, 0.03f, 0, 1.83f, FZ + 0.012f);
            for (int i = 0; i < 6; i++) pb.Box(i == 3 ? CH : S, 1.58f, i == 3 ? 0.07f : 0.045f, 0.03f, 0, 1.58f + i * 0.1f, FZ + 0.03f);
            pb.Box(CH, 1.74f, 0.04f, 0.04f, 0, 2.15f, FZ + 0.02f);
            foreach (var sx in new[] { -1, 1 }) pb.Box(S, 0.05f, 0.62f, 0.04f, sx * 0.85f, 1.83f, FZ + 0.02f);
            // Tritt im Grill zum Scheibenputzen + Griffe an der A-Säule
            pb.Box(S, 0.7f, 0.04f, 0.16f, 0, 1.52f, FZ + 0.08f);
            foreach (var sx in new[] { -1, 1 }) pb.Tube(B, 0.022f, P3(sx * 1.12f, 2.3f, 4.08f, sx * 1.17f, 2.32f, 4.02f, sx * 1.17f, 2.95f, 3.92f));
            // Scheinwerfer in den unteren Ecken mit V-förmigem Tagfahrlicht
            foreach (var sx in new[] { -1, 1 }) {
                pb.Box(B, 0.3f, 0.3f, 0.04f, sx * 1.0f, 1.43f, FZ + 0.015f);
                pb.Box(A, 0.3f, 0.07f, 0.03f, sx * 1.0f, 1.31f, FZ + 0.03f);
            }
            // Stoßfänger: dreiteilig aus Stahl, mittig Abschleppbolzen, darunter Unterfahrschutz
            pb.RBox(D, 1.3f, 0.32f, 0.26f, 0.05f, 0, 1.06f, FZ + 0.08f);
            foreach (var sx in new[] { -1, 1 }) {
                pb.RBox(D, 0.56f, 0.32f, 0.26f, 0.05f, sx * 0.92f, 1.06f, FZ + 0.02f, 0, sx * 0.12f, 0);
                pb.Box(B, 0.22f, 0.04f, 0.16f, sx * 0.95f, 0.94f, FZ + 0.12f); // Trittmulde in der Ecke
                pb.Box(MATS.light, 0.16f, 0.07f, 0.02f, sx * 0.88f, 1.08f, FZ + 0.16f); // Nebelscheinwerfer
            }
            pb.Box(S, 0.18f, 0.12f, 0.12f, 0, 1.0f, FZ + 0.23f);
            pb.Cyl(S, 0.04f, 0.04f, 0.22f, 8, 0, 1.0f, FZ + 0.27f);
            pb.BeamYZ(S, 1.9f, 0.06f, 0.88f, FZ + 0.06f, 0.56f, FZ - 0.55f);
            foreach (var sx in new[] { -0.7f, 0.7f }) pb.Box(S, 0.06f, 0.12f, 0.5f, sx, 0.68f, FZ - 0.25f, 0.55f, 0, 0);
            // Wischer
            foreach (var sx in new[] { -0.5f, 0.5f }) pb.Box(B, 0.72f, 0.025f, 0.03f, sx, 2.27f, 4.11f, 0, 0, sx * 0.12f);
            foreach (var sx in new[] { -1, 1 }) {
                var X = sx * (CW / 2f);
                // Türfugen, Griffe, Fensterrahmen
                pb.Box(D, 0.012f, 1.86f, 0.02f, X + sx * 0.006f, 2.25f, 2.75f);
                pb.Box(D, 0.012f, 1.0f, 0.02f, X + sx * 0.006f, 1.78f, 4.0f);
                pb.Box(D, 0.012f, 0.02f, 1.25f, X + sx * 0.006f, 1.29f, 3.38f);
                pb.Box(S, 0.03f, 0.04f, 0.2f, X + sx * 0.02f, 2.2f, 2.95f);
                // Einstiegstreppe hinter der Lenkachse
                pb.Box(B, 0.34f, 0.05f, 0.5f, sx * 1.04f, 1.0f, 2.55f);
                pb.Box(B, 0.34f, 0.05f, 0.5f, sx * 1.04f, 0.62f, 2.55f);
                pb.Box(D, 0.04f, 0.48f, 0.52f, X + sx * 0.02f, 0.84f, 2.55f);
                pb.Tube(B, 0.02f, P3(X + sx * 0.03f, 1.4f, 2.3f, X + sx * 0.05f, 2.6f, 2.3f));
                // Große Spiegel an Rohrauslegern, Weitwinkel darunter, Rampenspiegel vorn
                pb.Tube(B, 0.022f, P3(X, 3.0f, 3.85f, X + sx * 0.3f, 3.05f, 3.9f, X + sx * 0.3f, 2.2f, 3.95f, X, 2.25f, 3.9f));
                pb.RBox(B, 0.07f, 0.48f, 0.26f, 0.05f, X + sx * 0.36f, 2.74f, 3.95f);
                pb.RBox(B, 0.07f, 0.24f, 0.24f, 0.04f, X + sx * 0.32f, 2.3f, 4.0f);
                pb.RBox(B, 0.26f, 0.06f, 0.2f, 0.03f, sx * 0.85f, 3.3f, 4.22f);
                // Kotflügel über beiden Lenkachsen, Spritzlappen
                foreach (var z in new[] { 3.3f, 1.85f }) {
                    FenderArc(pb, B, sx * 1.02f, 0.53f, z, 0.64f, 0.5f, 0.08f, 0.9f, 3);
                    FenderArc(pb, B, sx * 1.02f, 0.53f, z, 0.64f, 0.5f, Mathf.PI - 0.9f, Mathf.PI - 0.08f, 3);
                }
                pb.Box(B, 0.5f, 0.04f, 2.15f, sx * 1.02f, 1.17f, -2.17f);
                pb.Box(B, 0.46f, 0.5f, 0.02f, sx * 1.02f, 0.7f, -3.5f);
                pb.Box(B, 0.46f, 0.4f, 0.02f, sx * 1.02f, 0.75f, 1.05f);
                // Seitenschutz zwischen den Achsen, Seitenmarkierungsleuchten
                pb.Box(D, 0.04f, 0.05f, 2.0f, sx * 1.08f, 0.88f, 0.25f);
                pb.Box(D, 0.04f, 0.05f, 2.0f, sx * 1.08f, 0.62f, 0.25f);
                foreach (var z in new[] { 0.9f, -0.6f, -2.2f }) pb.Box(MATS.beacon, 0.03f, 0.06f, 0.1f, sx * 1.1f, 0.9f, z);
            }
            // Tank (rund) und Batteriekasten zwischen 2. Achse und Tandem, Auspuff und Luftansaugung hinter dem Haus
            pb.Cyl(S, 0.27f, 0.27f, 1.1f, 16, 0.8f, 0.98f, 0.25f, Mathf.PI / 2f, 0, 0);
            pb.Box(B, 0.5f, 0.45f, 0.8f, -0.82f, 0.98f, 0.25f);
            pb.Cyl(CH, 0.07f, 0.07f, 1.4f, 10, -0.92f, 2.9f, 2.06f);
            pb.Box(S, 0.2f, 0.6f, 0.06f, -0.92f, 2.6f, 2.14f);
            pb.RBox(D, 0.34f, 1.3f, 0.28f, 0.08f, 0.92f, 2.6f, 2.04f);
            pb.RBox(D, 0.4f, 0.12f, 0.4f, 0.05f, 0.92f, 3.3f, 2.04f);
            // Rückleuchten-Träger
            pb.Box(B, 2.3f, 0.12f, 0.08f, 0, 1.0f, -4.28f);
            pb.Build(ch);
            // Glas: Frontscheibe geneigt, Seitenfenster mit nach vorn abfallender Unterkante
            pb.Box(MATS.glass, 2.1f, 0.86f, 0.02f, 0, 2.67f, 4.04f, -0.135f, 0, 0);
            var win = P2(2.95f, 2.34f, 3.5f, 2.34f, 3.74f, 2.08f, 3.97f, 2.08f, 3.87f, 3.0f, 2.95f, 3.0f);
            foreach (var sx in new[] { -1, 1 }) pb.ProfileX(MATS.glass, win, 0.02f, sx * (CW / 2f + 0.008f));
            pb.Build(ch);
            foreach (var sx in new[] { -1, 1 }) {
                pb.Box(MATS.light, 0.17f, 0.13f, 0.03f, sx * 1.05f, 1.44f, FZ + 0.04f);
                // V-Tagfahrlicht: zwei schräge Leisten innen am Scheinwerfer
                foreach (var k in new[] { -1, 1 }) pb.Box(MATS.light, 0.022f, 0.2f, 0.02f, sx * 0.9f + k * 0.038f, 1.45f, FZ + 0.045f, 0, 0, -k * 0.38f);
                pb.Box(MATS.tail, 0.25f, 0.15f, 0.05f, sx * 1.2f, 1.0f, -4.33f);
            }
            pb.Build(ch);
            this.beacon = Models.MakeBeacon(ch, 0.62f, 3.42f, 3.3f);
            this.cabEye = new Vector3(0.55f, 2.78f, 3.15f);
            // Räder: zwei Lenkachsen vorn (hintere lenkt weniger), Tandem hinten
            wheels.Clear();
            steerWheels.Clear();
            float r = 0.53f, rearMid = (AX[2] + AX[3]) / 2f;
            foreach (var z in AX) {
                foreach (var sx in new[] { -1, 1 }) {
                    var w = Models.MakeWheel(r, 0.42f, MATS.steel, 0.6f, 20);
                    w.root.SetPos(sx * 1.02f, r, z);
                    w.root.SetParent(ch, false);
                    this.wheels.Add(w);
                    if (z > 0) {
                        w.steerK = (z - rearMid) / (AX[0] - rearMid);
                        this.steerWheels.Add(w);
                    }
                }
            }
            this.wheelR = r;
        }

        protected virtual void SpinWheels(float dt)
        {
            foreach (var w in wheels) w.SetSpin(w.spinA + speed * dt / wheelR);
            foreach (var w in steerWheels)
                w.root.SetRot(Th.Yaw(!float.IsNaN(w.steerK) && w.steerK != 0 ? Mathf.Atan(Mathf.Tan(steer) * w.steerK) : steer));
        }
        protected static string[] ControlsBase() => new[] { "Gas", "Bremse/Rück", "Lenken L", "Lenken R" };
        public override Vector3 CameraTarget() => new Vector3(pos.x, pos.y + 2.4f, pos.z);
        public override void Cabin(out Vector3 eye, out Vector3 look)
        {
            eye = WP(root, cabEye);
            look = WD(root, new Vector3(0, -0.12f, 1));
        }
    }

    // ---------------- Dreiseitenkipper / Muldenkipper ----------------
    public class DumpTruck : Truck, ICatcher
    {
        public float bedA, bedV, cargo;
        public int cargoMat = MAT.SOIL;
        public readonly float cap;
        float spillAcc;
        protected Transform bedG, gateG;
        protected float bedL, bedW, bedH;
        protected BedHeap heap;
        protected HydCylinder ram;
        PourStream stream;
        protected Vector3 ramA = new Vector3(0, 1.05f, 1.45f), ramB = new Vector3(0, 0.05f, 5.2f);

        public DumpTruck(float x, float z, float yaw) : this(Defaults(new VOpt { name = "Kipper-Lkw", shortName = "Kipper", x = x, z = z, yaw = yaw, mass = 13, idle = 650, rmax = 1900, vol = 0.9f }), 12) { }
        protected DumpTruck(VOpt o, float cap) : base(o)
        {
            this.cap = cap;
            Build();
            W.catchers.Add(this);
            stream = new PourStream(this);
        }

        // Oberkante der Ladung unter Punkt p (Welt, Browser-Raum), wenn p in der Mulde liegt
        public bool BedTop(Vector3 p, out float y)
        {
            y = 0;
            var l = LoadFxUtil.ToLocal(bedG, p);
            if (Mathf.Abs(l.x) > heap.W / 2 || l.z < heap.z0 || l.z > heap.z0 + heap.L) return false;
            float top = heap.fy + heap.HeightAt(l.x, l.z);
            if (l.y > top + 0.02f || l.y < heap.fy - 0.5f) return false;
            y = WP(bedG, l.x, top, l.z).y;
            return true;
        }

        protected virtual void Build()
        {
            BuildChassis(MATS.white, MATS.blue);
            var pb = new PartBuilder();
            Material Y = MATS.blue, D = MATS.dark;
            // Mulde mit Kipppunkt am Heck
            var bed = (this.bedG = Grp());
            bed.SetPos(0, 1.2f, -3.85f);
            bed.SetParent(this.chassis, false);
            float L = 5.4f, Wd = 2.4f, H = 1.15f;
            bedL = L; bedW = Wd; bedH = H;
            pb.Box(Y, Wd, 0.12f, L, 0, 0.06f, L / 2f + 0.15f);
            pb.Box(Y, 0.08f, H, L, Wd / 2f - 0.04f, H / 2f + 0.1f, L / 2f + 0.15f);
            pb.Box(Y, 0.08f, H, L, -Wd / 2f + 0.04f, H / 2f + 0.1f, L / 2f + 0.15f);
            pb.Box(Y, Wd, H + 0.35f, 0.1f, 0, (H + 0.35f) / 2f + 0.1f, L + 0.15f);
            pb.Box(Y, Wd, 0.1f, 0.6f, 0, H + 0.4f, L + 0.45f); // Schutzdach
            for (int i = 1; i < 5; i++) {
                pb.Box(D, 0.1f, H * 0.9f, 0.1f, Wd / 2f + 0.03f, H / 2f + 0.1f, 0.15f + (L * i) / 5f);
                pb.Box(D, 0.1f, H * 0.9f, 0.1f, -Wd / 2f - 0.03f, H / 2f + 0.1f, 0.15f + (L * i) / 5f);
            }
            // Obergurt und Bodenkante (Stahlprofile), Hilfsrahmen unter der Mulde
            foreach (var sx in new[] { -1, 1 }) {
                pb.Box(MATS.steel, 0.14f, 0.1f, L + 0.02f, sx * (Wd / 2f + 0.01f), H + 0.12f, L / 2f + 0.15f);
                pb.Box(D, 0.12f, 0.12f, L, sx * (Wd / 2f - 0.02f), 0.06f, L / 2f + 0.15f);
                pb.Box(D, 0.14f, 0.16f, L - 0.3f, sx * 0.42f, -0.06f, L / 2f + 0.2f);
            }
            pb.Build(bed);
            // Heckklappe (hängt oben)
            var gate = (this.gateG = Grp());
            gate.SetPos(0, H + 0.1f, 0.1f);
            gate.SetParent(bed, false);
            pb.Box(Y, Wd, H, 0.08f, 0, -H / 2f, 0);
            pb.Build(gate);
            // Ladung: Haufen als Höhenfeld mit Brocken obenauf
            heap = new BedHeap(bed, Wd - 0.2f, L - 0.25f, 0.275f, 0.12f);
            this.ram = new HydCylinder(0.13f, 0.09f, 1.0f, MATS.steel);
        }

        public override float PayloadMass() => cargo * (cargoMat >= 0 && cargoMat < MAT.Density.Length ? MAT.Density[cargoMat] : 1.6f);

        // Fängt fallendes Material in der Mulde auf
        public bool TryCatch(Falling o)
        {
            if (o.mat == MAT.CONCRETE && o.vol <= 0) return false;
            float L = bedL, Wd = bedW, Hw = bedH;
            var v = Th.P(bedG.InverseTransformPoint(Th.P(o.x, o.y, o.z)));
            if (v.z < 0.2f || v.z > L + 0.1f || v.y < -0.4f) return false;
            float ax = Mathf.Abs(v.x), inner = Wd / 2 - 0.05f;
            bool rim = false;
            if (ax > Wd / 2 + 0.22f) return false;
            if (ax > inner)
            {
                if (ax > Wd / 2 + 0.02f || v.y > Hw - 0.2f)
                {
                    // schlägt auf die Bordwand-Oberkante und rutscht nach innen
                    if (v.y > Hw + 0.25f || v.y < Hw - 0.2f) return false;
                    rim = true;
                }
                v.x = Mathf.Sign(v.x) * (inner - 0.08f);
            }
            float top = heap.fy + heap.HeightAt(v.x, v.z);
            if (!rim && v.y > top + 0.25f) return false;
            // Schau-Klumpen des Schüttstroms verschwinden einfach im Haufen
            if (o.vol <= 0) return true;
            if (cargo >= cap * 1.05f)
            {
                // überläuft seitlich
                o.vx += v.x > 0 ? 1.5f : -1.5f;
                return false;
            }
            if (cargo < 0.05f || o.vol > cargo * 0.1f) cargoMat = o.mat;
            // landet genau dort, wo es hinfällt; Brocken bleiben obenauf liegen
            heap.AddAt(v.x, v.z, o.vol, cargoMat);
            if (o is Clod c) heap.AddChunk(v.x, v.z, c.r * 0.85f, c.col, c.q);
            else if (o is SoilParticles.Crumb cr && cr.sz > 0.08f && o.mat != MAT.CONCRETE && o.mat != MAT.HOTMIX && U.Rand() < 0.35f) heap.AddChunk(v.x, v.z, cr.sz * 0.9f, cr.col);
            cargo += o.vol;
            return true;
        }

        public override Controls GetControls() => Ctl(ControlsBase(), new[] { "Mulde heben", "Mulde senken", "", "" });

        public override void Update(float dt, InputState? inp)
        {
            float thr = 0, st = 0, bd = 0;
            if (inp != null) { var i = inp.Value; thr = i.ly; st = i.lx; bd = i.ry; }
            Drive(dt, thr, st, 0);
            UpdateGround(dt);
            bedV = U.Approach(bedV, bd > 0.2f ? 0.16f : bd < -0.2f ? -0.22f : 0, dt * 1.5f);
            bedA = U.Clamp(bedA + bedV * dt, 0, 0.9f);
            if (bedA <= 0 || bedA >= 0.9f) bedV = 0;
            bedG.SetRot(Th.Euler(-bedA, 0, 0));
            gateG.SetRot(Th.Euler(bedA * 0.92f, 0, 0));
            // Abkippen: Material rutscht ab ca. 22°
            bool dumping = false;
            if (cargo > 0 && bedA > 0.38f)
            {
                dumping = true;
                float flow = Mathf.Min(cargo, cap * 0.32f * (bedA - 0.36f) * dt * 2);
                cargo -= flow;
                spillAcc += flow;
                // breiter Erdstrom über die Heckkante
                stream.Emit(WP(bedG, 0, 0.3f, -0.12f), WD(bedG, Vector3.right) * (bedW * 0.4f), -Forward * 1.1f + Vector3.down * 0.3f, flow / Mathf.Max(dt, 1e-3f), cap * 0.35f, 0.35f, cargoMat);
                const float chunk = 0.05f;
                while (spillAcc > chunk)
                {
                    spillAcc -= chunk;
                    var p = WP(bedG, (U.Rand() - 0.5f) * 2.0f, 0.25f + U.Rand() * 0.3f, -0.1f);
                    var dir = Forward;
                    if (W.clods != null && cargoMat != MAT.CONCRETE && cargoMat != MAT.HOTMIX && U.Rand() < 0.45f)
                        W.clods.Spawn(p.x, p.y + 0.1f, p.z, -dir.x * 1.4f + (U.Rand() - 0.5f) * 0.6f, -0.2f, -dir.z * 1.4f + (U.Rand() - 0.5f) * 0.6f, chunk * (1.5f + U.Rand() * 2.5f), cargoMat);
                    else W.soil.Spawn(p.x, p.y, p.z, -dir.x * 1.2f + (U.Rand() - 0.5f) * 0.6f, -0.3f, -dir.z * 1.2f + (U.Rand() - 0.5f) * 0.6f, chunk, cargoMat, 0.05f + U.Rand() * 0.09f);
                }
                if (U.Rand() < 0.2f) Fx.Shot("soil", 1, 0.15f);
                if (U.Rand() < 0.1f) W.effects.Dust(pos.x - fwd.x * 5, pos.y + 0.5f, pos.z - fwd.z * 5, 2, 0x9b8a70, 1.4f);
            }
            // Heißes Mischgut dampft
            if (cargoMat == MAT.HOTMIX && cargo > 0.5f && U.Rand() < dt * 2.5f)
            {
                var p = WP(bedG, (U.Rand() - 0.5f) * 1.6f, 1.3f, 1 + U.Rand() * 4);
                W.effects.Dust(p.x, p.y, p.z, 1, 0xe4e2dc, 0.7f);
            }
            float f = cargo / cap;
            heap.Update(dt, cargo, cargoMat, bedA, dumping);
            stream.Update(dt);
            ram.Update(WP(chassis, ramA), WP(bedG, ramB));
            ram.SetVisible(bedA > 0.02f);
            SpinWheels(dt);
            hyd = Mathf.Abs(bedV) * 5;
            load = U.Clamp(Mathf.Abs(thr) * (0.4f + f * 0.5f) + hyd * 0.4f, 0, 1);
            UpdateCommon(dt, 0.1f + Mathf.Abs(thr) * 0.6f + Mathf.Abs(speed) / maxSpeed * 0.3f + hyd * 0.4f);
        }

        public override List<(string, string, string, bool)> Hud()
        {
            float t = PayloadMass();
            return new List<(string, string, string, bool)>
            {
                ("Ladung", $"{F(cargo, 1)} / {cap.ToString(IC)} m³", cargo > 0.05f ? $"{MatName(cargoMat)}, {F(t, 1)} t" : "leer", false),
                ("Tempo", $"{F(Mathf.Abs(speed) * 3.6f, 0)} km/h", speed < -0.1f ? "rückwärts" : "", false),
                ("Mulde", $"{Mathf.RoundToInt(bedA * 180 / Mathf.PI)}°", t > 15 ? "überladen!" : "", false),
            };
        }
        public override void Draw() => heap.Draw();
    }

    // ---------------- Knickgelenkter Dumper (6×6, Muldenkipper fürs Gelände) ----------------
    // Vorderwagen mit Kabine und Motor lenkt über das Knickgelenk, Hinterwagen mit Pendel-Tandemachse und Mulde.
    public class ArticulatedDumper : DumpTruck
    {
        Transform rearG, frontG;
        HydCylinder[] steerCyl;

        public ArticulatedDumper(float x, float z, float yaw) : base(Defaults(new VOpt
        {
            name = "Knickgelenkter Dumper", shortName = "Dumper", kind = "articulated", x = x, z = z, yaw = yaw, mass = 20,
            hl = 2.45f, hw = 1.1f, colHL = 4.45f, colHW = 1.35f, colOff = 0.25f, maxSpeed = 10, revSpeed = 4, height = 3.6f, idle = 680, rmax = 2050,
        }), 15)
        {
            wheelbase = 4.9f;
            accel = 1.7f;
            tireW = 0.66f;
        }

        protected override void Build()
        {
            var pb = new PartBuilder();
            Material Y = MATS.yellow, D = MATS.dark, B = MATS.black, S = MATS.steel, CH = MATS.chrome;
            float R = 0.78f, TW = 0.62f;
            // ----- Hinterwagen (Ursprung) -----
            var rear = (this.chassis = this.rearG = Grp());
            rear.SetParent(root, false);
            pb.Box(D, 0.9f, 0.6f, 0.5f, 0, 1.0f, 0.75f);
            foreach (var sx in new[] { -0.4f, 0.4f }) pb.Box(D, 0.25f, 0.4f, 4.7f, sx, 1.05f, -1.65f);
            foreach (var z in new[] { -0.6f, -2.45f, -3.9f }) pb.Box(D, 0.8f, 0.2f, 0.14f, 0, 1.05f, z);
            // Pendel-Tandem: Achsen und Schwingen
            foreach (var z in new[] { -1.75f, -3.15f }) {
                pb.CylX(D, 0.15f, 2.0f, 8, 0, R, z);
                pb.RBox(D, 0.5f, 0.45f, 0.5f, 0.08f, 0, R, z);
            }
            foreach (var sx in new[] { -0.66f, 0.66f }) {
                pb.RBox(D, 0.2f, 0.32f, 1.95f, 0.1f, sx, R + 0.05f, -2.45f);
                pb.CylX(S, 0.12f, 0.3f, 10, sx, R + 0.05f, -2.45f);
            }
            // Kotflügel über dem Tandem, Rückleuchten, Anhängebock
            foreach (var sx in new[] { -1.1f, 1.1f }) {
                pb.Box(D, 0.74f, 0.05f, 2.7f, sx, R + 0.92f, -2.45f);
                pb.Box(D, 0.74f, 0.05f, 0.5f, sx, R + 0.75f, -0.95f, 0.6f, 0, 0);
                pb.Box(D, 0.74f, 0.05f, 0.5f, sx, R + 0.75f, -3.95f, -0.6f, 0, 0);
                pb.Box(D, 0.05f, 0.3f, 2.6f, sx + Mathf.Sign(sx) * 0.37f, R + 0.8f, -2.45f);
            }
            foreach (var sx in new[] { -0.75f, 0.75f }) {
                pb.Box(B, 0.3f, 0.2f, 0.08f, sx, 1.15f, -4.05f);
                pb.Box(MATS.tail, 0.22f, 0.12f, 0.04f, sx, 1.15f, -4.1f);
            }
            pb.Box(D, 0.5f, 0.25f, 0.3f, 0, 0.85f, -4.05f);
            pb.Build(rear);
            // ----- Mulde: Drehpunkt hinten, offenes Heck mit hochgezogenem Boden, Schutzdach vorne -----
            var bed = (this.bedG = Grp());
            bed.SetPos(0, 1.72f, -3.95f);
            bed.SetParent(rear, false);
            float L = 4.8f, Wd = 2.5f, H = 1.3f;
            bedL = L; bedW = Wd; bedH = H;
            pb.Box(Y, Wd, 0.14f, L - 0.5f, 0, 0.07f, L / 2f + 0.25f);
            pb.Box(Y, Wd, 0.14f, 0.75f, 0, 0.18f, 0.3f, 0.35f, 0, 0); // hochgezogener Heckboden
            foreach (var sx in new[] { -1, 1 }) {
                pb.ProfileX(Y, P2(0.0f, 0.05f, L, 0.05f, L, H + 0.25f, 0.6f, H + 0.1f, 0.0f, H - 0.25f), 0.1f, sx * (Wd / 2f - 0.05f));
                pb.RBox(Y, 0.16f, 0.14f, L - 0.5f, 0.05f, sx * (Wd / 2f - 0.02f), H + 0.06f, L / 2f + 0.3f);
                for (int i = 0; i < 4; i++) pb.Box(D, 0.08f, H * 0.85f, 0.12f, sx * (Wd / 2f + 0.03f), H * 0.5f, 0.9f + i * 1.1f);
            }
            pb.Box(Y, Wd, H + 0.5f, 0.12f, 0, (H + 0.5f) / 2f, L);
            pb.Box(Y, Wd + 0.1f, 0.1f, 0.45f, 0, H + 0.5f, L + 0.2f); // Schutzdach
            for (int i = 0; i < 3; i++) pb.Box(D, Wd * 0.9f, 0.08f, 0.1f, 0, 0.4f + i * 0.4f, L + 0.07f);
            foreach (var sx in new[] { -0.45f, 0.45f }) pb.Box(D, 0.18f, 0.22f, L - 0.4f, sx, -0.1f, L / 2f + 0.2f); // Längsträger unten
            pb.Build(bed);
            this.gateG = Grp(); // offenes Heck, keine Klappe
            this.gateG.SetParent(bed, false);
            heap = new BedHeap(bed, Wd - 0.25f, L - 0.5f, 0.5f, 0.14f);
            this.ram = new HydCylinder(0.13f, 0.09f, 1.6f, MATS.steel);
            ramA = new Vector3(0, 0.9f, -0.6f);
            ramB = new Vector3(0, -0.05f, 2.9f);
            // ----- Vorderwagen (dreht im Knickgelenk) -----
            var front = (this.frontG = Grp());
            front.SetPos(0, 0, 1.0f);
            front.SetParent(root, false);
            pb.Cyl(D, 0.22f, 0.22f, 0.75f, 12, 0, 1.0f, 0);
            pb.Box(D, 0.8f, 0.5f, 2.9f, 0, 1.0f, 1.35f);
            pb.CylX(D, 0.16f, 2.0f, 8, 0, R, 1.45f);
            pb.RBox(D, 0.5f, 0.45f, 0.5f, 0.08f, 0, R, 1.45f);
            // Motorhaube mit Kühlergrill vorne, Seitenlüftung
            pb.ProfileX(Y, P2(2.1f, 1.25f, 2.1f, 2.72f, 3.25f, 2.55f, 3.6f, 2.35f, 3.72f, 2.0f, 3.72f, 1.25f), 1.5f);
            for (int i = 0; i < 7; i++) pb.Box(D, 1.2f, 0.05f, 0.04f, 0, 1.45f + i * 0.1f, 3.74f);
            foreach (var sx in new[] { -0.76f, 0.76f }) for (int i = 0; i < 6; i++) pb.Box(D, 0.02f, 0.45f, 0.05f, sx, 2.0f, 2.45f + i * 0.12f);
            pb.RBox(D, 2.3f, 0.32f, 0.28f, 0.06f, 0, 1.12f, 3.8f);
            foreach (var sx in new[] { -0.62f, 0.62f }) {
                pb.Box(B, 0.22f, 0.16f, 0.06f, sx, 2.12f, 3.68f);
                pb.Box(MATS.light, 0.17f, 0.11f, 0.02f, sx, 2.12f, 3.72f);
            }
            // Kotflügel vorne mit Trittfläche
            foreach (var sx in new[] { -1.1f, 1.1f }) FenderArc(pb, Y, sx, R, 1.45f, 0.98f, 0.72f, 0.3f, Mathf.PI - 0.3f, 7);
            pb.Box(D, 2.95f, 0.06f, 0.7f, 0, R + 0.95f, 1.45f);
            // Kabine mittig über der Vorderachse
            pb.RBox(Y, 1.7f, 0.3f, 1.5f, 0.06f, 0, 1.72f, 1.45f);
            foreach (var sx in new[] { -0.8f, 0.8f }) {
                pb.BeamYZ(B, 0.07f, 0.08f, 1.85f, 2.15f, 3.35f, 2.02f, sx);
                pb.Box(B, 0.07f, 1.55f, 0.08f, sx, 2.62f, 0.75f);
            }
            pb.Box(B, 1.6f, 0.08f, 0.08f, 0, 1.9f, 2.15f);
            pb.RBox(Y, 1.82f, 0.14f, 1.66f, 0.06f, 0, 3.42f, 1.42f);
            foreach (var x in new[] { -0.55f, 0.55f }) {
                pb.Box(B, 0.18f, 0.12f, 0.09f, x, 3.42f, 2.27f);
                pb.Box(MATS.light, 0.14f, 0.08f, 0.02f, x, 3.42f, 2.32f);
            }
            pb.Box(MATS.glass, 1.54f, 1.42f, 0.02f, 0, 2.62f, 2.09f, -0.08f, 0, 0);
            foreach (var sx in new[] { -0.8f, 0.8f }) pb.Box(MATS.glass, 0.02f, 1.4f, 1.3f, sx, 2.64f, 1.42f);
            pb.Box(MATS.glass, 1.54f, 1.2f, 0.02f, 0, 2.72f, 0.76f);
            pb.RBox(B, 0.5f, 0.16f, 0.5f, 0.05f, 0, 2.05f, 1.3f);
            pb.RBox(B, 0.48f, 0.65f, 0.12f, 0.05f, 0, 2.4f, 1.05f, 0.15f, 0, 0);
            pb.Cyl(B, 0.18f, 0.18f, 0.04f, 14, 0, 2.45f, 1.75f, 0.9f, 0, 0);
            pb.Box(B, 0.02f, 0.6f, 0.02f, 0.2f, 2.3f, 2.12f, 0, 0, 0.5f);
            // Aufstieg links hinter dem Vorderrad, Spiegel, Auspuff
            for (int i = 0; i < 3; i++) pb.Box(D, 0.36f, 0.04f, 0.24f, 0.98f, 0.55f + i * 0.36f, 0.42f);
            pb.Box(D, 0.04f, 1.2f, 0.04f, 1.15f, 0.95f, 0.42f);
            pb.Tube(S, 0.02f, P3(0.82f, 1.9f, 0.6f, 0.86f, 1.9f, 0.6f, 0.86f, 3.1f, 0.6f, 0.82f, 3.1f, 0.6f));
            foreach (var sx in new[] { -1, 1 }) {
                pb.Tube(S, 0.015f, P3(sx * 0.82f, 3.2f, 2.0f, sx * 1.2f, 3.25f, 2.05f));
                pb.Box(B, 0.05f, 0.3f, 0.18f, sx * 1.24f, 3.1f, 2.05f);
            }
            pb.Cyl(CH, 0.07f, 0.08f, 0.9f, 10, -0.6f, 3.0f, 2.3f);
            pb.Cyl(D, 0.085f, 0.085f, 0.05f, 10, -0.6f, 3.47f, 2.3f);
            pb.Build(front);
            this.beacon = Models.MakeBeacon(front, 0, 3.49f, 1.0f);
            this.cabEye = new Vector3(0, 2.8f, 1.4f);
            this.exhaustParent = front;
            this.exhaustL = new Vector3(-0.6f, 3.55f, 2.3f);
            // Räder: 2 vorne am Vorderwagen, 4 hinten am Tandem
            wheels.Clear();
            steerWheels.Clear();
            foreach (var (g, z) in new[] { (front, 1.45f), (rear, -1.75f), (rear, -3.15f) }) {
                foreach (var sx in new[] { -1, 1 }) {
                    var w = Models.MakeWheel(R, TW, MATS.yellow, 0.55f, 18);
                    w.root.SetPos(sx * 1.1f, R, z);
                    w.root.SetParent(g, false);
                    this.wheels.Add(w);
                }
            }
            this.wheelR = R;
            this.steerCyl = new[] { new HydCylinder(0.06f, 0.035f, 0.45f, MATS.dark), new HydCylinder(0.06f, 0.035f, 0.45f, MATS.dark) };
        }

        protected override void SpinWheels(float dt)
        {
            base.SpinWheels(dt);
            // Knicklenkung und Lenkzylinder
            frontG.SetRot(Th.Yaw(steer));
            steerCyl[0].Update(WP(rearG, 0.42f, 1.0f, 0.2f), WP(frontG, 0.38f, 1.0f, 0.75f));
            steerCyl[1].Update(WP(rearG, -0.42f, 1.0f, 0.2f), WP(frontG, -0.38f, 1.0f, 0.75f));
        }
        public override Vector3 CameraTarget() => new Vector3(pos.x, pos.y + 2.6f, pos.z);
        public override void Cabin(out Vector3 eye, out Vector3 look)
        {
            eye = WP(frontG, cabEye);
            look = WD(frontG, new Vector3(0, -0.12f, 1));
        }
    }
}
