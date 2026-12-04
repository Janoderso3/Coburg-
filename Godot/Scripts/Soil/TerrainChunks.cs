using Godot;
using System;
using System.Collections.Generic;

namespace BauSandbox;

public class LayerDef
{
    public string key; public Color color; public TexKind tex; public float tile; public float smooth;
    public LayerDef(string k, string hex, TexKind t, float tile, float smooth = 0.1f) { key = k; color = Color.FromHtml(hex); tex = t; this.tile = tile; this.smooth = smooth; }
}

/// <summary>
/// Darstellung und Kollision des Bodens in 16-m-Blöcken. Geänderte Blöcke werden neu aufgebaut
/// (Mesh sofort, Kollision gedrosselt). Ein Shader mischt 12 Bodenschichten mit Normal- und Rauheitskarten.
/// Dazu je Block: Krümel auf losem Material (Erdbrocken, Asphaltschollen, Fräsgut) und Grasbüschel.
/// </summary>
public partial class TerrainChunks : Node3D
{
    public static readonly LayerDef[] Layers =
    {
        new("grass", "#5C7A35", TexKind.Grass, 3f),
        new("topsoil", "#4A3524", TexKind.Topsoil, 2f),
        new("clay", "#9A7046", TexKind.Clay, 2.5f, 0.2f),
        new("sand", "#BCA37B", TexKind.Sand, 2f),
        new("gravel", "#9D9A92", TexKind.Gravel, 1.2f),
        new("loose", "#5E4530", TexKind.LooseSoil, 1.2f),
        new("rubble", "#8F8A84", TexKind.Rubble, 1.5f),
        new("concrete", "#7C7B78", TexKind.Concrete, 3f, 0.25f),
        new("asphalt_old", "#5A5A5B", TexKind.Asphalt, 3f, 0.05f),
        new("asphalt_new", "#2C2C2E", TexKind.AsphaltFresh, 2.5f, 0.25f),
        new("milled", "#4A4948", TexKind.Milled, 1.6f, 0.05f),
        new("hotmix", "#1E1D1C", TexKind.HotMix, 1.2f, 0.45f),
    };

    const int CC = 64; // Zellen je Block
    readonly SoilTerrain s;
    int nChunks;
    MeshInstance3D[] meshes;
    CollisionShape3D[] shapes;
    ArrayMesh[] arrayMeshes;
    MultiMeshInstance3D[] crumbs, grass;
    bool[] dirtyMesh, dirtyCol;
    float colTimer;
    ShaderMaterial mat;
    static StandardMaterial3D crumbMat;
    static ShaderMaterial grassMat;
    static Mesh crumbMesh, plateMesh, grassMesh;
    public static int LayerTexSize = 512;
    public static float GrassDensity = 1f;   // per Grafikstufe

    public TerrainChunks(SoilTerrain soil) { s = soil; Name = "Bodenblöcke"; }
    public TerrainChunks() { }

