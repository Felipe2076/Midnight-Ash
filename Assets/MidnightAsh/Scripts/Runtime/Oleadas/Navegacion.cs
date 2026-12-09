using UnityEngine;
using UnityEngine.AI;

namespace MidnightAsh
{
    /// <summary>Hacia dónde andar para llegar a un punto: sigue el NavMesh del mapa si lo hay (rodea columnas y muros)
    /// y, si no, va en línea recta. Recalcula la ruta cuatro veces por segundo.</summary>
    public class Ruta
    {
        NavMeshPath camino;   // se crea al usarse: Unity no deja crearlo al construir el componente
        float proxima; int esquina; bool valida;

        public Vector3 Direccion(Vector3 desde, Vector3 hasta)
        {
            camino ??= new NavMeshPath();
            if (Time.time >= proxima)
            {
                proxima = Time.time + 0.25f; esquina = 1;
                valida = NavMesh.SamplePosition(desde, out var a, 1.5f, NavMesh.AllAreas) && NavMesh.SamplePosition(hasta, out var b, 1.5f, NavMesh.AllAreas)
                         && NavMesh.CalculatePath(a.position, b.position, NavMesh.AllAreas, camino) && camino.corners.Length > 1;
            }
            Vector3 d;
            if (valida)
            {
                while (esquina < camino.corners.Length - 1 && Plano(camino.corners[esquina] - desde).sqrMagnitude < 0.36f) esquina++;
                d = camino.corners[Mathf.Min(esquina, camino.corners.Length - 1)] - desde;
            }
            else d = hasta - desde;
            d = Plano(d);
            return d.sqrMagnitude > 1e-6f ? d.normalized : Vector3.zero;
        }

        static Vector3 Plano(Vector3 v) { v.y = 0f; return v; }
    }
}
