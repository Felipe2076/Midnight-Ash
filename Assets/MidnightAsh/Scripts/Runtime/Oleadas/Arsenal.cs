using System;
using System.Collections.Generic;
using UnityEngine;

namespace MidnightAsh
{
    /// <summary>Armas del jugador: las que tiene (con su nivel) y las dos equipadas, una empuñada y una mágica.
    /// Aplica sus números al Combatiente y sus efectos (quemadura, explosión, luz) a cada golpe y conjuro.</summary>
    [RequireComponent(typeof(Combatiente), typeof(Bolsa))]
    public class Arsenal : MonoBehaviour
    {
        [Serializable] public class Poseida { public Arma arma; public int nivel = 1; }

        public Arma empunadaInicial;
        [SerializeField] List<Poseida> poseidas = new();
        public Arma Empunada { get; private set; }
        public Arma Magica { get; private set; }
        public event Action AlCambiar;

        Combatiente yo; Bolsa bolsa;
        readonly Dictionary<TipoArma, GameObject> modelos = new();

        void Awake()
        {
            yo = GetComponent<Combatiente>(); bolsa = GetComponent<Bolsa>();
            yo.AlActivar += SonidoAtaque;
            yo.AlImpactar += AlImpactar;
            yo.AlLanzar += AlLanzar;
        }

        void Start()
        {
            if (empunadaInicial && Nivel(empunadaInicial) == 0) poseidas.Add(new Poseida { arma = empunadaInicial });
            if (empunadaInicial) Equipar(empunadaInicial);
            else Aplicar();
        }

        // ------------------------------------------------------------- consultas
        public int Nivel(Arma a) { foreach (var p in poseidas) if (p.arma == a) return p.nivel; return 0; }
        /// <summary>Armas que tiene y su nivel (para guardar la partida).</summary>
        public IEnumerable<Poseida> Poseidas => poseidas;

        /// <summary>Devuelve un arma con su nivel al cargar una partida guardada (sin cobrarla).</summary>
        public void Restaurar(Arma a, int nivel)
        {
            if (!a) return;
            nivel = Mathf.Clamp(nivel, 1, a.NivelMax);
            foreach (var p in poseidas) if (p.arma == a) { p.nivel = nivel; Aplicar(); AlCambiar?.Invoke(); return; }
            poseidas.Add(new Poseida { arma = a, nivel = nivel }); Aplicar(); AlCambiar?.Invoke();
        }
        public bool Tiene(Arma a) => Nivel(a) > 0;
        public bool Equipada(Arma a) => a && (Empunada == a || Magica == a);
        public Transform ModeloEmpunada => modelos.TryGetValue(TipoArma.Empunada, out var g) && g ? g.transform : null;
        /// <summary>Coste de la próxima compra o mejora (0 si ya está al máximo).</summary>
        public int CosteSiguiente(Arma a) { int n = Nivel(a); return n >= a.NivelMax ? 0 : a.niveles[n].coste; }

        // ------------------------------------------------------------- tienda
        /// <summary>Compra (si no la tiene) o sube un nivel. Devuelve false si falta ceniza o ya está al máximo.</summary>
        public bool ComprarOMejorar(Arma a)
        {
            if (!a) return false;
            int n = Nivel(a);
            if (n >= a.NivelMax || !bolsa.Gastar(a.niveles[n].coste)) return false;
            if (n == 0) { poseidas.Add(new Poseida { arma = a }); Equipar(a); }
            else
            {
                foreach (var p in poseidas) if (p.arma == a) p.nivel++;
                Aplicar();
            }
            Efectos.Reproducir("Mejora", transform.position + Vector3.up * 1.1f, Quaternion.identity, transform);
            AlCambiar?.Invoke();
            return true;
        }

        public bool Equipar(Arma a)
        {
            if (!a || !Tiene(a)) return false;
            if (a.tipo == TipoArma.Empunada) Empunada = a; else Magica = a;
            ColocarModelo(a);
            Aplicar();
            AlCambiar?.Invoke();
            return true;
        }

        void ColocarModelo(Arma a)
        {
            if (modelos.TryGetValue(a.tipo, out var viejo) && viejo) Destroy(viejo);
            modelos.Remove(a.tipo);
            if (!a.modelo) return;
            bool orbita = a.modelo.GetComponent<Orbitar>();   // el orbe gira alrededor del personaje en vez de ir en la mano
            var go = Instantiate(a.modelo, orbita ? transform : yo.Hueso(a.hueso));
            go.name = a.nombre;
            if (orbita) go.GetComponent<Orbitar>().Iniciar(yo);
            else go.transform.SetLocalPositionAndRotation(a.posicion, Quaternion.Euler(a.rotacion));
            foreach (var c in go.GetComponentsInChildren<Collider>()) Destroy(c);   // el golpe lo resuelve el Combatiente
            modelos[a.tipo] = go;
        }

        /// <summary>Los números de las armas equipadas sobre el Combatiente.</summary>
        void Aplicar()
        {
            yo.MultiplicadorDanio = 1f; yo.MultiplicadorPostura = 1f; yo.AlcanceExtra = 0f; yo.RadioExtra = 0f;
            yo.MultiplicadorCosteEscudo = 1f; yo.MultiplicadorCuracion = 1f; yo.MultiplicadorConjuro = 1f;
            if (Empunada)
            {
                var n = Empunada.Nivel(Nivel(Empunada));
                yo.MultiplicadorDanio = n.multDanio; yo.MultiplicadorPostura = n.multPostura;
                yo.AlcanceExtra = n.alcanceExtra; yo.RadioExtra = n.radioExtra;
            }
            if (Magica)
            {
                var n = Magica.Nivel(Nivel(Magica));
                yo.MultiplicadorCosteEscudo = n.multCosteEscudo; yo.MultiplicadorCuracion = n.multCuracion; yo.MultiplicadorConjuro = n.multDanio;
            }
        }

        // ------------------------------------------------------------- efectos en combate
        void SonidoAtaque(Movimiento m)
        {
            if (m.tipo != TipoMovimiento.Ataque) return;
            var efecto = Empunada ? Empunada.efecto : EfectoArma.Ninguno;
            var clave = efecto == EfectoArma.Siega ? "Arma_Siega" : efecto == EfectoArma.Quemadura ? "Arma_Brasa" : "Arma_Filo";
            AudioCapilla.Sonar(clave, transform.position);
        }

        void AlImpactar(Combatiente victima, float danio)
        {
            if (danio > 0f) AudioCapilla.Sonar("Arma_Impacto", victima.transform.position);
            if (!Empunada || Empunada.efecto != EfectoArma.Quemadura || !victima.Atributos.Vivo) return;
            var n = Empunada.Nivel(Nivel(Empunada));
            Quemadura.Aplicar(victima, yo, n.potencia, n.duracion, Empunada.color);
        }

        void AlLanzar(Proyectil p)
        {
            AudioCapilla.Sonar(Magica && Magica.efecto == EfectoArma.Luz ? "Arma_Luz" : "Arma_Orbe", p.transform.position);
            if (!Magica) return;
            var n = Magica.Nivel(Nivel(Magica));
            if (Magica.efecto == EfectoArma.Explosion) p.radioExplosion = n.potencia;
            if (Magica.efecto == EfectoArma.Luz) p.luz = true;
        }
    }
}
