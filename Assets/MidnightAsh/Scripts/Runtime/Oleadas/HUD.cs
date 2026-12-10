using System.Collections.Generic;
using UnityEngine;

namespace MidnightAsh
{
    /// <summary>Interfaz con IMGUI y arte propio (Resources/UI, ver Art/UI/interfaz.py): metal dorado, esmalte, gemas y la letra
    /// Cinzel. Se dibuja sobre un lienzo virtual de 900 de alto que se escala a cualquier pantalla.</summary>
    public static class HUD
    {
        public static readonly Color Ceniza = new(0.95f, 0.72f, 0.38f), Fondo = new(0.06f, 0.05f, 0.07f, 0.88f), Borde = new(0.55f, 0.36f, 0.2f, 1f);
        public static readonly Color Oro = new(1f, 0.86f, 0.55f), Hueso = new(0.95f, 0.91f, 0.84f), Gris = new(0.72f, 0.68f, 0.64f);
        public static readonly Color ColorVida = new(0.8f, 0.1f, 0.12f), ColorResistencia = new(0.22f, 0.66f, 0.3f);
        public const float AltoVirtual = 900f;
        /// <summary>Las grabaciones automáticas lo activan: el ratón y el teclado del escritorio no pulsan nada en la interfaz.</summary>
        public static bool SinEntrada;
        public static float Escala => Screen.height / AltoVirtual;
        public static float Ancho => Screen.width / Escala;
        static bool Pinta => Event.current.type == EventType.Repaint;

        // ------------------------------------------------------------- recursos
        static readonly Dictionary<string, Texture2D> texturas = new();
        public static Texture2D Tex(string n)
        {
            if (!texturas.TryGetValue(n, out var t)) texturas[n] = t = Resources.Load<Texture2D>("UI/" + n);
            return t;
        }
        static Font regular, negrita, negra;
        static Font Letra(FontStyle e)
        {
            if (!regular) { regular = Resources.Load<Font>("UI/Fuentes/Cinzel-Regular"); negrita = Resources.Load<Font>("UI/Fuentes/Cinzel-Bold"); negra = Resources.Load<Font>("UI/Fuentes/Cinzel-Black"); }
            return e == FontStyle.Bold ? negrita : e == FontStyle.BoldAndItalic ? negra : regular;
        }

        /// <summary>Pasa al lienzo virtual (900 de alto). Devuelve la matriz previa para restaurarla.</summary>
        public static Matrix4x4 Lienzo() { var m = GUI.matrix; GUI.matrix = Matrix4x4.Scale(new Vector3(Escala, Escala, 1f)); return m; }

        // ------------------------------------------------------------- texto
        static readonly Dictionary<(int, TextAnchor, FontStyle, bool), GUIStyle> estilos = new();
        /// <summary>Cinzel para títulos y cifras (Negrita = Cinzel Bold, Negrita y cursiva = Cinzel Black); Italic = letra normal en
        /// cursiva, para textos largos que en Cinzel costarían de leer.</summary>
        public static GUIStyle Estilo(int tam, TextAnchor ancla = TextAnchor.MiddleCenter, FontStyle estilo = FontStyle.Normal, bool ajustar = false)
        {
            var k = (tam, ancla, estilo, ajustar);
            if (estilos.TryGetValue(k, out var s) && s.font) return s;
            s = new GUIStyle(GUI.skin.label) { fontSize = tam, alignment = ancla, wordWrap = ajustar, richText = true, clipping = TextClipping.Overflow };
            if (estilo == FontStyle.Italic) s.fontStyle = FontStyle.Italic; else { s.font = Letra(estilo); s.fontStyle = FontStyle.Normal; }
            return estilos[k] = s;
        }

