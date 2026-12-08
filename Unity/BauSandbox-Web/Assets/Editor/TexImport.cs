// Import der aus der Browser-Fassung exportierten Texturen: lineare Werte (wie dort), kachelbar, Mipmaps
using UnityEditor;
using UnityEngine;

public class TexImport : AssetPostprocessor
{
    void OnPreprocessTexture()
    {
        if (!assetPath.Contains("Resources/Textures")) return;
        var ti = (TextureImporter)assetImporter;
        ti.textureType = TextureImporterType.Default;
        ti.sRGBTexture = false;
        ti.wrapMode = TextureWrapMode.Repeat;
        ti.filterMode = FilterMode.Trilinear;
        ti.anisoLevel = 4;
        ti.mipmapEnabled = true;
        ti.alphaIsTransparency = assetPath.Contains("softDot");
        ti.textureCompression = TextureImporterCompression.Uncompressed;
        ti.isReadable = false;
    }
}
