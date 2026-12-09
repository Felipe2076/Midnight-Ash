using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.AI;
using static MidnightAsh.EditorTools.ConstructorEfectos;

namespace MidnightAsh.EditorTools
{
    /// <summary>Coloca en el mapa el puesto del herrero y los adornos (Prefabs/Mapa) sin estorbar el juego: cada pieza va sobre
    /// el suelo navegable, con el suelo bajo ella (rayo hacia abajo), sin pisar otra pieza ni las ruinas, y lejos de los caminos
    /// que los enemigos siguen hasta el elfo y de los puntos reservados (brasero, inicio, frente del puesto, entrada).
    /// Determinista: misma semilla, mismo mapa.</summary>
    internal sealed class PoblarMapa
    {
        readonly List<Vector3[]> caminos; readonly List<Vector3> reservados; readonly Transform padre; readonly System.Random rnd = new(20261209);
        public int Puestas { get; private set; }

        public PoblarMapa(Transform padre, List<Vector3[]> caminos, List<Vector3> reservados) { this.padre = padre; this.caminos = caminos; this.reservados = reservados; }

        static GameObject Prefab(string nombre) => AssetDatabase.LoadAssetAtPath<GameObject>($"{ConstructorProps.Carpeta}/{nombre}.prefab")
                                                    ?? throw new System.Exception($"Midnight Ash: falta el adorno {nombre} (Midnight Ash › Crear adornos del mapa)");

        static float DistSegmento(Vector3 p, Vector3 a, Vector3 b)
        {
            p.y = a.y = b.y = 0f; var ab = b - a; float t = Mathf.Clamp01(Vector3.Dot(p - a, ab) / Mathf.Max(ab.sqrMagnitude, 1e-6f));
            return Vector3.Distance(p, a + ab * t);
        }

        public bool CercaDeCaminos(Vector3 p, float holgura) =>
            caminos.Any(c => Enumerable.Range(1, c.Length - 1).Any(i => DistSegmento(p, c[i - 1], c[i]) < holgura));

        bool Reservado(Vector3 p, float holgura) => reservados.Any(r => Vector3.Distance(Plano(p), Plano(r)) < holgura);
        static Vector3 Plano(Vector3 v) { v.y = 0f; return v; }

        /// <summary>Altura del suelo bajo el punto (terreno o ruinas), ignorando los adornos ya puestos.</summary>
        bool Suelo(Vector3 p, out float y)
        {
            y = p.y;
            var golpes = Physics.RaycastAll(p + Vector3.up * 4f, Vector3.down, 9f, ~0, QueryTriggerInteraction.Ignore)
                                .Where(h => !h.collider.transform.IsChildOf(padre)).OrderBy(h => h.distance).ToArray();
            if (golpes.Length == 0) return false;
            y = golpes[0].point.y; return true;
        }

        /// <summary>El suelo bajo la huella es casi llano; devuelve la altura más baja (nada queda flotando).</summary>
        public bool Llano(Vector3 c, Quaternion giro, float ancho, float fondo, float tolerancia, out float y)
        {
            y = 0f; var alturas = new List<float>();
            foreach (var (dx, dz) in new[] { (0f, 0f), (-1f, -1f), (1f, -1f), (-1f, 1f), (1f, 1f) })
            {
                if (!Suelo(c + giro * new Vector3(dx * ancho, 0f, dz * fondo), out var h)) return false;
                alturas.Add(h);
            }
            y = alturas.Min(); return alturas.Max() - y <= tolerancia;
        }

        /// <summary>Nada (salvo el terreno) dentro de la caja de la pieza.</summary>
        public bool Ocupado(Vector3 base_, Quaternion giro, Bounds local)
        {
            Physics.SyncTransforms();
            var centro = base_ + giro * (local.center + Vector3.up * 0.12f);
            var mitad = local.extents - new Vector3(0f, 0.12f, 0f); mitad.y = Mathf.Max(mitad.y, 0.05f);
            return Physics.OverlapBox(centro, mitad, giro, ~0, QueryTriggerInteraction.Ignore).Any(c => !(c is TerrainCollider));
        }

        /// <summary>Caja de la malla de la pieza ("Modelo") respecto a su base, con la pieza sin girar.</summary>
        static Bounds Caja(GameObject prefab)
        {
            var ins = (GameObject)PrefabUtility.InstantiatePrefab(prefab);
            try { var b = ins.transform.Find("Modelo").GetComponent<MeshRenderer>().bounds; b.center -= ins.transform.position; return b; }
            finally { Object.DestroyImmediate(ins); }
        }

