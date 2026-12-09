using System.Collections.Generic;
using System.Text;
using UnityEngine;

namespace MidnightAsh
{
    /// <summary>Tienda del brasero: entre oleadas se compran, equipan y mejoran armas con ceniza.</summary>
    public class Tienda : MonoBehaviour
    {
        public Arsenal arsenal;
        public ControlJugador control;
        public List<Arma> catalogo = new();
        public bool Abierta { get; private set; }
        public string Mensaje { get; private set; } = "";
        int abiertaEn; Vector2 scroll; float mensajeHasta;

        Bolsa Bolsa => arsenal ? arsenal.GetComponent<Bolsa>() : null;

        public void Abrir()
        {
            if (Abierta || !arsenal) return;
            Abierta = true; abiertaEn = Time.frameCount;
            if (control) control.Habilitado = false;
            Cursor.lockState = CursorLockMode.None; Cursor.visible = true;
        }

        public void Cerrar()
        {
            if (!Abierta) return;
            Abierta = false;
            if (control) control.Habilitado = true;
            Cursor.lockState = CursorLockMode.Locked; Cursor.visible = false;
        }

        void Update()
        {
            if (Abierta && Time.frameCount > abiertaEn && (Entrada.Cerrar || Entrada.Interactuar)) Cerrar();
        }

        /// <summary>Compra o mejora (lo usan los botones y las pruebas).</summary>
        public bool Comprar(Arma a)
        {
            bool ok = arsenal.ComprarOMejorar(a);
            Avisar(ok ? (arsenal.Nivel(a) == 1 ? $"Has comprado {a.nombre}" : $"{a.nombre} sube a nivel {arsenal.Nivel(a)}") : "No te llega la ceniza");
            return ok;
        }

        void Avisar(string m) { Mensaje = m; mensajeHasta = Time.unscaledTime + 2f; }

        // ------------------------------------------------------------- textos
        public static string Detalle(Arma a, NivelArma n)
        {
            var sb = new StringBuilder();
            if (a.tipo == TipoArma.Empunada)
            {
                sb.Append($"Daño ×{n.multDanio:0.##}");
                if (n.alcanceExtra > 0f) sb.Append($" · Alcance +{n.alcanceExtra:0.##} m");
                if (n.radioExtra > 0f) sb.Append($" · Barrido +{n.radioExtra:0.##} m");
                if (n.multPostura != 1f) sb.Append($" · Postura ×{n.multPostura:0.##}");
                if (a.efecto == EfectoArma.Quemadura) sb.Append($" · Quema {n.potencia:0} por s durante {n.duracion:0} s");
            }
            else
            {
                sb.Append($"Conjuro ×{n.multDanio:0.##}");
                if (a.efecto == EfectoArma.Explosion) sb.Append($" · Explota en {n.potencia:0.#} m");
                if (a.efecto == EfectoArma.Luz) sb.Append(" · Luz que aturde a las Sombras");
                if (n.multCosteEscudo != 1f) sb.Append($" · Barrera −{(1f - n.multCosteEscudo) * 100f:0} %");
                if (n.multCuracion != 1f) sb.Append($" · Canalización ×{n.multCuracion:0.##}");
            }
            return sb.ToString();
        }

