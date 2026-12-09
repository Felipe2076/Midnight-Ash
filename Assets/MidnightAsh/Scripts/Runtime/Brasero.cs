using UnityEngine;

namespace MidnightAsh
{
    /// <summary>Brasero de la capilla: al encenderlo empieza la cuenta atrás; la llama se apaga con el tiempo.</summary>
    public class Brasero : MonoBehaviour
    {
        public Light llama;
        public Renderer brasas;
        public float intensidadMax = 6f;
        public bool Encendido { get; private set; }
        [Range(0, 1)] public float nivel = 1f;   // 1 = llama completa, 0 = apagada
        [Tooltip("Radio de su luz: dentro, las Sombras reciben más daño y no pueden teletransportarse.")] public float radioLuz = 7f;
        public bool Ilumina(Vector3 punto) => Encendido && Vector3.Distance(new Vector3(punto.x, transform.position.y, punto.z), transform.position) < radioLuz * (0.4f + 0.6f * nivel);

        public void Encender() { Encendido = true; nivel = 1f; }
        public void Apagar() { Encendido = false; nivel = 0f; }

        void Update()
        {
            float parpadeo = 0.85f + 0.15f * Mathf.PerlinNoise(Time.time * 7f, 0.3f);
            float i = Encendido ? intensidadMax * (0.25f + 0.75f * nivel) * parpadeo : 0.15f;
            if (llama) llama.intensity = i;
            // en URP (color lineal y bloom) un brillo de 2,5 quemaba las brasas en amarillo: 0,9 las deja anaranjadas
            if (brasas) brasas.material.SetColor("_EmissionColor", new Color(1f, 0.3f, 0.05f) * (Encendido ? 0.9f * nivel * parpadeo : 0.06f));
        }
    }
}
