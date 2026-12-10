using UnityEngine;

namespace MidnightAsh
{
    /// <summary>Peso al moverse: el tronco se ladea hacia el lado del giro y se inclina al acelerar o frenar, repartido entre
    /// columna y pecho y con suavizado. Se suma a la pose del clip después de muestrearla (ReproductorAnimacion la pone en su
    /// LateUpdate) y antes del orbe (Orbitar), que esquiva la pose final. Ángulos pequeños: no abre cruces con la ropa.</summary>
    [DefaultExecutionOrder(50)]
    [RequireComponent(typeof(Combatiente))]
    public class Inclinacion : MonoBehaviour
    {
        [Tooltip("Grados de ladeo por cada 100°/s de giro, a plena velocidad.")] public float porGiro = 2.5f;
        [Tooltip("Grados de inclinación por cada m/s² de aceleración hacia delante.")] public float porAceleracion = 0.8f;
        public float maxLadeo = 6f, maxCabeceo = 4f, suavizado = 0.15f, velocidadPlena = 1.5f;

        Combatiente yo; Transform columna, pecho; float yawPrev, ladeo, cabeceo; Vector3 velPrev;

        void Start()
        {
            yo = GetComponent<Combatiente>(); columna = yo.Hueso("Spine"); pecho = yo.Hueso("Chest");
            if (columna == transform) columna = null;
            if (pecho == transform) pecho = null;
            yawPrev = transform.eulerAngles.y;
        }

        void LateUpdate()
        {
            float dt = Time.deltaTime;
            if (dt <= 0f || !columna) return;
            float giro = Mathf.DeltaAngle(yawPrev, transform.eulerAngles.y) / dt; yawPrev = transform.eulerAngles.y;
            var v = yo.VelocidadLocomocion; var a = (v - velPrev) / dt; velPrev = v;
            float plena = Mathf.Clamp01(v.magnitude / velocidadPlena);
            float objLadeo = Mathf.Clamp(-giro / 100f * porGiro * plena, -maxLadeo, maxLadeo);   // giro a la derecha: se ladea a la derecha
            float objCabeceo = Mathf.Clamp(Vector3.Dot(a, transform.forward) * porAceleracion, -maxCabeceo, maxCabeceo);
            float k = 1f - Mathf.Exp(-dt / suavizado);
            ladeo = Mathf.Lerp(ladeo, objLadeo, k); cabeceo = Mathf.Lerp(cabeceo, objCabeceo, k);
            var mitad = Quaternion.Slerp(Quaternion.identity, Quaternion.AngleAxis(ladeo, transform.forward) * Quaternion.AngleAxis(cabeceo, transform.right), 0.5f);
            columna.rotation = mitad * columna.rotation;
            if (pecho) pecho.rotation = mitad * pecho.rotation;
        }
    }
}
