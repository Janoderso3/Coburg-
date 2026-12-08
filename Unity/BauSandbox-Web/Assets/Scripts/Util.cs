// Hilfsfunktionen (Port von js/util.js): Mathematik, Rauschen, Farben.
// Die Simulation rechnet in den Koordinaten der Browser-Fassung (rechtshändig, +y oben).
// Erst beim Setzen von Transforms wird nach Unity umgerechnet (x gespiegelt), siehe Th.
using System;
using UnityEngine;

namespace Bau
{
    public static class U
    {
        public const float PI = Mathf.PI;
        public static float Clamp(float v, float a, float b) => v < a ? a : v > b ? b : v;
        public static double Clamp(double v, double a, double b) => v < a ? a : v > b ? b : v;
        public static float Lerp(float a, float b, float t) => a + (b - a) * t;
        public static double Lerp(double a, double b, double t) => a + (b - a) * t;
        public static float Smoothstep(float a, float b, float x)
        {
            float t = Clamp((x - a) / (b - a), 0f, 1f);
            return t * t * (3 - 2 * t);
        }
        public static double Smoothstep(double a, double b, double x)
        {
            double t = Clamp((x - a) / (b - a), 0.0, 1.0);
            return t * t * (3 - 2 * t);
        }
        // Annäherung an ein Ziel mit begrenzter Rate
        public static float Approach(float v, float target, float rate)
        {
            if (v < target) return Mathf.Min(target, v + rate);
            return Mathf.Max(target, v - rate);
        }
        // Exponentielle Glättung, bildratenunabhängig
        public static float Damp(float v, float target, float lambda, float dt) => Lerp(v, target, 1 - Mathf.Exp(-lambda * dt));
        public static float WrapAngle(float a)
        {
            while (a > Mathf.PI) a -= Mathf.PI * 2;
            while (a < -Mathf.PI) a += Mathf.PI * 2;
            return a;
        }
        public static float DampAngle(float a, float target, float lambda, float dt) => a + WrapAngle(target - a) * (1 - Mathf.Exp(-lambda * dt));
        public static float Hypot(float a, float b) => Mathf.Sqrt(a * a + b * b);
        public static double Hypot(double a, double b) => Math.Sqrt(a * a + b * b);
        public static float Hypot(float a, float b, float c) => Mathf.Sqrt(a * a + b * b + c * c);
        public static float Rand() => UnityEngine.Random.value;

        // Abstand Punkt zu Strecke in XZ
        public static float DistPointSeg2(float px, float pz, float ax, float az, float bx, float bz)
        {
            float dx = bx - ax, dz = bz - az;
            float l2 = dx * dx + dz * dz;
            float t = l2 > 0 ? ((px - ax) * dx + (pz - az) * dz) / l2 : 0;
            t = Clamp(t, 0, 1);
            float qx = ax + dx * t - px, qz = az + dz * t - pz;
            return Mathf.Sqrt(qx * qx + qz * qz);
        }

        // sRGB -> linear (wie util.js)
        public static float SrgbToLinear(float c) => c < 0.04045f ? c * 0.0773993808f : Mathf.Pow(c * 0.9478672986f + 0.0521327014f, 2.4f);
        public static Color Lin(float r, float g, float b) => new Color(SrgbToLinear(r), SrgbToLinear(g), SrgbToLinear(b));
        // Hex-Farbe (sRGB) -> lineare Farbe (wie col() in util.js)
        public static Color Col(int hex) => Lin(((hex >> 16) & 255) / 255f, ((hex >> 8) & 255) / 255f, (hex & 255) / 255f);
        // Hex-Farbe als sRGB-Color (für Unity-Eigenschaften, die selbst umrechnen)
        public static Color Srgb(int hex) => new Color(((hex >> 16) & 255) / 255f, ((hex >> 8) & 255) / 255f, (hex & 255) / 255f);
    }

    // Deterministischer Zufall (wie rng() in util.js, gleiche Zahlenfolge)
    public class Rng
    {
        double s;
        public Rng(int seed = 12345)
        {
            s = seed % 2147483647;
            if (s <= 0) s += 2147483646;
        }
        public double NextD() { s = (s * 16807) % 2147483647; return s / 2147483647; }
        public float Next() => (float)NextD();
    }

