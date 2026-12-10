using UnityEngine;

namespace MidnightAsh
{
    /// <summary>La Sombra: cazadora frágil y rápida. Emerge de un charco, acecha a media distancia deslizándose y elige entre
    /// el zarpazo doble, desvanecerse y reaparecer a tu espalda (los ojos avisan 0,6 s antes) o agarrarte desde el suelo
    /// (aparece un charco bajo tus pies 0,8 s antes: hay que salir de él). Dentro de la luz del brasero recibe un 50 % más
    /// de daño y no puede teletransportarse; el Conjuro de luz la aturde.</summary>
    [RequireComponent(typeof(Combatiente), typeof(Enemigo))]
    public class IASombra : MonoBehaviour
    {
        public enum Estado { Emerge, Acecha, Ataca, Desvanece, Espera, Reaparece, Agarra, Muerto }

        public Combatiente jugador;
        public Brasero brasero;
        [Header("Velocidades")] public float deslizar = 3.2f, rodeo = 1.4f;
        [Header("Distancias")] public float acecho = 5f, ataque = 1.9f;
        [Header("Tiempos")] public float pensar = 1.6f, avisoEspalda = 0.6f, avisoAgarre = 0.8f;
        public float danioExtraLuz = 1.5f;

        public Estado Fase { get; private set; }
        public bool EnLuz { get; private set; }
        Combatiente yo; Ruta ruta = new(); float decideEn, esperaHasta; int rodeoSigno = 1; Vector3 destino; bool siguienteAgarre;
        GameObject aviso;

        void Awake()
        {
            yo = GetComponent<Combatiente>();
            yo.AlMorir += _ => { Fase = Estado.Muerto; QuitarAviso(); Efectos.Reproducir("DisolverSombra", transform.position, Quaternion.identity); };
        }

        void Start()
        {
            Efectos.Reproducir("CharcoSombra", transform.position + Vector3.up * 0.02f, Quaternion.identity, null, 2.5f);
            yo.Ejecutar("Emerger");
            AudioCapilla.Sonar("Sombra_Emerger", transform.position);
            Fase = Estado.Emerge; decideEn = Time.time + pensar;
        }

        static Vector3 Plano(Vector3 v) { v.y = 0f; return v; }
        float Distancia => jugador ? Vector3.Distance(Plano(jugador.transform.position), Plano(transform.position)) : 99f;
        bool PuedeSaltar => !EnLuz && (!brasero || !brasero.Ilumina(jugador.transform.position));

        void Update()
        {
            if (Fase == Estado.Muerto || !yo.Atributos.Vivo) return;
            EnLuz = brasero && brasero.Ilumina(transform.position);
            yo.MultiplicadorDanioRecibido = EnLuz ? danioExtraLuz : 1f;
            if (!jugador || !jugador.Atributos.Vivo) { if (yo.Libre) yo.Locomocion(yo.reposo, 1f); return; }
            yo.Objetivo = jugador;

            switch (Fase)
            {
                case Estado.Emerge:
                case Estado.Ataca:
                case Estado.Reaparece:
                case Estado.Agarra:
                    if (yo.Libre) { Fase = Estado.Acecha; decideEn = Time.time + pensar * Random.Range(0.7f, 1.3f); }
                    break;
                case Estado.Acecha:
                    Acechar();
                    break;
                case Estado.Desvanece:
                    if (yo.Libre) Saltar();
                    break;
                case Estado.Espera:
                    if (Time.time >= esperaHasta) Reaparecer();
                    break;
            }
        }

        void Acechar()
        {
            if (!yo.Libre) return;
            float dist = Distancia;
            if (Time.time >= decideEn)
            {
                float r = Random.value;
                if (PuedeSaltar && r < 0.25f) { Desvanecer(agarre: false); return; }
                if (PuedeSaltar && r < 0.45f) { Desvanecer(agarre: true); return; }
                if (dist <= ataque) { yo.Encarar(jugador.transform.position, true); if (yo.Ejecutar("ZarpazoDoble")) { AudioCapilla.Sonar("Sombra_Zarpazo", transform.position); Fase = Estado.Ataca; return; } }
                else { Deslizar(jugador.transform.position, deslizar); return; }   // se lanza a por ti hasta tenerte a tiro
            }
            if (dist > acecho + 1.5f) Deslizar(jugador.transform.position, deslizar * 0.6f);
            else
            {   // rodea a media distancia, de cara al jugador
                var d = Plano(jugador.transform.position - transform.position).normalized;
                var lado = Vector3.Cross(Vector3.up, d) * rodeoSigno;
                if (Random.value < 0.005f) rodeoSigno = -rodeoSigno;
                yo.Encarar(jugador.transform.position);
                yo.Locomocion("Flotar", 1f);
                yo.Mover((lado + d * (dist < acecho - 1f ? -0.6f : 0f)).normalized * rodeo);
            }
        }

        void Deslizar(Vector3 hacia, float velocidad)
        {
            var d = ruta.Direccion(transform.position, hacia);
            if (d == Vector3.zero) return;
            yo.Encarar(transform.position + d);
            yo.Locomocion("Deslizarse", velocidad / deslizar);
            yo.Mover(d * velocidad);
        }

        void Desvanecer(bool agarre)
        {
            if (!yo.Ejecutar("Desvanecer")) return;
            siguienteAgarre = agarre; Fase = Estado.Desvanece;
            Efectos.Reproducir("CharcoSombra", transform.position + Vector3.up * 0.02f, Quaternion.identity, null, 1.5f);
        }

        /// <summary>Ya hundida: elige dónde reaparecer y avisa (ojos a tu espalda o charco bajo tus pies).</summary>
        void Saltar()
        {
            var j = jugador.transform;
            destino = siguienteAgarre ? j.position : j.position - Plano(j.forward).normalized * 1.8f;
            QuitarAviso();
            AudioCapilla.Sonar("Sombra_Aviso", destino);
            aviso = Efectos.Reproducir(siguienteAgarre ? "AvisoAgarre" : "OjosSombra", destino + Vector3.up * (siguienteAgarre ? 0.02f : 1.9f),
                                       Quaternion.LookRotation(Plano(j.position - destino) + j.forward * 0.01f), null, 0f);
            Fase = Estado.Espera; esperaHasta = Time.time + (siguienteAgarre ? avisoAgarre : avisoEspalda);
            Mostrar(false);   // hundida en su charco: ni se ve ni se la puede golpear
        }

        void Mostrar(bool si)
        {
            foreach (var r in GetComponentsInChildren<Renderer>()) r.enabled = si;
            GetComponent<CharacterController>().enabled = si;
        }

        void Reaparecer()
        {
            QuitarAviso();
            transform.position = destino;
            Mostrar(true);
            yo.Encarar(jugador.transform.position, true);
            if (siguienteAgarre) { yo.Ejecutar("Agarre"); Fase = Estado.Agarra; }
            else { Efectos.Reproducir("CharcoSombra", destino + Vector3.up * 0.02f, Quaternion.identity, null, 2f); yo.Ejecutar("Emerger"); Fase = Estado.Reaparece; }
        }

        void QuitarAviso() { if (aviso) Destroy(aviso); aviso = null; }
        void OnDestroy() => QuitarAviso();
    }
}
