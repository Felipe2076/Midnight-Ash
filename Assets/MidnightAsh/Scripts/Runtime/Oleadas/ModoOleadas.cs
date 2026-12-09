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

        void Update()
        {
            if (Estado == Fase.Derrota) { if (Entrada.Reiniciar) SceneManager.LoadScene(SceneManager.GetActiveScene().name); return; }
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
        void OnGUI()
        {
            if (!jugador) return;
            var a = jugador.Atributos;
            HUD.Barra(new Rect(24, 22, 320, 18), a.Vida / a.vidaMax, new Color(0.75f, 0.15f, 0.15f));
            HUD.Barra(new Rect(24, 44, 260, 12), a.Resistencia / a.resistenciaMax, new Color(0.35f, 0.75f, 0.35f));
            if (control)
            {
                for (int i = 0; i < control.cargasMax; i++) HUD.Barra(new Rect(24 + i * 26, 62, 22, 8), Mathf.Clamp01(control.Cargas - i), new Color(0.9f, 0.85f, 0.5f));
                HUD.Texto(new Rect(24, 74, 520, 22), $"1 Conjuro {(control.FaltaProyectil > 0 ? control.FaltaProyectil.ToString("0.0") : "listo")} · 2 Barrera · 3 Canalización {(control.FaltaCuracion > 0 ? control.FaltaCuracion.ToString("0") : "lista")}", HUD.Estilo(14, TextAnchor.MiddleLeft), Color.white);
            }
            var ars = jugador.GetComponent<Arsenal>();
            if (ars) HUD.Texto(new Rect(24, 96, 520, 22), $"{(ars.Empunada ? $"{ars.Empunada.nombre} {ars.Nivel(ars.Empunada)}" : "Sin arma")}{(ars.Magica ? $" · {ars.Magica.nombre} {ars.Nivel(ars.Magica)}" : "")}", HUD.Estilo(14, TextAnchor.MiddleLeft), HUD.Ceniza);
            HUD.Texto(new Rect(Screen.width - 260, 18, 236, 34), $"{(bolsa ? bolsa.Ceniza : 0)} ceniza", HUD.Estilo(24, TextAnchor.MiddleRight, FontStyle.Bold), HUD.Ceniza);
            HUD.Texto(new Rect(Screen.width - 260, 50, 236, 22), $"Récord: oleada {Record}", HUD.Estilo(13, TextAnchor.MiddleRight), new Color(0.8f, 0.78f, 0.75f));

            var centro = HUD.Estilo(20, TextAnchor.MiddleCenter, FontStyle.Bold);
            string arriba = Estado switch
            {
                Fase.Preparacion => $"Oleada {Numero} en {Mathf.CeilToInt(Mathf.Max(0f, Restante))} s",
                Fase.Oleada => $"Oleada {Numero} · {Vivos + PorAparecer} enemigos",
                _ => "",
            };
            HUD.Texto(new Rect(Screen.width / 2f - 250, 14, 500, 30), arriba, centro, Color.white);
            if (Estado == Fase.Preparacion && !(tienda && tienda.Abierta))
                HUD.Texto(new Rect(Screen.width / 2f - 300, 44, 600, 24),
                          CercaDeLaTienda ? $"E · {(puestoTienda ? "Puesto del herrero" : "Tienda del brasero")}   ·   G · Empezar ya"
                                          : $"{(puestoTienda ? "Ve al puesto del herrero" : "Vuelve al brasero")} para comprar · G · Empezar ya", HUD.Estilo(15), HUD.Ceniza);
            if (Jefe && Jefe.Combatiente.Atributos.Vivo)
            {
                var g = Jefe.Combatiente.Atributos;
                HUD.Texto(new Rect(Screen.width / 2f - 260, Screen.height - 74, 520, 24), "Guardián de Ceniza", HUD.Estilo(18), Color.white);
                HUD.Barra(new Rect(Screen.width / 2f - 260, Screen.height - 48, 520, 16), g.Vida / g.vidaMax, new Color(0.8f, 0.3f, 0.1f));
                HUD.Barra(new Rect(Screen.width / 2f - 260, Screen.height - 28, 520, 6), g.Postura / g.posturaMax, new Color(0.95f, 0.8f, 0.3f));
            }
            if (Time.time < avisoHasta) HUD.Texto(new Rect(0, Screen.height * 0.28f, Screen.width, 40), aviso, HUD.Estilo(30, TextAnchor.MiddleCenter, FontStyle.Bold), HUD.Ceniza);
            if (Time.time - jugador.UltimoEventoTiempo < 0.8f && jugador.UltimoEvento != "Golpe")
                HUD.Texto(new Rect(Screen.width / 2f - 150, Screen.height / 2f - 80, 300, 30), jugador.UltimoEvento, HUD.Estilo(18), Color.white);
            if (Estado == Fase.Derrota)
            {
                HUD.Texto(new Rect(0, Screen.height / 2f - 40, Screen.width, 50), "HAS CAÍDO", HUD.Estilo(36, TextAnchor.MiddleCenter, FontStyle.Bold), new Color(0.9f, 0.3f, 0.2f));
                HUD.Texto(new Rect(0, Screen.height / 2f + 10, Screen.width, 30), $"Aguantaste {Numero - 1} oleadas · {(bolsa ? bolsa.Total : 0)} ceniza · R para reiniciar", HUD.Estilo(18), Color.white);
            }
        }
    }

    static class VectorExt
    {
        public static Vector3 ToPlano(this Vector3 v) { v.y = 0f; return v; }
    }
}
