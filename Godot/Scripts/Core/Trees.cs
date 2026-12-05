using Godot;
using System;
using System.Collections.Generic;

namespace BauSandbox;

/// <summary>
/// Prozedurale Bäume: Laubbäume (Stamm, Äste, Blattbüschel als gekreuzte Karten mit Alphatextur)
/// und Nadelbäume (Etagen aus hängenden Zweigkarten). Viele Bäume werden zu wenigen Meshes zusammengefasst.
/// </summary>
public class TreeKit
{
    readonly MeshKit trunks = new();
    readonly SurfaceTool leaf = new(), needle = new();
    int leafCount, needleCount;
    static StandardMaterial3D leafMat, needleMat;
    readonly Rng r;

    public TreeKit(int seed) { r = new Rng(seed); leaf.Begin(Mesh.PrimitiveType.Triangles); needle.Begin(Mesh.PrimitiveType.Triangles); }

    static Texture2D CardTexture(bool conifer)
    {
        int S = 256;
        var img = Image.CreateEmpty(S, S, false, Image.Format.Rgba8);
        img.Fill(new Color(0, 0, 0, 0));
        var rr = new Rng(conifer ? 5 : 9);
        if (!conifer)
        {
            // Zweig mit vielen Blättern
            for (int b = 0; b < 170; b++)
            {
                float cx = 20 + rr.Next() * (S - 40), cy = 20 + rr.Next() * (S - 40);
                float dx = cx - S / 2f, dy = cy - S / 2f;
                if (dx * dx + dy * dy > (S * 0.47f) * (S * 0.47f)) continue;
                float a = rr.Next() * MathF.PI, len = 9 + rr.Next() * 9, wid = len * 0.5f;
                var col = new Color(0.20f + rr.Next() * 0.12f, 0.34f + rr.Next() * 0.16f, 0.09f + rr.Next() * 0.07f);
                if (rr.Next() < 0.1f) col = new Color(0.42f, 0.48f, 0.16f);
                float ca = MathF.Cos(a), sa = MathF.Sin(a);
                for (int y = (int)(cy - len); y <= (int)(cy + len); y++)
                    for (int x = (int)(cx - len); x <= (int)(cx + len); x++)
                    {
                        if (x < 0 || y < 0 || x >= S || y >= S) continue;
                        float u = (x - cx) * ca + (y - cy) * sa, v = -(x - cx) * sa + (y - cy) * ca;
                        float e = (u * u) / (len * len) + (v * v) / (wid * wid);
                        if (e > 1) continue;
                        float shade = 0.75f + 0.35f * (1 - e) + (u / len) * 0.12f;
                        img.SetPixel(x, y, new Color(col.R * shade, col.G * shade, col.B * shade, 1));
                    }
            }
        }
        else
        {
            // hängender Fichtenzweig: Mittelrippe + Nadeln
            for (int br = 0; br < 5; br++)
            {
                float x0 = S * (0.15f + br * 0.17f);
                for (int t = 0; t < 220; t++)
                {
                    float f = t / 220f;
                    float x = x0 + (rr.Next() - 0.5f) * 6, y = S * 0.05f + f * S * 0.9f;
                    for (int n = 0; n < 3; n++)
                    {
                        float ang = (rr.Next() - 0.5f) * 2.4f, l = 8 + rr.Next() * 10 * (1 - f * 0.5f);
                        var col = new Color(0.10f + rr.Next() * 0.06f, 0.22f + rr.Next() * 0.1f, 0.12f + rr.Next() * 0.05f);
                        for (int q = 0; q < (int)l; q++)
                        {
                            int px = (int)(x + MathF.Sin(ang) * q), py = (int)(y + MathF.Cos(ang) * q * 0.6f);
                            if (px < 0 || py < 0 || px >= S || py >= S) continue;
                            img.SetPixel(px, py, new Color(col.R, col.G, col.B, 1));
                        }
                    }
                }
            }
        }
        img.GenerateMipmaps();
        return ImageTexture.CreateFromImage(img);
    }

    static StandardMaterial3D CardMat(bool conifer) => new()
    {
        AlbedoTexture = CardTexture(conifer),
        Transparency = BaseMaterial3D.TransparencyEnum.AlphaScissor,
        AlphaScissorThreshold = 0.45f,
        CullMode = BaseMaterial3D.CullModeEnum.Disabled,
        Roughness = 0.85f,
        BacklightEnabled = true,
        Backlight = new Color(0.22f, 0.3f, 0.08f),
        TextureFilter = BaseMaterial3D.TextureFilterEnum.LinearWithMipmapsAnisotropic,
        VertexColorUseAsAlbedo = true,
    };

