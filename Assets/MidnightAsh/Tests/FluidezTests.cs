using System.Collections;
using System.Linq;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace MidnightAsh.Tests
{
    /// <summary>Fluidez: cambios bruscos de clip (andar, correr, guardia, ataque y esquiva con pocos fotogramas de por medio) no
    /// dan saltos de pose. Se mide, a 60 fotogramas por segundo, el mayor giro de un hueso entre dos fotogramas.</summary>
    public class FluidezTests
    {
        static readonly string[] Huesos = { "Hips", "Spine", "Chest", "Head", "UpperArm.L", "UpperArm.R", "Forearm.L", "Forearm.R", "Thigh.L", "Thigh.R", "Shin.L", "Shin.R" };

        [UnityTest]
        public IEnumerator LosCambiosDeClipNoDanSaltos()
        {
            MenuPrincipal.Saltar = true;
            SceneManager.LoadScene("Oleadas");
            yield return null; yield return null;
            var modo = Object.FindAnyObjectByType<ModoOleadas>();
            modo.control.Habilitado = false;
            var elfo = modo.jugador; elfo.Atributos.Escalar(100f);
            var huesos = Huesos.Select(elfo.Hueso).ToArray();
            var antes = huesos.Select(h => h.localRotation).ToArray();
            float peor = 0f; string donde = "";
            Time.captureFramerate = 60;
            try
            {
                var pasos = new (string orden, int cuadros)[]
                {
                    ("Avance", 18), ("Carrera", 6), ("Guardia", 3), ("Avance", 4), ("Carrera", 20), ("Ataque", 3), ("Esquiva", 30),
                    ("Guardia", 2), ("Retroceso", 5), ("PasoLateral", 5), ("Guardia", 12), ("Conjuro", 8), ("Guardia", 20),
                };
                foreach (var (orden, cuadros) in pasos)
                {
                    if (orden is "Ataque" or "Esquiva" or "Conjuro") elfo.Ejecutar(orden);
                    else { elfo.Detener(); elfo.Locomocion(orden, 1f); }
                    for (int f = 0; f < cuadros; f++)
                    {
                        yield return null;
                        for (int i = 0; i < huesos.Length; i++)
                        {
                            float g = Quaternion.Angle(antes[i], huesos[i].localRotation);
                            if (g > peor) { peor = g; donde = $"{Huesos[i]} en {orden} f{f}"; }
                            antes[i] = huesos[i].localRotation;
                        }
                    }
                }
            }
            finally { Time.captureFramerate = 0; }
            Debug.Log($"FLUIDEZ mayor giro entre fotogramas {peor:0.0}° ({donde})");
            // 30° en un fotograma a 60 fps: por encima de los tajos más rápidos (el Ataque llega a ~27°), por debajo de un corte de mezcla
            Assert.Less(peor, 30f, $"Salto de pose de {peor:0.0}° en un fotograma ({donde})");
        }
    }
}
