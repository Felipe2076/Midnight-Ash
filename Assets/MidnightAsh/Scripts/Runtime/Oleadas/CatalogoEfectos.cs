using System;
using System.Collections.Generic;
using UnityEngine;

namespace MidnightAsh
{
    /// <summary>Catálogo de efectos por nombre (partículas, destellos). Vive en Resources para que cualquier script lo use.</summary>
    [CreateAssetMenu(menuName = "Midnight Ash/Catálogo de efectos")]
    public class CatalogoEfectos : ScriptableObject
    {
        [Serializable] public class Entrada { public string nombre; public GameObject prefab; [Tooltip("Segundos hasta destruirlo (0 = lo gestiona él).")] public float vida = 3f; }
        public List<Entrada> efectos = new();
        Dictionary<string, Entrada> indice;

        public Entrada Get(string nombre)
        {
            if (indice == null || indice.Count != efectos.Count)
            {
                indice = new Dictionary<string, Entrada>();
                foreach (var e in efectos) if (e != null && !string.IsNullOrEmpty(e.nombre)) indice[e.nombre] = e;
            }
            return indice.TryGetValue(nombre, out var r) ? r : null;
        }
    }
}
