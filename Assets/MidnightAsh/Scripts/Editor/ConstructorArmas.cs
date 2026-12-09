using System.Linq;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

namespace MidnightAsh.EditorTools
{
    /// <summary>Crea los prefabs de las cinco armas a partir de Armas_Agarre.fbx (las armas exportadas desde Blender colgadas de
    /// Hand.R o Hand.L del esqueleto del elfo) y pone en cada Arma su modelo, hueso, posición y rotación tal como los resolvió el
    /// importador: así el mango cae entre los dedos sin convertir ejes ni unidades a mano.
    /// Menú Midnight Ash › Crear armas (también lo llama Crear modo de oleadas).</summary>
    public static class ConstructorArmas
    {
        public const string Fbx = "Assets/MidnightAsh/Armas/Armas_Agarre.fbx";
        const string CarpetaMat = "Assets/MidnightAsh/Armas/Materiales";
        const string CarpetaPrefabs = ConstructorOleadas.Prefabs + "/Armas";
        static readonly (string asset, string nodo)[] Tabla =
            { ("Daga_Hueso", "Arma_Daga"), ("Hoz_Ceniza", "Arma_Hoz"), ("Espada_Brasero", "Arma_Espada"), ("Orbe_Brasa", "Arma_Orbe"), ("Farol_Vigilia", "Arma_Farol") };

        static Material Mat(string nombre, Color c, float metal = 0f, float liso = 0.3f, Color? emision = null, bool transparente = false)
        {
            System.IO.Directory.CreateDirectory(CarpetaMat);
            var path = $"{CarpetaMat}/{nombre}.mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (!m) { m = new Material(Shader.Find("Standard")); AssetDatabase.CreateAsset(m, path); }
            m.color = c; m.SetFloat("_Metallic", metal); m.SetFloat("_Glossiness", liso);
            if (emision is { } e) { m.EnableKeyword("_EMISSION"); m.SetColor("_EmissionColor", e); m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive; }
            else m.DisableKeyword("_EMISSION");
            if (transparente)
            {
                // modo Fade: el reflejo también se desvanece (en Transparent el cristal reflejaba la luz del brasero y se veía opaco)
                m.SetFloat("_Mode", 2f); m.SetOverrideTag("RenderType", "Transparent");
                m.SetInt("_SrcBlend", (int)UnityEngine.Rendering.BlendMode.SrcAlpha); m.SetInt("_DstBlend", (int)UnityEngine.Rendering.BlendMode.OneMinusSrcAlpha);
                m.SetInt("_ZWrite", 0); m.DisableKeyword("_ALPHAPREMULTIPLY_ON"); m.EnableKeyword("_ALPHABLEND_ON"); m.renderQueue = (int)UnityEngine.Rendering.RenderQueue.Transparent;
            }
            EditorUtility.SetDirty(m);
            return m;
        }

        static Material PorNombre(string nombre) => nombre switch
        {
            "Arma_Hueso" => Mat(nombre, new Color(0.86f, 0.81f, 0.68f), 0f, 0.35f),
            "Arma_Cuero" => Mat(nombre, new Color(0.27f, 0.16f, 0.1f), 0f, 0.2f),
            "Arma_Hierro" => Mat(nombre, new Color(0.22f, 0.22f, 0.24f), 0.85f, 0.55f),
            "Arma_Ceniza" => Mat(nombre, new Color(0.62f, 0.6f, 0.57f), 0.8f, 0.65f),
            "Arma_Laton" => Mat(nombre, new Color(0.62f, 0.47f, 0.22f), 0.9f, 0.6f),
            "Arma_Brasa" => Mat(nombre, new Color(1f, 0.4f, 0.08f), 0f, 0.5f, new Color(1f, 0.38f, 0.05f) * 2.2f),
            "Arma_LuzFria" => Mat(nombre, new Color(0.65f, 0.85f, 1f), 0f, 0.5f, new Color(0.6f, 0.82f, 1f) * 2f),
            "Arma_Vidrio" => Mat(nombre, new Color(0.7f, 0.85f, 1f, 0.22f), 0f, 0.6f, null, true),
            _ => throw new System.Exception($"Midnight Ash: material de arma desconocido {nombre}"),
        };

        static Transform Buscar(Transform t, string nombre)
        {
            if (t.name == nombre) return t;
            foreach (Transform h in t) { var r = Buscar(h, nombre); if (r) return r; }
            return null;
        }