    const string ShaderCode = @"
shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back, diffuse_burley, specular_schlick_ggx;
uniform sampler2DArray albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray rough_tex : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float tile[12];
uniform float smoothness[12];
varying vec4 w0;
varying vec4 w1;
varying vec4 w2;
varying vec4 ex;
varying vec3 wpos;
varying vec3 wnrm;

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vnoise(vec2 p) {
    vec2 i = floor(p); vec2 f = fract(p); f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
// Netzrisse: Ränder einer verzerrten Zellstruktur
float cracks(vec2 p) {
    p += vec2(vnoise(p * 1.7), vnoise(p * 1.7 + 7.3)) * 0.6;
    vec2 i = floor(p); vec2 f = fract(p);
    float d1 = 9.0, d2 = 9.0;
    for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
        vec2 o = vec2(float(x), float(y));
        vec2 r = o + vec2(hash(i + o), hash(i + o + 3.1)) - f;
        float d = dot(r, r);
        if (d < d1) { d2 = d1; d1 = d; } else if (d < d2) { d2 = d; }
    }
    return 1.0 - smoothstep(0.0, 0.06, sqrt(d2) - sqrt(d1));
}
void vertex() {
    w0 = COLOR;
    w1 = CUSTOM0;
    w2 = CUSTOM1;
    ex = CUSTOM2;
    wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
    wnrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}
void fragment() {
    float ws[12] = float[12](w0.r, w0.g, w0.b, w0.a, w1.r, w1.g, w1.b, w1.a, w2.r, w2.g, w2.b, w2.a);
    vec3 alb = vec3(0.0);
    vec3 nrm = vec3(0.0);
    float rgh = 0.0;
    float tot = 0.0;
    float steep = smoothstep(0.45, 0.8, 1.0 - abs(wnrm.y));
    vec2 side = abs(wnrm.x) > abs(wnrm.z) ? wpos.zy : wpos.xy;
    for (int i = 0; i < 12; i++) {
        float w = ws[i];
        if (w < 0.004) continue;
        vec2 uv = wpos.xz / tile[i];
        // zweite, gedrehte Abtastung gegen sichtbares Kachelmuster
        vec2 uv2 = mat2(vec2(0.8, -0.6), vec2(0.6, 0.8)) * wpos.xz / (tile[i] * 2.7) + 0.37;
        vec2 uvs = side / tile[i];
        vec3 a = mix(texture(albedo_tex, vec3(uv, float(i))).rgb, texture(albedo_tex, vec3(uv2, float(i))).rgb, 0.35);
        vec3 n = texture(normal_tex, vec3(uv, float(i))).rgb;
        float r = texture(rough_tex, vec3(uv, float(i))).r;
        if (steep > 0.01) {
            a = mix(a, texture(albedo_tex, vec3(uvs, float(i))).rgb, steep);
            n = mix(n, texture(normal_tex, vec3(uvs, float(i))).rgb, steep);
        }
        alb += a * w;
        nrm += n * w;
        rgh += mix(r, 1.0 - smoothness[i], 0.5) * w;
        tot += w;
    }
    tot = max(tot, 0.001);
    alb /= tot;
    // großräumige Farbvariation (trockene/feuchte Stellen)
    float macro = vnoise(wpos.xz * 0.045) * 0.6 + vnoise(wpos.xz * 0.17) * 0.4;
    alb *= 0.86 + macro * 0.26;
    // Risse in alter Decke (ex.x: Vorschädigung 0..1, Sägeschnitte = 1)
    float asphaltW = (w2.r + w2.b * 0.5) / tot;
    if (asphaltW > 0.05) {
        float c = cracks(wpos.xz * 0.9) * smoothstep(0.15, 0.6, ex.x + 0.18 * vnoise(wpos.xz * 0.3));
        c = max(c, cracks(wpos.xz * 2.3) * smoothstep(0.55, 1.0, ex.x) * 0.8);
        alb = mix(alb, alb * 0.25, c * asphaltW);
    }
    // Fahrbahnmarkierung (weiß / gelb für Baustellen), leicht abgefahren
    float mw = smoothstep(0.45, 0.6, ex.z) * (0.75 + 0.25 * vnoise(wpos.xz * 6.0));
    float my = smoothstep(0.45, 0.6, ex.w) * (0.8 + 0.2 * vnoise(wpos.xz * 6.0));
    alb = mix(alb, vec3(0.82, 0.82, 0.8), mw);
    alb = mix(alb, vec3(0.85, 0.62, 0.08), my);
    // heißes Mischgut glänzt leicht (Bitumen)
    rgh /= tot;
    rgh = mix(rgh, 0.55, max(mw, my));
    ALBEDO = alb;
    NORMAL_MAP = nrm / tot;
    NORMAL_MAP_DEPTH = 1.3;
    ROUGHNESS = clamp(rgh, 0.05, 1.0);
}
";

