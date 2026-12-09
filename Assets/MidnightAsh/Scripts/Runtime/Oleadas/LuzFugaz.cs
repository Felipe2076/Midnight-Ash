using UnityEngine;

namespace MidnightAsh
{
    /// <summary>Luz que se enciende de golpe y se apaga (explosiones, parry, impactos).</summary>
    public class LuzFugaz : MonoBehaviour
    {
        public float intensidad = 6f, duracion = 0.35f;
        Light luz; float t;
        void Awake() { luz = GetComponent<Light>(); if (luz) luz.intensity = intensidad; }
        void Update()
        {
            t += Time.deltaTime;
            if (luz) luz.intensity = intensidad * Mathf.Clamp01(1f - t / duracion) * Mathf.Clamp01(1f - t / duracion);
            if (t >= duracion && luz) luz.enabled = false;
        }
    }
}
