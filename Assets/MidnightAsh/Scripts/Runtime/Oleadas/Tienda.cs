using System.Collections.Generic;
using System.Text;
using UnityEngine;

namespace MidnightAsh
{
    /// <summary>La tienda (en el puesto del herrero o en el brasero): entre oleadas se compran, equipan y mejoran armas con ceniza.
    /// Con ratón, o con teclado y mando: flechas o cruceta para elegir, Intro o A para comprar o mejorar, F o X para equipar.</summary>
    public class Tienda : MonoBehaviour
    {
        public Arsenal arsenal;
        public ControlJugador control;
        public List<Arma> catalogo = new();
        public string titulo = "Tienda del brasero";
        [Tooltip("Plano de cámara mientras la tienda está abierta (el mostrador del puesto).")] public Transform enfoque;
        int fila, columna;
        public bool Abierta { get; private set; }
        public string Mensaje { get; private set; } = "";
        int abiertaEn; Vector2 scroll; float mensajeHasta;

        Bolsa Bolsa => arsenal ? arsenal.GetComponent<Bolsa>() : null;

        public void Abrir()
        {
            if (Abierta || !arsenal) return;
            Abierta = true; abiertaEn = Time.frameCount; AudioCapilla.Interfaz("UI_Abrir");
            if (control) control.Habilitado = false;
            Camara(enfoque);
            Cursor.lockState = CursorLockMode.None; Cursor.visible = true;
        }

        public void Cerrar()
        {
            if (!Abierta) return;
            Abierta = false; AudioCapilla.Interfaz("UI_Cerrar");
            if (control) control.Habilitado = true;
            Camara(null);
            Cursor.lockState = CursorLockMode.Locked; Cursor.visible = false;
        }

        void Camara(Transform plano)
        {
            var cam = control && control.camara ? control.camara.GetComponent<CamaraTercera>() : null;
            if (cam) cam.enfoque = plano;
        }

        List<Arma> Columna(TipoArma tipo) { var l = new List<Arma>(); foreach (var a in catalogo) if (a && a.tipo == tipo) l.Add(a); return l; }
        public Arma Seleccionada { get { var c = Columna(columna == 0 ? TipoArma.Empunada : TipoArma.Magica); return c.Count == 0 ? null : c[Mathf.Clamp(fila, 0, c.Count - 1)]; } }

        void Update()
        {
            if (!Abierta || Time.frameCount <= abiertaEn || HUD.SinEntrada) return;
            if (Entrada.Cerrar || Entrada.Interactuar) { Cerrar(); return; }
            Navegar(Entrada.Navegar);
            var a = Seleccionada;
            if (!a) return;
            if (Entrada.Confirmar && arsenal.Nivel(a) < a.NivelMax) Comprar(a);
            if (Entrada.EquiparArma && arsenal.Nivel(a) > 0) Equipar(a);
        }

        /// <summary>Mueve la selección: x cambia de columna (empuñadas / mágicas) e y sube (+1) o baja (−1) en la lista.</summary>
        public void Navegar(Vector2Int n)
        {
            if (n != Vector2Int.zero) AudioCapilla.Interfaz("UI_Mover", 0.6f);
            if (n.x != 0) columna = Mathf.Clamp(columna + n.x, 0, 1);
            fila = Mathf.Clamp(fila - n.y, 0, Mathf.Max(0, Columna(columna == 0 ? TipoArma.Empunada : TipoArma.Magica).Count - 1));
        }

        public void Equipar(Arma a)
        {
            if (!arsenal.Equipar(a)) return;
            AudioCapilla.Interfaz("UI_Confirmar"); Avisar($"{a.nombre} equipada");
        }