    const string GrassShader = @"
shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_disabled;
uniform sampler2D blade_tex : source_color, filter_linear_mipmap;
uniform float fade_end = 55.0;
varying float vfade;
void vertex() {
    vec3 wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
    float h = UV.y < 0.5 ? 1.0 : 0.0;
    float t = TIME * 1.6;
    vec2 wind = vec2(sin(t + wp.x * 0.35 + wp.z * 0.2), cos(t * 0.8 + wp.z * 0.3)) * 0.06;
    VERTEX.xz += wind * h * VERTEX.y * 2.0;
    NORMAL = vec3(0.0, 1.0, 0.0);
    vfade = 1.0 - smoothstep(fade_end * 0.7, fade_end, length(wp - CAMERA_POSITION_WORLD));
}
void fragment() {
    vec4 c = texture(blade_tex, UV);
    if (c.a * vfade < 0.45) discard;
    ALBEDO = c.rgb * COLOR.rgb;
    ROUGHNESS = 0.85;
    BACKLIGHT = vec3(0.25, 0.32, 0.12);
}
";

    public void BuildAll()
    {
        nChunks = (SoilTerrain.Res - 1) / CC;
        int n = nChunks * nChunks;
        meshes = new MeshInstance3D[n]; shapes = new CollisionShape3D[n]; arrayMeshes = new ArrayMesh[n];
        crumbs = new MultiMeshInstance3D[n]; grass = new MultiMeshInstance3D[n];
        dirtyMesh = new bool[n]; dirtyCol = new bool[n];
        mat = new ShaderMaterial { Shader = new Shader { Code = ShaderCode } };
        BuildLayerTextures();
        BuildDetailResources();
        var body = new StaticBody3D { Name = "Bodenkollision", CollisionLayer = BauSandbox.Layers.Terrain, CollisionMask = 0 };
        body.PhysicsMaterialOverride = new PhysicsMaterial { Friction = 0.85f, Rough = false };
        AddChild(body);
        for (int c = 0; c < n; c++)
        {
            arrayMeshes[c] = new ArrayMesh();
            meshes[c] = new MeshInstance3D { Mesh = arrayMeshes[c], MaterialOverride = mat, CastShadow = GeometryInstance3D.ShadowCastingSetting.On };
            AddChild(meshes[c]);
            crumbs[c] = new MultiMeshInstance3D
            {
                Multimesh = new MultiMesh { TransformFormat = MultiMesh.TransformFormatEnum.Transform3D, UseColors = true, Mesh = crumbMesh },
                MaterialOverride = crumbMat, CastShadow = GeometryInstance3D.ShadowCastingSetting.On,
                VisibilityRangeEnd = 90f, VisibilityRangeEndMargin = 10f,
            };
            AddChild(crumbs[c]);
            grass[c] = new MultiMeshInstance3D
            {
                Multimesh = new MultiMesh { TransformFormat = MultiMesh.TransformFormatEnum.Transform3D, UseColors = true, Mesh = grassMesh },
                MaterialOverride = grassMat, CastShadow = GeometryInstance3D.ShadowCastingSetting.Off,
                VisibilityRangeEnd = 70f, VisibilityRangeEndMargin = 8f,
            };
            AddChild(grass[c]);
            shapes[c] = new CollisionShape3D { Shape = new ConcavePolygonShape3D { BackfaceCollision = true } };
            body.AddChild(shapes[c]);
            RebuildMesh(c);
            RebuildCollision(c);
        }
    }

    void BuildLayerTextures()
    {
        int size = LayerTexSize;
        int L = Layers.Length;
        var alb = new Godot.Collections.Array<Image>();
        var nrm = new Godot.Collections.Array<Image>();
        var rgh = new Godot.Collections.Array<Image>();
        var tiles = new float[L]; var sm = new float[L];
        for (int i = 0; i < L; i++)
        {
            var d = Layers[i];
            var r = ProcTex.Make(d.tex, d.color, size);
            var rough = new Color[r.rough.Length];
            for (int q = 0; q < rough.Length; q++) rough[q] = new Color(r.rough[q], r.rough[q], r.rough[q]);
            var ia = ProcTex.ToImage(r.albedo, size); ia.GenerateMipmaps();
            var inn = ProcTex.ToImage(ProcTex.NormalFromHeight(r.height, size, 5f * size / 256f), size); inn.GenerateMipmaps();
            var ir = ProcTex.ToImage(rough, size); ir.GenerateMipmaps();
            alb.Add(ia); nrm.Add(inn); rgh.Add(ir);
            tiles[i] = d.tile; sm[i] = d.smooth;
        }
        var ta = new Texture2DArray(); ta.CreateFromImages(alb);
        var tn = new Texture2DArray(); tn.CreateFromImages(nrm);
        var tr = new Texture2DArray(); tr.CreateFromImages(rgh);
        mat.SetShaderParameter("albedo_tex", ta);
        mat.SetShaderParameter("normal_tex", tn);
        mat.SetShaderParameter("rough_tex", tr);
        mat.SetShaderParameter("tile", tiles);
        mat.SetShaderParameter("smoothness", sm);
    }

