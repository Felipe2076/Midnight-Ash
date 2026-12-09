using UnityEngine;

namespace MidnightAsh
{
    /// <summary>Controles del jugador sobre un Combatiente: locomoción con o sin objetivo fijado, esquiva con
    /// cargas, parry, réplica, ataques y tres habilidades (proyectil, escudo mantenido, curación mantenida).</summary>
    [RequireComponent(typeof(Combatiente))]
    public class ControlJugador : MonoBehaviour
    {
        public Transform camara;
        [Header("Velocidades de diseño de los clips (m/s), ver Art/Blender/V5/LEEME.md")]
        public float andar = 0.95f, correr = 2.0f, atras = 0.6f, lateral = 0.42f;
        [Tooltip("Acelera a la vez desplazamiento y animación: los pies siguen sin patinar.")] public float ritmo = 1.3f;
        public float costeCorrer = 12f;
        [Header("Esquiva")] public int cargasMax = 2; public float recargaCarga = 2f;
        [Header("Movimientos")] public string ataque = "Ataque", pesado = "Contraataque", proyectil = "Conjuro", escudo = "Barrera", curacion = "Canalizacion";
        public float enfriamientoProyectil = 4f, enfriamientoCuracion = 12f, duracionCuracion = 3f, radioFijar = 15f;

        Combatiente yo; float cargas, listoProyectil, listoCuracion, inicioCuracion;
        public float Cargas => cargas;
        public float FaltaProyectil => Mathf.Max(0f, listoProyectil - Time.time);
        public float FaltaCuracion => Mathf.Max(0f, listoCuracion - Time.time);
        public bool Habilitado { get; set; } = true;

        void Awake() { yo = GetComponent<Combatiente>(); cargas = cargasMax; }

        Vector3 DireccionCamara(Vector2 m)
        {
            var fwd = camara ? camara.forward : Vector3.forward; fwd.y = 0f; fwd.Normalize();
            var der = new Vector3(fwd.z, 0f, -fwd.x);
            return fwd * m.y + der * m.x;
        }

        void FijarObjetivo()
        {
            if (yo.Objetivo) { yo.Objetivo = null; return; }
            Combatiente mejor = null; float dmin = radioFijar;
            foreach (var c in FindObjectsByType<Combatiente>(FindObjectsSortMode.None))
            {
                if (c == yo || !c.Atributos.Vivo) continue;
                float d = Vector3.Distance(c.transform.position, transform.position);
                if (d < dmin) { dmin = d; mejor = c; }
            }
            yo.Objetivo = mejor;
        }

        void Update()
        {
            cargas = Mathf.Min(cargasMax, cargas + Time.deltaTime / recargaCarga);
            if (!Habilitado || !yo.Atributos.Vivo) return;
            if (yo.Objetivo && !yo.Objetivo.Atributos.Vivo) yo.Objetivo = null;
            if (Entrada.Fijar) FijarObjetivo();

            Vector2 m = Entrada.Mover;
            Vector3 dir = DireccionCamara(m);
            var accion = yo.Accion;
            if (accion != null && accion.tipo == TipoMovimiento.Escudo && (!Entrada.Habilidad2 || yo.Atributos.Resistencia <= 0f)) yo.Detener();
            if (accion != null && accion.tipo == TipoMovimiento.Curacion && (!Entrada.Habilidad3 || Time.time - inicioCuracion > duracionCuracion)) yo.Detener();

            if (Entrada.Esquivar && cargas >= 1f) Esquivar(dir);
            else if (Entrada.Parry) yo.Ejecutar("Parry");
            else if (Entrada.AtaqueLigero) { if (!yo.Replicar()) yo.Ejecutar(ataque); }
            else if (Entrada.AtaquePesado) yo.Ejecutar(pesado);
            else if (Entrada.Habilidad1 && Time.time >= listoProyectil) { if (yo.Ejecutar(proyectil)) listoProyectil = Time.time + enfriamientoProyectil; }
            else if (Entrada.Habilidad2 && yo.Libre) yo.Ejecutar(escudo);
            else if (Entrada.Habilidad3 && yo.Libre && Time.time >= listoCuracion)
            {
                if (yo.Ejecutar(curacion)) { inicioCuracion = Time.time; listoCuracion = Time.time + enfriamientoCuracion; }
            }

            if (yo.Libre) Locomocion(m, dir);
        }

        void Esquivar(Vector3 dir)
        {
            bool atrasLocal = dir.sqrMagnitude < 0.01f || (yo.Objetivo && Vector3.Dot(transform.InverseTransformDirection(dir), Vector3.forward) < -0.5f);
            if (!atrasLocal) transform.rotation = Quaternion.LookRotation(Quaternion.Euler(0f, 90f, 0f) * dir.normalized); // el clip esquiva hacia la izquierda
            if (yo.Ejecutar(atrasLocal ? "SaltoAtras" : "Esquiva")) cargas -= 1f;
        }

        void Locomocion(Vector2 m, Vector3 dir)
        {
            if (m.sqrMagnitude < 0.01f) { yo.Locomocion("Guardia", 1f); return; }
            if (yo.Objetivo)
            {
                yo.Encarar(yo.Objetivo.transform.position);
                var local = transform.InverseTransformDirection(dir.normalized);
                if (local.z > 0.6f) Andar("Avance", dir, andar * m.magnitude, 1f);
                else if (local.z < -0.6f) Andar("Retroceso", dir, atras * m.magnitude, 1f);
                else Andar("PasoLateral", dir, lateral * m.magnitude, local.x < 0f ? 1f : -1f); // a la derecha, el clip al revés
                return;
            }
            yo.Encarar(transform.position + dir);
            bool corre = Entrada.Correr && yo.Atributos.Resistencia > 0f;
            if (corre) yo.Atributos.Drenar(costeCorrer);
            Andar(corre ? "Carrera" : "Avance", dir, corre ? correr : andar * m.magnitude, 1f);
        }

        void Andar(string clip, Vector3 dir, float velocidad, float signo)
        {
            yo.Locomocion(clip, signo * ritmo * Mathf.Max(velocidad / ClipVelocidad(clip), 0.5f));
            yo.Mover(dir.normalized * velocidad * ritmo);
        }

        float ClipVelocidad(string clip) => clip switch
        {
            "Carrera" => correr, "Retroceso" => atras, "PasoLateral" => lateral, _ => andar
        };
    }
}
