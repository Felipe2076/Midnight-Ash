using System;
using System.Collections.Generic;
using UnityEngine;

namespace MidnightAsh
{
    public enum EstadoCombate { Libre, Accion, Aturdido, Muerto }

    /// <summary>Máquina de estados de combate común a jugador y guardián. Lee las ventanas de cada movimiento
    /// por fotograma y resuelve golpes, invulnerabilidad, parry, bloqueo, postura y réplica.</summary>
    [RequireComponent(typeof(ReproductorAnimacion), typeof(Atributos), typeof(CharacterController))]
    [DisallowMultipleComponent]   // un segundo Combatiente (p. ej. añadido por un RequireComponent) dejaría a medias al personaje
    public class Combatiente : MonoBehaviour
    {
        public ConjuntoMovimientos movimientos;
        public float duracionAturdido = 1f, ventanaReplica = 1.2f, multiplicadorReplica = 2.5f;
        [Tooltip("Ángulo máximo (grados) para que un parry o un bloqueo cuenten: hay que estar de frente.")]
        public float anguloDefensa = 70f;
        public float giroVelocidad = 720f;
        [Tooltip("Inercia al andar (s): arranca y frena en este tiempo en vez de en seco.")] public float inercia = 0.09f;
        [Tooltip("Con armadura, los golpes recibidos durante un ataque no lo interrumpen (solo la postura rota).")]
        public bool armaduraAlAtacar;
        public LayerMask capas = ~0;
        [Tooltip("Clip de reposo al que vuelve tras cada acción (el Necrófago y la Sombra no tienen «Guardia»).")]
        public string reposo = "Guardia";
        [Tooltip("0 = sin bando (golpea a todos). Los del mismo bando no se golpean entre sí (los enemigos de una oleada).")]
        public int bando;
        [Tooltip("Proyectil del Conjuro; sin él se crea una esfera luminosa.")]
        public Proyectil proyectilPrefab;

        public EstadoCombate Estado { get; private set; }
        public Movimiento Accion => Estado == EstadoCombate.Accion ? accion : null;
        public Combatiente Objetivo { get; set; }
        public float MultiplicadorDanio { get; set; } = 1f;
        public float MultiplicadorPostura { get; set; } = 1f;
        /// <summary>Daño del Conjuro (lo suben las armas mágicas; el de las empuñadas no le afecta).</summary>
        public float MultiplicadorConjuro { get; set; } = 1f;
        public float AlcanceExtra { get; set; }
        public float RadioExtra { get; set; }
        /// <summary>Daño que recibe (la Sombra recibe más dentro de la luz del brasero).</summary>
        public float MultiplicadorDanioRecibido { get; set; } = 1f;
        public float MultiplicadorCosteEscudo { get; set; } = 1f;
        public float MultiplicadorCuracion { get; set; } = 1f;
        public bool Aliado(Combatiente otro) => otro && bando != 0 && otro.bando == bando;
        public Atributos Atributos => atr;
        public ReproductorAnimacion Animacion => anim;
        public string UltimoEvento { get; private set; } = "";
        /// <summary>Quién dio el último golpe recibido (los efectos colocan ahí la onda de la Barrera).</summary>
        public Combatiente UltimoAtacante { get; private set; }
        public float UltimoEventoTiempo { get; private set; } = -99f;
        public event Action<Movimiento> AlActivar;
        /// <summary>Empieza una acción (ataque, esquiva, conjuro...): la usan las voces para el quejido de esfuerzo.</summary>
        public event Action<Movimiento> AlEjecutar;
        /// <summary>Un golpe propio conecta: (víctima, daño aplicado). Lo usan las armas (quemadura, drenaje) y los efectos.</summary>
        public event Action<Combatiente, float> AlImpactar;
        public event Action<Proyectil> AlLanzar;
        public event Action<string> AlEvento;
        public event Action<Combatiente> AlMorir;

        ReproductorAnimacion anim; Atributos atr; CharacterController cc;
        Movimiento accion; bool activo; int ventana; float multAccion = 1f, finAturdido, velVertical, progresoPrev;
        Vector3 movPendiente, velPedida, velLocomocion;
        public Vector3 VelocidadLocomocion => velLocomocion;
        Combatiente replicaContra; float replicaHasta;
        readonly HashSet<Combatiente> golpeados = new();
        readonly Dictionary<string, Transform> huesos = new();

        void Awake()
        {
            anim = GetComponent<ReproductorAnimacion>(); atr = GetComponent<Atributos>(); cc = GetComponent<CharacterController>();
        }

        void Start() => Locomocion(reposo, 1f);

        // ------------------------------------------------------------- consultas
        float T => anim.Tiempo;
        public bool Libre => Estado == EstadoCombate.Libre;
        public bool Invulnerable => Estado == EstadoCombate.Accion && accion.EnVentana(T, accion.invulnerableDesde, accion.invulnerableHasta);
        public bool EnParry => Estado == EstadoCombate.Accion && accion.tipo == TipoMovimiento.Parry && accion.EnVentana(T, accion.parryDesde, accion.parryHasta);
        public bool Bloqueando => Estado == EstadoCombate.Accion && accion.tipo == TipoMovimiento.Escudo;
        public bool PuedeReplicar => replicaContra != null && Time.time < replicaHasta && replicaContra.Estado == EstadoCombate.Aturdido;
        public bool Cancelable => Estado == EstadoCombate.Accion && accion.cancelableDesde > 0 && T >= Movimiento.Tiempo(accion.cancelableDesde);

