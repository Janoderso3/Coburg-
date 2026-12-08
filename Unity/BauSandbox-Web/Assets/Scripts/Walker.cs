// Zu Fuß: Bauarbeiter mit Warnweste und Helm (Port von js/walker.js). Aussteigen, herumlaufen, springen,
// durchs Wasser waten, wieder einsteigen. Alle Werte im Browser-Raum; Darstellung über Th.
using System.Collections.Generic;
using UnityEngine;

namespace Bau
{
    public class Walker
    {
        public const float ENTER_D = 2.6f; // Einsteigen bis zu diesem Abstand
        public readonly string name = "Bauarbeiter", shortName = "Zu Fuß";
        public Vector3 pos;
        public float yaw, speed, vy, phase, amp, vx, vz, moveSp, jumpCool, splashT;
        public readonly float r = 0.3f;
        public bool active, wantJump;
        public (string shortName, float d)? near;
        public System.Action onEnter;
        public readonly GameObject root;
        readonly Transform body;
        readonly Transform[] legs = new Transform[2], arms = new Transform[2];
        readonly Game W;

        public Walker(Game world)
        {
            W = world;
            Material M(int hex, float spec = 0)
            {
                var m = Mats.Lambert(hex);
                if (spec > 0) { m.SetFloat("_Spec", spec); m.SetFloat("_Shine", 24); }
                return m;
            }
            var vest = M(0xff7a12); var stripe = M(0xd8dcd8, 0.5f); var shirt = M(0x2f3b4a); var pants = M(0x2b3036);
            var boots = M(0x3a2a1c); var skin = M(0xd9a27e); var helmet = M(0xf2c40f, 0.25f);
            var boxCache = new Dictionary<(float, float, float), Mesh>();
            Transform Grp(string n, Transform parent, float x, float y, float z)
            {
                var g = new GameObject(n).transform;
                g.SetParent(parent, false);
                g.SetPos(x, y, z);
                return g;
            }
            void Box(float w, float h, float d, Material m, float x, float y, float z, Transform parent)
            {
                if (!boxCache.TryGetValue((w, h, d), out var mesh)) boxCache[(w, h, d)] = mesh = Geo.Box(w, h, d).ToMesh("Teil");
                var go = Mats.Obj("Teil", mesh, m, parent, true, true);
                go.transform.SetPos(x, y, z);
            }
            root = new GameObject("Bauarbeiter");
            root.transform.SetParent(world.transform, false);
            body = Grp("Körper", root.transform, 0, 0, 0);
            // Beine (Drehpunkt in der Hüfte)
            int li = 0;
            foreach (var sx in new[] { 1f, -1f })
            {
                var g = Grp("Bein", body, sx * 0.1f, 0.9f, 0);
                Box(0.15f, 0.82f, 0.17f, pants, 0, -0.41f, 0, g);
                Box(0.16f, 0.12f, 0.28f, boots, 0, -0.84f, 0.04f, g);
                legs[li++] = g;
            }
            // Rumpf mit Warnweste und Reflexstreifen
            Box(0.4f, 0.2f, 0.22f, pants, 0, 0.98f, 0, body);
            Box(0.44f, 0.56f, 0.25f, vest, 0, 1.3f, 0, body);
            Box(0.452f, 0.05f, 0.262f, stripe, 0, 1.16f, 0, body);
            Box(0.452f, 0.05f, 0.262f, stripe, 0, 1.33f, 0, body);
            Box(0.2f, 0.06f, 0.2f, skin, 0, 1.6f, 0, body); // Hals
            // Arme (Drehpunkt an der Schulter)
            int ai = 0;
            foreach (var sx in new[] { 1f, -1f })
            {
                var g = Grp("Arm", body, sx * 0.29f, 1.52f, 0);
                Box(0.12f, 0.34f, 0.13f, vest, 0, -0.15f, 0, g);
                Box(0.11f, 0.3f, 0.12f, shirt, 0, -0.45f, 0, g);
                Box(0.09f, 0.1f, 0.1f, skin, 0, -0.64f, 0, g);
                arms[ai++] = g;
            }
            // Kopf mit Helm
            var head = Mats.Obj("Kopf", Geo.Sphere(0.12f, 12, 10).ToMesh("Kopf"), skin, body, true, true);
            head.transform.SetPos(0, 1.74f, 0);
            head.transform.localScale = new Vector3(1, 1.12f, 1.05f);
            var hat = Mats.Obj("Helm", Geo.Sphere(0.145f, 14, 8, 0, Mathf.PI * 2, 0, Mathf.PI / 2).ToMesh("Helm"), helmet, body, true, true);
            hat.transform.SetPos(0, 1.8f, 0);
            var brim = Mats.Obj("Krempe", Geo.Cylinder(0.17f, 0.17f, 0.02f, 16).ToMesh("Krempe"), helmet, body, false, true);
            brim.transform.SetPos(0, 1.8f, 0.025f);
            brim.transform.localScale = new Vector3(1, 1, 1.12f);
            root.SetActive(false);
        }

