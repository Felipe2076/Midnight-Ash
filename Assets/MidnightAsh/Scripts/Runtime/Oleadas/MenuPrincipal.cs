using System.Collections;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace MidnightAsh
{
    /// <summary>Menú principal sobre el propio mapa (la cámara gira despacio alrededor del brasero, con el fuego, la niebla y el
    /// tema del menú) y menú de pausa con Esc. Continuar la partida guardada, nueva partida, opciones (volúmenes, pantalla
    /// completa y calidad) y salir. Se maneja con ratón o con flechas, Intro y Esc (o mando).</summary>
    [RequireComponent(typeof(ModoOleadas))]
    public class MenuPrincipal : MonoBehaviour
    {
        /// <summary>Entra directo a jugar (al reintentar tras caer, y en las pruebas).</summary>
        public static bool Saltar;

        enum Pantalla { Ninguna, Titulo, Opciones, Pausa }
        Pantalla pantalla, volverA; int eleccion; float giro;
        ModoOleadas modo; CamaraTercera camara; Musica musica; Guardado.Datos guardada; bool tiendaPrevia;

        public bool Abierto => pantalla != Pantalla.Ninguna;
        public void NuevaPartida() => StartCoroutine(Jugar(false));
        public void ContinuarPartida() { guardada ??= Guardado.Leer(); StartCoroutine(Jugar(true)); }

        void Start()
        {
            modo = GetComponent<ModoOleadas>();
            camara = modo.control && modo.control.camara ? modo.control.camara.GetComponent<CamaraTercera>() : null;
            if (Saltar) { Saltar = false; return; }
            AbrirTitulo();
        }

        void AbrirTitulo()
        {
            pantalla = Pantalla.Titulo; eleccion = 0; guardada = Guardado.Leer();
            modo.enabled = false;                       // sin cuenta atrás ni HUD hasta jugar (su Start espera a que se active)
            if (modo.control) modo.control.Habilitado = false;
            if (camara) camara.enabled = false;
            modo.IniciarAmbiente();
            AudioCapilla.IniciarMusica(gameObject); musica = GetComponent<Musica>(); musica.fijo = true; musica.tema = Musica.Tema.Menu;
            Cursor.lockState = CursorLockMode.None; Cursor.visible = true;
        }

        IEnumerator Jugar(bool continuar)
        {
            pantalla = Pantalla.Ninguna;
            if (!continuar) Guardado.Borrar();
            modo.enabled = true;
            yield return null;                          // arranca el modo (Start) antes de cargar la partida
            if (continuar) Guardado.Aplicar(modo, guardada);
            if (musica) musica.fijo = false;
            if (camara) camara.enabled = true;
            if (modo.control) modo.control.Habilitado = true;
            Cursor.lockState = CursorLockMode.Locked; Cursor.visible = false;
        }

        void Pausar(bool si)
        {
            pantalla = si ? Pantalla.Pausa : Pantalla.Ninguna; eleccion = 0;
            Time.timeScale = si ? 0f : 1f;
            if (modo.control) modo.control.Habilitado = !si;
            Cursor.lockState = si ? CursorLockMode.None : CursorLockMode.Locked; Cursor.visible = si;
            AudioCapilla.Interfaz(si ? "UI_Abrir" : "UI_Cerrar");
        }

        void IrAlMenu() { Time.timeScale = 1f; Saltar = false; SceneManager.LoadScene(SceneManager.GetActiveScene().name); }

        void OnDisable() { if (pantalla == Pantalla.Pausa) Time.timeScale = 1f; }

        // ------------------------------------------------------------- entrada
        string[] Opciones() => pantalla switch
        {
            Pantalla.Titulo => guardada != null ? new[] { "Continuar partida", "Nueva partida", "Opciones", "Salir" } : new[] { "Nueva partida", "Opciones", "Salir" },
            Pantalla.Pausa => new[] { "Continuar", "Opciones", "Menú principal" },
            Pantalla.Opciones => new[] { "Música", "Efectos", "Voces", "Interfaz", "Pantalla completa", "Calidad", "Volver" },
            _ => new string[0],
        };

        void Elegir(string o)
        {
            AudioCapilla.Interfaz("UI_Confirmar");
            switch (o)
            {
                case "Continuar partida": StartCoroutine(Jugar(true)); break;
                case "Nueva partida": StartCoroutine(Jugar(false)); break;
                case "Opciones": volverA = pantalla; pantalla = Pantalla.Opciones; eleccion = 0; break;
                case "Salir": Application.Quit(); break;
                case "Continuar": Pausar(false); break;
                case "Menú principal": IrAlMenu(); break;
                case "Pantalla completa": Screen.fullScreen = !Screen.fullScreen; break;
                case "Calidad": CambiarCalidad(1); break;
                case "Volver": pantalla = volverA; eleccion = 0; break;
            }
        }

        static void CambiarCalidad(int d)
        {
            int n = QualitySettings.names.Length; if (n == 0) return;
            QualitySettings.SetQualityLevel(((QualitySettings.GetQualityLevel() + d) % n + n) % n, true);
        }

        static readonly Canal[] canales = { Canal.Musica, Canal.Efectos, Canal.Voces, Canal.Interfaz };

        void Update()
        {
            if (pantalla == Pantalla.Ninguna)
            {
                bool tienda = modo.tienda && modo.tienda.Abierta;
                if (!HUD.SinEntrada && modo.enabled && modo.Estado != ModoOleadas.Fase.Derrota && !tienda && !tiendaPrevia && Entrada.Cerrar) Pausar(true);
                tiendaPrevia = tienda;
                return;
            }
            if (pantalla == Pantalla.Titulo || (pantalla == Pantalla.Opciones && volverA == Pantalla.Titulo)) Orbitar();
            if (HUD.SinEntrada) return;
            var ops = Opciones(); var n = Entrada.Navegar;
            if (n.y != 0) { eleccion = (eleccion - n.y + ops.Length) % ops.Length; AudioCapilla.Interfaz("UI_Mover", 0.6f); }
            if (pantalla == Pantalla.Opciones && n.x != 0)
            {
                if (eleccion < 4) AudioCapilla.FijarVolumen(canales[eleccion], AudioCapilla.Volumen(canales[eleccion]) + 0.1f * n.x);
                else if (ops[eleccion] == "Calidad") CambiarCalidad(n.x);
                else if (ops[eleccion] == "Pantalla completa") Screen.fullScreen = !Screen.fullScreen;
                AudioCapilla.Interfaz("UI_Mover", 0.6f);
            }
            if (Entrada.Confirmar && eleccion < ops.Length) Elegir(ops[eleccion]);
            else if (Entrada.Cerrar)
            {
                if (pantalla == Pantalla.Opciones) { pantalla = volverA; eleccion = 0; AudioCapilla.Interfaz("UI_Cerrar"); }
                else if (pantalla == Pantalla.Pausa) Pausar(false);
            }
        }

        void Orbitar()
        {
            var cam = modo.control && modo.control.camara ? modo.control.camara.transform : Camera.main ? Camera.main.transform : null;
            if (!cam) return;
            var centro = modo.brasero ? modo.brasero.transform.position : modo.jugador.transform.position;
            giro += Time.unscaledDeltaTime * 0.06f;
            var p = centro + new Vector3(Mathf.Sin(giro) * 10.5f, 4.2f, Mathf.Cos(giro) * 10.5f);
            cam.SetPositionAndRotation(p, Quaternion.LookRotation(centro + Vector3.up * 1.6f - p));
        }

        // ------------------------------------------------------------- dibujo
        void OnGUI()
        {
            if (pantalla == Pantalla.Ninguna) return;
            var previa = HUD.Lienzo(); float W = HUD.Ancho, H = HUD.AltoVirtual, cx = W / 2f;
            var ops = Opciones();
            if (pantalla == Pantalla.Titulo)
            {
                HUD.Oscurecer(0.25f);
                HUD.Texto(new Rect(0, 120, W, 120), "MIDNIGHT ASH", HUD.Estilo(104, TextAnchor.MiddleCenter, FontStyle.BoldAndItalic), HUD.Oro);
                HUD.Separador(new Rect(cx - 330, 236, 660, 20));
                HUD.Texto(new Rect(0, 256, W, 36), "Mantén vivo el brasero", HUD.Estilo(24, TextAnchor.MiddleCenter, FontStyle.Bold), HUD.Hueso);
                for (int i = 0; i < ops.Length; i++)
                {
                    var r = new Rect(cx - 200, 360 + i * 84, 400, 64);
                    if (HUD.Boton(r, ops[i], true, i == eleccion, 22)) Elegir(ops[i]);
                    if (ops[i] == "Continuar partida" && guardada != null)
                        HUD.Texto(new Rect(cx - 200, r.yMax - 2, 400, 22), $"Oleada {guardada.oleada}  ·  {guardada.ceniza} ceniza  ·  {guardada.fecha}", HUD.Estilo(13, TextAnchor.MiddleCenter), HUD.Gris);
                }
                HUD.Texto(new Rect(0, H - 44, W, 24), "Ratón, o flechas e Intro  ·  Música compuesta para el juego  ·  Voces y efectos libres (ver créditos)", HUD.Estilo(13), HUD.Gris);
            }
            else if (pantalla == Pantalla.Pausa)
            {
                HUD.Oscurecer(0.5f);
                var r = new Rect(cx - 260, H / 2f - 230, 520, 430); HUD.Panel(r);
                HUD.Texto(new Rect(r.x, r.y + 30, r.width, 50), "Pausa", HUD.Estilo(40, TextAnchor.MiddleCenter, FontStyle.Bold), HUD.Oro);
                HUD.Separador(new Rect(cx - 180, r.y + 82, 360, 16));
                for (int i = 0; i < ops.Length; i++)
                    if (HUD.Boton(new Rect(cx - 170, r.y + 130 + i * 84, 340, 62), ops[i], true, i == eleccion, 22)) Elegir(ops[i]);
            }
            else
            {
                HUD.Oscurecer(0.5f);
                var r = new Rect(cx - 400, H / 2f - 330, 800, 660); HUD.Panel(r);
                HUD.Texto(new Rect(r.x, r.y + 28, r.width, 50), "Opciones", HUD.Estilo(40, TextAnchor.MiddleCenter, FontStyle.Bold), HUD.Oro);
                HUD.Separador(new Rect(cx - 220, r.y + 80, 440, 16));
                for (int i = 0; i < ops.Length - 1; i++)
                {
                    var fila = new Rect(r.x + 60, r.y + 116 + i * 66, r.width - 120, 58);
                    if (i == eleccion) HUD.Nueve(fila, "Carta_Elegida", 24, 24, 24, 24);
                    HUD.Texto(new Rect(fila.x + 26, fila.y, 260, fila.height), ops[i], HUD.Estilo(21, TextAnchor.MiddleLeft, FontStyle.Bold), HUD.Hueso);
                    var ctl = new Rect(fila.x + 290, fila.y + 10, 330, 38);
                    if (i < 4)
                    {
                        float v = AudioCapilla.Volumen(canales[i]), nv = Deslizador(ctl, v, "vol" + i);
                        if (!Mathf.Approximately(v, nv)) AudioCapilla.FijarVolumen(canales[i], nv);
                        HUD.Texto(new Rect(ctl.xMax + 8, fila.y, 70, fila.height), $"{Mathf.RoundToInt(nv * 100)}%", HUD.Estilo(18, TextAnchor.MiddleLeft, FontStyle.Bold), HUD.Ceniza);
                    }
                    else if (ops[i] == "Pantalla completa") { if (HUD.Boton(new Rect(ctl.x, ctl.y - 4, 200, 46), Screen.fullScreen ? "Sí" : "No", true, false, 18)) Elegir(ops[i]); }
                    else if (HUD.Boton(new Rect(ctl.x, ctl.y - 4, 260, 46), QualitySettings.names.Length > 0 ? QualitySettings.names[QualitySettings.GetQualityLevel()] : "—", true, false, 18)) Elegir(ops[i]);
                }
                if (HUD.Boton(new Rect(cx - 150, r.yMax - 100, 300, 60), "Volver", true, eleccion == ops.Length - 1, 22)) Elegir("Volver");
            }
            GUI.matrix = previa;
        }

        /// <summary>Barra dorada que se arrastra con el ratón (las flechas la mueven de 10 en 10).</summary>
        static float Deslizador(Rect r, float v, string id)
        {
            int ctl = GUIUtility.GetControlID(FocusType.Passive); var e = Event.current;
            if (!HUD.SinEntrada) switch (e.GetTypeForControl(ctl))
            {
                case EventType.MouseDown: if (r.Contains(e.mousePosition)) { GUIUtility.hotControl = ctl; v = Mathf.Clamp01((e.mousePosition.x - r.x) / r.width); e.Use(); } break;
                case EventType.MouseDrag: if (GUIUtility.hotControl == ctl) { v = Mathf.Clamp01((e.mousePosition.x - r.x) / r.width); e.Use(); } break;
                case EventType.MouseUp: if (GUIUtility.hotControl == ctl) { GUIUtility.hotControl = 0; e.Use(); AudioCapilla.Interfaz("UI_Click"); } break;
            }
            HUD.BarraAdornada(r, v, new Color(0.95f, 0.7f, 0.3f), id, true);
            float x = r.x + 28f * (r.height / 52f) + (r.width - 56f * (r.height / 52f)) * v;
            HUD.Imagen(new Rect(x - 13, r.center.y - 15, 26, 30), "Gema_Llena");
            return v;
        }
    }
}
