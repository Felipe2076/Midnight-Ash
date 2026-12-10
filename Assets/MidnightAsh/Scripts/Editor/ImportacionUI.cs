using UnityEditor;
using UnityEngine;

namespace MidnightAsh.EditorTools
{
    /// <summary>Texturas de la interfaz: nítidas (sin mipmaps ni compresión, que ensucia los degradados dorados), sin repetir
    /// en los bordes y con la transparencia limpia.</summary>
    class ImportacionUI : AssetPostprocessor
    {
        void OnPreprocessTexture()
        {
            if (!assetPath.Contains("/Resources/UI/")) return;
            var t = (TextureImporter)assetImporter;
            t.textureType = TextureImporterType.Default;
            t.mipmapEnabled = false; t.wrapMode = TextureWrapMode.Clamp; t.filterMode = FilterMode.Bilinear;
            t.alphaIsTransparency = true; t.npotScale = TextureImporterNPOTScale.None;
            t.textureCompression = TextureImporterCompression.Uncompressed; t.maxTextureSize = 1024;
        }
    }
}
