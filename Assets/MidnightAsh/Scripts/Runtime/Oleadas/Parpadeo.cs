using UnityEngine;

namespace MidnightAsh
{
    /// <summary>Luz con parpadeo de llama (brasero, quemaduras).</summary>
    public class Parpadeo : MonoBehaviour
    {
        public float intensidad = 2f, variacion = 0.3f, rapidez = 9f;
        Light luz; float semilla;
        void Awake() { luz = GetComponent<Light>(); semilla = Random.value * 100f; }
        void Update() { if (luz) luz.intensity = intensidad * (1f - variacion + variacion * 2f * Mathf.PerlinNoise(semilla, Time.time * rapidez)); }
    }
}
