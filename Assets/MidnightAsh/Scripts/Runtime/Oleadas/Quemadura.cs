using UnityEngine;

namespace MidnightAsh
{
    /// <summary>Arde unos segundos: daño por segundo (sin romper postura) y brasas en el cuerpo. Un golpe nuevo la renueva.</summary>
    public class Quemadura : MonoBehaviour
    {
        Combatiente victima, autor; float dps, hasta; GameObject brasas;

        public static void Aplicar(Combatiente victima, Combatiente autor, float dps, float duracion, Color color)
        {
            if (dps <= 0f || duracion <= 0f) return;
            var q = victima.GetComponent<Quemadura>();
            if (!q) q = victima.gameObject.AddComponent<Quemadura>();
            q.victima = victima; q.autor = autor;
            q.dps = Mathf.Max(q.dps, dps); q.hasta = Time.time + duracion;
            if (!q.brasas) q.brasas = Efectos.Reproducir("Quemadura", victima.Hueso("Chest").position, Quaternion.identity, victima.Hueso("Chest"), duracion + 1f);
        }

        void Update()
        {
            if (!victima || !victima.Atributos.Vivo || Time.time > hasta)
            {
                if (brasas) Destroy(brasas, 0.5f);
                Destroy(this); return;
            }
            victima.Atributos.RecibirDanio(dps * Time.deltaTime, 0f);
            if (!victima.Atributos.Vivo) victima.RecibirGolpe(autor ? autor : victima, 0f, 0f);   // muere con su animación
        }
    }
}
