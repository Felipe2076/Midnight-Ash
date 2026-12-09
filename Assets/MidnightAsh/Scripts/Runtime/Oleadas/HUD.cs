using UnityEngine;

namespace MidnightAsh
{
    /// <summary>Piezas de interfaz con IMGUI (sin dependencias de UI): barras, paneles y textos con sombra.</summary>
    public static class HUD
    {
        public static readonly Color Ceniza = new(0.95f, 0.72f, 0.38f), Fondo = new(0.06f, 0.05f, 0.07f, 0.88f), Borde = new(0.55f, 0.36f, 0.2f, 1f);

        public static void Barra(Rect r, float v, Color c)
        {
            GUI.color = new Color(0f, 0f, 0f, 0.6f); GUI.DrawTexture(r, Texture2D.whiteTexture);
            GUI.color = c; GUI.DrawTexture(new Rect(r.x + 2, r.y + 2, (r.width - 4) * Mathf.Clamp01(v), r.height - 4), Texture2D.whiteTexture);
            GUI.color = Color.white;
        }

        public static void Panel(Rect r)
        {
            GUI.color = Borde; GUI.DrawTexture(r, Texture2D.whiteTexture);
            GUI.color = Fondo; GUI.DrawTexture(new Rect(r.x + 2, r.y + 2, r.width - 4, r.height - 4), Texture2D.whiteTexture);
            GUI.color = Color.white;
        }

        public static GUIStyle Estilo(int tam, TextAnchor ancla = TextAnchor.MiddleCenter, FontStyle estilo = FontStyle.Normal, bool ajustar = false)
            => new(GUI.skin.label) { fontSize = tam, alignment = ancla, fontStyle = estilo, wordWrap = ajustar, richText = true };

        /// <summary>Texto con sombra: legible sobre la capilla oscura y sobre el fuego.</summary>
        public static void Texto(Rect r, string t, GUIStyle s, Color c)
        {
            var c0 = s.normal.textColor;
            s.normal.textColor = new Color(0f, 0f, 0f, 0.85f); GUI.Label(new Rect(r.x + 2, r.y + 2, r.width, r.height), t, s);
            s.normal.textColor = c; GUI.Label(r, t, s);
            s.normal.textColor = c0;
        }
    }
}
