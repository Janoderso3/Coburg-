// Spielstand der Natur-Karte (wie saveGame/loadGame der Browser-Fassung): Gelände als Abweichung vom erzeugten
// Stand, Wasserstand, Bäume, Findlinge, Maschinen und Aufgaben. Binär geschrieben, Nullfolgen gepackt
// (wie packBytes in util.js) und als Base64 im Browser-Speicher der Seite abgelegt.
using System;
using System.Collections.Generic;
using System.IO;

namespace Bau
{
    public static class SaveIO
    {
        public static void Shorts(BinaryWriter w, short[] a)
        {
            var b = new byte[a.Length * 2];
            Buffer.BlockCopy(a, 0, b, 0, b.Length);
            w.Write(b);
        }
        public static short[] ReadShorts(BinaryReader r, int n)
        {
            var b = r.ReadBytes(n * 2);
            if (b.Length != n * 2) throw new EndOfStreamException();
            var a = new short[n];
            Buffer.BlockCopy(b, 0, a, 0, b.Length);
            return a;
        }
        public static void UShorts(BinaryWriter w, ushort[] a)
        {
            var b = new byte[a.Length * 2];
            Buffer.BlockCopy(a, 0, b, 0, b.Length);
            w.Write(b);
        }
        public static ushort[] ReadUShorts(BinaryReader r, int n)
        {
            var b = r.ReadBytes(n * 2);
            if (b.Length != n * 2) throw new EndOfStreamException();
            var a = new ushort[n];
            Buffer.BlockCopy(b, 0, a, 0, b.Length);
            return a;
        }
        public static byte[] ReadBytes(BinaryReader r, int n)
        {
            var b = r.ReadBytes(n);
            if (b.Length != n) throw new EndOfStreamException();
            return b;
        }

        // Nullfolgen packen: 0, dann die Länge in 7-Bit-Gruppen
        public static byte[] Pack(byte[] u8)
        {
            var o = new List<byte>(u8.Length / 8 + 64);
            for (int i = 0; i < u8.Length;)
            {
                if (u8[i] != 0) { o.Add(u8[i++]); continue; }
                int n = 0;
                while (i < u8.Length && u8[i] == 0) { n++; i++; }
                o.Add(0);
                while (n >= 128) { o.Add((byte)((n & 127) | 128)); n >>= 7; }
                o.Add((byte)n);
            }
            return o.ToArray();
        }
        public static byte[] Unpack(byte[] p)
        {
            var o = new List<byte>(p.Length * 4);
            for (int i = 0; i < p.Length;)
            {
                byte c = p[i++];
                if (c != 0) { o.Add(c); continue; }
                int n = 0, sh = 0, v;
                do { v = p[i++]; n |= (v & 127) << sh; sh += 7; } while ((v & 128) != 0);
                for (int k = 0; k < n; k++) o.Add(0);
            }
            return o.ToArray();
        }
    }

    public static class SaveGame
    {
        const int MAGIC = 0x31554142; // „BAU1“
        const int VERSION = 1;

        public static string Write(Game g)
        {
            using var ms = new MemoryStream();
            using (var w = new BinaryWriter(ms))
            {
                // Kopf: Größen zum Prüfen vor dem Laden
                w.Write(MAGIC); w.Write(VERSION);
                w.Write(g.terrain.V * g.terrain.V);
                w.Write(g.water.sim.d.Length);
                w.Write(g.nature.trees.Count);
                w.Write(g.nature.rocks.Count);
                w.Write(g.vehicles.Count);
                g.terrain.Save(w);
                g.water.sim.Save(w);
                g.nature.Save(w);
                foreach (var v in g.vehicles) v.Save(w);
                g.SaveExtra(w);
            }
            return Convert.ToBase64String(SaveIO.Pack(ms.ToArray()));
        }

        // false: kein gültiger Stand für diese Karte (dann bleibt alles, wie es ist)
        public static bool Read(Game g, string s)
        {
            if (string.IsNullOrEmpty(s)) return false;
            byte[] raw;
            try { raw = SaveIO.Unpack(Convert.FromBase64String(s)); }
            catch (Exception) { return false; }
            using var r = new BinaryReader(new MemoryStream(raw));
            try
            {
                if (r.ReadInt32() != MAGIC || r.ReadInt32() != VERSION) return false;
                if (r.ReadInt32() != g.terrain.V * g.terrain.V || r.ReadInt32() != g.water.sim.d.Length) return false;
                if (r.ReadInt32() != g.nature.trees.Count || r.ReadInt32() != g.nature.rocks.Count || r.ReadInt32() != g.vehicles.Count) return false;
                // erst alles lesen und prüfen, dann übernehmen
                var apply = new List<Action>();
                apply.Add(g.terrain.Load(r));
                apply.Add(g.water.sim.Load(r));
                apply.Add(g.nature.Load(r));
                foreach (var v in g.vehicles) apply.Add(v.Load(r));
                apply.Add(g.LoadExtra(r));
                foreach (var a in apply) a();
                return true;
            }
            catch (Exception e)
            {
                UnityEngine.Debug.LogWarning("Spielstand beschädigt: " + e.Message);
                return false;
            }
        }
    }
}
