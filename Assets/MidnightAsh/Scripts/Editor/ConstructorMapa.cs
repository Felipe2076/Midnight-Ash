using System.Collections.Generic;
using System.Linq;
using Unity.AI.Navigation;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.AI;

namespace MidnightAsh.EditorTools
{
    /// <summary>Monta el modo de oleadas sobre el escenario gótico de Yorkaz. Su escena (Assets/Scenes/SampleScene.unity) no se
    /// toca: se abre, se guarda una copia en Escenas/Oleadas_Mapa.unity y sobre la copia se hornea el NavMesh y se añaden el
    /// brasero con la tienda delante del altar, el elfo, los puntos de aparición (elegidos sobre el NavMesh y con camino hasta
    /// el brasero), los charcos de las Sombras y la entrada del jefe. Su cámara se reutiliza con su postprocesado.
    /// Si Yorkaz cambia el mapa, basta con volver a ejecutarlo. Menú Midnight Ash › Crear oleadas en el mapa.</summary>
    public static class ConstructorMapa
    {
        public const string Mapa = "Assets/Scenes/SampleScene.unity";
        public const string Escena = "Assets/MidnightAsh/Escenas/Oleadas_Mapa.unity";

        [MenuItem("Midnight Ash/Crear oleadas en el mapa")]
        public static void Construir() { var p = ConstructorOleadas.Preparar(); ConstructorProps.Construir(); Montar(p); }

        /// <summary>Todas las escenas: la sala de prueba del guardián, la capilla de oleadas (la usan las pruebas) y el mapa (la del juego).</summary>
        public static void ConstruirTodo()
        {
            ConstructorSala.Construir();
            var p = ConstructorOleadas.Preparar();
            ConstructorOleadas.Construir(p);
            ConstructorProps.Construir();   // el puesto y los adornos (usan las armas y los efectos recién creados)
            Montar(p);
        }

        static Vector3 Centro(GameObject go)
        {
            var rs = go.GetComponentsInChildren<Renderer>();
            if (rs.Length == 0) return go.transform.position;
            var b = rs[0].bounds; foreach (var r in rs) b.Encapsulate(r.bounds);
            return b.center;
        }

        static GameObject Buscar(string prefijo) =>
            Object.FindObjectsByType<Transform>(FindObjectsInactive.Exclude).Select(t => t.gameObject).FirstOrDefault(g => g.name.StartsWith(prefijo))
            ?? throw new System.Exception($"Midnight Ash: el mapa no tiene '{prefijo}'");

        static bool Navegable(Vector3 p, float radio, out Vector3 punto)
        {
            punto = p;
            if (!NavMesh.SamplePosition(p, out var hit, radio, NavMesh.AllAreas)) return false;
            punto = hit.position; return true;
        }

        /// <summary>Hay camino completo y razonable (no un rodeo enorme) entre los dos puntos.</summary>
        static bool Conectado(Vector3 a, Vector3 b)
        {
            var camino = new NavMeshPath();
            if (!NavMesh.CalculatePath(a, b, NavMesh.AllAreas, camino) || camino.status != NavMeshPathStatus.PathComplete) return false;
            float largo = 0f; for (int i = 1; i < camino.corners.Length; i++) largo += Vector3.Distance(camino.corners[i - 1], camino.corners[i]);
            return largo < Vector3.Distance(a, b) * 2.5f + 4f;
        }

        /// <summary>Un punto por sector alrededor del centro, el más lejano dentro del anillo que esté en el NavMesh y con camino
        /// hasta 'evitar' (el inicio del elfo; el brasero recorta su propio hueco en el NavMesh y no sirve de destino).</summary>
        static List<Vector3> Anillo(Vector3 centro, int sectores, float rMin, float rMax, float lejosDe, Vector3 evitar)
        {
            var puntos = new List<Vector3>();
            for (int s = 0; s < sectores; s++)
            {
                Vector3? mejor = null;
                for (float r = rMax; r >= rMin && mejor == null; r -= 1.5f)
                    for (int k = 0; k < 5 && mejor == null; k++)
                    {
                        float a = (s + (k + 0.5f) / 5f) * 360f / sectores * Mathf.Deg2Rad;
                        var q = centro + new Vector3(Mathf.Sin(a), 0f, Mathf.Cos(a)) * r;
                        if (Navegable(q, 2f, out var p) && Mathf.Abs(p.y - centro.y) < 3f && Vector3.Distance(p, evitar) > lejosDe && Conectado(p, evitar)
                            && puntos.All(o => Vector3.Distance(o, p) > 4f)) mejor = p;
                    }
                if (mejor is { } m) puntos.Add(m);
            }
            return puntos;
        }

