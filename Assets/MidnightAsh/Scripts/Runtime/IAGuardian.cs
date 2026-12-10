using UnityEngine;

namespace MidnightAsh
{
    /// <summary>Guardián de Ceniza: se acerca, rodea al jugador y ataca según la fase de la partida
    /// (1: golpes sueltos y anunciados · 2: combo con aviso sostenido · 3: el zarpazo lanza una onda de ceniza).</summary>
    [RequireComponent(typeof(Combatiente))]
    public class IAGuardian : MonoBehaviour
    {
        public Combatiente jugador;
        public Partida partida;
        public float andar = 1.05f, correr = 2.8f, lateral = 0.7f, ritmo = 1.15f;
        public float distanciaAtaque = 2.5f, enfriamiento = 1.6f, radioOnda = 6f;
        public bool Despierto { get; set; }

        Combatiente yo; float proximo, rodeoHasta; int rodeoSigno = 1; bool comboPendiente;
        AnilloCeniza aviso;
        // en la sala, la fase la marca el reloj del brasero; como jefe de oleada, su propia vida (2/3 y 1/3)
        int Fase => partida ? partida.Fase : yo.Atributos.Vida > yo.Atributos.vidaMax * 0.66f ? 1 : yo.Atributos.Vida > yo.Atributos.vidaMax * 0.33f ? 2 : 3;
        Vector3 PuntoImpacto => transform.position + transform.forward * 1.6f;

        void Awake() { yo = GetComponent<Combatiente>(); yo.AlActivar += AlActivar; }

        void Update()
        {
            if (!Despierto || jugador == null || !yo.Atributos.Vivo) return;
            if (!jugador.Atributos.Vivo) { yo.Objetivo = null; yo.Locomocion("Amenaza", 1f); return; }
            yo.Objetivo = jugador;

            var acc = yo.Accion;
            if (acc != null && acc.nombre == "Zarpazo" && Fase >= 2)  // brazos sostenidos en alto: aviso del segundo golpe
            {
                float t = yo.Animacion.Tiempo;
                yo.Animacion.Velocidad = t > Movimiento.Tiempo(9) && t < Movimiento.Tiempo(13) ? 0.45f : 1f;
            }
            if (comboPendiente && acc != null && acc.nombre == "Ataque" && yo.Cancelable)
            {
                comboPendiente = false;
                if (yo.Ejecutar("Zarpazo") && Fase == 3) Avisar();
            }
            if (!yo.Libre) return;

            var d = jugador.transform.position - transform.position; d.y = 0f;
            float dist = d.magnitude;
            yo.Encarar(jugador.transform.position);
            if (dist > distanciaAtaque)
            {
                bool corre = dist > 7f;
                yo.Locomocion(corre ? "Carrera" : "Avance", ritmo);
                yo.Mover(d.normalized * (corre ? correr : andar) * ritmo);
                return;
            }
            if (Time.time < proximo)
            {
                if (Time.time > rodeoHasta) { rodeoSigno = Random.value < 0.5f ? 1 : -1; rodeoHasta = Time.time + Random.Range(0.8f, 1.6f); }
                var izquierda = -Vector3.Cross(Vector3.up, d.normalized);
                yo.Locomocion("PasoLateral", rodeoSigno * ritmo);   // el clip va a la izquierda; al revés, a la derecha
                yo.Mover(izquierda * rodeoSigno * lateral * ritmo);
                return;
            }
            string mov;
            switch (Fase)
            {
                case 1: mov = Random.value < 0.6f ? "Ataque" : "Zarpazo"; comboPendiente = false; break;
                case 2: mov = Random.value < 0.5f ? "Ataque" : "Zarpazo"; comboPendiente = mov == "Ataque" && Random.value < 0.7f; break;
                default: mov = Random.value < 0.35f ? "Ataque" : "Zarpazo"; comboPendiente = mov == "Ataque"; break;
            }
            if (!yo.Ejecutar(mov)) return;
            proximo = Time.time + enfriamiento * (Fase == 1 ? 1.3f : Fase == 2 ? 1f : 0.8f);
            if (mov == "Zarpazo" && Fase == 3) Avisar();
        }

        void Avisar()
        {
            if (aviso) Destroy(aviso.gameObject);
            aviso = AnilloCeniza.Crear(PuntoImpacto, radioOnda, null);   // círculo de brasas fijo hasta el impacto
        }

        void AlActivar(Movimiento m)
        {
            if (m.nombre == "Ataque" || m.nombre == "Zarpazo") AudioCapilla.Sonar("Guardian_Golpe", PuntoImpacto);
            if (m.nombre != "Zarpazo" || Fase != 3) return;
            if (aviso) Destroy(aviso.gameObject);
            AnilloCeniza.Crear(PuntoImpacto, radioOnda, yo);   // la onda se expande y daña a su paso
        }
    }
}
