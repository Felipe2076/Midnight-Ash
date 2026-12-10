using UnityEngine;

namespace MidnightAsh
{
    /// <summary>El Necrófago: deambula cojeando hacia el ruido; si te ve (cono de 70°, 10 m) grita y corre a trompicones.
    /// A 2,5 m enciende la mecha (1,2 s, se hincha y brilla) y revienta con un radio de 3,5 m que hiere a todos,
    /// también a otros enemigos. Si le rompes la postura durante la mecha, la apaga. Si muere antes, cae sin reventar.</summary>
    [RequireComponent(typeof(Combatiente), typeof(Enemigo))]
    public class IANecrofago : MonoBehaviour
    {
        public enum Estado { Deambula, Grita, Corre, Mecha, Revienta, Muerto }

        public Combatiente jugador;
        [Header("Velocidades de diseño de los clips (m/s)")] public float deambular = 0.36f, correr = 1.45f;
        [Header("Visión")] public float distanciaVision = 10f, anguloVision = 70f;
        [Header("Mecha")] public float distanciaMecha = 2.5f, radioExplosion = 3.5f, danioExplosion = 60f, posturaExplosion = 90f;
        [Tooltip("Brillo de las pústulas: reposo, mecha al máximo.")] public float brilloReposo = 1f, brilloMecha = 6f;

        public Estado Fase { get; private set; }
        Combatiente yo; Enemigo enemigo; Ruta ruta = new(); Renderer[] cuerpos; MaterialPropertyBlock mpb;
        AudioSource voz;
        float rumboHasta; Vector3 rumbo; float inicioMecha = -1f;
        static readonly int Emision = Shader.PropertyToID("_EmissionColor");

        void Awake()
        {
            voz = AudioCapilla.Fuente(gameObject);
            yo = GetComponent<Combatiente>(); enemigo = GetComponent<Enemigo>();
            yo.armaduraAlAtacar = true;   // los golpes sueltos no cortan la mecha: hay que romperle la postura
            cuerpos = GetComponentsInChildren<SkinnedMeshRenderer>(); mpb = new MaterialPropertyBlock();
            yo.AlMorir += _ => { voz.Stop(); Fase = Estado.Muerto; Brillo(0.2f); };
        }

        bool Ve()
        {
            if (!jugador || !jugador.Atributos.Vivo) return false;
            var d = jugador.transform.position - transform.position; d.y = 0f;
            return d.magnitude < distanciaVision && Vector3.Angle(transform.forward, d) < anguloVision;
        }

        float Distancia => jugador ? Vector3.Distance(Plano(jugador.transform.position), Plano(transform.position)) : 99f;
        static Vector3 Plano(Vector3 v) { v.y = 0f; return v; }

        void Update()
        {
            if (Fase == Estado.Muerto || !yo.Atributos.Vivo) return;
            if (jugador) yo.Objetivo = jugador;
            switch (Fase)
            {
                case Estado.Deambula:
                    if (Ve() || Distancia < 3f) { if (yo.Ejecutar("Grito")) { voz.PlayOneShot(AudioCapilla.Clip("Necro_Grito")); Fase = Estado.Grita; } break; }
                    Deambular();
                    break;
                case Estado.Grita:
                    if (yo.Libre) Fase = Estado.Corre;
                    break;
                case Estado.Corre:
                    if (!jugador || !jugador.Atributos.Vivo) { Fase = Estado.Deambula; break; }
                    if (Distancia < distanciaMecha && yo.Libre) { if (yo.Ejecutar("Mecha")) { voz.PlayOneShot(AudioCapilla.Clip("Necro_Mecha")); Fase = Estado.Mecha; inicioMecha = Time.time; } break; }
                    if (yo.Libre) Andar("CarreraTorpe", correr, jugador.transform.position);
                    break;
                case Estado.Mecha:
                    if (yo.Estado == EstadoCombate.Aturdido)   // postura rota: la mecha se apaga y vuelve a perseguir
                    {
                        voz.Stop(); Fase = Estado.Corre; inicioMecha = -1f; Brillo(brilloReposo);
                        break;
                    }
                    Brillo(Mathf.Lerp(brilloReposo, brilloMecha, Mathf.Clamp01((Time.time - inicioMecha) / 1.2f)) * (1f + 0.25f * Mathf.Sin(Time.time * 40f)));
                    if (yo.Libre && yo.Ejecutar("Explosion")) Fase = Estado.Revienta;
                    break;
                case Estado.Revienta:
                    Brillo(brilloMecha * 1.6f);
                    if (yo.Libre) Reventar();
                    break;
            }
        }

        void Deambular()
        {
            if (Time.time > rumboHasta)
            {
                rumboHasta = Time.time + Random.Range(2.5f, 5f);
                var hacia = jugador ? Plano(jugador.transform.position - transform.position).normalized : transform.forward;
                rumbo = Quaternion.Euler(0f, Random.Range(-50f, 50f), 0f) * hacia;   // vaga, pero se acerca
            }
            Andar("Deambular", deambular, transform.position + rumbo * 3f);
        }

        void Andar(string clip, float velocidad, Vector3 destino)
        {
            var d = ruta.Direccion(transform.position, destino);
            if (d == Vector3.zero) { yo.Locomocion(yo.reposo, 1f); return; }
            yo.Encarar(transform.position + d);
            yo.Locomocion(clip, 1f);
            yo.Mover(d * velocidad);
        }

        void Brillo(float intensidad)
        {
            foreach (var r in cuerpos)
            {
                r.GetPropertyBlock(mpb);
                mpb.SetColor(Emision, Color.white * intensidad);
                r.SetPropertyBlock(mpb);
            }
        }

        /// <summary>Estalla: hiere a todos en el radio (la esquiva con invulnerabilidad lo evita) y muere sin dar ceniza.</summary>
        public void Reventar()
        {
            if (Fase == Estado.Muerto) return;
            var centro = transform.position + Vector3.up * 1f;
            AudioCapilla.Sonar("Necro_Estallido", centro);
            Efectos.Reproducir("ExplosionNecrofago", centro, Quaternion.identity);
            foreach (var col in Physics.OverlapSphere(centro, radioExplosion, ~0, QueryTriggerInteraction.Ignore))
            {
                var c = col.GetComponentInParent<Combatiente>();
                if (c == null || c == yo || !c.Atributos.Vivo) continue;
                float caida = 1f - 0.5f * Mathf.Clamp01(Vector3.Distance(c.transform.position, transform.position) / radioExplosion);
                c.RecibirGolpe(yo, danioExplosion * caida, posturaExplosion * caida);
            }
            enemigo.SinRecompensa = true;
            enemigo.retirarTras = 0f; enemigo.hundir = 3f;
            foreach (var r in cuerpos) r.enabled = false;   // el efecto ocupa su lugar
            yo.Matar();
        }
    }
}
