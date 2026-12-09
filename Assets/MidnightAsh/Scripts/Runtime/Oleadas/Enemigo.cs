using System;
using System.Collections.Generic;
using UnityEngine;

namespace MidnightAsh
{
    /// <summary>Lo común a todo enemigo de oleada: recompensa en ceniza, aviso al morir y retirada del cadáver
    /// (se hunde en el suelo tras su animación de muerte).</summary>
    [RequireComponent(typeof(Combatiente))]
    public class Enemigo : MonoBehaviour
    {
        public static readonly List<Enemigo> Vivos = new();
        public static event Action<Enemigo> AlCaer;

        public int recompensa = 10;
        public float retirarTras = 3f, hundir = 1.2f;
        public bool esJefe;
        public Combatiente Combatiente { get; private set; }
        public Bolsa BolsaJugador { get; set; }
        /// <summary>Murió sin que lo matara el jugador (el Necrófago que revienta): no da ceniza.</summary>
        public bool SinRecompensa { get; set; }

        float muerteEn = -1f;

        void Awake() { Combatiente = GetComponent<Combatiente>(); Combatiente.AlMorir += AlMorir; }
        void OnEnable() => Vivos.Add(this);
        void OnDisable() => Vivos.Remove(this);

        void AlMorir(Combatiente c)
        {
            Vivos.Remove(this);
            muerteEn = Time.time;
            var cc = GetComponent<CharacterController>(); if (cc) cc.enabled = false;   // el cadáver no estorba
            if (!SinRecompensa) OrbeCeniza.Soltar(transform.position, recompensa, BolsaJugador);
            AlCaer?.Invoke(this);
        }

        void Update()
        {
            if (muerteEn < 0f) return;
            float t = Time.time - muerteEn - retirarTras;
            if (t > 0f) transform.position += Vector3.down * (hundir / 1.5f) * Time.deltaTime;
            if (t > 1.5f) Destroy(gameObject);
        }
    }
}
