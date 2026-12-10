using UnityEngine;

namespace MidnightAsh
{
    /// <summary>Voz y pasos de un personaje: quejidos de esfuerzo al atacar, dolor al recibir golpes, grito de muerte, jadeo
    /// cuando se queda sin resistencia (el jugador) y gemidos o gruñidos sueltos (los enemigos). Elige solo las claves según
    /// quién es (elfo, Necrófago, Sombra o guardián); los sonidos de armas y conjuros los pone Arsenal.</summary>
    [RequireComponent(typeof(Combatiente))]
    public class VozCombatiente : MonoBehaviour
    {
        public string esfuerzo, golpeFuerte, dolor, muerte, reposo, cansado;
        [Range(0f, 1f)] public float probEsfuerzo = 0.55f;
        [Tooltip("Segundos entre gemidos sueltos (mín, máx); 0 = nunca.")] public Vector2 cadaReposo;
        [Tooltip("Metros entre pasos; 0 = sin pasos (la Sombra flota).")] public float zancada = 0.9f;
        public float tonoVoz = 1f, tonoPasos = 1f, volumenPasos = 0.7f;

        Combatiente yo; Atributos atr; Vector3 ultimaPos; float recorrido, proxReposo, ultimoDolor = -9f, proxJadeo; bool jadea;

        void Start()
        {
            yo = GetComponent<Combatiente>(); atr = yo.Atributos;
            if (string.IsNullOrEmpty(dolor)) Preset();
            yo.AlEjecutar += Ejecuta; yo.AlEvento += Evento; yo.AlMorir += _ => Decir(muerte, 1f, 0f);
            ultimaPos = transform.position; proxReposo = Time.time + Random.Range(cadaReposo.x, cadaReposo.y);
        }

        void Preset()
        {
            if (GetComponent<ControlJugador>()) { esfuerzo = "Elfo_Esfuerzo"; golpeFuerte = "Elfo_Golpe"; dolor = "Elfo_Dolor"; muerte = "Elfo_Muerte"; cansado = "Elfo_Cansado"; }
            else if (GetComponent<IANecrofago>()) { esfuerzo = "Necro_Ataque"; dolor = "Necro_Dolor"; muerte = "Necro_Muerte"; reposo = "Necro_Gemido"; cadaReposo = new Vector2(3.5f, 8f); probEsfuerzo = 0.8f; zancada = 0.75f; tonoPasos = 0.9f; }
            else if (GetComponent<IASombra>()) { dolor = "Sombra_Dolor"; muerte = "Sombra_Muerte"; reposo = "Sombra_Susurro"; cadaReposo = new Vector2(5f, 11f); zancada = 0f; }
            else if (GetComponent<IAGuardian>()) { esfuerzo = "Lobo_Grunido"; golpeFuerte = "Lobo_Rugido"; dolor = "Lobo_Dolor"; muerte = "Lobo_Muerte"; reposo = "Lobo_Grunido"; cadaReposo = new Vector2(4f, 9f); probEsfuerzo = 0.5f; zancada = 1.3f; tonoPasos = 0.7f; volumenPasos = 1f; }
        }

        Vector3 Boca => yo.Hueso("Head").position;

        void Decir(string clave, float volumen, float variacion = 0.05f) => AudioCapilla.Sonar(clave, Boca, volumen, variacion, 0.05f, tonoVoz);

        void Ejecuta(Movimiento m)
        {
            switch (m.tipo)
            {
                case TipoMovimiento.Ataque:
                    bool fuerte = m.nombre is "Contraataque" or "Replica" or "Zarpazo" or "ZarpazoDoble";
                    if (fuerte && !string.IsNullOrEmpty(golpeFuerte)) Decir(golpeFuerte, 1f);
                    else if (Random.value < probEsfuerzo) Decir(esfuerzo, 0.8f);
                    break;
                case TipoMovimiento.Esquiva:
                    AudioCapilla.Sonar("Ropa", transform.position + Vector3.up, 0.9f);
                    if (Random.value < 0.35f) Decir(esfuerzo, 0.55f);
                    break;
                case TipoMovimiento.Proyectil:
                    if (Random.value < 0.6f) Decir(esfuerzo, 0.7f);
                    break;
                case TipoMovimiento.Escudo:
                    AudioCapilla.Sonar("Barrera_Alzar", transform.position + Vector3.up, 0.8f);
                    break;
            }
        }

        void Evento(string e)
        {
            var pecho = transform.position + Vector3.up * 1.2f;
            switch (e)
            {
                case "¡Parry!": AudioCapilla.Sonar("Arma_Parry", pecho, 1f); break;
                case "Bloqueado": AudioCapilla.Sonar("Arma_Bloqueo", pecho, 0.9f); break;
                case "Guardia rota": AudioCapilla.Sonar("Arma_Parry", pecho, 1f, 0.03f, 0.04f, 0.7f); Dolor(); break;
                case "Golpe": case "Postura rota": Dolor(); break;
            }
        }

        void Dolor()
        {
            if (!atr.Vivo || Time.time - ultimoDolor < 0.45f) return;   // el de muerte lo pone AlMorir
            ultimoDolor = Time.time; Decir(dolor, 1f);
        }

        void Update()
        {
            if (!atr.Vivo) return;
            // pasos por distancia recorrida: van a tiempo con cualquier velocidad de andar o correr
            var p = transform.position; var d = p - ultimaPos; d.y = 0f; ultimaPos = p;
            if (zancada > 0f && d.magnitude < 1f)
            {
                recorrido += d.magnitude;
                if (recorrido >= zancada) { recorrido = 0f; AudioCapilla.Sonar("Paso", p, volumenPasos, 0.08f, 0.02f, tonoPasos); }
            }
            if (cadaReposo.y > 0f && Time.time > proxReposo)
            {
                proxReposo = Time.time + Random.Range(cadaReposo.x, cadaReposo.y);
                if (yo.Libre) Decir(reposo, 0.75f, 0.08f);
            }
            if (!string.IsNullOrEmpty(cansado))
            {
                float r = atr.Resistencia / Mathf.Max(1f, atr.resistenciaMax);
                if (r < 0.22f) jadea = true; else if (r > 0.5f) jadea = false;
                if (jadea && Time.time > proxJadeo) { proxJadeo = Time.time + 2.6f; Decir(cansado, 0.65f, 0.03f); }
            }
        }
    }
}
