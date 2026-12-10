using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace MidnightAsh
{
    /// <summary>Modo de oleadas: preparación junto al brasero (tienda abierta), oleada de enemigos desde los puntos de
    /// aparición del mapa y, al limpiarla, bono de ceniza y descanso. Cada 5 oleadas sale el guardián. Sin fin: a partir de
    /// la tabla, cada oleada trae más enemigos y con más vida. Funciona con cualquier mapa que tenga PuntoAparicion
    /// (si no hay ninguno, crea un anillo alrededor del centro).</summary>
    public class ModoOleadas : MonoBehaviour
    {
        public enum Fase { Preparacion, Oleada, Derrota }
        [Serializable] public class Oleada { public int necrofagos, sombras; public bool jefe; }

        public Combatiente jugador;
        public ControlJugador control;
        public Brasero brasero;
        public Tienda tienda;
        [Header("Enemigos")] public Enemigo prefabNecrofago;
        public Enemigo prefabSombra, prefabJefe;
        public List<Oleada> oleadas = new()
        {
            new() { necrofagos = 4 }, new() { necrofagos = 6 }, new() { necrofagos = 4, sombras = 2 }, new() { necrofagos = 6, sombras = 3 },
            new() { necrofagos = 3, jefe = true }, new() { necrofagos = 8, sombras = 4 }, new() { necrofagos = 8, sombras = 5 },
            new() { necrofagos = 10, sombras = 6 }, new() { necrofagos = 10, sombras = 7 }, new() { necrofagos = 4, sombras = 4, jefe = true },
        };
        [Header("Ritmo")] public float preparacionInicial = 30f, descanso = 20f, intervalo = 1.2f;
        public int maxVivos = 8;
        [Tooltip("Vida extra por oleada a partir de la sexta (0,08 = +8 %).")] public float escaladoVida = 0.08f;
        [Header("Ceniza")] public int bonoOleada = 20, bonoPorNumero = 5;
        public float distanciaTienda = 3f;
        [Tooltip("Frente del puesto del herrero: ahí se compra. Sin puesto, la tienda está en el brasero.")] public Transform puestoTienda;
        [Tooltip("Los Necrófagos de las oleadas ven al jugador desde esta distancia: la horda sabe dónde está y en un mapa grande no se queda vagando.")]
        public float visionHorda = 40f;

        public Fase Estado { get; private set; }
        public int Numero { get; private set; } = 1;
        public float Restante { get; private set; }
        public int PorAparecer => cola.Count;
        public int Vivos => Enemigo.Vivos.Count;
        public Enemigo Jefe { get; private set; }
        public int Record { get; private set; }

        readonly Queue<Enemigo> cola = new();
        float proxima; Bolsa bolsa; List<PuntoAparicion> puntos;
        string aviso = ""; float avisoHasta;

        void Start()
        {
            AudioCapilla.IniciarMusica(gameObject);
            IniciarAmbiente();
            bolsa = jugador.GetComponent<Bolsa>();
            puntos = FindObjectsByType<PuntoAparicion>().ToList();
            if (puntos.Count == 0) CrearAnillo();
            if (brasero) brasero.Encender();
            Record = PlayerPrefs.GetInt("MidnightAsh.RecordOleadas", 0);
            Preparar(preparacionInicial);
            Cursor.lockState = CursorLockMode.Locked; Cursor.visible = false;
        }

        void CrearAnillo()
        {
            for (int i = 0; i < 8; i++)
            {
                float a = i * Mathf.PI / 4f;
                var p = new GameObject($"Aparición {i + 1}").AddComponent<PuntoAparicion>();
                p.transform.position = new Vector3(Mathf.Cos(a) * 10f, 0f, Mathf.Sin(a) * 10f);
                p.tipo = i % 2 == 0 ? TipoAparicion.Cualquiera : TipoAparicion.Charco;
                puntos.Add(p);
            }
        }

        Transform PuntoTienda => puestoTienda ? puestoTienda : brasero ? brasero.transform : null;
        public bool CercaDeLaTienda => PuntoTienda && Vector3.Distance(jugador.transform.position, PuntoTienda.position) < distanciaTienda;

        bool ambiente;
        /// <summary>Fuego del brasero y viento (también suenan en el menú principal).</summary>
        public void IniciarAmbiente()
        {
            if (ambiente) return; ambiente = true;
            if (brasero) AudioCapilla.Bucle("Brasero_Fuego", brasero.transform, 0.55f, true);
            AudioCapilla.Bucle("Viento", transform, 0.22f, false);
        }

        /// <summary>Al cargar una partida guardada: esa oleada, con su descanso por delante.</summary>
        public void FijarOleada(int n) { Numero = Mathf.Max(1, n); Preparar(preparacionInicial); }

        void Update()
        {
            if (Estado == Fase.Derrota)
            {
                if (HUD.SinEntrada) return;
                if (Entrada.Reiniciar) { MenuPrincipal.Saltar = true; SceneManager.LoadScene(SceneManager.GetActiveScene().name); }
                else if (Entrada.Cerrar) { MenuPrincipal.Saltar = false; SceneManager.LoadScene(SceneManager.GetActiveScene().name); }
                return;
            }
            if (!jugador.Atributos.Vivo) { Perder(); return; }
            switch (Estado)
            {
                case Fase.Preparacion:
                    if (tienda && tienda.Abierta) break;   // el tiempo no corre mientras compras
                    Restante -= Time.deltaTime;
                    if (CercaDeLaTienda && Entrada.Interactuar && tienda) tienda.Abrir();
                    else if (Entrada.Listo || Restante <= 0f) EmpezarOleada();
                    break;
                case Fase.Oleada:
                    if (cola.Count > 0 && Time.time >= proxima && Vivos < maxVivos) { Aparecer(cola.Dequeue()); proxima = Time.time + intervalo; }
                    if (cola.Count == 0 && Vivos == 0) Superada();
                    break;
            }
        }

        // ------------------------------------------------------------- fases
        void Preparar(float segundos) { Estado = Fase.Preparacion; Restante = segundos; }

        public Oleada Composicion(int n)
        {
            if (n <= oleadas.Count) return oleadas[n - 1];
            int extra = n - oleadas.Count;
            return new Oleada { necrofagos = 10 + 2 * extra, sombras = 7 + extra, jefe = n % 5 == 0 };
        }

        public void EmpezarOleada()
        {
            if (Estado != Fase.Preparacion) return;
            if (tienda) tienda.Cerrar();
            var o = Composicion(Numero);
            var lista = new List<Enemigo>();
            for (int i = 0; i < o.necrofagos; i++) lista.Add(prefabNecrofago);
            for (int i = 0; i < o.sombras; i++) lista.Add(prefabSombra);
            lista = lista.Where(e => e).OrderBy(_ => UnityEngine.Random.value).ToList();
            cola.Clear();
            if (o.jefe && prefabJefe) cola.Enqueue(prefabJefe);
            foreach (var e in lista) cola.Enqueue(e);
            Estado = Fase.Oleada; proxima = Time.time + 0.5f;
            Avisar(o.jefe ? $"Oleada {Numero} · ¡El guardián despierta!" : $"Oleada {Numero}");
        }

        void Superada()
        {
            int bono = bonoOleada + bonoPorNumero * Numero;
            bolsa.Ganar(bono);
            Avisar($"Oleada {Numero} superada · +{bono} ceniza");
            Numero++; Jefe = null;
            if (Numero - 1 > Record) { Record = Numero - 1; PlayerPrefs.SetInt("MidnightAsh.RecordOleadas", Record); }
            Preparar(descanso);
            Guardado.Guardar(this);   // cada descanso es un punto de guardado: «Continuar partida» vuelve aquí
        }

        void Perder()
        {
            Estado = Fase.Derrota;
            if (tienda) tienda.Cerrar();
            if (control) control.Habilitado = false;
        }

        void Avisar(string m) { aviso = m; avisoHasta = Time.time + 3f; }

        // ------------------------------------------------------------- aparición
        PuntoAparicion Elegir(Enemigo prefab)
        {
            bool sombra = prefab && prefab.GetComponent<IASombra>(), jefe = prefab && prefab.esJefe;
            var jp = jugador.transform.position;
            IEnumerable<PuntoAparicion> validos = puntos.Where(p => p);
            if (jefe) validos = validos.Where(p => p.tipo == TipoAparicion.Jefe).DefaultIfEmpty(validos.OrderByDescending(p => Vector3.Distance(p.transform.position, jp)).First());
            else if (sombra) validos = validos.Where(p => p.tipo != TipoAparicion.Jefe && (!brasero || !brasero.Ilumina(p.transform.position)));
            else validos = validos.Where(p => p.tipo == TipoAparicion.Cualquiera);
            var lista = validos.ToList();
            if (lista.Count == 0) lista = puntos.Where(p => p).ToList();
            var lejos = lista.Where(p => Vector3.Distance(p.transform.position, jp) > 6f).ToList();   // nunca encima del jugador
            var opciones = lejos.Count > 0 ? lejos : lista;
            return opciones[UnityEngine.Random.Range(0, opciones.Count)];
        }

        public Enemigo Aparecer(Enemigo prefab)
        {
            if (!prefab) return null;
            var p = Elegir(prefab);
            var rumbo = jugador.transform.position - p.transform.position; rumbo.y = 0f;
            var e = Instantiate(prefab, p.transform.position + UnityEngine.Random.insideUnitSphere.ToPlano() * 0.8f, Quaternion.LookRotation(rumbo.sqrMagnitude > 0.01f ? rumbo : Vector3.forward));
            e.name = prefab.name;
            e.BolsaJugador = bolsa;
            e.Combatiente.bando = 1;
            if (Numero > 5) e.Combatiente.Atributos.Escalar(1f + escaladoVida * (Numero - 5));
            var n = e.GetComponent<IANecrofago>(); if (n) { n.jugador = jugador; n.distanciaVision = Mathf.Max(n.distanciaVision, visionHorda); }
            var s = e.GetComponent<IASombra>(); if (s) { s.jugador = jugador; s.brasero = brasero; }
            var g = e.GetComponent<IAGuardian>(); if (g) { g.jugador = jugador; g.partida = null; g.Despierto = true; Jefe = e; }
            return e;
        }

        // ------------------------------------------------------------- HUD
        Combatiente ObjetivoVisible()
        {
            if (jugador.Objetivo && jugador.Objetivo.Atributos.Vivo) return jugador.Objetivo;
            Combatiente mejor = null; float md = 9f; var p = jugador.transform.position; var f = jugador.transform.forward;
            foreach (var e in Enemigo.Vivos)
            {
                if (!e || e.esJefe || !e.Combatiente.Atributos.Vivo) continue;
                var d = e.transform.position - p; d.y = 0f; float m = d.magnitude;
                if (m < md && Vector3.Dot(d / Mathf.Max(m, 0.01f), f) > 0.3f) { md = m; mejor = e.Combatiente; }
            }
            return mejor;
        }

        static string Reloj(float s) { int t = Mathf.CeilToInt(Mathf.Max(0f, s)); return $"{t / 60}:{t % 60:00}"; }

        static void Habilidad(Rect r, string icono, string tecla, float falta, float total, bool usable)
        {
            HUD.Imagen(r, "Marco_Habilidad");
            var dentro = new Rect(r.x + r.width * 0.18f, r.y + r.height * 0.18f, r.width * 0.64f, r.height * 0.64f);
            HUD.Imagen(dentro, icono, usable && falta <= 0f ? Color.white : new Color(0.45f, 0.45f, 0.45f, 1f));
            if (falta > 0f && Event.current.type == EventType.Repaint)
            {
                GUI.color = new Color(0f, 0f, 0f, 0.55f);
                GUI.DrawTexture(new Rect(dentro.x, dentro.y, dentro.width, dentro.height * Mathf.Clamp01(falta / Mathf.Max(0.01f, total))), Texture2D.whiteTexture);
                GUI.color = Color.white;
                HUD.Texto(dentro, falta.ToString(falta < 10f ? "0.0" : "0"), HUD.Estilo(24, TextAnchor.MiddleCenter, FontStyle.Bold), Color.white);
            }
            var tab = new Rect(r.center.x - 24, r.yMax - 16, 48, 30);
            HUD.Placa(tab); HUD.Texto(tab, tecla, HUD.Estilo(16, TextAnchor.MiddleCenter, FontStyle.Bold), HUD.Oro);
        }

        static void Arma(Rect r, Arma a, Arsenal ars, int tam)
        {
            HUD.Placa(r);
            if (!a) { HUD.Texto(r, "Sin arma", HUD.Estilo(tam, TextAnchor.MiddleCenter, FontStyle.Bold), HUD.Gris); return; }
            float ic = r.height * 1.4f;
            HUD.Imagen(new Rect(r.x - ic * 0.2f, r.center.y - ic / 2f, ic, ic), HUD.IconoArma(a));
            HUD.Texto(new Rect(r.x + ic * 0.9f, r.y + 2, r.width - ic, r.height * 0.6f), a.nombre, HUD.Estilo(tam, TextAnchor.MiddleLeft, FontStyle.Bold), HUD.Hueso);
            HUD.Gemas(new Rect(r.x + ic * 0.9f, r.y + r.height * 0.6f, 0f, r.height * 0.26f), ars.Nivel(a), a.NivelMax);
        }

        void OnGUI()
        {
            if (!jugador) return;
            var a = jugador.Atributos;
            var objetivo = ObjetivoVisible();
            HUD.EnemigosVisibles(objetivo);
            HUD.Vitales(a, control);
            var previa = HUD.Lienzo(); float W = HUD.Ancho, H = HUD.AltoVirtual, cx = W / 2f;

            bool compra = tienda && tienda.Abierta;   // con la tienda abierta, el panel ocupa el centro: fuera lo que taparía
            // arriba al centro: el brasero, la fase y el tiempo o los enemigos que quedan
            if (!compra) {
            HUD.Imagen(new Rect(cx - 24, 4, 48, 48), "Icono_Llama");
            string etiqueta = Estado == Fase.Oleada ? $"Oleada {Numero}" : Estado == Fase.Preparacion ? "Descanso" : "";
            string grande = Estado == Fase.Oleada ? $"{Vivos + PorAparecer}" : Estado == Fase.Preparacion ? Reloj(Restante) : "";
            HUD.Texto(new Rect(cx - 160, 48, 320, 26), etiqueta, HUD.Estilo(20, TextAnchor.MiddleCenter, FontStyle.Bold), HUD.Hueso);
            HUD.Separador(new Rect(cx - 170, 74, 340, 14));
            HUD.Texto(new Rect(cx - 160, 84, 320, 54), grande, HUD.Estilo(46, TextAnchor.MiddleCenter, FontStyle.Bold), Estado == Fase.Oleada ? HUD.Hueso : HUD.Oro);
            if (Estado == Fase.Oleada) HUD.Texto(new Rect(cx - 160, 134, 320, 22), Vivos + PorAparecer == 1 ? "enemigo" : "enemigos", HUD.Estilo(14), HUD.Gris);
            if (Estado == Fase.Preparacion && !(tienda && tienda.Abierta))
                HUD.Texto(new Rect(cx - 380, 140, 760, 26),
                          CercaDeLaTienda ? $"E · {(puestoTienda ? "Puesto del herrero" : "Tienda del brasero")}     ·     G · Empezar ya"
                                          : $"{(puestoTienda ? "Ve al puesto del herrero" : "Vuelve al brasero")} para comprar     ·     G · Empezar ya", HUD.Estilo(16, TextAnchor.MiddleCenter, FontStyle.Bold), HUD.Ceniza);
            }

            // arriba a la derecha: oleada, ceniza, récord y el enemigo al que miras
            HUD.Placa(new Rect(W - 262, 14, 240, 58));
            HUD.Texto(new Rect(W - 262, 14, 240, 58), $"Oleada {Numero}", HUD.Estilo(25, TextAnchor.MiddleCenter, FontStyle.Bold), HUD.Hueso);
            HUD.Imagen(new Rect(W - 64, 78, 34, 34), "Icono_Ceniza");
            HUD.Texto(new Rect(W - 300, 76, 230, 38), $"{(bolsa ? bolsa.Ceniza : 0)}", HUD.Estilo(28, TextAnchor.MiddleRight, FontStyle.Bold), HUD.Ceniza);
            HUD.Texto(new Rect(W - 300, 112, 270, 20), $"Récord: oleada {Record}", HUD.Estilo(13, TextAnchor.MiddleRight), HUD.Gris);
            HUD.Objetivo(Jefe && objetivo == Jefe.Combatiente ? null : objetivo, 140);   // el guardián ya tiene su barra abajo

            // abajo: habilidades a la izquierda, armas a la derecha, guardián en el centro
            if (control && !compra)
            {
                Habilidad(new Rect(26, H - 136, 96, 96), "Icono_Conjuro", "1", control.FaltaProyectil, control.enfriamientoProyectil, true);
                Habilidad(new Rect(136, H - 136, 96, 96), "Icono_Barrera", "2", 0f, 1f, a.Resistencia > 5f);
                Habilidad(new Rect(246, H - 136, 96, 96), "Icono_Canalizacion", "3", control.FaltaCuracion, control.enfriamientoCuracion, true);
            }
            var ars = jugador.GetComponent<Arsenal>();
            if (ars && !compra)
            {
                Arma(new Rect(W - 380, H - 96, 344, 66), ars.Empunada, ars, 22);
                if (ars.Magica) Arma(new Rect(W - 330, H - 166, 294, 52), ars.Magica, ars, 18);
            }
            if (Jefe && Jefe.Combatiente.Atributos.Vivo)
            {
                var g = Jefe.Combatiente.Atributos;
                var placa = new Rect(cx - 180, H - 138, 360, 46);
                HUD.Placa(placa, true); HUD.Texto(placa, "Guardián de Ceniza", HUD.Estilo(21, TextAnchor.MiddleCenter, FontStyle.Bold), HUD.Hueso);
                HUD.BarraAdornada(new Rect(cx - 370, H - 94, 740, 46), g.Vida / g.vidaMax, new Color(0.9f, 0.3f, 0.06f), "jefe", true);
                HUD.Barra(new Rect(cx - 300, H - 44, 600, 7), g.Postura / g.posturaMax, new Color(0.95f, 0.8f, 0.3f));
            }

            // avisos y derrota
            if (Time.time < avisoHasta)
            {
                HUD.Texto(new Rect(0, H * 0.26f, W, 50), aviso, HUD.Estilo(36, TextAnchor.MiddleCenter, FontStyle.Bold), HUD.Oro);
                HUD.Separador(new Rect(cx - 240, H * 0.26f + 50, 480, 16));
            }
            if (Time.time - jugador.UltimoEventoTiempo < 0.8f && jugador.UltimoEvento != "Golpe")
                HUD.Texto(new Rect(cx - 220, H / 2f - 96, 440, 36), jugador.UltimoEvento, HUD.Estilo(24, TextAnchor.MiddleCenter, FontStyle.Bold), Color.white);
            if (Estado == Fase.Derrota)
            {
                HUD.Oscurecer(0.55f);
                HUD.Texto(new Rect(0, H / 2f - 80, W, 84), "HAS CAÍDO", HUD.Estilo(66, TextAnchor.MiddleCenter, FontStyle.BoldAndItalic), new Color(0.88f, 0.18f, 0.12f));
                HUD.Separador(new Rect(cx - 280, H / 2f + 8, 560, 18));
                HUD.Texto(new Rect(0, H / 2f + 32, W, 30), $"Aguantaste {Numero - 1} oleadas  ·  {(bolsa ? bolsa.Total : 0)} ceniza", HUD.Estilo(20), HUD.Hueso);
                HUD.Texto(new Rect(0, H / 2f + 70, W, 26), "R para reintentar  ·  Esc para el menú", HUD.Estilo(16, TextAnchor.MiddleCenter, FontStyle.Bold), HUD.Ceniza);
            }
            GUI.matrix = previa;
        }
    }

    static class VectorExt
    {
        public static Vector3 ToPlano(this Vector3 v) { v.y = 0f; return v; }
    }
}