        /// <summary>Compra o mejora (lo usan los botones y las pruebas).</summary>
        public bool Comprar(Arma a)
        {
            bool ok = arsenal.ComprarOMejorar(a);
            AudioCapilla.Interfaz(!ok ? "UI_Error" : arsenal.Nivel(a) == 1 ? "Compra" : "Mejora");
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
            var previa = HUD.Lienzo(); float W = HUD.Ancho, H = HUD.AltoVirtual;
            HUD.Oscurecer(0.35f);
            float w = Mathf.Min(1080f, W - 60f), h = Mathf.Min(744f, H - 30f);
            var r = new Rect((W - w) / 2f, (H - h) / 2f, w, h);
            HUD.Panel(r);
            HUD.Texto(new Rect(r.x, r.y + 24, w, 44), titulo, HUD.Estilo(34, TextAnchor.MiddleCenter, FontStyle.Bold), HUD.Oro);
            HUD.Separador(new Rect(r.center.x - 250, r.y + 68, 500, 16));
            HUD.Imagen(new Rect(r.xMax - 78, r.y + 30, 34, 34), "Icono_Ceniza");
            HUD.Texto(new Rect(r.xMax - 280, r.y + 28, 196, 38), $"{(Bolsa ? Bolsa.Ceniza : 0)}", HUD.Estilo(28, TextAnchor.MiddleRight, FontStyle.Bold), HUD.Ceniza);

            float colW = (w - 100f) / 2f, y0 = r.y + 94f;
            Columna(new Rect(r.x + 40, y0, colW, h - 160f), "Empuñadas", TipoArma.Empunada);
            Columna(new Rect(r.x + 60 + colW, y0, colW, h - 160f), "Mágicas", TipoArma.Magica);

            bool aviso = Time.unscaledTime < mensajeHasta;
            string m = aviso ? Mensaje : "Flechas o cruceta: elegir   ·   Intro o A: comprar o mejorar   ·   F o X: equipar   ·   E o Esc: cerrar";
            HUD.Texto(new Rect(r.x, r.yMax - 56, w, 28), m, HUD.Estilo(aviso ? 18 : 14, TextAnchor.MiddleCenter, aviso ? FontStyle.Bold : FontStyle.Normal), aviso ? HUD.Oro : HUD.Hueso);
            GUI.matrix = previa;
        }

        void Columna(Rect r, string titulo, TipoArma tipo)
        {
            HUD.Texto(new Rect(r.x + 6, r.y, r.width, 28), titulo, HUD.Estilo(22, TextAnchor.MiddleLeft, FontStyle.Bold), HUD.Hueso);
            float y = r.y + 36f;
            foreach (var a in catalogo)
            {
                if (!a || a.tipo != tipo) continue;
                Tarjeta(new Rect(r.x, y, r.width, 172f), a, a == Seleccionada);
                y += 178f;
            }
        }

        void Tarjeta(Rect r, Arma a, bool elegida)
        {
            int nivel = arsenal.Nivel(a); bool equipada = arsenal.Equipada(a);
            HUD.Nueve(r, elegida ? "Carta_Elegida" : "Carta", elegida ? 24 : 16, elegida ? 24 : 16, elegida ? 24 : 16, elegida ? 24 : 16);
            if (equipada && Event.current.type == EventType.Repaint)
            {
                GUI.color = new Color(a.color.r, a.color.g, a.color.b, 0.14f);
                GUI.DrawTexture(new Rect(r.x + 8, r.y + 8, r.width - 16, r.height - 16), Texture2D.whiteTexture); GUI.color = Color.white;
            }
            HUD.Imagen(new Rect(r.x + 10, r.y + 12, 100, 100), HUD.IconoArma(a), nivel > 0 ? Color.white : new Color(0.55f, 0.55f, 0.55f, 1f));
            float tx = r.x + 118, tw = r.width - 118 - 152;
            HUD.Texto(new Rect(tx, r.y + 10, tw, 26), a.nombre, HUD.Estilo(19, TextAnchor.MiddleLeft, FontStyle.Bold), HUD.Hueso);
            HUD.Gemas(new Rect(tx, r.y + 38, 0f, 16f), nivel, a.NivelMax);
            HUD.Texto(new Rect(tx, r.y + 58, tw, 50), a.descripcion, HUD.Estilo(13, TextAnchor.UpperLeft, FontStyle.Italic, true), new Color(0.84f, 0.8f, 0.76f));
            string det = Detalle(a, a.Nivel(Mathf.Max(nivel, 1)));
            if (nivel > 0 && nivel < a.NivelMax) det += $"\n<color=#f3b862>Nivel {nivel + 1}: {Detalle(a, a.Nivel(nivel + 1))}</color>";
            HUD.Texto(new Rect(tx, r.y + 110, tw, 58), det, HUD.Estilo(12, TextAnchor.UpperLeft, FontStyle.Italic, true), new Color(0.92f, 0.9f, 0.86f));

            int coste = arsenal.CosteSiguiente(a);
            var b = new Rect(r.xMax - 148, r.y + 16, 136, 46);
            if (nivel >= a.NivelMax) HUD.Boton(b, "Al máximo", false, false, 15);
            else if (HUD.Boton(b, (nivel == 0 ? "Comprar " : "Mejorar ") + coste, Bolsa && Bolsa.Ceniza >= coste, elegida, 15)) Comprar(a);
            var e = new Rect(r.xMax - 148, r.y + 70, 136, 42);
            if (equipada) HUD.Texto(e, "Equipada", HUD.Estilo(16, TextAnchor.MiddleCenter, FontStyle.Bold), HUD.Oro);
            else if (nivel > 0 && HUD.Boton(e, "Equipar", true, false, 15)) Equipar(a);
        }
    }
}