    static void BuildDetailResources()
    {
        if (crumbMesh != null) return;
        crumbMesh = SoilFX.RockMesh(5, 0.35f);
        plateMesh = crumbMesh;
        var t = Mats.Textures(TexKind.LooseSoil, 4f);
        crumbMat = new StandardMaterial3D
        {
            VertexColorUseAsAlbedo = true,
            AlbedoTexture = t.alb,
            NormalEnabled = true, NormalTexture = t.nrm,
            Roughness = 0.92f,
            Uv1Triplanar = true, Uv1Scale = new Vector3(3, 3, 3),
            TextureFilter = BaseMaterial3D.TextureFilterEnum.LinearWithMipmaps,
        };
        // Grasbüschel: drei gekreuzte Halm-Karten
        var st = new SurfaceTool();
        st.Begin(Mesh.PrimitiveType.Triangles);
        for (int q = 0; q < 3; q++)
        {
            float a = q * MathF.PI / 3f;
            var d = new Vector3(MathF.Cos(a), 0, MathF.Sin(a)) * 0.22f;
            Vector3 p0 = -d, p1 = d, p2 = d + Vector3.Up * 0.32f, p3 = -d + Vector3.Up * 0.32f;
            void V(Vector3 p, float u, float v) { st.SetNormal(Vector3.Up); st.SetUV(new Vector2(u, v)); st.AddVertex(p); }
            V(p0, 0, 1); V(p2, 1, 0); V(p1, 1, 1);
            V(p0, 0, 1); V(p3, 0, 0); V(p2, 1, 0);
        }
        grassMesh = st.Commit();
        grassMat = new ShaderMaterial { Shader = new Shader { Code = GrassShader } };
        grassMat.SetShaderParameter("blade_tex", BladeTexture());
    }

    static Texture2D BladeTexture()
    {
        int W = 128, H = 128;
        var img = Image.CreateEmpty(W, H, false, Image.Format.Rgba8);
        img.Fill(new Color(0, 0, 0, 0));
        var r = new Rng(17);
        for (int b = 0; b < 26; b++)
        {
            float x0 = 6 + r.Next() * (W - 12);
            float lean = (r.Next() - 0.5f) * 36f;
            float h = H * (0.55f + r.Next() * 0.45f);
            float w = 2.2f + r.Next() * 2.2f;
            var col = new Color(0.30f + r.Next() * 0.12f, 0.42f + r.Next() * 0.16f, 0.14f + r.Next() * 0.08f);
            if (r.Next() < 0.15f) col = new Color(0.55f, 0.52f, 0.3f);
            for (int y = 0; y < (int)h; y++)
            {
                float t = y / h;
                float cx = x0 + lean * t * t;
                float ww = w * (1f - t * 0.85f);
                var c = col * (0.65f + 0.45f * t);
                for (int x = (int)(cx - ww); x <= (int)(cx + ww); x++)
                {
                    if (x < 0 || x >= W) continue;
                    img.SetPixel(x, H - 1 - y, new Color(c.R, c.G, c.B, 1));
                }
            }
        }
        img.GenerateMipmaps();
        return ImageTexture.CreateFromImage(img);
    }

    /// <summary>Krümelfarbe je Material (wird mit der Krümeltextur multipliziert).</summary>
    static Color CrumbColor(byte m, float v) => m switch
    {
        (byte)SoilMat.Rubble => v > 0.7f ? new Color(0.62f, 0.36f, 0.27f) : new Color(0.66f, 0.64f, 0.6f) * (0.8f + v * 0.3f),
        (byte)SoilMat.Gravel => new Color(0.66f, 0.64f, 0.6f) * (0.75f + v * 0.4f),
        (byte)SoilMat.Asphalt => new Color(0.26f, 0.26f, 0.27f) * (0.75f + v * 0.5f),
        (byte)SoilMat.Millings => new Color(0.24f, 0.24f, 0.24f) * (0.8f + v * 0.5f),
        (byte)SoilMat.HotMix => new Color(0.11f, 0.11f, 0.11f),
        _ => new Color(0.52f, 0.39f, 0.27f) * (0.75f + v * 0.5f),
    };