    // 2D-Value-Noise mit glatter Interpolation (gleiche Werte wie noise2/fbm in util.js)
    public static class Noise
    {
        static readonly byte[] PERM = Build();
        static byte[] Build()
        {
            var r = new Rng(1337);
            var p = new int[256];
            for (int i = 0; i < 256; i++) p[i] = i;
            for (int i = 255; i > 0; i--)
            {
                int j = (int)Math.Floor(r.NextD() * (i + 1));
                int t = p[i]; p[i] = p[j]; p[j] = t;
            }
            var perm = new byte[512];
            for (int i = 0; i < 512; i++) perm[i] = (byte)p[i & 255];
            return perm;
        }
        static double Hash2(long x, long y) => PERM[(PERM[x & 255] + y) & 511] / 255.0;
        public static double N2(double x, double y)
        {
            double xi = Math.Floor(x), yi = Math.Floor(y);
            double xf = x - xi, yf = y - yi;
            double u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf);
            long X = (long)xi, Y = (long)yi;
            double a = Hash2(X, Y), b = Hash2(X + 1, Y), c = Hash2(X, Y + 1), d = Hash2(X + 1, Y + 1);
            return U.Lerp(U.Lerp(a, b, u), U.Lerp(c, d, u), v) * 2 - 1;
        }
        public static float N2f(float x, float y) => (float)N2(x, y);
        public static double Fbm(double x, double y, int oct = 4)
        {
            double s = 0, a = 0.5, f = 1;
            for (int i = 0; i < oct; i++)
            {
                s += a * N2(x * f, y * f);
                f *= 2.03;
                a *= 0.5;
            }
            return s;
        }
        // periodisches Rauschen (für kachelbare Texturen)
        public static double TileNoise(double nx, double ny, int f)
        {
            double x = nx * f, y = ny * f;
            double xi = Math.Floor(x), yi = Math.Floor(y);
            double xf = x - xi, yf = y - yi;
            double u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf);
            long m(long k) => ((k % f) + f) % f;
            long X = (long)xi, Y = (long)yi;
            double a = Hash2(m(X), m(Y)), b = Hash2(m(X + 1), m(Y)), c = Hash2(m(X), m(Y + 1)), d = Hash2(m(X + 1), m(Y + 1));
            return U.Lerp(U.Lerp(a, b, u), U.Lerp(c, d, u), v) * 2 - 1;
        }
    }

    // Umrechnung zwischen Browser-Koordinaten (rechtshändig) und Unity (linkshändig): x gespiegelt.
    // In beiden Systemen zeigt die Vorderseite in Richtung Kreuz(b−a, c−a). Die Spiegelung dreht dieses
    // Kreuzprodukt um, daher wird beim Übernehmen von Netzen jedes Dreieck umgedreht (b und c getauscht).
    public static class Th
    {
        public static Vector3 P(Vector3 v) => new Vector3(-v.x, v.y, v.z);
        public static Vector3 P(float x, float y, float z) => new Vector3(-x, y, z);
        public static Quaternion Q(Quaternion q) => new Quaternion(q.x, -q.y, -q.z, q.w);
        public static void SetPos(this Transform t, Vector3 v) => t.localPosition = new Vector3(-v.x, v.y, v.z);
        public static void SetPos(this Transform t, float x, float y, float z) => t.localPosition = new Vector3(-x, y, z);
        public static void SetRot(this Transform t, Quaternion q) => t.localRotation = new Quaternion(q.x, -q.y, -q.z, q.w);
        public static Vector3 GetPos(this Transform t) { var p = t.localPosition; return new Vector3(-p.x, p.y, p.z); }
        // Matrix aus Browser-Raum nach Unity-Raum: M·A·M mit M = diag(-1,1,1)
        public static Matrix4x4 M(Matrix4x4 a)
        {
            a.m01 = -a.m01; a.m02 = -a.m02; a.m03 = -a.m03;
            a.m10 = -a.m10; a.m20 = -a.m20; a.m30 = -a.m30;
            return a;
        }
        // Drehung um die y-Achse (Browser-Gierwinkel, Bogenmaß)
        public static Quaternion Yaw(float a) => new Quaternion(0, Mathf.Sin(a / 2), 0, Mathf.Cos(a / 2));
        public static Quaternion AxisAngle(Vector3 axis, float a)
        {
            float s = Mathf.Sin(a / 2);
            return new Quaternion(axis.x * s, axis.y * s, axis.z * s, Mathf.Cos(a / 2));
        }
        // Drehung, die vFrom auf vTo bringt (wie Quaternion.setFromUnitVectors)
        public static Quaternion FromUnitVectors(Vector3 a, Vector3 b)
        {
            float r = Vector3.Dot(a, b) + 1;
            Quaternion q;
            if (r < 1e-6f)
            {
                r = 0;
                q = Mathf.Abs(a.x) > Mathf.Abs(a.z) ? new Quaternion(-a.y, a.x, 0, r) : new Quaternion(0, -a.z, a.y, r);
            }
            else q = new Quaternion(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x, r);
            float l = Mathf.Sqrt(q.x * q.x + q.y * q.y + q.z * q.z + q.w * q.w);
            return new Quaternion(q.x / l, q.y / l, q.z / l, q.w / l);
        }
        // Euler-Winkel in der Reihenfolge XYZ wie three.js (Bogenmaß)
        public static Quaternion Euler(float x, float y, float z)
        {
            float c1 = Mathf.Cos(x / 2), c2 = Mathf.Cos(y / 2), c3 = Mathf.Cos(z / 2);
            float s1 = Mathf.Sin(x / 2), s2 = Mathf.Sin(y / 2), s3 = Mathf.Sin(z / 2);
            return new Quaternion(
                s1 * c2 * c3 + c1 * s2 * s3,
                c1 * s2 * c3 - s1 * c2 * s3,
                c1 * c2 * s3 + s1 * s2 * c3,
                c1 * c2 * c3 - s1 * s2 * s3);
        }
    }
}