        // ------------------------------------------------------------- panel
        void OnGUI()
        {
            if (!Abierta || !arsenal) return;
            float w = Mathf.Min(980f, Screen.width - 40f), h = Mathf.Min(620f, Screen.height - 40f);
            var r = new Rect((Screen.width - w) / 2f, (Screen.height - h) / 2f, w, h);
            HUD.Panel(r);
            var titulo = HUD.Estilo(28, TextAnchor.MiddleLeft, FontStyle.Bold);
            HUD.Texto(new Rect(r.x + 24, r.y + 14, w - 48, 40), "Tienda del brasero", titulo, HUD.Ceniza);
            HUD.Texto(new Rect(r.x + 24, r.y + 14, w - 48, 40), $"{(Bolsa ? Bolsa.Ceniza : 0)} ceniza", HUD.Estilo(22, TextAnchor.MiddleRight, FontStyle.Bold), HUD.Ceniza);

            float colW = (w - 72f) / 2f, y0 = r.y + 70f;
            Columna(new Rect(r.x + 24, y0, colW, h - 130f), "Empuñadas", TipoArma.Empunada);
            Columna(new Rect(r.x + 48 + colW, y0, colW, h - 130f), "Mágicas", TipoArma.Magica);

            var pie = HUD.Estilo(15);
            string m = Time.unscaledTime < mensajeHasta ? Mensaje : "E o Esc para cerrar";
            HUD.Texto(new Rect(r.x, r.yMax - 48, w, 30), m, pie, Color.white);
        }

        void Columna(Rect r, string titulo, TipoArma tipo)
        {
            HUD.Texto(new Rect(r.x, r.y, r.width, 26), titulo, HUD.Estilo(20, TextAnchor.MiddleLeft, FontStyle.Bold), new Color(0.85f, 0.8f, 0.75f));
            float y = r.y + 34f;
            foreach (var a in catalogo)
            {
                if (!a || a.tipo != tipo) continue;
                Tarjeta(new Rect(r.x, y, r.width, 112f), a);
                y += 120f;
            }
        }

        void Tarjeta(Rect r, Arma a)
        {
            int nivel = arsenal.Nivel(a); bool equipada = arsenal.Equipada(a);
            GUI.color = equipada ? new Color(a.color.r, a.color.g, a.color.b, 0.35f) : new Color(1f, 1f, 1f, 0.06f);
            GUI.DrawTexture(r, Texture2D.whiteTexture); GUI.color = Color.white;
            string estrellas = nivel == 0 ? "" : $"  <color=#f3b862>{new string('●', nivel)}{new string('○', a.NivelMax - nivel)}</color>";
            HUD.Texto(new Rect(r.x + 10, r.y + 6, r.width - 150, 24), $"<b>{a.nombre}</b>{estrellas}", HUD.Estilo(17, TextAnchor.MiddleLeft), Color.white);
            HUD.Texto(new Rect(r.x + 10, r.y + 30, r.width - 150, 40), a.descripcion, HUD.Estilo(13, TextAnchor.UpperLeft, FontStyle.Italic, true), new Color(0.82f, 0.78f, 0.74f));
            var n = a.Nivel(Mathf.Max(nivel, 1));
            string det = Detalle(a, n);
            if (nivel > 0 && nivel < a.NivelMax) det += $"\n<color=#f3b862>Nivel {nivel + 1}: {Detalle(a, a.Nivel(nivel + 1))}</color>";
            HUD.Texto(new Rect(r.x + 10, r.y + 68, r.width - 150, 42), det, HUD.Estilo(12, TextAnchor.UpperLeft, FontStyle.Normal, true), new Color(0.9f, 0.88f, 0.85f));

            int coste = arsenal.CosteSiguiente(a);
            var b = new Rect(r.xMax - 132, r.y + 12, 120, 38);
            if (nivel >= a.NivelMax) { GUI.enabled = false; GUI.Button(b, "Al máximo"); GUI.enabled = true; }
            else
            {
                GUI.enabled = Bolsa && Bolsa.Ceniza >= coste;
                if (GUI.Button(b, nivel == 0 ? $"Comprar\n{coste}" : $"Mejorar\n{coste}")) Comprar(a);
                GUI.enabled = true;
            }
            if (nivel > 0 && !equipada && GUI.Button(new Rect(r.xMax - 132, r.y + 58, 120, 30), "Equipar")) arsenal.Equipar(a);
            if (equipada) HUD.Texto(new Rect(r.xMax - 132, r.y + 58, 120, 30), "Equipada", HUD.Estilo(14, TextAnchor.MiddleCenter, FontStyle.Bold), a.color);
        }
    }
}
