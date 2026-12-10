using System;
using System.Collections.Generic;
using UnityEngine;

namespace MidnightAsh
{
    public enum Canal { Musica, Efectos, Voces, Interfaz }

    /// <summary>Sonidos del juego. Cada clave tiene variantes en Resources/AudioCeniza (Clave_1, Clave_2...): se elige una al
    /// azar sin repetir la anterior, con un poco de tono distinto, para que nada suene a disco rayado. Los volúmenes por
    /// canal (música, efectos, voces, interfaz) se guardan en PlayerPrefs y los cambia el menú de opciones.</summary>
    public static class AudioCapilla
    {
        static Dictionary<string, AudioClip[]> banco;
        static readonly Dictionary<string, int> ultimaVariante = new();
        static readonly Dictionary<string, float> ultimoUso = new();
        static AudioSource[] fuentes; static int siguiente; static AudioSource fuente2D;

        public static event Action AlCambiarVolumen;
        static string Clave(Canal c) => "MidnightAsh.Volumen." + c;
        public static float Volumen(Canal c) => PlayerPrefs.GetFloat(Clave(c), c == Canal.Musica ? 0.75f : 1f);
        public static void FijarVolumen(Canal c, float v) { PlayerPrefs.SetFloat(Clave(c), Mathf.Clamp01(v)); AlCambiarVolumen?.Invoke(); }

        static void Cargar()
        {
            if (banco != null) return;
            var grupos = new Dictionary<string, List<AudioClip>>();
            foreach (var clip in Resources.LoadAll<AudioClip>("AudioCeniza"))
            {
                var n = clip.name; int g = n.LastIndexOf('_');
                var clave = g > 0 && int.TryParse(n[(g + 1)..], out _) ? n[..g] : n;
                if (!grupos.TryGetValue(clave, out var l)) grupos[clave] = l = new List<AudioClip>();
                l.Add(clip);
            }
            banco = new Dictionary<string, AudioClip[]>();
            foreach (var kv in grupos) banco[kv.Key] = kv.Value.ToArray();
        }

        public static bool Existe(string clave) { Cargar(); return !string.IsNullOrEmpty(clave) && banco.ContainsKey(clave); }

        /// <summary>Una variante al azar de la clave, distinta de la última que sonó (null si no hay sonido).</summary>
        public static AudioClip Clip(string clave)
        {
            Cargar();
            if (string.IsNullOrEmpty(clave) || !banco.TryGetValue(clave, out var v) || v.Length == 0) return null;
            int i = UnityEngine.Random.Range(0, v.Length);
            if (v.Length > 1 && ultimaVariante.TryGetValue(clave, out var u) && u == i) i = (i + 1) % v.Length;
            ultimaVariante[clave] = i; return v[i];
        }

        /// <summary>Voces de personajes y criaturas van al canal de voces; los de la tienda e interfaz, al de interfaz.</summary>
        public static Canal CanalDe(string clave)
        {
            if (clave.StartsWith("UI_") || clave == "Compra" || clave == "Mejora" || clave == "Ceniza") return Canal.Interfaz;
            if (clave.StartsWith("Musica_")) return Canal.Musica;
            if (clave.StartsWith("Elfo_") || clave.StartsWith("Lobo_") || clave is "Necro_Gemido" or "Necro_Dolor" or "Necro_Ataque"
                or "Necro_Grito" or "Necro_Muerte" or "Sombra_Susurro" or "Sombra_Dolor" or "Sombra_Muerte" or "Sombra_Emerger") return Canal.Voces;
            return Canal.Efectos;
        }

        static void Preparar()
        {
            if (fuentes != null && fuentes[0]) return;
            var raiz = new GameObject("AudioCapilla"); UnityEngine.Object.DontDestroyOnLoad(raiz);
            fuentes = new AudioSource[28];
            for (int i = 0; i < fuentes.Length; i++)
            {
                var go = new GameObject("Voz" + i); go.transform.SetParent(raiz.transform);
                fuentes[i] = Configurar(go.AddComponent<AudioSource>(), 2f, 32f);
            }
            fuente2D = raiz.AddComponent<AudioSource>(); fuente2D.playOnAwake = false; fuente2D.spatialBlend = 0f;
        }

        static AudioSource Configurar(AudioSource f, float min, float max)
        {
            f.playOnAwake = false; f.spatialBlend = 1f; f.rolloffMode = AudioRolloffMode.Linear;
            f.minDistance = min; f.maxDistance = max; f.dopplerLevel = 0f; return f;
        }

        /// <summary>Un sonido en un punto del mundo. minimo evita que la misma clave se amontone (p. ej. diez golpes a la vez).</summary>
        public static AudioSource Sonar(string clave, Vector3 posicion, float volumen = 1f, float variacionTono = 0.06f, float minimo = 0.04f, float tono = 1f)
        {
            var clip = Clip(clave);
            if (!clip) return null;
            if (ultimoUso.TryGetValue(clave, out var t) && Time.unscaledTime - t < minimo) return null;
            ultimoUso[clave] = Time.unscaledTime;
            Preparar();
            AudioSource f = null;
            for (int k = 0; k < fuentes.Length && !f; k++) { var c = fuentes[(siguiente + k) % fuentes.Length]; if (!c.isPlaying) f = c; }
            f ??= fuentes[siguiente];
            siguiente = (siguiente + 1) % fuentes.Length;
            f.transform.position = posicion;
            f.clip = clip; f.volume = volumen * Volumen(CanalDe(clave));
            f.pitch = tono * (1f + UnityEngine.Random.Range(-variacionTono, variacionTono));
            f.Play(); return f;
        }

        /// <summary>Sonido sin posición (tienda, menú, recoger ceniza).</summary>
        public static void Interfaz(string clave, float volumen = 1f)
        {
            var clip = Clip(clave);
            if (!clip) return;
            Preparar(); fuente2D.pitch = 1f + UnityEngine.Random.Range(-0.03f, 0.03f);
            fuente2D.PlayOneShot(clip, volumen * Volumen(CanalDe(clave)));
        }

        /// <summary>Fuente propia de un objeto (la voz continua del Necrófago, por ejemplo).</summary>
        public static AudioSource Fuente(GameObject objeto)
        {
            var f = Configurar(objeto.AddComponent<AudioSource>(), 2f, 26f); f.volume = 0.8f * Volumen(Canal.Voces); return f;
        }

        /// <summary>Sonido en bucle pegado a un objeto (fuego del brasero) o sin posición (viento).</summary>
        public static AudioSource Bucle(string clave, Transform padre, float volumen, bool espacial)
        {
            var clip = Clip(clave);
            if (!clip) return null;
            var go = new GameObject("Bucle_" + clave); go.transform.SetParent(padre, false);
            var f = espacial ? Configurar(go.AddComponent<AudioSource>(), 1.5f, 18f) : go.AddComponent<AudioSource>();
            if (!espacial) f.spatialBlend = 0f;
            f.clip = clip; f.loop = true; f.volume = volumen * Volumen(CanalDe(clave));
            f.time = UnityEngine.Random.Range(0f, clip.length * 0.9f); f.Play();
            AlCambiarVolumen += () => { if (f) f.volume = volumen * Volumen(CanalDe(clave)); };
            return f;
        }

        /// <summary>Música del modo: adaptativa en las oleadas (ver Musica).</summary>
        public static void IniciarMusica(GameObject anfitrion)
        {
            if (!anfitrion.GetComponent<Musica>()) anfitrion.AddComponent<Musica>();
        }
    }
}
