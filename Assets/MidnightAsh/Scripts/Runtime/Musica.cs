using UnityEngine;

namespace MidnightAsh
{
    /// <summary>Banda sonora adaptativa: tranquila en la preparación y el descanso, épica durante la oleada y con su propio tema
    /// mientras vive el guardián. Las pistas se funden entre sí y los cambios de fase tienen su golpe musical (empieza la
    /// oleada, oleada superada, derrota). Sin modo de oleadas (la capilla) suena el tema del jefe; en el menú, el del menú.</summary>
    public class Musica : MonoBehaviour
    {
        public enum Tema { Calma, Epica, Jefe, Menu }
        [Tooltip("Fuerza un tema (el menú principal); si no, lo decide el modo de oleadas.")] public bool fijo;
        public Tema tema = Tema.Calma;
        public float fundido = 2.5f, volumen = 0.85f;

        static readonly string[] claves = { "Musica_Calma", "Musica_Epica", "Musica_Jefe", "Musica_Menu" };
        readonly AudioSource[] pistas = new AudioSource[4]; readonly float[] peso = new float[4];
        AudioSource golpe; ModoOleadas modo; ModoOleadas.Fase fasePrevia; float atenuar = 1f;

        void Start()
        {
            for (int i = 0; i < pistas.Length; i++)
            {
                var p = pistas[i] = gameObject.AddComponent<AudioSource>();
                p.playOnAwake = false; p.loop = true; p.spatialBlend = 0f; p.volume = 0f; p.clip = AudioCapilla.Clip(claves[i]);
            }
            golpe = gameObject.AddComponent<AudioSource>(); golpe.playOnAwake = false; golpe.spatialBlend = 0f;
            modo = GetComponent<ModoOleadas>() ?? FindAnyObjectByType<ModoOleadas>();
            if (modo) fasePrevia = modo.Estado;
            else if (!fijo) tema = Tema.Jefe;
            peso[(int)tema] = 1f; Aplicar();
        }

        void Golpe(string clave)
        {
            var c = AudioCapilla.Clip(clave);
            if (!c) return;
            golpe.PlayOneShot(c, volumen * AudioCapilla.Volumen(Canal.Musica)); atenuar = 0.35f;
        }

        void Update()
        {
            if (!fijo && modo)
            {
                var f = modo.Estado;
                if (f != fasePrevia)
                {
                    if (f == ModoOleadas.Fase.Oleada) Golpe("Musica_Inicio");
                    else if (f == ModoOleadas.Fase.Preparacion && fasePrevia == ModoOleadas.Fase.Oleada) Golpe("Musica_Superada");
                    else if (f == ModoOleadas.Fase.Derrota) Golpe("Musica_Derrota");
                    fasePrevia = f;
                }
                tema = f == ModoOleadas.Fase.Oleada ? (modo.Jefe && modo.Jefe.Combatiente.Atributos.Vivo ? Tema.Jefe : Tema.Epica) : Tema.Calma;
            }
            float paso = Time.unscaledDeltaTime / Mathf.Max(0.1f, fundido);
            for (int i = 0; i < peso.Length; i++) peso[i] = Mathf.MoveTowards(peso[i], i == (int)tema ? 1f : 0f, paso);
            if (modo && modo.Estado == ModoOleadas.Fase.Derrota) for (int i = 0; i < peso.Length; i++) peso[i] = Mathf.MoveTowards(peso[i], 0f, paso);
            atenuar = golpe.isPlaying ? Mathf.MoveTowards(atenuar, 0.35f, paso * 4f) : Mathf.MoveTowards(atenuar, 1f, paso);
            Aplicar();
        }

        void Aplicar()
        {
            float v = volumen * AudioCapilla.Volumen(Canal.Musica) * atenuar;
            for (int i = 0; i < pistas.Length; i++)
            {
                var p = pistas[i]; if (!p || !p.clip) continue;
                float w = Mathf.SmoothStep(0f, 1f, peso[i]);
                p.volume = v * w;
                if (w > 0.001f && !p.isPlaying) p.Play();
                else if (w <= 0.001f && p.isPlaying) p.Stop();   // al volver, empieza desde el principio de su frase
            }
        }
    }
}
