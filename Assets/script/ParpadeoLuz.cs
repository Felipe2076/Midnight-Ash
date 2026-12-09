using UnityEngine;

[RequireComponent(typeof(Light))]
public class ParpadeoLuz : MonoBehaviour
{
    // Qué tanto sube y baja la luz (0.3 = 30% de su intensidad)
    public float variacion = 0.3f;

    // Qué tan rápido parpadea
    public float velocidad = 3f;

    private Light luz;
    private float intensidadBase;
    private float semilla;

    void Start()
    {
        luz = GetComponent<Light>();
        intensidadBase = luz.intensity;

        // Cada luz parte con un valor distinto para que no parpadeen todas iguales
        semilla = Random.value * 100f;
    }

    void Update()
    {
        // PerlinNoise da un valor suave entre 0 y 1 que cambia con el tiempo
        float ruido = Mathf.PerlinNoise(semilla, Time.time * velocidad);

        // Convierte ese valor en un cambio de intensidad alrededor de la base
        luz.intensity = intensidadBase * (1f + (ruido - 0.5f) * 2f * variacion);
    }
}