        /// <summary>Pone la pieza cerca de 'cerca' (busca en un radio) si encuentra sitio válido. 'mirarA' orienta su frente (+Z).</summary>
        public GameObject Poner(string nombre, Vector3 cerca, float radioBusqueda, float holguraCamino, Vector3? mirarA = null, float ladeo = 0f, bool reservar = false)
        {
            var prefab = Prefab(nombre); var caja = Caja(prefab);
            float radio = Mathf.Max(caja.extents.x, caja.extents.z);
            for (int intento = 0; intento < 40; intento++)
            {
                var off = intento == 0 ? Vector2.zero : Random2() * radioBusqueda;
                var c = cerca + new Vector3(off.x, 0f, off.y);
                if (!NavMesh.SamplePosition(c, out var hit, 1.2f, NavMesh.AllAreas)) continue;
                var p = hit.position;
                if (CercaDeCaminos(p, radio + holguraCamino) || Reservado(p, radio + 2f)) continue;
                var d = (mirarA ?? p + Vector3.forward) - p; d.y = 0f;
                var giro = Quaternion.LookRotation(d.sqrMagnitude > 1e-4f ? d : Vector3.forward) * Quaternion.Euler(0f, (float)(rnd.NextDouble() - 0.5) * 16f, 0f);
                if (!Llano(p, giro, caja.extents.x * 0.9f, caja.extents.z * 0.9f, 0.35f, out var y)) continue;
                p.y = y;
                if (Ocupado(p, giro, caja)) continue;
                if (ladeo > 0f) giro *= Quaternion.Euler((float)(rnd.NextDouble() - 0.5) * 2f * ladeo, 0f, (float)(rnd.NextDouble() - 0.5) * 2f * ladeo);
                var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab, padre);
                go.transform.SetPositionAndRotation(p, giro);
                if (reservar) reservados.Add(p);
                Puestas++;
                return go;
            }
            return null;
        }

        Vector2 Random2() { double a = rnd.NextDouble() * Mathf.PI * 2, r = System.Math.Sqrt(rnd.NextDouble()); return new Vector2((float)(System.Math.Cos(a) * r), (float)(System.Math.Sin(a) * r)); }

        // ------------------------------------------------------------- ambiente
        public static void Animas(Transform padre, Vector3 centro, float radio)
        {
            var brillo = AssetDatabase.LoadAssetAtPath<Material>(CarpetaMat + "/Aditiva_Brillo.mat");
            var go = new GameObject("Ánimas").transform; go.SetParent(padre); go.position = centro + Vector3.up * 1.1f;
            PS("Ánimas", brillo, go).Base(6f, 9f, 0.03f, 0.1f, 0.04f, 0.08f, new Color(0.6f, 0.85f, 1f, 0.9f), new Color(0.75f, 0.95f, 1f, 0.7f), -0.01f, 30, 1f, true)
                .Ritmo(2.2f).Forma(ParticleSystemShapeType.Box, 0f).Caja(new Vector3(radio * 2f, 1.2f, radio * 2f), Vector3.zero).Ruido(0.35f, 0.3f)
                .ColorVida(Grad((Color.white, 0f, 0f), (Color.white, 1f, 0.2f), (Color.white, 1f, 0.8f), (Color.white, 0f, 1f)));
        }

        public static void Niebla(Transform padre, Vector3 centro, float ancho)
        {
            var humo = AssetDatabase.LoadAssetAtPath<Material>(CarpetaMat + "/Alfa_Humo.mat");
            var go = new GameObject("Niebla baja").transform; go.SetParent(padre); go.position = centro + Vector3.up * 0.25f;
            PS("Niebla baja", humo, go).Base(10f, 14f, 0.03f, 0.1f, 2.8f, 4.5f, new Color(0.55f, 0.57f, 0.62f, 0.14f), new Color(0.45f, 0.47f, 0.52f, 0.1f), 0f, 40, 1f, true)
                .Ritmo(1.6f).Forma(ParticleSystemShapeType.Box, 0f).Caja(new Vector3(ancho, 0.3f, ancho), Vector3.zero).Ruido(0.15f, 0.2f)
                .ColorVida(Grad((Color.white, 0f, 0f), (Color.white, 1f, 0.3f), (Color.white, 1f, 0.7f), (Color.white, 0f, 1f)));
        }
    }
}
