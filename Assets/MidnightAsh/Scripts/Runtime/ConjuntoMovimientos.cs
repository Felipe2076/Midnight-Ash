using System;
using System.Collections.Generic;
using UnityEngine;

namespace MidnightAsh
{
    public enum TipoMovimiento { Locomocion, Ataque, Esquiva, Parry, Proyectil, Escudo, Curacion, Reaccion }

    /// <summary>Un clip con sus ventanas en fotogramas de Blender (30 fps, el 1 es el inicio del clip).</summary>
    [Serializable]
    public class Movimiento
    {
        public string nombre;
        public AnimationClip clip;
        public TipoMovimiento tipo;
        public bool bucle;
        [Tooltip("Velocidad de reproducción (1 = la del clip).")] public float velocidad = 1f;
        public float costeResistencia;
        [Header("Golpe")] public float danio;
        public float danioPostura;
        public int activoDesde, activoHasta;          // ventana de golpe (o de lanzamiento del proyectil)
        [Tooltip("Segunda ventana de golpe (zarpazo doble): quien ya recibió el primero puede recibir este.")]
        public int activo2Desde, activo2Hasta;
        public string hueso = "Hand.R";
        public float radio = 0.45f, alcance = 0.3f;     // esfera en el hueso, adelantada 'alcance' metros
        [Header("Defensa")] public int invulnerableDesde, invulnerableHasta;
        public int parryDesde, parryHasta;
        [Header("Desplazamiento (lo aplica el controlador, los clips van en el sitio)")]
        public Vector3 desplazamiento;                  // metros en espacio local del personaje
        public int desplazamientoDesde, desplazamientoHasta;
        [Tooltip("Desde este fotograma la acción puede cancelarse en otra.")] public int cancelableDesde;

        public float Duracion => clip ? clip.length / Mathf.Max(velocidad, 0.01f) : 0f;
        public static float Tiempo(int fotograma) => (fotograma - 1) / 30f;
        public bool EnVentana(float t, int desde, int hasta) => hasta > 0 && t >= Tiempo(desde) && t <= Tiempo(hasta);
    }

    [CreateAssetMenu(menuName = "Midnight Ash/Conjunto de movimientos")]
    public class ConjuntoMovimientos : ScriptableObject
    {
        public List<Movimiento> movimientos = new();
        Dictionary<string, Movimiento> indice;

        public Movimiento Get(string nombre)
        {
            if (indice == null || indice.Count != movimientos.Count)
            {
                indice = new Dictionary<string, Movimiento>();
                foreach (var m in movimientos) indice[m.nombre] = m;
            }
            return indice.TryGetValue(nombre, out var mov) ? mov : null;
        }
    }
}