        [MenuItem("Midnight Ash/Crear armas")]
        public static void Construir()
        {
            var fbx = AssetDatabase.LoadAssetAtPath<GameObject>(Fbx);
            if (!fbx) throw new System.Exception($"Midnight Ash: falta {Fbx} (se exporta con Art/Blender/V5/Armas/exportar_armas.py)");
            System.IO.Directory.CreateDirectory(CarpetaPrefabs);
            var copia = Object.Instantiate(fbx);   // instanciado en el origen: la escala del hueso sale igual que en el elfo del juego
            try
            {
                foreach (var (asset, nodo) in Tabla)
                {
                    var arma = AssetDatabase.LoadAssetAtPath<Arma>($"{ConstructorOleadas.CarpetaArmas}/{asset}.asset");
                    var t = Buscar(copia.transform, nodo);
                    if (!arma || !t) throw new System.Exception($"Midnight Ash: falta el arma {asset} o el nodo {nodo} en {Fbx}");
                    var raiz = new GameObject("Arma_" + asset);
                    float w = t.lossyScale.x;   // escala del arma en el hueso (unidades del FBX)
                    bool orbita = asset == "Orbe_Brasa";   // el orbe gira alrededor del elfo: cuelga de la raíz del personaje, no del hueso
                    raiz.transform.localScale = orbita ? Vector3.one * w : t.localScale;
                    raiz.AddComponent<MeshFilter>().sharedMesh = t.GetComponent<MeshFilter>().sharedMesh;
                    raiz.AddComponent<MeshRenderer>().sharedMaterials = t.GetComponent<MeshRenderer>().sharedMaterials.Select(m => PorNombre(m.name)).ToArray();
                    // los efectos van en metros: compensan la escala de unidades que traiga el hueso
                    var fx = new GameObject("Efectos").transform; fx.SetParent(raiz.transform, false); fx.localScale = Vector3.one / w;
                    if (orbita) raiz.AddComponent<Orbitar>();
                    Efectos(asset, fx, raiz);
                    var prefab = PrefabUtility.SaveAsPrefabAsset(raiz, $"{CarpetaPrefabs}/{raiz.name}.prefab");
                    Object.DestroyImmediate(raiz);
                    arma.modelo = prefab; arma.hueso = t.parent.name; arma.posicion = t.localPosition; arma.rotacion = t.localEulerAngles;
                    EditorUtility.SetDirty(arma);
                }
            }
            finally { Object.DestroyImmediate(copia); }
            AssetDatabase.SaveAssets();
        }

        /// <summary>Cada partícula deja una estela corta que se afina (brasas que se ven moverse, no puntos sueltos).</summary>
        static ParticleSystem ConEstela(ParticleSystem ps, Material mat, float vida)
        {
            var t = ps.trails; t.enabled = true; t.ratio = 1f; t.lifetime = vida; t.dieWithParticles = true;
            t.widthOverTrail = new ParticleSystem.MinMaxCurve(1f, AnimationCurve.Linear(0f, 1f, 1f, 0f));
            t.colorOverTrail = new ParticleSystem.MinMaxGradient(ConstructorEfectos.Grad((Color.white, 1f, 0f), (Color.white, 0f, 1f)));
            ps.GetComponent<ParticleSystemRenderer>().trailMaterial = mat;
            return ps;
        }

        /// <summary>Halo suave y fijo alrededor de un foco de luz.</summary>
        static void Halo(Transform fx, Material mat, Color c, float tam)
            => ConstructorEfectos.PS("Halo", mat, fx).Base(0.6f, 0.6f, 0f, 0f, tam, tam * 1.08f, c, c, 0f, 3, 0.2f, true).Ritmo(5f).Local()
                   .ColorVida(ConstructorEfectos.Grad((Color.white, 0f, 0f), (Color.white, 1f, 0.5f), (Color.white, 0f, 1f)));

