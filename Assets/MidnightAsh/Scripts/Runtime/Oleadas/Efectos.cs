using UnityEngine;

namespace MidnightAsh
{
    public static class Efectos
    {
        public const string Ruta = "MidnightAsh/CatalogoEfectos";
        static CatalogoEfectos catalogo; static bool buscado;

        public static CatalogoEfectos Catalogo
        {
            get
            {
                if (!buscado) { catalogo = Resources.Load<CatalogoEfectos>(Ruta); buscado = true; }
                return catalogo;
            }
        }

        /// <summary>Crea el efecto si existe en el catálogo. vida &lt; 0 usa la del catálogo; 0 no lo destruye.</summary>
        public static GameObject Reproducir(string nombre, Vector3 posicion, Quaternion rotacion, Transform padre = null, float vida = -1f)
        {
            var e = Catalogo ? Catalogo.Get(nombre) : null;
            if (e == null || !e.prefab) return null;
            var go = UnityEngine.Object.Instantiate(e.prefab, posicion, rotacion, padre);
            float v = vida < 0f ? e.vida : vida;
            if (v > 0f) UnityEngine.Object.Destroy(go, v);
            foreach (var ch in go.GetComponentsInChildren<Charco>()) ch.vida = v;   // el charco se encoge antes de irse
            return go;
        }

        public static bool Existe(string nombre) => Catalogo && Catalogo.Get(nombre) != null;
    }
}