    static float Hash(int x, int y, int s)
    {
        uint h = (uint)(x * 374761393 + y * 668265263 + s * 1103515245);
        h = (h ^ (h >> 13)) * 1274126177u;
        return ((h ^ (h >> 16)) & 0xFFFF) / 65535f;
    }

    readonly List<float> buf = new(65536);
    void AddInstance(Basis b, Vector3 p, Color c)
    {
        buf.Add(b.X.X); buf.Add(b.Y.X); buf.Add(b.Z.X); buf.Add(p.X);
        buf.Add(b.X.Y); buf.Add(b.Y.Y); buf.Add(b.Z.Y); buf.Add(p.Y);
        buf.Add(b.X.Z); buf.Add(b.Y.Z); buf.Add(b.Z.Z); buf.Add(p.Z);
        buf.Add(c.R); buf.Add(c.G); buf.Add(c.B); buf.Add(c.A);
    }

    void RebuildDetail(int c)
    {
        int ci = c % nChunks, cj = c / nChunks;
        int i0 = ci * CC, j0 = cj * CC;
        int R = SoilTerrain.Res;
        float cell = SoilTerrain.Cell;
        // ---- Krümel ----
        buf.Clear();
        int count = 0;
        for (int j = j0; j < j0 + CC; j++)
            for (int i = i0; i < i0 + CC; i++)
            {
                int k = j * R + i;
                float fl = s.fill[k];
                if (fl < 0.012f) continue;
                byte m = s.fillMat[k];
                if (m == (byte)SoilMat.Concrete) continue;
                int maxN = m switch { (byte)SoilMat.Asphalt => 3, (byte)SoilMat.Millings => 3, (byte)SoilMat.HotMix => 1, (byte)SoilMat.Gravel => 2, (byte)SoilMat.Rubble => 2, _ => 3 };
                float dens = U.Clamp01(fl / 0.05f);
                for (int q = 0; q < maxN; q++)
                {
                    float hq = Hash(i, j, q * 7 + 1);
                    if (hq > dens * 0.85f) continue;
                    float jx = (Hash(i, j, q * 7 + 2) - 0.5f) * cell, jz = (Hash(i, j, q * 7 + 3) - 0.5f) * cell;
                    float x = s.Wx(i) + jx, z = s.Wx(j) + jz;
                    float v = Hash(i, j, q * 7 + 4);
                    float size = m switch
                    {
                        (byte)SoilMat.Asphalt => 0.09f + v * v * 0.22f,
                        (byte)SoilMat.Millings => 0.035f + v * 0.04f,
                        (byte)SoilMat.HotMix => 0.03f,
                        (byte)SoilMat.Gravel => 0.04f + v * 0.05f,
                        (byte)SoilMat.Rubble => 0.08f + v * v * 0.2f,
                        _ => 0.05f + v * v * 0.13f,
                    };
                    float flat = m == (byte)SoilMat.Asphalt ? 0.38f : m == (byte)SoilMat.Rubble ? 0.6f : 0.75f;
                    var rot = new Basis(new Vector3(Hash(i, j, q * 7 + 5) - 0.5f, 1f, Hash(i, j, q * 7 + 6) - 0.5f).Normalized(), v * 6.28f);
                    var b = rot * Basis.FromScale(new Vector3(size * (0.8f + v * 0.5f), size * flat, size));
                    float y = s.Height(x, z) - size * flat * 0.18f;
                    AddInstance(b, new Vector3(x, y, z), CrumbColor(m, Hash(i, j, q * 7 + 8)));
                    count++;
                }
            }
        var mm = crumbs[c].Multimesh;
        mm.InstanceCount = 0;
        if (count > 0) { mm.InstanceCount = count; mm.Buffer = buf.ToArray(); }
        // ---- Gras ----
        buf.Clear();
        count = 0;
        if (GrassDensity > 0.01f)
            for (int j = j0; j < j0 + CC; j++)
                for (int i = i0; i < i0 + CC; i++)
                {
                    int k = j * R + i;
                    if (s.surf[k] != 0 || s.fill[k] > 0.003f || s.pave[k] > 0) continue;
                    float depth = s.h0[k] - (s.h[k] - s.fill[k]);
                    if (depth > 0.02f || s.wear[k] > 0.35f) continue;
                    float hq = Hash(i, j, 91);
                    if (hq > 0.62f * GrassDensity) continue;
                    float x = s.Wx(i) + (Hash(i, j, 92) - 0.5f) * cell, z = s.Wx(j) + (Hash(i, j, 93) - 0.5f) * cell;
                    float v = Hash(i, j, 94);
                    float sc = 0.75f + v * 0.7f;
                    var b = new Basis(Vector3.Up, Hash(i, j, 95) * 6.28f) * Basis.FromScale(new Vector3(sc, sc * (0.8f + Hash(i, j, 96) * 0.7f), sc));
                    float tint = 0.85f + Hash(i, j, 97) * 0.3f;
                    AddInstance(b, new Vector3(x, s.Height(x, z) - 0.02f, z), new Color(tint, tint * (0.95f + v * 0.1f), tint * 0.9f));
                    count++;
                }
        var gm = grass[c].Multimesh;
        gm.InstanceCount = 0;
        if (count > 0) { gm.InstanceCount = count; gm.Buffer = buf.ToArray(); }
    }

