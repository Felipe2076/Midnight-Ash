using System.Collections.Generic;
using UnityEngine;

namespace MidnightAsh
{
    /// <summary>El arma mágica orbita alrededor del personaje a la altura del pecho. El cuerpo, la ropa y el arma empuñada se
    /// aproximan con cápsulas sobre los huesos; si algo se cruza en su camino (un brazo que ataca, la espada, la capa en una
    /// voltereta), el orbe se aparta. Si al apartarse de una cápsula queda dentro de otra (brazos y espada juntos delante del
    /// pecho), busca el punto libre más cercano alrededor del personaje: nunca los atraviesa.</summary>
    [DefaultExecutionOrder(100)]   // después de ReproductorAnimacion (que pone la pose en su LateUpdate): mide los huesos de este fotograma
    public class Orbitar : MonoBehaviour
    {
        public float radio = 0.7f, altura = 1.25f, velocidad = 75f, vaiven = 0.05f, radioPropio = 0.06f, holgura = 0.035f;

        Combatiente dueno; Arsenal arsenal; float angulo; Vector3 pos, vel; bool listo;
        readonly List<(Transform a, Transform b, float r)> huesos = new();
        readonly List<(Vector3 a, Vector3 b, float r)> segs = new();   // cápsulas en mundo de este fotograma
        Transform cabeza;

        // radio de la cápsula que sale de cada hueso hacia sus hijos (holgado: mangas acampanadas, abrigo, pelo)
        static readonly (string prefijo, float r)[] Radios =
        {
            ("Hips", 0.2f), ("Spine", 0.2f), ("Chest", 0.19f), ("Neck", 0.08f), ("Head", 0.11f), ("Shoulder", 0.09f),
            ("UpperArm", 0.09f), ("GiroBrazo", 0.09f), ("Forearm", 0.11f), ("GiroAntebrazo", 0.11f), ("Hand", 0.06f),
            ("Index", 0.022f), ("Middle", 0.022f), ("Ring", 0.022f), ("Little", 0.022f), ("Thumb", 0.025f),
            ("Thigh", 0.15f), ("Shin", 0.11f), ("Foot", 0.08f), ("Toe", 0.06f), ("Faldon", 0.07f), ("Pelo", 0.05f), ("Oreja", 0.04f), ("Mandibula", 0.06f),
        };

        static float RadioDe(string n) { foreach (var (p, r) in Radios) if (n.StartsWith(p)) return r; return -1f; }

        public void Iniciar(Combatiente c)
        {
            dueno = c; arsenal = c.GetComponent<Arsenal>(); huesos.Clear();
            var lista = new List<Transform>();
            foreach (var t in c.Hueso("Hips").GetComponentsInChildren<Transform>()) if (RadioDe(t.name) > 0f) lista.Add(t);
            var conjunto = new HashSet<Transform>(lista);
            foreach (var t in lista)
            {
                bool hoja = true;
                foreach (Transform h in t) if (conjunto.Contains(h)) { huesos.Add((t, h, RadioDe(t.name))); hoja = false; }
                if (hoja) huesos.Add((t, null, RadioDe(t.name) * 1.6f));   // punta de cadena: esfera algo mayor (cubre el último tramo)
            }
            cabeza = c.Hueso("Head");
            angulo = Random.Range(0f, 360f); listo = false;
        }

        void Recoger()
        {
            segs.Clear();
            foreach (var (a, b, r) in huesos) segs.Add((a.position, b ? b.position : a.position, r));
            if (cabeza) segs.Add((cabeza.position, cabeza.position + dueno.transform.up * 0.2f, 0.15f));
            var arma = arsenal ? arsenal.ModeloEmpunada : null;
            if (arma && arma.TryGetComponent<MeshFilter>(out var mf) && mf.sharedMesh)
            {
                var bb = mf.sharedMesh.bounds; var m = arma.localToWorldMatrix;
                segs.Add((m.MultiplyPoint3x4(new Vector3(0f, bb.min.y, 0f)), m.MultiplyPoint3x4(new Vector3(0f, bb.max.y, 0f)),
                          Mathf.Max(bb.extents.x, bb.extents.z) * arma.lossyScale.x));
            }
        }

        static Vector3 MasCercano(Vector3 p, Vector3 a, Vector3 b)
        {
            var ab = b - a; float t = Mathf.Clamp01(Vector3.Dot(p - a, ab) / Mathf.Max(ab.sqrMagnitude, 1e-8f));
            return a + ab * t;
        }

        bool Choca(Vector3 p)
        {
            foreach (var (a, b, r) in segs)
            {
                float need = r + radioPropio + holgura - 1e-4f;
                if ((p - MasCercano(p, a, b)).sqrMagnitude < need * need) return true;
            }
            return false;
        }

        Vector3 Apartar(Vector3 p, Vector3 sinDireccion)
        {
            for (int it = 0; it < 6; it++)
            {
                bool movido = false;
                foreach (var (a, b, r) in segs)
                {
                    var q = MasCercano(p, a, b); var d = p - q; float need = r + radioPropio + holgura;
                    if (d.sqrMagnitude >= need * need) continue;
                    p = q + (d.sqrMagnitude > 1e-8f ? d.normalized : sinDireccion) * need; movido = true;
                }
                if (!movido) break;
            }
            float suelo = dueno.transform.position.y + radioPropio + 0.05f;
            if (p.y < suelo) p.y = suelo;
            return Choca(p) ? Libre(p) : p;
        }

        /// <summary>El punto libre más cercano en una malla de anillos alrededor del personaje (fuera de su alcance hay sitio).</summary>
        Vector3 Libre(Vector3 p)
        {
            var c = dueno.transform.position; var mejor = p; float mejorD = float.MaxValue;
            for (float r = 0.55f; r <= 2.05f; r += 0.15f)
                for (float h = 0.8f; h <= 2.2f; h += 0.15f)
                    for (int k = 0; k < 24; k++)
                    {
                        float a = k * 15f * Mathf.Deg2Rad;
                        var q = c + new Vector3(Mathf.Sin(a) * r, h, Mathf.Cos(a) * r);
                        float d = (q - p).sqrMagnitude;
                        if (d < mejorD && !Choca(q)) { mejor = q; mejorD = d; }
                    }
            return mejor;
        }

        void LateUpdate()
        {
            if (!dueno) return;
            Recoger();
            angulo += velocidad * Time.deltaTime;
            var centro = dueno.transform.position + Vector3.up * (altura + vaiven * Mathf.Sin(Time.time * 2.3f));
            var radial = Quaternion.Euler(0f, angulo, 0f) * Vector3.forward;
            var objetivo = Apartar(centro + radial * radio, radial);
            pos = listo ? Vector3.SmoothDamp(pos, objetivo, ref vel, 0.06f) : objetivo; listo = true;
            transform.position = Apartar(pos, radial);   // el suavizado nunca lo deja dentro de nada
        }
    }
}