        public Transform Hueso(string nombre)
        {
            if (huesos.TryGetValue(nombre, out var h)) return h;
            h = Buscar(transform, nombre) ?? transform;
            huesos[nombre] = h; return h;
        }

        static Transform Buscar(Transform t, string nombre)
        {
            if (t.name == nombre) return t;
            foreach (Transform c in t) { var r = Buscar(c, nombre); if (r) return r; }
            return null;
        }

        // ------------------------------------------------------------- órdenes
        public void Locomocion(string nombre, float velocidad)
        {
            if (!Libre) return;
            var mov = movimientos.Get(nombre);
            if (mov == null) return;
            anim.Reproducir(mov, 0.2f, reiniciar: false);
            anim.Velocidad = velocidad;
        }

        /// <summary>Inicia una acción si el estado y la resistencia lo permiten.</summary>
        public bool Ejecutar(string nombre, float multiplicador = 1f)
        {
            var mov = movimientos.Get(nombre);
            if (mov == null || !atr.Vivo) return false;
            if (Estado == EstadoCombate.Aturdido || Estado == EstadoCombate.Muerto) return false;
            if (Estado == EstadoCombate.Accion && !Cancelable) return false;
            if (!atr.Gastar(mov.costeResistencia)) return false;
            accion = mov; Estado = EstadoCombate.Accion; activo = false; ventana = 0; multAccion = multiplicador; progresoPrev = 0f;
            golpeados.Clear();
            anim.Reproducir(mov, 0.08f);
            AlEjecutar?.Invoke(mov);
            return true;
        }

        /// <summary>Réplica tras un parry con éxito: daño multiplicado.</summary>
        public bool Replicar()
        {
            if (!PuedeReplicar) return false;
            Encarar(replicaContra.transform.position, instantaneo: true);
            replicaContra = null;
            return Ejecutar("Replica", multiplicadorReplica);
        }

        public void Detener()
        {
            if (Estado != EstadoCombate.Accion) return;
            Estado = EstadoCombate.Libre; accion = null;
            Locomocion(reposo, 1f);
        }

        /// <summary>Velocidad de locomoción pedida este fotograma; el personaje la alcanza con inercia.</summary>
        public void Mover(Vector3 velocidadHorizontal) => velPedida += velocidadHorizontal;

        public void Encarar(Vector3 punto, bool instantaneo = false)
        {
            var d = punto - transform.position; d.y = 0f;
            if (d.sqrMagnitude < 1e-4f) return;
            var q = Quaternion.LookRotation(d);
            transform.rotation = instantaneo ? q : Quaternion.RotateTowards(transform.rotation, q, giroVelocidad * Time.deltaTime);
        }

        public void Aturdir(float seg)
        {
            if (Estado == EstadoCombate.Muerto) return;
            Estado = EstadoCombate.Aturdido; accion = null; finAturdido = Time.time + seg;
            anim.Reproducir(movimientos.Get("Golpe"), 0.05f);
        }

        void Morir()
        {
            Estado = EstadoCombate.Muerto; accion = null;
            anim.Reproducir(movimientos.Get("Muerte"), 0.08f);
            AlMorir?.Invoke(this);
        }

        /// <summary>Muere sin pasar por un golpe (el Necrófago al reventar).</summary>
        public void Matar() { if (Estado != EstadoCombate.Muerto) { atr.RecibirDanio(atr.Vida + 1f, 0f); Morir(); } }

        void Evento(string e) { UltimoEvento = e; UltimoEventoTiempo = Time.time; AlEvento?.Invoke(e); }

        // ------------------------------------------------------------- golpes
        public void RecibirGolpe(Combatiente atacante, float danio, float danioPostura)
        {
            if (Estado == EstadoCombate.Muerto) return;
            UltimoAtacante = atacante;
            danio *= MultiplicadorDanioRecibido;
            if (Invulnerable) { Evento("Esquivado"); return; }
            var hacia = atacante.transform.position - transform.position; hacia.y = 0f;
            float ang = Vector3.Angle(transform.forward, hacia);
            if (EnParry && ang < anguloDefensa)
            {
                atacante.Aturdir(duracionAturdido);
                replicaContra = atacante; replicaHasta = Time.time + ventanaReplica;
                Evento("¡Parry!"); atacante.Evento("Desviado");
                return;
            }
            if (Bloqueando && ang < 90f)
            {
                danio *= 0.2f; danioPostura *= 0.3f;
                if (!atr.Gastar(10f + danioPostura) || atr.Resistencia <= 0f) { Evento("Guardia rota"); Aturdir(duracionAturdido); }
                else Evento("Bloqueado");
            }
            bool rota = atr.RecibirDanio(danio, danioPostura);
            Evento(rota ? "Postura rota" : "Golpe");
            if (!atr.Vivo) Morir();
            else if (rota) Aturdir(duracionAturdido);
            else if (Estado == EstadoCombate.Libre || (Estado == EstadoCombate.Accion && !armaduraAlAtacar && !Bloqueando)) Aturdir(0.35f);
        }

