using System.Linq;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;
using static MidnightAsh.EditorTools.ConstructorEfectos;

namespace MidnightAsh.EditorTools
{
    /// <summary>Prefabs del puesto del herrero y de los adornos del mapa a partir de Mapa/Props.fbx (Art/Blender/V5/Mapa/props.py).
    /// Cada prefab: raíz sin escala → "Modelo" (malla, materiales URP y colisión) + las anclas del FBX con sus efectos en metros.
    /// En el puesto, las cinco armas de la tienda cuelgan del estante. Menú Midnight Ash › Crear adornos del mapa.</summary>
    public static class ConstructorProps
    {
        public const string Fbx = "Assets/MidnightAsh/Mapa/Props.fbx";
        public const string Carpeta = ConstructorOleadas.Prefabs + "/Mapa";
        const string CarpetaMat = "Assets/MidnightAsh/Mapa/Materiales";

        static Material Mat(string nombre)
        {
            nombre = nombre.Split('.')[0];
            var m = MaterialesURP.Obtener($"{CarpetaMat}/{nombre}.mat", nombre);
            switch (nombre)
            {
                case "Madera": MaterialesURP.Superficie(m, new Color(0.42f, 0.29f, 0.18f), 0f, 0.25f); break;
                case "Madera_Oscura": MaterialesURP.Superficie(m, new Color(0.22f, 0.14f, 0.09f), 0f, 0.2f); break;
                case "Tela_Roja": MaterialesURP.Superficie(m, new Color(0.42f, 0.07f, 0.07f), 0f, 0.15f); break;
                case "Tela_Oro": MaterialesURP.Superficie(m, new Color(0.72f, 0.55f, 0.2f), 0.4f, 0.45f); break;
                case "Hierro_Forjado": MaterialesURP.Superficie(m, new Color(0.15f, 0.15f, 0.16f), 0.8f, 0.45f); break;
                case "Piedra_Musgo": MaterialesURP.Superficie(m, new Color(0.36f, 0.38f, 0.33f), 0f, 0.1f); break;
                case "Piedra_Oscura": MaterialesURP.Superficie(m, new Color(0.24f, 0.24f, 0.25f), 0f, 0.12f); break;
                case "Hueso_Viejo": MaterialesURP.Superficie(m, new Color(0.78f, 0.74f, 0.62f), 0f, 0.3f); break;
                case "Cera": MaterialesURP.Superficie(m, new Color(0.9f, 0.85f, 0.7f), 0f, 0.4f); break;
                case "Sombra_Hueca": MaterialesURP.Superficie(m, new Color(0.02f, 0.02f, 0.02f), 0f, 0f); break;
                case "Llama": MaterialesURP.Superficie(m, new Color(1f, 0.65f, 0.25f)); MaterialesURP.Emision(m, new Color(1f, 0.55f, 0.18f) * 3f); break;
                case "Brasa_Fragua": MaterialesURP.Superficie(m, new Color(1f, 0.3f, 0.05f)); MaterialesURP.Emision(m, new Color(1f, 0.28f, 0.04f) * 2.5f); break;
                case "Vidrio_Farol": MaterialesURP.Superficie(m, new Color(0.95f, 0.85f, 0.6f, 0.3f), 0f, 0.8f); MaterialesURP.Transparente(m); break;
                default: throw new System.Exception($"Midnight Ash: material de adorno desconocido {nombre}");
            }
            if (nombre != "Llama" && nombre != "Brasa_Fragua") MaterialesURP.Emision(m, null);
            return m;
        }

