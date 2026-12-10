using System;
using UnityEngine;

namespace MidnightAsh
{
    /// <summary>La ceniza del jugador: la sueltan los enemigos y se gasta en la tienda del brasero.</summary>
    public class Bolsa : MonoBehaviour
    {
        [SerializeField] int ceniza;
        public int Ceniza => ceniza;
        public int Total { get; private set; }   // lo ganado en la partida (para la puntuación)
        public event Action<int> AlCambiar;

        public void Ganar(int cantidad)
        {
            if (cantidad <= 0) return;
            ceniza += cantidad; Total += cantidad;
            AlCambiar?.Invoke(ceniza);
        }

        /// <summary>Al cargar una partida guardada.</summary>
        public void Fijar(int cantidad, int total) { ceniza = Mathf.Max(0, cantidad); Total = Mathf.Max(0, total); AlCambiar?.Invoke(ceniza); }

        public bool Gastar(int cantidad)
        {
            if (cantidad < 0 || cantidad > ceniza) return false;
            ceniza -= cantidad;
            AlCambiar?.Invoke(ceniza);
            return true;
        }
    }
}
