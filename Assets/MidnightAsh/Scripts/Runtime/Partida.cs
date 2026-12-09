using UnityEngine;
using UnityEngine.SceneManagement;

namespace MidnightAsh
{
    public enum EstadoPartida { Esperando, Combate, Victoria, Derrota }

    /// <summary>Bucle de la sala: encender el brasero despierta al guardián y empieza una cuenta atrás de 5 minutos.
    /// Gana si el guardián cae antes de que la llama se apague. HUD con IMGUI, sin dependencias de UI.</summary>
    public class Partida : MonoBehaviour
    {
        public Combatiente jugador, guardian;
        public ControlJugador control;
        public IAGuardian ia;
        public Brasero brasero;
        public float duracion = 300f, distanciaBrasero = 3f;
        public EstadoPartida Estado { get; private set; }
        public float Restante { get; private set; }
        public int Fase => Restante > duracion - 120f ? 1 : Restante > duracion - 240f ? 2 : 3;   // 0-2, 2-4 y 4-5 min
        string motivo = "";

        void Start()
        {
            Restante = duracion;
            Cursor.lockState = CursorLockMode.Locked; Cursor.visible = false;
        }

        bool CercaDelBrasero => brasero && Vector3.Distance(jugador.transform.position, brasero.transform.position) < distanciaBrasero;

        void Update()
        {
            if (Estado >= EstadoPartida.Victoria && Entrada.Reiniciar) SceneManager.LoadScene(SceneManager.GetActiveScene().buildIndex >= 0 ? SceneManager.GetActiveScene().buildIndex : 0);
            switch (Estado)
            {
                case EstadoPartida.Esperando:
                    if (Entrada.Interactuar && CercaDelBrasero) Encender();
                    break;
                case EstadoPartida.Combate:
                    Restante = Mathf.Max(0f, Restante - Time.deltaTime);
                    if (brasero) brasero.nivel = Restante / duracion;
                    if (!guardian.Atributos.Vivo) Terminar(EstadoPartida.Victoria, "El guardián se desmorona en ceniza");
                    else if (!jugador.Atributos.Vivo) Terminar(EstadoPartida.Derrota, "Has caído");
                    else if (Restante <= 0f) { if (brasero) brasero.Apagar(); Terminar(EstadoPartida.Derrota, "La llama se ha apagado"); }
                    break;
            }
        }

        public void Encender()
        {
            if (Estado != EstadoPartida.Esperando) return;
            Estado = EstadoPartida.Combate;
            if (brasero) brasero.Encender();
            if (ia) ia.Despierto = true;
        }

        void Terminar(EstadoPartida e, string m)
        {
            Estado = e; motivo = m;
            if (control) control.Habilitado = false;
            if (ia) ia.Despierto = e == EstadoPartida.Derrota;   // si pierdes, el guardián celebra
        }

        // ------------------------------------------------------------- HUD
        static void Barra(Rect r, float v, Color c) => HUD.Barra(r, v, c);

        void OnGUI()
        {
            if (!jugador || !guardian) return;
            var est = new GUIStyle(GUI.skin.label) { fontSize = 18, alignment = TextAnchor.MiddleCenter };
            var a = jugador.Atributos;
            Barra(new Rect(24, 22, 320, 18), a.Vida / a.vidaMax, new Color(0.75f, 0.15f, 0.15f));
            Barra(new Rect(24, 44, 260, 12), a.Resistencia / a.resistenciaMax, new Color(0.35f, 0.75f, 0.35f));
            if (control)
            {
                for (int i = 0; i < control.cargasMax; i++) Barra(new Rect(24 + i * 26, 62, 22, 8), Mathf.Clamp01(control.Cargas - i), new Color(0.9f, 0.85f, 0.5f));
                GUI.Label(new Rect(24, 74, 420, 22), $"1 Conjuro {(control.FaltaProyectil > 0 ? control.FaltaProyectil.ToString("0.0") : "listo")} · 2 Barrera · 3 Canalización {(control.FaltaCuracion > 0 ? control.FaltaCuracion.ToString("0") : "lista")}");
            }
            int s = Mathf.CeilToInt(Restante);
            GUI.Label(new Rect(Screen.width / 2 - 150, 14, 300, 30), Estado == EstadoPartida.Esperando ? "El brasero está frío" : $"{s / 60}:{s % 60:00} · Fase {Fase}", est);
            if (Estado != EstadoPartida.Esperando)
            {
                var g = guardian.Atributos;
                GUI.Label(new Rect(Screen.width / 2 - 260, Screen.height - 74, 520, 24), "Guardián de Ceniza", est);
                Barra(new Rect(Screen.width / 2 - 260, Screen.height - 48, 520, 16), g.Vida / g.vidaMax, new Color(0.8f, 0.3f, 0.1f));
                Barra(new Rect(Screen.width / 2 - 260, Screen.height - 28, 520, 6), g.Postura / g.posturaMax, new Color(0.95f, 0.8f, 0.3f));
            }
            if (Time.time - jugador.UltimoEventoTiempo < 0.8f && jugador.UltimoEvento != "Golpe")
                GUI.Label(new Rect(Screen.width / 2 - 150, Screen.height / 2 - 80, 300, 30), jugador.UltimoEvento, est);
            if (Estado == EstadoPartida.Esperando && CercaDelBrasero)
                GUI.Label(new Rect(Screen.width / 2 - 200, Screen.height / 2 + 60, 400, 30), "E · Encender el brasero", est);
            if (Estado >= EstadoPartida.Victoria)
            {
                var grande = new GUIStyle(est) { fontSize = 34 };
                GUI.Label(new Rect(0, Screen.height / 2 - 40, Screen.width, 50), Estado == EstadoPartida.Victoria ? "VICTORIA" : "DERROTA", grande);
                GUI.Label(new Rect(0, Screen.height / 2 + 10, Screen.width, 30), $"{motivo} · R para reiniciar", est);
            }
        }
    }
}