        [MenuItem("Midnight Ash/Crear adornos del mapa")]
        public static void Construir()
        {
            var fbx = AssetDatabase.LoadAssetAtPath<GameObject>(Fbx);
            if (!fbx) throw new System.Exception($"Midnight Ash: falta {Fbx} (se exporta con Art/Blender/V5/Mapa/props.py)");
            System.IO.Directory.CreateDirectory(Carpeta);
            var copia = Object.Instantiate(fbx);   // en el origen: las anclas salen en metros, ya convertidas
            try
            {
                foreach (var t in copia.GetComponentsInChildren<MeshFilter>().Select(f => f.transform).ToList())
                {
                    var raiz = new GameObject(t.name);
                    var modelo = new GameObject("Modelo").transform; modelo.SetParent(raiz.transform, false);
                    modelo.SetLocalPositionAndRotation(t.position, t.rotation); modelo.localScale = t.lossyScale;
                    var malla = t.GetComponent<MeshFilter>().sharedMesh;
                    modelo.gameObject.AddComponent<MeshFilter>().sharedMesh = malla;
                    modelo.gameObject.AddComponent<MeshRenderer>().sharedMaterials = t.GetComponent<MeshRenderer>().sharedMaterials.Select(m => Mat(m.name)).ToArray();
                    if (t.name != "Huesos") modelo.gameObject.AddComponent<MeshCollider>().sharedMesh = malla;   // los huesos son decorado: no estorban al andar
                    foreach (Transform s in t)
                    {
                        var a = new GameObject(s.name).transform; a.SetParent(raiz.transform, false);
                        a.SetLocalPositionAndRotation(s.position - t.position, s.rotation);
                    }
                    raiz.isStatic = false;
                    Efectos(raiz.transform);
                    PrefabUtility.SaveAsPrefabAsset(raiz, $"{Carpeta}/{raiz.name}.prefab");
                    Object.DestroyImmediate(raiz);
                }
            }
            finally { Object.DestroyImmediate(copia); }
            AssetDatabase.SaveAssets();
            Debug.Log("Midnight Ash: adornos del mapa en " + Carpeta);
        }

        static Transform Ancla(Transform raiz, string nombre) => raiz.Find(nombre) ?? throw new System.Exception($"Midnight Ash: {raiz.name} no tiene {nombre}");

