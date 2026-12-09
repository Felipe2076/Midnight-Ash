using UnityEngine;
using UnityEngine.Animations;
using UnityEngine.Playables;

namespace MidnightAsh
{
    /// <summary>Reproduce clips con fundido mediante Playables. El tiempo se avanza a mano: permite
    /// velocidad negativa (paso lateral a la derecha con el clip de la izquierda) y lectura exacta por fotograma.</summary>
    [RequireComponent(typeof(Animator))]
    public class ReproductorAnimacion : MonoBehaviour
    {
        PlayableGraph grafo;
        AnimationMixerPlayable mezcla;
        AnimationClipPlayable actual, anterior;
        float fundido, fundidoTotal;
        public Movimiento Actual { get; private set; }
        public float Tiempo { get; private set; }   // segundos de clip (no de juego)
        public float Velocidad { get; set; } = 1f;
        public bool Terminado => Actual != null && !Actual.bucle && Tiempo >= Actual.clip.length - 1e-4f;

        void Awake()
        {
            grafo = PlayableGraph.Create(name + " animación");
            grafo.SetTimeUpdateMode(DirectorUpdateMode.Manual);
            mezcla = AnimationMixerPlayable.Create(grafo, 2);
            var salida = AnimationPlayableOutput.Create(grafo, "salida", GetComponent<Animator>());
            salida.SetSourcePlayable(mezcla);
            grafo.Play();
        }

        void OnDestroy() { if (grafo.IsValid()) grafo.Destroy(); }

        public void Reproducir(Movimiento mov, float fundidoSeg = 0.12f, bool reiniciar = true)
        {
            if (mov == null || mov.clip == null) return;
            if (mov == Actual && !reiniciar) return;
            if (anterior.IsValid()) { grafo.Disconnect(mezcla, 0); anterior.Destroy(); }
            if (actual.IsValid()) { grafo.Disconnect(mezcla, 1); grafo.Connect(actual, 0, mezcla, 0); }
            anterior = actual;
            actual = AnimationClipPlayable.Create(grafo, mov.clip);
            actual.SetApplyFootIK(false);
            actual.SetSpeed(0);
            grafo.Connect(actual, 0, mezcla, 1);
            Actual = mov; Tiempo = 0f; Velocidad = 1f;
            fundidoTotal = anterior.IsValid() ? Mathf.Max(fundidoSeg, 1e-3f) : 1e-3f;
            fundido = 0f;
            Muestrear(0f);
        }

        void LateUpdate() => Muestrear(Time.deltaTime);

        void Muestrear(float dt)
        {
            if (Actual == null) return;
            float len = Actual.clip.length;
            Tiempo += dt * Velocidad * Actual.velocidad;
            Tiempo = Actual.bucle ? Mathf.Repeat(Tiempo, len) : Mathf.Clamp(Tiempo, 0f, len);
            actual.SetTime(Tiempo);
            fundido = Mathf.Min(fundido + dt, fundidoTotal);
            float w = fundido / fundidoTotal;
            mezcla.SetInputWeight(1, w);
            mezcla.SetInputWeight(0, anterior.IsValid() ? 1f - w : 0f);
            grafo.Evaluate(0f);
        }
    }
}