        /// <summary>Texto con sombra: legible sobre la capilla oscura y sobre el fuego.</summary>
        public static void Texto(Rect r, string t, GUIStyle s, Color c)
        {
            var c0 = s.normal.textColor;
            s.normal.textColor = new Color(0f, 0f, 0f, 0.85f * c.a); GUI.Label(new Rect(r.x + 2, r.y + 2, r.width, r.height), t, s);
            s.normal.textColor = new Color(0f, 0f, 0f, 0.45f * c.a); GUI.Label(new Rect(r.x - 1, r.y + 1, r.width, r.height), t, s);
            s.normal.textColor = c; GUI.Label(r, t, s);
            s.normal.textColor = c0;
        }

        // ------------------------------------------------------------- piezas
        static readonly Dictionary<string, GUIStyle> nueve = new();
        /// <summary>Textura estirada en 9 partes. escala agranda o achica también los bordes (las puntas de las barras).</summary>
        public static void Nueve(Rect r, string tex, int izq, int der, int arr, int aba, float escala = 1f, Color? tinte = null)
        {
            if (!Pinta) return;
            var t = Tex(tex); if (!t) return;
            string k = tex + izq + "_" + der + "_" + arr + "_" + aba;
            if (!nueve.TryGetValue(k, out var s)) nueve[k] = s = new GUIStyle { normal = { background = t }, border = new RectOffset(izq, der, arr, aba) };
            var m = GUI.matrix; var c = GUI.color; if (tinte.HasValue) GUI.color = tinte.Value;
            GUI.matrix = m * Matrix4x4.TRS(new Vector3(r.x, r.y, 0f), Quaternion.identity, new Vector3(escala, escala, 1f));
            s.Draw(new Rect(0f, 0f, r.width / escala, r.height / escala), false, false, false, false);
            GUI.matrix = m; GUI.color = c;
        }

        public static void Imagen(Rect r, string tex, Color? tinte = null)
        {
            if (!Pinta) return;
            var t = Tex(tex); if (!t) return;
            var c = GUI.color; if (tinte.HasValue) GUI.color = tinte.Value;
            GUI.DrawTexture(r, t, ScaleMode.ScaleToFit); GUI.color = c;
        }

        public static void Placa(Rect r, bool roja = false) => Nueve(r, roja ? "Placa_Roja" : "Placa", 36, 36, 0, 0, r.height / 64f);
        public static void Panel(Rect r) => Nueve(r, "Panel", 56, 56, 56, 56, 0.85f);
        public static void Separador(Rect r) => Imagen(r, "Separador");

        public static void Oscurecer(float a)
        {
            if (!Pinta) return;
            GUI.color = new Color(0f, 0f, 0f, a); GUI.DrawTexture(new Rect(-10, -10, Ancho + 20, AltoVirtual + 20), Texture2D.whiteTexture);
            GUI.color = Color.white; GUI.DrawTexture(new Rect(-10, -10, Ancho + 20, AltoVirtual + 20), Tex("Vineta"));
        }

        /// <summary>Botón con textura (normal, encima, apagado). Devuelve si se pulsó.</summary>
        public static bool Boton(Rect r, string texto, bool activo = true, bool elegido = false, int tam = 18)
        {
            bool encima = activo && (elegido || (!SinEntrada && r.Contains(Event.current.mousePosition)));
            Nueve(r, !activo ? "Boton_Apagado" : encima ? "Boton_Encima" : "Boton", 22, 22, 0, 0, r.height / 52f);
            Texto(r, texto, Estilo(tam, TextAnchor.MiddleCenter, FontStyle.Bold), activo ? (encima ? Color.white : Hueso) : Gris);
            if (!activo || SinEntrada) return false;
            bool pulsado = GUI.Button(r, GUIContent.none, GUIStyle.none);
            if (pulsado) AudioCapilla.Interfaz("UI_Click");
            return pulsado;
        }