        static void Efectos(Transform raiz)
        {
            var brillo = AssetDatabase.LoadAssetAtPath<Material>(CarpetaMat0 + "/Aditiva_Brillo.mat");
            var destello = AssetDatabase.LoadAssetAtPath<Material>(CarpetaMat0 + "/Aditiva_Destello.mat");
            var humo = AssetDatabase.LoadAssetAtPath<Material>(CarpetaMat0 + "/Alfa_Humo.mat");
            var fuego = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/MidnightAsh/Efectos/Prefabs/FuegoBrasero.prefab");
            switch (raiz.name)
            {
                case "Puesto_Herrero":
                    Luz("Luz", new Color(1f, 0.7f, 0.35f), 1.2f, 5f, Vector3.zero, parpadeo: true, padre: Ancla(raiz, "Ancla_Farol"));
                    var fragua = Ancla(raiz, "Ancla_Fragua");
                    Luz("Luz", new Color(1f, 0.45f, 0.15f), 1.6f, 4f, Vector3.up * 0.15f, parpadeo: true, padre: fragua);
                    PS("Chispas", brillo, fragua).Base(0.8f, 1.6f, 0.3f, 0.8f, 0.01f, 0.025f, new Color(1f, 0.75f, 0.35f), new Color(1f, 0.45f, 0.1f), -0.1f, 40, 1f, true)
                        .Ritmo(8f).Forma(ParticleSystemShapeType.Cone, 0.18f, 18f, rot: new Vector3(-90f, 0f, 0f)).Ruido(0.4f)
                        .ColorVida(Grad((Color.white, 1f, 0f), (Color.white, 1f, 0.6f), (Color.white, 0f, 1f)));
                    PS("Humo", humo, fragua).Base(3f, 5f, 0.2f, 0.4f, 0.35f, 0.7f, new Color(0.12f, 0.11f, 0.11f, 0.35f), new Color(0.08f, 0.08f, 0.08f, 0.25f), -0.03f, 20, 1f, true)
                        .Ritmo(2f).Forma(ParticleSystemShapeType.Cone, 0.15f, 10f, rot: new Vector3(-90f, 0f, 0f)).Ruido(0.25f).Tam((0f, 0.5f), (1f, 2.2f))
                        .ColorVida(Grad((Color.white, 0f, 0f), (Color.white, 0.6f, 0.2f), (Color.white, 0f, 1f)));
                    // el espíritu del herrero: una llama fría que flota sobre el mostrador y atiende el puesto
                    var espiritu = Ancla(raiz, "Ancla_Mercader");
                    var vaiven = espiritu.gameObject.AddComponent<Vaiven>(); vaiven.altura = 0.06f; vaiven.periodo = 2.6f;
                    Luz("Luz", new Color(0.55f, 0.8f, 1f), 1.4f, 4f, Vector3.zero, parpadeo: true, padre: espiritu).GetComponent<Parpadeo>().variacion = 0.15f;
                    PS("Nucleo", destello, espiritu).Base(0.5f, 0.7f, 0f, 0f, 0.32f, 0.4f, new Color(0.6f, 0.85f, 1f, 0.8f), new Color(0.85f, 0.95f, 1f, 0.7f), 0f, 12, 1f, true)
                        .Ritmo(8f).Local().ColorVida(Grad((Color.white, 0f, 0f), (Color.white, 1f, 0.3f), (Color.white, 0f, 1f)));
                    PS("Llama fria", brillo, espiritu).Base(0.5f, 0.9f, 0.15f, 0.35f, 0.04f, 0.09f, new Color(0.55f, 0.85f, 1f), Color.white, -0.4f, 60, 1f, true)
                        .Ritmo(28f).Forma(ParticleSystemShapeType.Sphere, 0.07f).Tam((0f, 1f), (1f, 0.1f))
                        .ColorVida(Grad((Color.white, 1f, 0f), (new Color(0.5f, 0.8f, 1f), 0.8f, 0.5f), (new Color(0.3f, 0.5f, 1f), 0f, 1f)));
                    // las armas de la tienda, expuestas en el estante
                    var orbe = AssetDatabase.LoadAssetAtPath<GameObject>(ConstructorOleadas.Prefabs + "/Armas/Arma_Orbe_Brasa.prefab");
                    float w = orbe ? orbe.transform.localScale.x : 1f;   // escala de las armas fuera de la mano (la que trae el orbe)
                    foreach (var (ancla, arma) in new[] { ("Daga", "Daga_Hueso"), ("Hoz", "Hoz_Ceniza"), ("Espada", "Espada_Brasero"), ("Orbe", "Orbe_Brasa"), ("Farol", "Farol_Vigilia") })
                    {
                        var prefab = AssetDatabase.LoadAssetAtPath<GameObject>($"{ConstructorOleadas.Prefabs}/Armas/Arma_{arma}.prefab");
                        if (!prefab) continue;
                        var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab, Ancla(raiz, "Ancla_Exhibidor_" + ancla));
                        go.transform.SetLocalPositionAndRotation(Vector3.zero, Quaternion.identity);
                        if (arma != "Orbe_Brasa") go.transform.localScale = Vector3.one * w;
                    }
                    // plano de cámara mientras compras: delante del mostrador, un poco de lado, mirando al espíritu y al estante
                    var fr = Ancla(raiz, "Ancla_Frente"); var fuera = fr.localPosition - espiritu.localPosition; fuera.y = 0f; fuera.Normalize();
                    var plano = new GameObject("Ancla_Camara").transform; plano.SetParent(raiz, false);
                    plano.localPosition = espiritu.localPosition + fuera * 3.2f + Vector3.Cross(Vector3.up, fuera) * 1.1f + Vector3.up * 0.45f;
                    plano.localRotation = Quaternion.LookRotation(espiritu.localPosition - Vector3.up * 0.25f - plano.localPosition);
                    break;
                case "Candelabro":
                    var llamas = new[] { "Ancla_Llama_1", "Ancla_Llama_2", "Ancla_Llama_3" }.Select(n => Ancla(raiz, n)).ToArray();
                    var centro = llamas.Aggregate(Vector3.zero, (s, l) => s + l.localPosition) / llamas.Length;
                    Luz("Luz", new Color(1f, 0.65f, 0.3f), 0.9f, 3.5f, centro + Vector3.up * 0.05f, parpadeo: true, padre: raiz);
                    foreach (var l in llamas)
                        PS("Halo", destello, l).Base(0.3f, 0.4f, 0f, 0f, 0.07f, 0.09f, new Color(1f, 0.7f, 0.35f, 0.7f), new Color(1f, 0.8f, 0.5f, 0.6f), 0f, 6, 1f, true).Ritmo(10f).Local();
                    break;
                case "Brasero_Pie":
                    var foco = Ancla(raiz, "Ancla_Fuego");
                    if (fuego) { var f = (GameObject)PrefabUtility.InstantiatePrefab(fuego, foco); f.transform.localPosition = Vector3.zero; f.transform.localScale = Vector3.one * 0.85f; }
                    Luz("Luz", new Color(1f, 0.5f, 0.2f), 1.5f, 6f, Vector3.up * 0.3f, parpadeo: true, padre: foco);
                    break;
            }
        }

        const string CarpetaMat0 = ConstructorEfectos.CarpetaMat;
    }
}
