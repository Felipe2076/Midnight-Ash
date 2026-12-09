using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace MidnightAsh.EditorTools
{
    /// <summary>Materiales URP Lit para los constructores. Reutiliza el material que ya exista en la ruta (su GUID no cambia y
    /// las escenas y prefabs que lo usan no lo pierden); si aún era del render Built-in, le cambia el shader.
    /// El color va a _BaseColor y la textura a _BaseMap (material.color / mainTexture apuntan a ellos en URP Lit).</summary>
    internal static class MaterialesURP
    {
        const string Lit = "Universal Render Pipeline/Lit";

        public static Material Obtener(string ruta, string nombre)
        {
            var sh = Shader.Find(Lit);
            if (!sh) throw new System.Exception($"Midnight Ash: no se encuentra el shader {Lit} (¿falta el paquete de URP?)");
            System.IO.Directory.CreateDirectory(System.IO.Path.GetDirectoryName(ruta));
            var m = AssetDatabase.LoadAssetAtPath<Material>(ruta);
            if (!m) { m = new Material(sh) { name = nombre }; AssetDatabase.CreateAsset(m, ruta); }
            else if (m.shader != sh) m.shader = sh;
            EditorUtility.SetDirty(m);
            return m;
        }

        public static void Superficie(Material m, Color c, float metal = 0f, float liso = 0.3f, Texture textura = null)
        {
            m.color = c; m.SetFloat("_Metallic", metal); m.SetFloat("_Smoothness", liso);
            if (textura) m.mainTexture = textura;
        }

        public static void Emision(Material m, Color? color, Texture mapa = null)
        {
            if (color is { } e)
            {
                m.EnableKeyword("_EMISSION"); m.SetColor("_EmissionColor", e);
                if (mapa) m.SetTexture("_EmissionMap", mapa);
                m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive;
            }
            else { m.DisableKeyword("_EMISSION"); m.SetColor("_EmissionColor", Color.black); }
        }

        /// <summary>Superficie transparente con mezcla alfa (el reflejo también se desvanece).</summary>
        public static void Transparente(Material m)
        {
            m.SetFloat("_Surface", 1f); m.SetFloat("_Blend", 0f); m.SetOverrideTag("RenderType", "Transparent");
            m.SetFloat("_SrcBlend", (float)BlendMode.SrcAlpha); m.SetFloat("_DstBlend", (float)BlendMode.OneMinusSrcAlpha);
            m.SetFloat("_SrcBlendAlpha", (float)BlendMode.One); m.SetFloat("_DstBlendAlpha", (float)BlendMode.OneMinusSrcAlpha);
            m.SetFloat("_ZWrite", 0f); m.EnableKeyword("_SURFACE_TYPE_TRANSPARENT"); m.renderQueue = (int)RenderQueue.Transparent;
        }
    }
}