        // ------------------------------------------------------------- barras
        static readonly Dictionary<string, float> retardo = new();
        /// <summary>Barra adornada: marco dorado (con punta a la derecha, o doble), relleno con brillo y el daño reciente en
        /// blanco, que se vacía despacio para que se vea cuánto quitó el golpe.</summary>
        public static void BarraAdornada(Rect r, float v, Color c, string id, bool doble = false)
        {
            v = Mathf.Clamp01(v);
            float s = r.height / (doble ? 52f : 60f), borde = (doble ? 28f : 32f) * s;
            var dentro = new Rect(r.x + borde, r.y + 8f * s, r.width - 2f * borde, r.height - 16f * s);
            if (Pinta)
            {
                float lag = retardo.TryGetValue(id, out var l) ? l : v;
                lag = v >= lag ? v : Mathf.MoveTowards(lag, v, Time.unscaledDeltaTime * 0.3f);
                retardo[id] = lag;
                Imagen(dentro, "Fondo_Barra");
                var t = Tex("Relleno_Barra");
                if (t)
                {
                    GUI.color = new Color(1f, 0.95f, 0.85f, 0.8f); GUI.DrawTexture(new Rect(dentro.x, dentro.y, dentro.width * lag, dentro.height), t, ScaleMode.StretchToFill);
                    GUI.color = c; GUI.DrawTexture(new Rect(dentro.x, dentro.y, dentro.width * v, dentro.height), t, ScaleMode.StretchToFill);
                    GUI.color = Color.white;
                }
            }
            Nueve(r, doble ? "Marco_Barra_Doble" : "Marco_Barra", doble ? 28 : 32, doble ? 28 : 34, 0, 0, s);
        }

        /// <summary>Compatibilidad: barra fina sin marco (la postura del guardián, la capilla).</summary>
        public static void Barra(Rect r, float v, Color c)
        {
            if (!Pinta) return;
            GUI.color = new Color(0f, 0f, 0f, 0.65f); GUI.DrawTexture(r, Texture2D.whiteTexture);
            var t = Tex("Relleno_Barra") ?? Texture2D.whiteTexture;
            GUI.color = c; GUI.DrawTexture(new Rect(r.x + 1, r.y + 1, (r.width - 2) * Mathf.Clamp01(v), r.height - 2), t, ScaleMode.StretchToFill);
            GUI.color = Color.white;
        }

        // ------------------------------------------------------------- bloques del HUD
        /// <summary>Retrato con vida, resistencia y cargas de esquiva (arriba a la izquierda).</summary>
        public static void Vitales(Atributos a, ControlJugador control = null)
        {
            var previa = Lienzo();
            BarraAdornada(new Rect(128, 32, 440, 50), a.Vida / Mathf.Max(1f, a.vidaMax), ColorVida, "vida");
            Texto(new Rect(178, 32, 380, 50), $"Vida   {Mathf.CeilToInt(a.Vida)}/{Mathf.CeilToInt(a.vidaMax)}", Estilo(19, TextAnchor.MiddleLeft, FontStyle.Bold), Hueso);
            BarraAdornada(new Rect(128, 84, 380, 42), a.Resistencia / Mathf.Max(1f, a.resistenciaMax), ColorResistencia, "resistencia");
            Texto(new Rect(178, 84, 320, 42), $"Resistencia   {Mathf.CeilToInt(a.Resistencia)}/{Mathf.CeilToInt(a.resistenciaMax)}", Estilo(16, TextAnchor.MiddleLeft, FontStyle.Bold), Hueso);
            if (control)
                for (int i = 0; i < control.cargasMax; i++)
                {
                    var g = new Rect(178 + i * 26, 128, 22, 22);
                    Imagen(g, "Gema_Vacia"); Imagen(g, "Gema_Llena", new Color(1, 1, 1, Mathf.Clamp01(control.Cargas - i)));
                }
            Imagen(new Rect(8, 6, 160, 160), "Retrato_Elfo_Marco");
            GUI.matrix = previa;
        }

        public static string NombreEnemigo(Combatiente c)
        {
            if (!c) return "";
            if (c.GetComponent<IASombra>()) return "Sombra";
            if (c.GetComponent<IANecrofago>()) return "Necrófago";
            if (c.GetComponent<IAGuardian>()) return "Guardián de Ceniza";
            return "Enemigo";
        }

