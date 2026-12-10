using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Animations;
using UnityEngine.Playables;

namespace MidnightAsh
{
    /// <summary>Reproduce clips con fundido mediante Playables. El tiempo se avanza a mano: permite velocidad negativa (paso
    /// lateral a la derecha con el clip de la izquierda) y lectura exacta por fotograma.
    /// Fluidez: mezcla hasta cuatro clips (un cambio a mitad de un fundido no corta el anterior), los clips que se van siguen
    /// avanzando, el peso sigue una curva suave y entre ciclos de locomoción el nuevo empieza en la misma fase de la pisada.</summary>
    [RequireComponent(typeof(Animator))]
    public class ReproductorAnimacion : MonoBehaviour
    {
        const int Capas = 4;
        sealed class Capa { public AnimationClipPlayable p; public Movimiento mov; public float tiempo, velocidad = 1f, peso, pesoInicio; }

        PlayableGraph grafo;
        AnimationMixerPlayable mezcla;
        readonly List<Capa> capas = new();   // la última es la actual
        float fundido, fundidoTotal = 1e-3f;
        public Movimiento Actual => capas.Count > 0 ? capas[^1].mov : null;
        public float Tiempo => capas.Count > 0 ? capas[^1].tiempo : 0f;   // segundos de clip (no de juego)
        public float Velocidad { get; set; } = 1f;
        public bool Terminado => Actual != null && !Actual.bucle && Tiempo >= Actual.clip.length - 1e-4f;

        void Awake()
        {
            grafo = PlayableGraph.Create(name + " animación");
            grafo.SetTimeUpdateMode(DirectorUpdateMode.Manual);
            mezcla = AnimationMixerPlayable.Create(grafo, Capas);
            var salida = AnimationPlayableOutput.Create(grafo, "salida", GetComponent<Animator>());
            salida.SetSourcePlayable(mezcla);
            grafo.Play();
        }

        void OnDestroy() { if (grafo.IsValid()) grafo.Destroy(); }

        static bool EsCiclo(Movimiento m) => m != null && m.bucle && m.tipo == TipoMovimiento.Locomocion;

        public void Reproducir(Movimiento mov, float fundidoSeg = 0.12f, bool reiniciar = true)
        {
            if (mov == null || mov.clip == null) return;
            if (mov == Actual && !reiniciar) return;
            var previa = Actual;
            // andar ↔ correr ↔ guardia: el nuevo ciclo empieza en la misma fase, así los pies no cambian de golpe
            float fase = EsCiclo(previa) && EsCiclo(mov) && previa != mov ? Mathf.Repeat(Tiempo / previa.clip.length, 1f) : 0f;
            if (capas.Count > 0) capas[^1].velocidad = Velocidad;   // el que se va conserva su ritmo mientras se funde
            if (capas.Count == Capas)
            {
                // sin sitio: se va la capa que menos pesa y su peso se reparte entre las demás (la pose no salta hacia la de reposo)
                int menor = 0; for (int i = 1; i < capas.Count; i++) if (capas[i].peso < capas[menor].peso) menor = i;
                Quitar(menor);
                float suma = 0f; foreach (var k in capas) suma += k.peso;
                if (suma > 1e-5f) foreach (var k in capas) k.peso /= suma;
            }
            var c = new Capa { p = AnimationClipPlayable.Create(grafo, mov.clip), mov = mov, tiempo = fase * mov.clip.length };
            c.p.SetApplyFootIK(false); c.p.SetSpeed(0);
            capas.Add(c);
            Conectar();
            foreach (var k in capas) k.pesoInicio = k.peso;
            fundidoTotal = capas.Count > 1 ? Mathf.Max(fundidoSeg, 1e-3f) : 1e-3f;
            fundido = 0f; Velocidad = 1f;
            Muestrear(0f);
        }

        void Quitar(int i)
        {
            capas[i].p.Destroy(); capas.RemoveAt(i);
        }

        void Conectar()
        {
            for (int i = 0; i < Capas; i++) if (mezcla.GetInput(i).IsValid()) grafo.Disconnect(mezcla, i);
            for (int i = 0; i < capas.Count; i++) grafo.Connect(capas[i].p, 0, mezcla, i);
        }

        void LateUpdate() => Muestrear(Time.deltaTime);

        void Muestrear(float dt)
        {
            if (capas.Count == 0) return;
            for (int i = 0; i < capas.Count; i++)
            {
                var c = capas[i]; float len = c.mov.clip.length;
                c.tiempo += dt * (i == capas.Count - 1 ? Velocidad : c.velocidad) * c.mov.velocidad;
                c.tiempo = c.mov.bucle ? Mathf.Repeat(c.tiempo, len) : Mathf.Clamp(c.tiempo, 0f, len);
                c.p.SetTime(c.tiempo);
            }
            fundido = Mathf.Min(fundido + dt, fundidoTotal);
            float w = Mathf.SmoothStep(0f, 1f, fundido / fundidoTotal);
            for (int i = 0; i < capas.Count; i++) capas[i].peso = i == capas.Count - 1 ? w : capas[i].pesoInicio * (1f - w);
            if (w >= 1f && capas.Count > 1) { while (capas.Count > 1) Quitar(0); Conectar(); capas[0].peso = 1f; }
            for (int i = 0; i < Capas; i++) mezcla.SetInputWeight(i, i < capas.Count ? capas[i].peso : 0f);
            grafo.Evaluate(0f);
        }
    }
}