        void Golpear()
        {
            var centro = Hueso(accion.hueso).position + transform.forward * (accion.alcance + AlcanceExtra);
            foreach (var col in Physics.OverlapSphere(centro, accion.radio + RadioExtra, capas, QueryTriggerInteraction.Ignore))
            {
                var c = col.GetComponentInParent<Combatiente>();
                if (c == null || c == this || Aliado(c) || !golpeados.Add(c)) continue;
                float d = accion.danio * MultiplicadorDanio * multAccion;
                c.RecibirGolpe(this, d, accion.danioPostura * multAccion * MultiplicadorPostura);
                AlImpactar?.Invoke(c, d);
            }
        }

        void Lanzar()
        {
            var origen = Hueso("Chest").position + transform.forward * 0.6f;
            Proyectil p;
            if (proyectilPrefab) p = Instantiate(proyectilPrefab, origen, transform.rotation);
            else
            {
                var go = GameObject.CreatePrimitive(PrimitiveType.Sphere);
                Destroy(go.GetComponent<Collider>());
                go.transform.position = origen; go.transform.localScale = Vector3.one * 0.28f;
                p = go.AddComponent<Proyectil>();
            }
            p.Configurar(this, Objetivo, transform.forward, accion.danio * MultiplicadorConjuro * multAccion, accion.danioPostura);
            AlLanzar?.Invoke(p);
        }

        // ------------------------------------------------------------- bucle
        void Update()
        {
            switch (Estado)
            {
                case EstadoCombate.Aturdido:
                    if (Time.time >= finAturdido) { Estado = EstadoCombate.Libre; Locomocion(reposo, 1f); }
                    break;
                case EstadoCombate.Accion:
                    ActualizarAccion();
                    break;
            }
            // arranque y frenada suaves; en una acción el impulso de la carrera se apaga deprisa (manda el desplazamiento del clip)
            float tau = Estado == EstadoCombate.Libre ? inercia : inercia * 0.4f;
            velLocomocion = Vector3.Lerp(velLocomocion, velPedida, 1f - Mathf.Exp(-Time.deltaTime / Mathf.Max(tau, 1e-3f)));
            velPedida = Vector3.zero;
            velVertical = cc.isGrounded ? -2f : velVertical - 20f * Time.deltaTime;
            if (cc.enabled) cc.Move(movPendiente + (velLocomocion + Vector3.up * velVertical) * Time.deltaTime);
            movPendiente = Vector3.zero;
        }

        void ActualizarAccion()
        {
            var mov = accion;
            if (Objetivo && T < Movimiento.Tiempo(Mathf.Max(mov.activoDesde, 2))) Encarar(Objetivo.transform.position);  // seguimiento en la anticipación
            if (mov.desplazamiento != Vector3.zero && mov.desplazamientoHasta > mov.desplazamientoDesde)
            {
                float a = Movimiento.Tiempo(mov.desplazamientoDesde), b = Movimiento.Tiempo(mov.desplazamientoHasta);
                float p = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(a, b, T));
                movPendiente += transform.TransformDirection(mov.desplazamiento * (p - progresoPrev));
                progresoPrev = p;
            }
            bool v1 = mov.EnVentana(T, mov.activoDesde, mov.activoHasta), v2 = mov.EnVentana(T, mov.activo2Desde, mov.activo2Hasta);
            bool enActivo = v1 || v2;
            if (v2 && ventana < 2) { ventana = 2; golpeados.Clear(); }   // segundo zarpazo: vuelve a poder golpear a todos
            else if (v1 && ventana < 1) ventana = 1;
            if (enActivo && !activo)
            {
                activo = true; AlActivar?.Invoke(mov);
                if (mov.tipo == TipoMovimiento.Proyectil) Lanzar();
            }
            if (enActivo && mov.tipo == TipoMovimiento.Ataque) Golpear();
            if (mov.tipo == TipoMovimiento.Escudo) atr.Drenar(mov.costeResistencia * MultiplicadorCosteEscudo);
            if (mov.tipo == TipoMovimiento.Curacion) atr.Curar(mov.danio * MultiplicadorCuracion * Time.deltaTime);   // en curación 'danio' es vida por segundo
            if (anim.Terminado) { Estado = EstadoCombate.Libre; accion = null; Locomocion(reposo, 1f); }
        }

        void OnDrawGizmosSelected()
        {
            if (Estado != EstadoCombate.Accion || accion == null || accion.tipo != TipoMovimiento.Ataque) return;
            Gizmos.color = activo ? Color.red : Color.yellow;
            Gizmos.DrawWireSphere(Hueso(accion.hueso).position + transform.forward * accion.alcance, accion.radio);
        }
    }
}