        public static Color ColorEnemigo(Combatiente c) =>
            c && c.GetComponent<IASombra>() ? new Color(0.58f, 0.3f, 0.92f) : c && c.GetComponent<IAGuardian>() ? new Color(0.9f, 0.35f, 0.08f) : new Color(0.55f, 0.72f, 0.18f);

        /// <summary>Barras pequeñas sobre los enemigos que se ven (no las del objetivo, que va arriba a la derecha).</summary>
        public static void EnemigosVisibles(Combatiente objetivo = null)
        {
            var cam = Camera.main;
            if (!cam || !Pinta) return;
            var previa = Lienzo(); float esc = Escala;
            foreach (var e in Enemigo.Vivos)
            {
                if (!e || e.esJefe || e.Combatiente == objetivo) continue;
                var sombra = e.GetComponent<IASombra>();
                if (sombra && (sombra.Fase == IASombra.Estado.Espera || sombra.Fase == IASombra.Estado.Desvanece)) continue;
                var cc = e.GetComponent<CharacterController>();
                var centro = cc && cc.enabled ? cc.bounds.center : e.transform.position + Vector3.up;
                var pos = cam.WorldToViewportPoint(centro + Vector3.up * (cc && cc.enabled ? cc.bounds.extents.y + .2f : 1.2f));
                if (pos.z <= 0 || pos.z > 18 || pos.x < 0 || pos.x > 1 || pos.y < 0 || pos.y > 1) continue;
                if (Physics.Linecast(cam.transform.position, centro, out var hit, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore)
                    && !hit.transform.IsChildOf(e.transform)) continue;
                var a = e.Combatiente.Atributos;
                float x = pos.x * Ancho, y = (1 - pos.y) * AltoVirtual, w = Mathf.Lerp(130f, 80f, pos.z / 18f);
                Texto(new Rect(x - 80, y - 24, 160, 18), NombreEnemigo(e.Combatiente), Estilo(13, TextAnchor.MiddleCenter, FontStyle.Bold), Hueso);
                BarraAdornada(new Rect(x - w / 2, y - 6, w, 16), a.Vida / Mathf.Max(1, a.vidaMax), ColorEnemigo(e.Combatiente), "flot" + e.GetEntityId(), true);
            }
            GUI.matrix = previa;
        }

        /// <summary>Nombre y vida del enemigo al que miras (arriba a la derecha).</summary>
        public static void Objetivo(Combatiente c, float yArriba)
        {
            if (!c || !c.Atributos.Vivo) return;
            var previa = Lienzo(); float W = Ancho; var a = c.Atributos;
            Texto(new Rect(W - 400, yArriba, 300, 26), NombreEnemigo(c), Estilo(18, TextAnchor.MiddleLeft, FontStyle.Bold), Hueso);
            Texto(new Rect(W - 400, yArriba, 330, 26), $"{Mathf.CeilToInt(a.Vida)}/{Mathf.CeilToInt(a.vidaMax)}", Estilo(16, TextAnchor.MiddleRight), Hueso);
            BarraAdornada(new Rect(W - 420, yArriba + 26, 370, 34), a.Vida / Mathf.Max(1, a.vidaMax), ColorEnemigo(c), "objetivo" + c.GetEntityId(), true);
            GUI.matrix = previa;
        }

        public static string IconoArma(Arma a)
        {
            if (!a) return null;
            foreach (var n in new[] { "Daga", "Hoz", "Espada", "Orbe", "Farol" }) if (a.nombre.Contains(n)) return "Arma_" + n;
            return null;
        }

        public static void Gemas(Rect r, int llenas, int total)
        {
            for (int i = 0; i < total; i++) Imagen(new Rect(r.x + i * (r.height + 3), r.y, r.height, r.height), i < llenas ? "Gema_Llena" : "Gema_Vacia");
        }
    }
}