    void RebuildMesh(int c)
    {
        int ci = c % nChunks, cj = c / nChunks;
        int i0 = ci * CC, j0 = cj * CC;
        int V = CC + 1;
        int R = SoilTerrain.Res;
        var verts = new Vector3[V * V];
        var nors = new Vector3[V * V];
        var cols = new Color[V * V];
        var custom = new float[V * V * 4];
        var custom1 = new float[V * V * 4];
        var custom2 = new float[V * V * 4];
        var uvs = new Vector2[V * V];
        var h = s.h;
        float cell = SoilTerrain.Cell;
        for (int j = 0; j < V; j++)
            for (int i = 0; i < V; i++)
            {
                int gi = i0 + i, gj = j0 + j;
                int k = gj * R + gi;
                int q = j * V + i;
                float x = s.Wx(gi), z = s.Wx(gj);
                verts[q] = new Vector3(x, h[k], z);
                float hl = h[gj * R + Math.Max(0, gi - 1)], hr = h[gj * R + Math.Min(R - 1, gi + 1)];
                float hd = h[Math.Max(0, gj - 1) * R + gi], hu = h[Math.Min(R - 1, gj + 1) * R + gi];
                nors[q] = new Vector3(hl - hr, 2 * cell, hd - hu).Normalized();
                var w = s.Weights(k);
                cols[q] = new Color(w[0], w[1], w[2], w[3]);
                custom[q * 4] = w[4]; custom[q * 4 + 1] = w[5]; custom[q * 4 + 2] = w[6]; custom[q * 4 + 3] = w[7];
                custom1[q * 4] = w[8]; custom1[q * 4 + 1] = w[9]; custom1[q * 4 + 2] = w[10]; custom1[q * 4 + 3] = w[11];
                custom2[q * 4] = s.pave[k] > 0 ? s.crack[k] : 0f;
                custom2[q * 4 + 1] = s.comp[k];
                custom2[q * 4 + 2] = s.mark[k] == 1 && s.pave[k] > 0.005f && s.fill[k] < 0.01f ? 1f : 0f;
                custom2[q * 4 + 3] = s.mark[k] == 2 && s.pave[k] > 0.005f && s.fill[k] < 0.01f ? 1f : 0f;
                uvs[q] = new Vector2(x, z);
            }
        var idx = new int[CC * CC * 6];
        int p = 0;
        for (int j = 0; j < CC; j++)
            for (int i = 0; i < CC; i++)
            {
                int a = j * V + i, b = a + 1, cc = a + V, d = cc + 1;
                // Godot: Vorderseite im Uhrzeigersinn (von oben gesehen)
                if (((i0 + i + j0 + j) & 1) == 1) { idx[p++] = a; idx[p++] = b; idx[p++] = cc; idx[p++] = b; idx[p++] = d; idx[p++] = cc; }
                else { idx[p++] = a; idx[p++] = d; idx[p++] = cc; idx[p++] = a; idx[p++] = b; idx[p++] = d; }
            }
        var arrays = new Godot.Collections.Array();
        arrays.Resize((int)Mesh.ArrayType.Max);
        arrays[(int)Mesh.ArrayType.Vertex] = verts;
        arrays[(int)Mesh.ArrayType.Normal] = nors;
        arrays[(int)Mesh.ArrayType.Color] = cols;
        arrays[(int)Mesh.ArrayType.TexUV] = uvs;
        arrays[(int)Mesh.ArrayType.Custom0] = custom;
        arrays[(int)Mesh.ArrayType.Custom1] = custom1;
        arrays[(int)Mesh.ArrayType.Custom2] = custom2;
        arrays[(int)Mesh.ArrayType.Index] = idx;
        var m = arrayMeshes[c];
        m.ClearSurfaces();
        var fmt = (Mesh.ArrayFormat)(((long)Mesh.ArrayCustomFormat.RgbaFloat << (int)Mesh.ArrayFormat.FormatCustom0Shift)
                                   | ((long)Mesh.ArrayCustomFormat.RgbaFloat << (int)Mesh.ArrayFormat.FormatCustom1Shift)
                                   | ((long)Mesh.ArrayCustomFormat.RgbaFloat << (int)Mesh.ArrayFormat.FormatCustom2Shift));
        m.AddSurfaceFromArrays(Mesh.PrimitiveType.Triangles, arrays, null, null, fmt);
        RebuildDetail(c);
        dirtyMesh[c] = false;
    }

