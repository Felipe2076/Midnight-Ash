using System;
using UnityEngine;

namespace MidnightAsh
{
    public enum TipoArma { Empunada, Magica }
    public enum EfectoArma { Ninguno, Siega, Quemadura, Explosion, Luz }

    /// <summary>Un nivel de mejora de un arma. Las empuñadas usan daño, alcance, radio y postura; las mágicas,
    /// el daño del Conjuro, la explosión, la Barrera y la Canalización.</summary>
    [Serializable]
    public class NivelArma
    {
        [Tooltip("Ceniza para subir a este nivel (el nivel 1 cuesta lo que el arma).")] public int coste;
        public float multDanio = 1f;
        public float alcanceExtra, radioExtra;
        public float multPostura = 1f;
        [Header("Efecto")]
        [Tooltip("Quemadura: daño por segundo · Explosión: radio en metros.")] public float potencia;
        [Tooltip("Quemadura: segundos que arde.")] public float duracion;
        [Header("Mágicas")] public float multCosteEscudo = 1f;
        public float multCuracion = 1f;
    }

    /// <summary>Arma de la tienda: se compra con ceniza y se mejora hasta su último nivel.</summary>
    [CreateAssetMenu(menuName = "Midnight Ash/Arma")]
    public class Arma : ScriptableObject
    {
        public string nombre = "Arma";
        [TextArea] public string descripcion;
        public TipoArma tipo;
        public EfectoArma efecto;
        [Tooltip("Modelo que se coloca en el hueso (opcional).")] public GameObject modelo;
        [Tooltip("Hueso donde va: Hand.R para las empuñadas, Hand.L para las mágicas.")] public string hueso = "Hand.R";
        public Vector3 posicion, rotacion;
        [Tooltip("Color del brillo del arma y de sus efectos.")] public Color color = new(1f, 0.6f, 0.25f);
        public NivelArma[] niveles = { new() };

        public int Precio => niveles.Length > 0 ? niveles[0].coste : 0;
        public int NivelMax => niveles.Length;
        public NivelArma Nivel(int n) => niveles[Mathf.Clamp(n, 1, niveles.Length) - 1];
    }
}
