using UnityEngine;

namespace MidnightAsh
{
    /// <summary>Ceniza que suelta un enemigo: salta, flota un instante y vuela hacia el jugador; al tocarlo se suma a su bolsa.</summary>
    public class OrbeCeniza : MonoBehaviour
    {
        public float espera = 0.5f, velocidad = 9f, aceleracion = 18f;
        Bolsa bolsa; int valor; Vector3 vel; float nacido;

        /// <summary>Reparte la cantidad en varios orbes alrededor del punto.</summary>
        public static void Soltar(Vector3 punto, int cantidad, Bolsa bolsa)
        {
            if (cantidad <= 0 || !bolsa) return;
            int n = Mathf.Clamp(cantidad / 5, 1, 8), resto = cantidad;
            for (int i = 0; i < n; i++)
            {
                int v = i == n - 1 ? resto : cantidad / n; resto -= v;
                var go = Efectos.Reproducir("OrbeCeniza", punto + Vector3.up * 0.8f, Quaternion.identity, null, 0f);
                if (!go) { go = new GameObject("Orbe de ceniza"); go.transform.position = punto + Vector3.up * 0.8f; }
                var o = go.GetComponent<OrbeCeniza>();
                if (!o) o = go.AddComponent<OrbeCeniza>();
                o.bolsa = bolsa; o.valor = v; o.nacido = Time.time;
                float a = i * Mathf.PI * 2f / n;
                o.vel = new Vector3(Mathf.Cos(a) * 1.6f, 3.2f, Mathf.Sin(a) * 1.6f);
            }
        }

        void Update()
        {
            if (!bolsa) { Destroy(gameObject); return; }
            var destino = bolsa.transform.position + Vector3.up * 1.1f;
            if (Time.time - nacido < espera) { vel += Physics.gravity * 0.5f * Time.deltaTime; vel *= 1f - 2f * Time.deltaTime; }
            else
            {
                var hacia = destino - transform.position;
                vel = Vector3.MoveTowards(vel, hacia.normalized * velocidad, aceleracion * Time.deltaTime);
                velocidad += 6f * Time.deltaTime;
                if (hacia.magnitude < 0.45f) { bolsa.Ganar(valor); AudioCapilla.Interfaz("Ceniza", 0.5f); Efectos.Reproducir("RecogerCeniza", destino, Quaternion.identity, bolsa.transform); Destroy(gameObject); return; }
            }
            transform.position += vel * Time.deltaTime;
            if (transform.position.y < 0.2f) { transform.position = new Vector3(transform.position.x, 0.2f, transform.position.z); vel.y = Mathf.Abs(vel.y) * 0.3f; }
        }
    }
}
