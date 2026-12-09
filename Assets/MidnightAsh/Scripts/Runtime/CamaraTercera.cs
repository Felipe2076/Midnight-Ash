using UnityEngine;

namespace MidnightAsh
{
    /// <summary>Cámara en tercera persona: órbita libre con ratón o stick y encuadre del rival al fijar objetivo.</summary>
    public class CamaraTercera : MonoBehaviour
    {
        public Combatiente jugador;
        public float distancia = 4.5f, altura = 1.55f, sensibilidad = 2.5f, suavizado = 8f;
        [Tooltip("Plano fijo al que la cámara se acerca con suavidad (el mostrador del puesto mientras compras).")] public Transform enfoque;
        float yaw, pitch = 14f, mezclaEnfoque; Vector3 enfoquePos; Quaternion enfoqueRot;

        void Start() { if (jugador) yaw = jugador.transform.eulerAngles.y; }

        void LateUpdate()
        {
            if (!jugador) return;
            var foco = jugador.transform.position + Vector3.up * altura;
            var objetivo = jugador.Objetivo;
            if (objetivo)
            {
                var d = objetivo.transform.position - jugador.transform.position; d.y = 0f;
                yaw = Mathf.LerpAngle(yaw, Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg, suavizado * Time.deltaTime);
                pitch = Mathf.Lerp(pitch, 16f, suavizado * Time.deltaTime);
            }
            else
            {
                var m = Entrada.Mirar;
                yaw += m.x * sensibilidad; pitch = Mathf.Clamp(pitch - m.y * sensibilidad, -10f, 60f);
            }
            var rot = Quaternion.Euler(pitch, yaw, 0f);
            var pos = foco - rot * Vector3.forward * distancia;
            if (Physics.Raycast(foco, pos - foco, out var hit, distancia, ~0, QueryTriggerInteraction.Ignore) && !hit.collider.GetComponentInParent<Combatiente>())
                pos = hit.point + hit.normal * 0.2f;
            var giro = objetivo ? Quaternion.LookRotation(Vector3.Lerp(foco, objetivo.Hueso("Chest").position, 0.35f) - pos) : rot;
            if (enfoque) { enfoquePos = enfoque.position; enfoqueRot = enfoque.rotation; }
            mezclaEnfoque = Mathf.MoveTowards(mezclaEnfoque, enfoque ? 1f : 0f, Time.unscaledDeltaTime * 1.6f);
            float k = Mathf.SmoothStep(0f, 1f, mezclaEnfoque);
            transform.SetPositionAndRotation(Vector3.Lerp(pos, enfoquePos, k), Quaternion.Slerp(giro, enfoqueRot, k));
        }
    }
}