    void RebuildCollision(int c)
    {
        int ci = c % nChunks, cj = c / nChunks;
        int i0 = ci * CC, j0 = cj * CC;
        int R = SoilTerrain.Res;
        var faces = new Vector3[CC * CC * 6];
        int p = 0;
        var h = s.h;
        for (int j = 0; j < CC; j++)
            for (int i = 0; i < CC; i++)
            {
                int gi = i0 + i, gj = j0 + j;
                var a = new Vector3(s.Wx(gi), h[gj * R + gi], s.Wx(gj));
                var b = new Vector3(s.Wx(gi + 1), h[gj * R + gi + 1], s.Wx(gj));
                var cc = new Vector3(s.Wx(gi), h[(gj + 1) * R + gi], s.Wx(gj + 1));
                var d = new Vector3(s.Wx(gi + 1), h[(gj + 1) * R + gi + 1], s.Wx(gj + 1));
                faces[p++] = a; faces[p++] = b; faces[p++] = cc;
                faces[p++] = b; faces[p++] = d; faces[p++] = cc;
            }
        ((ConcavePolygonShape3D)shapes[c].Shape).SetFaces(faces);
        dirtyCol[c] = false;
    }

    public void MarkDirty(int i0, int j0, int i1, int j1)
    {
        int c0 = Math.Clamp(i0 / CC, 0, nChunks - 1), c1 = Math.Clamp(i1 / CC, 0, nChunks - 1);
        int r0 = Math.Clamp(j0 / CC, 0, nChunks - 1), r1 = Math.Clamp(j1 / CC, 0, nChunks - 1);
        for (int r = r0; r <= r1; r++)
            for (int c = c0; c <= c1; c++) { dirtyMesh[r * nChunks + c] = true; dirtyCol[r * nChunks + c] = true; }
    }

    public void Flush(float dt)
    {
        for (int c = 0; c < dirtyMesh.Length; c++) if (dirtyMesh[c]) RebuildMesh(c);
        colTimer += dt;
        if (colTimer > 0.12f)
        {
            colTimer = 0;
            for (int c = 0; c < dirtyCol.Length; c++) if (dirtyCol[c]) RebuildCollision(c);
        }
    }
}