        public void Place(float x, float z, float yaw, float refY = 1e9f)
        {
            pos = new Vector3(x, W.GroundHeight(x, z, refY + 0.6f), z);
            this.yaw = yaw;
            speed = 0; vy = 0; vx = 0; vz = 0;
            Sync();
        }

        float Ground(float x, float z) => W.GroundHeight(x, z, pos.y + 0.45f);

        float WaterDepth(float x, float z, float gy)
        {
            if (W.water == null) return 0;
            var lv = W.water.LevelAt(x, z);
            return lv == null ? 0 : Mathf.Max(0, lv.Value - gy);
        }

        // Kann man hier stehen? (Aussteigen)
        public bool CanStand(float x, float z, float refY = 1e9f)
        {
            if (!W.terrain.Inside(x, z, 1.2f)) return false;
            float gy = W.GroundHeight(x, z, refY + 0.6f);
            if (gy > refY + 1.5f) return false;
            if (WaterDepth(x, z, gy) > 0.7f) return false;
            return !W.WalkerBlocked(x, z, r, gy);
        }

        public void Update(float dt, InputState inp)
        {
            // Ego-Steuerung: linker Stick vor/zurück und seitwärts, Blickrichtung kommt von der Kamera
            float fwd = inp.ly, side = inp.lx;
            float a = Mathf.Min(1, U.Hypot(fwd, side));
            // leicht antippen = gehen, ganz nach vorn = rennen (rückwärts und seitwärts nur gehen)
            float walkV = 1.7f * U.Clamp(a / 0.35f, 0, 1);
            float runK = fwd > 0.6f ? U.Clamp((fwd - 0.72f) / 0.25f, 0, 1) : 0;
            float vmax = walkV + (5.2f - walkV) * runK;
            float gy0 = Ground(pos.x, pos.z);
            float depth = WaterDepth(pos.x, pos.z, gy0);
            float wade = 1 - U.Clamp(depth / 0.9f, 0, 0.7f);
            bool air = pos.y > gy0 + 0.05f || vy > 0;
            float s = Mathf.Sin(yaw), c = Mathf.Cos(yaw);
            float len = U.Hypot(fwd, side); if (len == 0) len = 1;
            float tx = (s * fwd - c * side) / len * vmax * wade, tz = (c * fwd + s * side) / len * vmax * wade;
            float acc = (air ? 2.5f : a > 0.05f ? 12 : 16) * dt;
            vx = U.Approach(vx, tx, acc);
            vz = U.Approach(vz, tz, acc);
            speed = vx * s + vz * c;
            moveSp = U.Hypot(vx, vz);
            // Bewegung mit Kollision (an Hindernissen entlanggleiten)
            float dx = vx * dt, dz = vz * dt;
            if (moveSp > 1e-3f)
            {
                bool TryMove(float nx, float nz)
                {
                    if (W.WalkerBlocked(nx, nz, r, pos.y)) return false;
                    float gy = Ground(nx, nz);
                    float rise = gy - gy0;
                    float d = U.Hypot(nx - pos.x, nz - pos.z); if (d == 0) d = 1e-6f;
                    // Mauern höher als eine Stufe und sehr steile Erdwände halten auf
                    if (rise > 0.45f || (rise > 0.02f && rise / d > 1.1f)) return false;
                    if (WaterDepth(nx, nz, gy) > 1.25f) return false;
                    pos.x = nx; pos.z = nz;
                    return true;
                }
                if (!TryMove(pos.x + dx, pos.z + dz))
                {
                    if (TryMove(pos.x + dx, pos.z)) vz *= 0.5f;
                    else if (TryMove(pos.x, pos.z + dz)) vx *= 0.5f;
                    else { vx *= 0.3f; vz *= 0.3f; }
                }
            }
            // Springen (nur vom Boden, nicht im tiefen Wasser)
            jumpCool = Mathf.Max(0, jumpCool - dt);
            if (wantJump)
            {
                wantJump = false;
                if (!air && jumpCool <= 0 && depth < 0.5f) { vy = 4.6f; pos.y += 0.02f; jumpCool = 0.35f; }
            }
            // Schwerkraft: Stufen hinunter fallen, kleine Unebenheiten nachgehen
            float gyN = Ground(pos.x, pos.z);
            if (pos.y > gyN + 0.25f || vy > 0)
            {
                vy -= 9.81f * dt;
                pos.y += vy * dt;
                if (pos.y <= gyN) { pos.y = gyN; vy = 0; }
            }
            else
            {
                pos.y = U.Damp(pos.y, gyN, 25, dt);
                vy = 0;
            }
            // Spritzwasser beim Waten
            splashT -= dt;
            float dep = WaterDepth(pos.x, pos.z, gyN);
            if (dep > 0.05f && moveSp > 0.4f && splashT <= 0)
            {
                splashT = 0.28f;
                Fx.Dust(pos.x + s * 0.3f, pos.y + dep + 0.05f, pos.z + c * 0.3f, 1, 0xdfe8ec, 0.35f);
            }
            // Laufanimation
            phase += moveSp * dt * 3.2f * (speed < -0.05f ? -1 : 1);
            amp = U.Damp(amp, U.Clamp(moveSp / 3.5f, 0, 1), 8, dt);
            Sync();
        }