    void Card(SurfaceTool st, Vector3 c, Vector3 right, Vector3 up, Vector3 nrm, Color tint, ref int count)
    {
        var p0 = c - right - up; var p1 = c + right - up; var p2 = c + right + up; var p3 = c - right + up;
        void V(Vector3 p, float u, float v) { st.SetColor(tint); st.SetNormal(nrm); st.SetUV(new Vector2(u, v)); st.AddVertex(p); }
        V(p0, 0, 1); V(p2, 1, 0); V(p1, 1, 1);
        V(p0, 0, 1); V(p3, 0, 0); V(p2, 1, 0);
        count++;
    }

    Vector3 RandDir() { var v = new Vector3(r.Next() - 0.5f, r.Next() - 0.5f, r.Next() - 0.5f); return v.LengthSquared() < 1e-4f ? Vector3.Up : v.Normalized(); }

    public float Deciduous(Vector3 basePos, float s)
    {
        float h = (5.5f + r.Next() * 2.5f) * s;
        trunks.Cyl("bark", basePos + Vector3.Up * h * 0.35f, 0.16f * s, 0.3f * s, h * 0.7f, 8, Quaternion.Identity, false);
        var crown = basePos + Vector3.Up * h * 0.72f;
        float cr = (2.2f + r.Next() * 0.9f) * s;
        // Hauptäste
        for (int i = 0; i < 4; i++)
        {
            float a = r.Next() * MathF.Tau;
            var end = crown + new Vector3(MathF.Cos(a) * cr * 0.7f, (r.Next() * 0.6f + 0.2f) * cr, MathF.Sin(a) * cr * 0.7f);
            trunks.Beam("bark", basePos + Vector3.Up * h * 0.55f, end, 0.12f * s, 0.12f * s, Vector3.Up, 0);
        }
        var tint = new Color(0.85f + r.Next() * 0.3f, 0.85f + r.Next() * 0.3f, 0.8f + r.Next() * 0.2f);
        int clusters = 4 + (int)(r.Next() * 3);
        for (int cI = 0; cI < clusters; cI++)
        {
            var cc = crown + new Vector3((r.Next() - 0.5f) * cr * 1.1f, (r.Next() - 0.3f) * cr * 0.9f, (r.Next() - 0.5f) * cr * 1.1f);
            float rad = cr * (0.55f + r.Next() * 0.25f);
            for (int q = 0; q < 9; q++)
            {
                var d = RandDir();
                var p = cc + d * rad * (0.4f + r.Next() * 0.6f);
                var nrm = (p - crown).Normalized();
                var right = nrm.Cross(RandDir()).Normalized();
                if (right.LengthSquared() < 0.1f) right = Vector3.Right;
                var up = nrm.Cross(right).Normalized();
                float size = (0.9f + r.Next() * 0.6f) * s;
                Card(leaf, p, right * size, up * size, (nrm + Vector3.Up * 0.5f).Normalized(), tint, ref leafCount);
            }
        }
        return h;
    }

    public float Conifer(Vector3 basePos, float s)
    {
        float h = (9f + r.Next() * 5f) * s;
        trunks.Cyl("bark", basePos + Vector3.Up * h * 0.5f, 0.06f * s, 0.32f * s, h, 7, Quaternion.Identity, false);
        var tint = new Color(0.85f + r.Next() * 0.25f, 0.9f + r.Next() * 0.2f, 0.85f + r.Next() * 0.2f);
        int layers = 9;
        for (int l = 0; l < layers; l++)
        {
            float t = l / (float)(layers - 1);
            float y = h * (0.22f + 0.76f * t);
            float rad = (2.6f * (1 - t) + 0.35f) * s;
            int n = Math.Max(4, (int)(9 * (1 - t)) + 3);
            float off = r.Next() * MathF.Tau;
            for (int i = 0; i < n; i++)
            {
                float a = off + i / (float)n * MathF.Tau;
                var outDir = new Vector3(MathF.Cos(a), 0, MathF.Sin(a));
                var c = basePos + Vector3.Up * y + outDir * rad * 0.5f - Vector3.Up * rad * 0.18f;
                var right = new Vector3(-outDir.Z, 0, outDir.X) * rad * 0.42f;
                var down = (outDir * 0.9f + Vector3.Down * 0.45f).Normalized() * rad * 0.55f;
                Card(needle, c, right, down, (outDir + Vector3.Up * 0.6f).Normalized(), tint, ref needleCount);
            }
        }
        return h;
    }

    public void Build(Node3D parent)
    {
        leafMat ??= CardMat(false);
        needleMat ??= CardMat(true);
        trunks.Build(parent, "Staemme");
        if (leafCount > 0)
        {
            leaf.GenerateTangents();
            parent.AddChild(new MeshInstance3D { Name = "Laub", Mesh = leaf.Commit(), MaterialOverride = leafMat, CastShadow = GeometryInstance3D.ShadowCastingSetting.On });
        }
        if (needleCount > 0)
        {
            needle.GenerateTangents();
            parent.AddChild(new MeshInstance3D { Name = "Nadeln", Mesh = needle.Commit(), MaterialOverride = needleMat, CastShadow = GeometryInstance3D.ShadowCastingSetting.On });
        }
    }
}
