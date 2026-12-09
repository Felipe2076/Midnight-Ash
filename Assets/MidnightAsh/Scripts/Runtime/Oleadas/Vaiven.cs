using UnityEngine;

namespace MidnightAsh
{
    /// <summary>Flota: sube y baja despacio alrededor de su posición inicial (el espíritu del herrero, las ánimas).</summary>
    public class Vaiven : MonoBehaviour
    {
        public float altura = 0.06f, periodo = 2.6f;
        Vector3 origen; float fase;
        void Start() { origen = transform.localPosition; fase = Random.value * Mathf.PI * 2f; }
        void Update() => transform.localPosition = origen + Vector3.up * (altura * Mathf.Sin(Time.time * Mathf.PI * 2f / periodo + fase));
    }
}