        /// <summary>El puesto del herrero a un lado del inicio (unos 8 m), en suelo llano y libre, mirando al elfo y fuera de los caminos.</summary>
        static GameObject ColocarPuesto(PoblarMapa pm, Vector3 inicio, Vector3 haciaEntrada)
        {
            var lateral = Vector3.Cross(Vector3.up, haciaEntrada).normalized;
            foreach (float d in new[] { 8f, 7f, 9.5f, 6f, 11f })
                foreach (float a in new[] { 0f, 180f, 25f, 155f, -25f, 205f, 50f, 130f, -50f, 230f })
                {
                    var go = pm.Poner("Puesto_Herrero", inicio + Quaternion.Euler(0f, a, 0f) * lateral * d, 0.8f, 1.6f, mirarA: inicio, reservar: true);
                    if (!go) continue;
                    var f = go.transform.Find("Ancla_Frente").position;
                    if (Navegable(f, 1.2f, out var fp) && Conectado(fp, inicio)) return go;
                    Object.DestroyImmediate(go);
                }
            return null;
        }

        /// <summary>Adornos con sentido: candelabros alrededor del altar, braseros de pie flanqueando el camino de la entrada,
        /// estandartes en la puerta, tres cementerios pequeños (lápidas, cruz, sarcófago, verja, huesos y ánimas) y niebla baja.</summary>
        static void Decorar(PoblarMapa pm, Transform padre, Vector3 brasero, Vector3 inicio, Vector3 haciaEntrada, Vector3 entrada, List<Vector3> apariciones)
        {
            var lateral = Vector3.Cross(Vector3.up, haciaEntrada).normalized;
            foreach (var a in new[] { 70f, 110f, 150f, 210f, 250f, 290f })
                pm.Poner("Candelabro", brasero + Quaternion.Euler(0f, a, 0f) * haciaEntrada * 5f, 0.9f, 0.6f, mirarA: brasero);
            foreach (var t in new[] { 0.3f, 0.65f })
                foreach (var lado in new[] { -1f, 1f })
                    pm.Poner("Brasero_Pie", Vector3.Lerp(entrada, inicio, t) + lateral * lado * 2.8f, 1.2f, 0.9f);
            var haciaDentro = Vector3.Lerp(entrada, inicio, 0.3f);
            foreach (var lado in new[] { -1f, 1f }) pm.Poner("Estandarte", entrada + lateral * lado * 2.4f + (inicio - entrada).normalized * 1.2f, 1.2f, 0.8f, mirarA: haciaDentro);
            var grupos = new List<Vector3>();
            for (int k = 0; k < 48 && grupos.Count < 3; k++)
            {
                var c = brasero + Quaternion.Euler(0f, k * 15f + 7f, 0f) * haciaEntrada * (13f + (k % 3) * 2.5f);
                if (!Navegable(c, 2f, out var h)) continue;
                if (grupos.Any(g => Vector3.Distance(g, h) < 9f) || apariciones.Any(q => Vector3.Distance(q, h) < 3.5f) || pm.CercaDeCaminos(h, 3f)) continue;
                grupos.Add(h);
            }
            for (int g = 0; g < grupos.Count; g++)
            {
                var c = grupos[g];
                for (int i = 0; i < 4; i++) pm.Poner(i == 1 ? "Cruz_Piedra" : "Lapida", c, 2.6f, 0.8f, mirarA: brasero, ladeo: 6f);
                if (g == 0) pm.Poner("Sarcofago", c, 2.2f, 1f, mirarA: brasero);
                var fuera = c - brasero; fuera.y = 0f;
                pm.Poner("Verja", c + fuera.normalized * 2.8f, 1.5f, 0.8f, mirarA: brasero);
                pm.Poner("Huesos", c, 2.5f, -10f);
                PoblarMapa.Animas(padre, c, 3.5f);
            }
            foreach (var q in apariciones.Take(5)) pm.Poner("Huesos", q, 2.5f, -10f);   // decorado sin colisión: puede quedar en el camino
            for (int i = 0; i < 6; i++)
                pm.Poner(i % 2 == 0 ? "Barril" : "Caja", brasero + Quaternion.Euler(0f, 30f + 60f * i, 0f) * haciaEntrada * 16f, 4f, 0.9f);
            PoblarMapa.Niebla(padre, brasero + haciaEntrada * 9f, 26f);
            PoblarMapa.Niebla(padre, brasero - haciaEntrada * 2f + lateral * 12f, 18f);
            PoblarMapa.Niebla(padre, brasero - haciaEntrada * 2f - lateral * 12f, 18f);
        }

