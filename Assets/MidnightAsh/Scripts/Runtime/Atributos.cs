using UnityEngine;

namespace MidnightAsh
{
    /// <summary>Vida, resistencia compartida (atacar, esquivar, bloquear) y postura.</summary>
    public class Atributos : MonoBehaviour
    {
        public float vidaMax = 100f, resistenciaMax = 100f, posturaMax = 60f;
        public float regenResistencia = 30f, esperaResistencia = 0.6f;
        public float regenPostura = 8f, esperaPostura = 2f;
        public float Vida { get; private set; }
        public float Resistencia { get; private set; }
        public float Postura { get; private set; }
        public bool Vivo => Vida > 0f;
        float ultimoGasto = -99f, ultimoGolpe = -99f;

        void Awake() { Vida = vidaMax; Resistencia = resistenciaMax; Postura = posturaMax; }

        void Update()
        {
            if (Time.time - ultimoGasto > esperaResistencia)
                Resistencia = Mathf.Min(resistenciaMax, Resistencia + regenResistencia * Time.deltaTime);
            if (Time.time - ultimoGolpe > esperaPostura)
                Postura = Mathf.Min(posturaMax, Postura + regenPostura * Time.deltaTime);
        }

        /// <summary>Gasta resistencia si hay algo disponible (se puede acabar en negativo hasta cero, como en un soulslike).</summary>
        public bool Gastar(float coste)
        {
            if (coste <= 0f) return true;
            if (Resistencia <= 0f) return false;
            Resistencia = Mathf.Max(0f, Resistencia - coste);
            ultimoGasto = Time.time;
            return true;
        }

        public void Drenar(float porSegundo) { Resistencia = Mathf.Max(0f, Resistencia - porSegundo * Time.deltaTime); ultimoGasto = Time.time; }

        /// <summary>Aplica daño; devuelve true si la postura se rompe.</summary>
        public bool RecibirDanio(float danio, float danioPostura)
        {
            Vida = Mathf.Max(0f, Vida - danio);
            Postura -= danioPostura; ultimoGolpe = Time.time;
            if (Postura > 0f) return false;
            Postura = posturaMax;
            return true;
        }

        public void Curar(float cantidad) => Vida = Mathf.Min(vidaMax, Vida + cantidad);

        /// <summary>Más vida y postura para las oleadas avanzadas (vuelve a llenarlas).</summary>
        public void Escalar(float factor) { vidaMax *= factor; posturaMax *= Mathf.Sqrt(factor); Vida = vidaMax; Postura = posturaMax; }
    }
}
