using UnityEngine;

namespace MidnightAsh
{
    /// <summary>Charco de sombra: crece al aparecer y se encoge antes de irse (el efecto dura 'vida' segundos; 0 = hasta que lo destruyan).</summary>
    public class Charco : MonoBehaviour
    {
        public float vida, crecer = 0.35f; [Range(0, 1)] public float aviso;
        Material mat; float t;
        static readonly int pAparicion = Shader.PropertyToID("_Aparicion"), pAviso = Shader.PropertyToID("_Aviso");
        void Awake() { var r = GetComponent<Renderer>(); if (r) mat = r.material; }
        void Update()
        {
            t += Time.deltaTime;
            float a = Mathf.Clamp01(t / crecer);
            if (vida > 0f) a = Mathf.Min(a, Mathf.Clamp01((vida - t) / crecer));
            if (mat) { mat.SetFloat(pAparicion, Mathf.SmoothStep(0f, 1f, a)); mat.SetFloat(pAviso, aviso); }
        }
    }
}