        static void Montar(ConstructorOleadas.Partida p)
        {
            if (!System.IO.File.Exists(Mapa)) throw new System.Exception($"Midnight Ash: falta el mapa {Mapa}");
            var escena = EditorSceneManager.OpenScene(Mapa, OpenSceneMode.Single);
            System.IO.Directory.CreateDirectory(System.IO.Path.GetDirectoryName(Escena));
            EditorSceneManager.SaveScene(escena, Escena);   // desde aquí todo va a la copia: el mapa de Yorkaz queda igual

            // navegación sobre el terreno y las ruinas (todas las piezas traen su colisión)
            var nav = new GameObject("Navegación").AddComponent<NavMeshSurface>();
            ConstructorOleadas.Hornear(nav, Escena);

            // el brasero delante del altar, mirando a la entrada; el elfo entre el brasero y la entrada
            var altar = Centro(Buscar("Altar"));
            var entrada = (GameObject.Find(" luz entrada") ?? Buscar("structure")).transform.position;
            var haciaEntrada = entrada - altar; haciaEntrada.y = 0f; haciaEntrada.Normalize();
            if (!Navegable(altar + haciaEntrada * 4f, 4f, out var posBrasero)) throw new System.Exception("Midnight Ash: no hay suelo navegable delante del altar");
            var brasero = ConstructorSala.CrearBrasero(posBrasero);
            ConstructorOleadas.EncenderBrasero(brasero);
            var obstaculo = brasero.gameObject.AddComponent<NavMeshObstacle>();   // los enemigos rodean el brasero
            obstaculo.carving = true; obstaculo.shape = NavMeshObstacleShape.Capsule; obstaculo.radius = 0.55f; obstaculo.height = 1.2f; obstaculo.center = Vector3.up * 0.6f;
            if (!Navegable(posBrasero + haciaEntrada * 3.5f, 3f, out var inicio)) inicio = posBrasero + haciaEntrada * 3.5f;

            // caminos que los enemigos seguirán hasta el elfo (desde cada aparición posible y desde la entrada): ningún adorno los pisa
            var caminos = new List<Vector3[]>();
            void Camino(Vector3 desde) { var c = new NavMeshPath(); if (NavMesh.CalculatePath(desde, inicio, NavMesh.AllAreas, c) && c.status == NavMeshPathStatus.PathComplete) caminos.Add(c.corners); }
            var provisionales = Anillo(posBrasero, 12, 11f, 25f, 8f, inicio);
            foreach (var q in provisionales) Camino(q);
            Camino(posBrasero);   // del elfo al brasero, también despejado
            if (!Navegable(entrada, 4f, out var posEntrada)) posEntrada = provisionales.OrderByDescending(q => Vector3.Distance(q, posBrasero)).First();
            Camino(posEntrada);
            var adornos = new GameObject("Adornos").transform;
            var poblar = new PoblarMapa(adornos, caminos, new List<Vector3> { posBrasero, inicio, posEntrada });
            var puesto = ColocarPuesto(poblar, inicio, haciaEntrada) ?? throw new System.Exception("Midnight Ash: no hay sitio llano y libre para el puesto del herrero");
            var frente = puesto.transform.Find("Ancla_Frente");
            Camino(frente.position);
            Decorar(poblar, adornos, posBrasero, inicio, haciaEntrada, posEntrada, provisionales);
            ConstructorOleadas.Hornear(nav, Escena);   // navegación definitiva: los adornos ya son obstáculos
            if (!Navegable(frente.position, 1.5f, out var posFrente) || !Conectado(posFrente, inicio)) throw new System.Exception("Midnight Ash: el puesto del herrero quedó sin camino desde el inicio");

            // apariciones: alrededor del brasero, lejos del elfo y con camino hasta él; charcos más cerca; el jefe por la entrada
            var apariciones = new GameObject("Puntos de aparición").transform;
            var puntos = Anillo(posBrasero, 8, 12f, 24f, 9f, inicio);
            if (puntos.Count < 6) throw new System.Exception($"Midnight Ash: solo {puntos.Count} puntos de aparición navegables en el mapa");
            for (int i = 0; i < puntos.Count; i++) ConstructorOleadas.Punto($"Aparición {i + 1}", puntos[i], TipoAparicion.Cualquiera, apariciones, posBrasero);
            var charcos = Anillo(posBrasero, 5, 6f, 11f, 4f, inicio);
            for (int i = 0; i < charcos.Count; i++) ConstructorOleadas.Punto($"Charco {i + 1}", charcos[i], TipoAparicion.Charco, apariciones, posBrasero);
            if (!Navegable(entrada, 4f, out var posJefe) || !Conectado(posJefe, inicio)) posJefe = puntos.OrderByDescending(q => Vector3.Distance(q, posBrasero)).First();
            ConstructorOleadas.Punto("Jefe", posJefe, TipoAparicion.Jefe, apariciones, posBrasero);

            var camara = Object.FindObjectsByType<Camera>(FindObjectsInactive.Exclude).FirstOrDefault(c => c.CompareTag("MainCamera"));
            var mira = posBrasero - inicio; mira.y = 0f;
            var modo = ConstructorOleadas.MontarJuego(p, brasero, inicio, Quaternion.LookRotation(mira).eulerAngles.y, camara);
            modo.puestoTienda = frente;
            modo.tienda.titulo = "Puesto del herrero"; modo.tienda.enfoque = puesto.transform.Find("Ancla_Camara");
            ConstructorOleadas.Guardar(Escena, 0);
            Debug.Log($"Midnight Ash: oleadas en el mapa en {Escena} · brasero {posBrasero} · puesto {puesto.transform.position} · {poblar.Puestas} adornos · {puntos.Count} apariciones · {charcos.Count} charcos · jefe {posJefe}");
        }
    }
}