        static void Efectos(string asset, Transform fx, GameObject raiz)
        {
            var brillo = AssetDatabase.LoadAssetAtPath<Material>(ConstructorEfectos.CarpetaMat + "/Aditiva_Brillo.mat");
            var destello = AssetDatabase.LoadAssetAtPath<Material>(ConstructorEfectos.CarpetaMat + "/Aditiva_Destello.mat");
            var brasa = ConstructorEfectos.Grad((Color.white, 1f, 0f), (new Color(1f, 0.45f, 0.12f), 0.85f, 0.4f), (new Color(0.55f, 0.1f, 0.02f), 0f, 1f));
            switch (asset)
            {
                case "Espada_Brasero":   // la acanaladura arde y suelta brasas que quedan atrás al tajar
                    ConstructorEfectos.Luz("Luz", new Color(1f, 0.45f, 0.12f), 0.9f, 1.1f, new Vector3(0f, 0.35f, 0f), parpadeo: true, padre: fx);
                    ConEstela(ConstructorEfectos.PS("Brasas", brillo, fx).Base(0.5f, 1.1f, 0.03f, 0.12f, 0.014f, 0.028f, new Color(1f, 0.65f, 0.25f), new Color(1f, 0.4f, 0.1f), -0.05f, 120, 1f, true)
                        .Ritmo(26f).Forma(ParticleSystemShapeType.Box, 0f).Caja(new Vector3(0.012f, 0.5f, 0.004f), new Vector3(0f, 0.34f, 0f)).ColorVida(brasa), brillo, 0.35f);
                    ConstructorEfectos.PS("Chispazos", destello, fx).Base(0.08f, 0.14f, 0f, 0f, 0.04f, 0.08f, new Color(1f, 0.7f, 0.3f), Color.white, 0f, 6, 1f, true)
                        .Ritmo(2.5f).Forma(ParticleSystemShapeType.Box, 0f).Caja(new Vector3(0.01f, 0.5f, 0.004f), new Vector3(0f, 0.34f, 0f)).Local();
                    break;
                case "Orbe_Brasa":   // el corazón de brasa gira despacio dentro de su jaula
                    raiz.AddComponent<Girar>().velocidad = 40f;
                    ConstructorEfectos.Luz("Luz", new Color(1f, 0.45f, 0.1f), 1.3f, 1.8f, Vector3.zero, parpadeo: true, padre: fx);
                    Halo(fx, destello, new Color(1f, 0.5f, 0.15f, 0.45f), 0.28f);
                    ConEstela(ConstructorEfectos.PS("Brasas", brillo, fx).Base(0.5f, 1f, 0.02f, 0.08f, 0.01f, 0.022f, new Color(1f, 0.6f, 0.2f), new Color(1f, 0.35f, 0.08f), -0.04f, 60, 1f, true)
                        .Ritmo(18f).Forma(ParticleSystemShapeType.Sphere, 0.045f).ColorVida(brasa), brillo, 0.4f);
                    var estela = new GameObject("Estela").AddComponent<TrailRenderer>(); estela.transform.SetParent(fx, false);   // la órbita deja un rastro de brasa
                    estela.sharedMaterial = brillo; estela.time = 0.45f; estela.minVertexDistance = 0.02f;
                    estela.widthCurve = AnimationCurve.Linear(0f, 0.09f, 1f, 0f); estela.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                    estela.colorGradient = ConstructorEfectos.Grad((new Color(1f, 0.75f, 0.35f), 0.9f, 0f), (new Color(1f, 0.35f, 0.06f), 0.5f, 0.4f), (new Color(0.6f, 0.1f, 0.02f), 0f, 1f));
                    break;
                case "Farol_Vigilia":   // luz fría que no se apaga, con motas que flotan alrededor
                    ConstructorEfectos.Luz("Luz", new Color(0.65f, 0.85f, 1f), 1.0f, 2.0f, Vector3.zero, parpadeo: true, padre: fx).GetComponent<Parpadeo>().variacion = 0.12f;
                    ConstructorEfectos.PS("Motas", brillo, fx).Base(1.2f, 2f, 0.01f, 0.04f, 0.006f, 0.014f, new Color(0.7f, 0.9f, 1f), new Color(0.55f, 0.8f, 1f), -0.01f, 30, 1f, true)
                        .Ritmo(6f).Forma(ParticleSystemShapeType.Sphere, 0.07f)
                        .ColorVida(ConstructorEfectos.Grad((Color.white, 0f, 0f), (Color.white, 0.9f, 0.3f), (Color.white, 0f, 1f)));
                    Halo(fx, destello, new Color(0.6f, 0.85f, 1f, 0.35f), 0.32f);
                    break;
            }
        }
    }
}