        void Sync()
        {
            float sw = Mathf.Sin(phase) * (0.25f + 0.5f * amp) * Mathf.Min(1, amp * 4);
            legs[0].SetRot(Th.AxisAngle(Vector3.right, sw));
            legs[1].SetRot(Th.AxisAngle(Vector3.right, -sw));
            arms[0].SetRot(Th.AxisAngle(Vector3.right, -sw * 0.8f));
            arms[1].SetRot(Th.AxisAngle(Vector3.right, sw * 0.8f));
            body.SetPos(0, Mathf.Abs(Mathf.Cos(phase)) * 0.05f * amp, 0);
            body.SetRot(Th.AxisAngle(Vector3.right, 0.12f * amp * Mathf.Sign(speed)));
            root.transform.SetPos(pos);
            root.transform.SetRot(Th.Yaw(yaw));
        }

        public Foot Footprint() => new Foot { x = pos.x, z = pos.z, hw = r, hl = r, yaw = 0 };

        public Controls GetControls()
        {
            var c = new Controls
            {
                left = new[] { "Vor", "Zurück", "Seitwärts", "Seitwärts" },
                right = new[] { "Hochschauen", "Runterschauen", "Umdrehen", "Umdrehen" },
            };
            c.buttons.Add(("jump", "Springen", "Leertaste"));
            if (near != null && near.Value.d < ENTER_D) c.buttons.Add(("enter", "Einsteigen", near.Value.shortName));
            return c;
        }

        public bool OnButton(string id)
        {
            if (id == "enter" && onEnter != null) { onEnter(); return true; }
            if (id == "jump") { wantJump = true; return true; }
            return false;
        }

        public List<(string, string, string, bool)> HudRows()
        {
            float sp = moveSp;
            var rows = new List<(string, string, string, bool)>
            {
                ("Zu Fuß", BauUI.F(sp * 3.6f) + " km/h", sp > 2.6f ? "rennen" : sp > 0.2f ? "gehen" : "steht", false),
            };
            if (near != null)
                rows.Add(("Nächste Maschine", near.Value.shortName, near.Value.d < ENTER_D ? "einsteigen möglich" : $"{near.Value.d:F0} m entfernt", false));
            return rows;
        }

        public Vector3 CameraTarget() => pos + new Vector3(0, 1.35f, 0);
        public float CameraYaw() => yaw;

        // Ego-Sicht: Augenhöhe, Blick in Gehrichtung, leichtes Kopfwippen beim Gehen
        public void Cabin(out Vector3 eye, out Vector3 look)
        {
            float s = Mathf.Sin(yaw), c = Mathf.Cos(yaw);
            float bob = Mathf.Abs(Mathf.Sin(phase)) * 0.045f * amp, sway = Mathf.Sin(phase) * 0.03f * amp;
            eye = new Vector3(pos.x + s * 0.12f + c * sway, pos.y + 1.66f + bob, pos.z + c * 0.12f - s * sway);
            look = new Vector3(s, 0, c);
        }
    }
}
