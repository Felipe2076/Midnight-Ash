using UnityEngine;

namespace MidnightAsh
{
    /// <summary>Sin autor: círculo de brasas que avisa de la zona del impacto. Con autor: onda de ceniza que se
    /// expande y golpea una vez a quien cruce su frente (la invulnerabilidad de la esquiva la evita).</summary>
    [RequireComponent(typeof(LineRenderer))]
    public class AnilloCeniza : MonoBehaviour
    {
        public float duracion = 0.9f, ancho = 0.7f, danio = 22f, danioPostura = 30f;
        Combatiente autor; float radioMax, inicio; LineRenderer linea; bool golpeado;
        const int Segmentos = 72;

        public static AnilloCeniza Crear(Vector3 centro, float radio, Combatiente autor)
        {
            var go = new GameObject(autor ? "Onda de ceniza" : "Aviso de brasas");
            go.transform.position = new Vector3(centro.x, 0.03f, centro.z);
            var a = go.AddComponent<AnilloCeniza>();
            a.autor = autor; a.radioMax = radio; a.inicio = Time.time;
            a.linea = go.GetComponent<LineRenderer>();
            a.linea.loop = true; a.linea.positionCount = Segmentos; a.linea.useWorldSpace = false;
            a.linea.material = new Material(Shader.Find("Sprites/Default"));
            var c = autor ? new Color(0.75f, 0.72f, 0.68f, 0.9f) : new Color(1f, 0.35f, 0.08f, 0.9f);
            a.linea.startColor = a.linea.endColor = c;
            a.Dibujar(autor ? 0.3f : radio);
            return a;
        }

        void Dibujar(float r)
        {
            linea.startWidth = linea.endWidth = autor ? ancho : 0.12f + 0.05f * Mathf.Sin(Time.time * 18f);
            for (int i = 0; i < Segmentos; i++)
            {
                float a = i * Mathf.PI * 2f / Segmentos;
                linea.SetPosition(i, new Vector3(Mathf.Cos(a) * r, 0f, Mathf.Sin(a) * r));
            }
        }

        void Update()
        {
            if (!autor) { Dibujar(radioMax); return; }
            float p = (Time.time - inicio) / duracion;
            float r = Mathf.Lerp(0.3f, radioMax, p);
            Dibujar(r);
            if (!golpeado)
            {
                foreach (var c in FindObjectsByType<Combatiente>(FindObjectsSortMode.None))
                {
                    if (c == autor || autor.Aliado(c)) continue;
                    var d = c.transform.position - transform.position; d.y = 0f;
                    if (Mathf.Abs(d.magnitude - r) < ancho * 0.5f + 0.3f && c.transform.position.y < 0.6f)
                    {
                        c.RecibirGolpe(autor, danio, danioPostura);
                        golpeado = true;
                    }
                }
            }
            if (p >= 1f) Destroy(gameObject);
        }
    }
}
