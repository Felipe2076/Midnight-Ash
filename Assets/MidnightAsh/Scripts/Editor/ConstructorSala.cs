using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

namespace MidnightAsh.EditorTools
{
    /// <summary>Crea los datos por fotograma de cada personaje y la sala de prueba (capilla, brasero, elfo y guardián).
    /// Menú Midnight Ash › Crear sala de prueba, o en modo batch: -executeMethod MidnightAsh.EditorTools.ConstructorSala.Construir</summary>
    public static class ConstructorSala
    {
        internal const string Paquete = "Assets/MidnightAsh/Personajes/PackV5";
        internal const string Datos = "Assets/MidnightAsh/Datos";
        public const string Escena = "Assets/MidnightAsh/Escenas/SalaPrueba.unity";

        // ------------------------------------------------------------- tabla de movimientos (fotogramas de Blender, 30 fps)
        internal static Movimiento M(string n, TipoMovimiento t, bool bucle = false, float coste = 0, float danio = 0, float postura = 0,
                            int act0 = 0, int act1 = 0, string hueso = "Hand.R", float radio = 0.5f, float alcance = 0.3f,
                            int inv0 = 0, int inv1 = 0, int par0 = 0, int par1 = 0, Vector3 desp = default, int d0 = 0, int d1 = 0, int cancel = 0)
            => new Movimiento
            {
                nombre = n, tipo = t, bucle = bucle, costeResistencia = coste, danio = danio, danioPostura = postura,
                activoDesde = act0, activoHasta = act1, hueso = hueso, radio = radio, alcance = alcance,
                invulnerableDesde = inv0, invulnerableHasta = inv1, parryDesde = par0, parryHasta = par1,
                desplazamiento = desp, desplazamientoDesde = d0, desplazamientoHasta = d1, cancelableDesde = cancel
            };

        internal static List<Movimiento> TablaElfo() => new()
        {
            M("Guardia", TipoMovimiento.Locomocion, true), M("Avance", TipoMovimiento.Locomocion, true),
            M("Carrera", TipoMovimiento.Locomocion, true), M("Retroceso", TipoMovimiento.Locomocion, true),
            M("PasoLateral", TipoMovimiento.Locomocion, true),
            M("Ataque", TipoMovimiento.Ataque, coste: 15, danio: 14, postura: 18, act0: 9, act1: 13, radio: 0.55f, alcance: 0.35f, cancel: 20),
            M("Contraataque", TipoMovimiento.Ataque, coste: 30, danio: 26, postura: 35, act0: 10, act1: 15, radio: 0.6f, alcance: 0.4f,
              desp: new Vector3(0, 0, 0.6f), d0: 8, d1: 11, cancel: 22),
            M("Replica", TipoMovimiento.Ataque, coste: 0, danio: 16, postura: 40, act0: 6, act1: 10, hueso: "Hand.L", radio: 0.6f, alcance: 0.4f),
            M("Conjuro", TipoMovimiento.Proyectil, coste: 30, danio: 25, postura: 30, act0: 23, act1: 24),
            M("Parry", TipoMovimiento.Parry, coste: 10, par0: 4, par1: 9, cancel: 12),
            M("Desvio", TipoMovimiento.Parry, coste: 10, par0: 5, par1: 11, cancel: 14),
            M("Barrera", TipoMovimiento.Escudo, true, coste: 15),
            M("Canalizacion", TipoMovimiento.Curacion, true, danio: 10),
            M("Esquiva", TipoMovimiento.Esquiva, coste: 20, inv0: 5, inv1: 13, desp: new Vector3(-1.1f, 0, 0), d0: 7, d1: 13, cancel: 17),
            M("SaltoAtras", TipoMovimiento.Esquiva, coste: 20, inv0: 6, inv1: 14, desp: new Vector3(0, 0, -1.3f), d0: 8, d1: 15, cancel: 19),
            M("Golpe", TipoMovimiento.Reaccion), M("Muerte", TipoMovimiento.Reaccion),
        };

        internal static List<Movimiento> TablaLobo() => new()
        {
            M("Guardia", TipoMovimiento.Locomocion, true), M("Avance", TipoMovimiento.Locomocion, true),
            M("Carrera", TipoMovimiento.Locomocion, true), M("Retroceso", TipoMovimiento.Locomocion, true),
            M("PasoLateral", TipoMovimiento.Locomocion, true), M("Amenaza", TipoMovimiento.Locomocion, true),
            M("Ataque", TipoMovimiento.Ataque, coste: 15, danio: 18, postura: 22, act0: 10, act1: 16, radio: 0.7f, alcance: 0.4f, cancel: 17),
            M("Zarpazo", TipoMovimiento.Ataque, coste: 30, danio: 32, postura: 45, act0: 15, act1: 20, hueso: "Chest", radio: 1.0f, alcance: 1.1f),
            M("Contraataque", TipoMovimiento.Ataque, coste: 30, danio: 24, postura: 30, act0: 12, act1: 16, radio: 0.7f, alcance: 0.4f,
              desp: new Vector3(0, 0, 0.7f), d0: 9, d1: 12, cancel: 24),
            M("Replica", TipoMovimiento.Ataque, coste: 0, danio: 18, postura: 40, act0: 6, act1: 10, radio: 0.8f, alcance: 0.3f),
            M("Parry", TipoMovimiento.Parry, coste: 10, par0: 5, par1: 11, cancel: 14),
            M("Desvio", TipoMovimiento.Parry, coste: 10, par0: 5, par1: 11, cancel: 14),
            M("Proteccion", TipoMovimiento.Escudo, true, coste: 15),
            M("Esquiva", TipoMovimiento.Esquiva, coste: 20, inv0: 5, inv1: 13, desp: new Vector3(-1.3f, 0, 0), d0: 7, d1: 13, cancel: 17),
            M("SaltoAtras", TipoMovimiento.Esquiva, coste: 20, inv0: 6, inv1: 14, desp: new Vector3(0, 0, -1.5f), d0: 8, d1: 15, cancel: 19),
            M("Golpe", TipoMovimiento.Reaccion), M("Muerte", TipoMovimiento.Reaccion),
        };

        /// <summary>clipDe: el clip de cada movimiento cuando su nombre no coincide (la muerte de la Sombra es «Disolverse»).</summary>
        internal static ConjuntoMovimientos CrearConjunto(string personaje, List<Movimiento> tabla, Dictionary<string, string> clipDe = null)
        {
            foreach (var m in tabla)
            {
                string clip = clipDe != null && clipDe.TryGetValue(m.nombre, out var c) ? c : m.nombre;
                var ruta = $"{Paquete}/{personaje}/Anim_{personaje}_{clip}_IP.fbx";
                m.clip = AssetDatabase.LoadAllAssetRepresentationsAtPath(ruta).OfType<AnimationClip>().FirstOrDefault(c => !c.name.StartsWith("__preview__"));
                if (m.clip == null) Debug.LogError($"Midnight Ash: falta el clip {ruta}");
            }
            var so = ScriptableObject.CreateInstance<ConjuntoMovimientos>();
            so.movimientos = tabla;
            System.IO.Directory.CreateDirectory(Datos);
            var path = $"{Datos}/Movimientos_{personaje}.asset";
            AssetDatabase.DeleteAsset(path);
            AssetDatabase.CreateAsset(so, path);
            return so;
        }

        // ------------------------------------------------------------- escena
        internal static Material Mat(string nombre, Color c, Color emision = default)
        {
            // se reutiliza el existente: su GUID no cambia y las otras escenas que lo usan no lo pierden
            var m = MaterialesURP.Obtener($"{Datos}/Materiales/{nombre}.mat", nombre);
            MaterialesURP.Superficie(m, c);
            MaterialesURP.Emision(m, emision != default ? emision : null);
            return m;
        }

        internal static GameObject Pieza(PrimitiveType t, string n, Vector3 pos, Vector3 escala, Material m, Transform padre)
        {
            var go = GameObject.CreatePrimitive(t); go.name = n;
            go.transform.SetParent(padre); go.transform.position = pos; go.transform.localScale = escala;
            go.GetComponent<Renderer>().sharedMaterial = m;
            return go;
        }

        internal static Combatiente Personaje(string personaje, Vector3 pos, float yaw, ConjuntoMovimientos conjunto, float alto, float radio)
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>($"{Paquete}/{personaje}/Char_{personaje}_Base.fbx");
            var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab);
            go.name = personaje; go.transform.SetPositionAndRotation(pos, Quaternion.Euler(0, yaw, 0));
            var an = go.GetComponent<Animator>(); if (!an) an = go.AddComponent<Animator>();  // ?? no sirve con objetos de Unity
            an.applyRootMotion = false; an.cullingMode = AnimatorCullingMode.AlwaysAnimate;
            var cc = go.AddComponent<CharacterController>();
            cc.height = alto; cc.radius = radio; cc.center = new Vector3(0, alto / 2f, 0);
            cc.minMoveDistance = 0f;   // con 1 mm (el valor por defecto) a muchos fotogramas por segundo cada paso es menor y no se mueve
            cc.stepOffset = 0.4f;      // el mismo escalón que el agente del NavMesh (agentClimb): por donde pasa la ruta, pasa el personaje
            go.AddComponent<ReproductorAnimacion>();
            go.AddComponent<Atributos>();
            var c = go.AddComponent<Combatiente>(); c.movimientos = conjunto;
            go.AddComponent<VozCombatiente>();   // voz y pasos: elige sus sonidos según quién es
            go.AddComponent<Inclinacion>();   // después del Combatiente: lo exige (RequireComponent) y si no, Unity crearía otro vacío
            return c;
        }

        /// <summary>Unity no extrae solo las texturas incrustadas en el FBX, y la imagen empaquetada en Blender no trae
        /// extensión: se extrae, se le da la suya según la cabecera y el material del FBX se remapea a uno con esa textura.</summary>
        internal static void PrepararTexturas(string personaje)
        {
            var fbx = $"{Paquete}/{personaje}/Char_{personaje}_Base.fbx";
            var carpeta = $"{Paquete}/{personaje}/Texturas";
            var mi = (ModelImporter)AssetImporter.GetAtPath(fbx);
            if (!AssetDatabase.IsValidFolder(carpeta))
            {
                AssetDatabase.CreateFolder($"{Paquete}/{personaje}", "Texturas");
                mi.ExtractTextures(carpeta);
                AssetDatabase.Refresh();
            }
            var destino = $"{carpeta}/{personaje}_Textura";
            var sinExtension = System.IO.Directory.GetFiles(carpeta).Select(p => p.Replace('\\', '/'))
                .Where(f => !f.EndsWith(".meta") && System.IO.Path.GetExtension(f) == "").ToList();
            foreach (var f in sinExtension)
            {
                var cab = new byte[4];
                using (var s = System.IO.File.OpenRead(f)) s.Read(cab, 0, 4);
                var ext = cab[0] == 0xFF && cab[1] == 0xD8 ? ".jpg" : cab[0] == 0x89 && cab[1] == 0x50 ? ".png" : null;
                if (ext == null) continue;
                // la extraída entró sin extensión con el importador genérico: una copia nueva se importa como textura
                // (con una sola textura se llama <P>_Textura; con varias conserva su nombre: Color, Emision)
                System.IO.File.Copy(f, (sinExtension.Count == 1 ? destino : f) + ext, true);
                AssetDatabase.DeleteAsset(f);
            }
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
            var texturas = AssetDatabase.FindAssets("t:Texture2D", new[] { carpeta }).Select(g => AssetDatabase.LoadAssetAtPath<Texture2D>(AssetDatabase.GUIDToAssetPath(g))).ToList();
            var emisionTex = texturas.FirstOrDefault(t => t.name.Contains("Emision") || t.name.Contains("Emission"));
            var tex = texturas.FirstOrDefault(t => t != emisionTex && t.name.Contains("Color")) ?? texturas.FirstOrDefault(t => t != emisionTex);
            if (tex == null) { Debug.LogError($"Midnight Ash: no hay textura para {personaje}"); return; }
            var mat = Mat($"Personaje_{personaje}", Color.white);
            MaterialesURP.Superficie(mat, Color.white, 0f, 0.15f, tex);
            if (emisionTex) MaterialesURP.Emision(mat, Color.white, emisionTex);   // pústulas, ojos y grietas: el juego sube su brillo por código (_EmissionColor)
            EditorUtility.SetDirty(mat);
            foreach (var m in AssetDatabase.LoadAllAssetsAtPath(fbx).OfType<Material>())
                mi.AddRemap(new AssetImporter.SourceAssetIdentifier(m), mat);
            mi.SaveAndReimport();
        }

        /// <summary>Luz, niebla, capilla en ruinas y brasero (la sala de prueba y las oleadas comparten escenario).</summary>
        internal static Brasero CrearEscenario()
        {
            RenderSettings.ambientMode = AmbientMode.Flat;
            RenderSettings.ambientLight = new Color(0.16f, 0.17f, 0.22f);
            RenderSettings.fog = true; RenderSettings.fogColor = new Color(0.07f, 0.07f, 0.09f); RenderSettings.fogDensity = 0.035f;

            var sol = new GameObject("Luz de luna").AddComponent<Light>();
            sol.type = LightType.Directional; sol.color = new Color(0.62f, 0.68f, 0.85f); sol.intensity = 0.55f; sol.shadows = LightShadows.Soft;
            sol.transform.rotation = Quaternion.Euler(48, -35, 0);

            var capilla = new GameObject("Capilla en ruinas").transform;
            var piedra = Mat("Piedra", new Color(0.33f, 0.31f, 0.3f));
            var losa = Mat("Losa", new Color(0.22f, 0.21f, 0.21f));
            Pieza(PrimitiveType.Plane, "Suelo", Vector3.zero, new Vector3(3, 1, 3), losa, capilla);
            var rnd = new System.Random(7);
            for (int i = 0; i < 12; i++)
            {
                float a = i * Mathf.PI * 2f / 12f, h = 2.5f + (float)rnd.NextDouble() * 4.5f;
                Pieza(PrimitiveType.Cylinder, $"Columna {i + 1}", new Vector3(Mathf.Cos(a) * 11.5f, h / 2f, Mathf.Sin(a) * 11.5f), new Vector3(1.1f, h / 2f, 1.1f), piedra, capilla);
            }
            for (int i = 0; i < 5; i++)
            {
                float a = (i * 72f + 20f) * Mathf.Deg2Rad;
                var muro = Pieza(PrimitiveType.Cube, $"Muro {i + 1}", new Vector3(Mathf.Cos(a) * 14f, 1.2f, Mathf.Sin(a) * 14f), new Vector3(6f, 2.4f + (float)rnd.NextDouble() * 2f, 0.8f), piedra, capilla);
                muro.transform.rotation = Quaternion.Euler(0, -i * 72f - 20f + 90f, 0);
            }

            return CrearBrasero(new Vector3(0, 0, -3.5f));
        }

        /// <summary>El brasero de vigilia: pie de piedra, brasas encendidas y su llama (luz con sombras).</summary>
        internal static Brasero CrearBrasero(Vector3 pos)
        {
            var piedra = Mat("Piedra", new Color(0.33f, 0.31f, 0.3f));
            var bras = new GameObject("Brasero");
            bras.transform.position = pos;
            Pieza(PrimitiveType.Cylinder, "Pie", bras.transform.position + Vector3.up * 0.45f, new Vector3(0.5f, 0.45f, 0.5f), piedra, bras.transform);
            var brasas = Pieza(PrimitiveType.Cylinder, "Brasas", bras.transform.position + Vector3.up * 0.95f, new Vector3(0.9f, 0.08f, 0.9f), Mat("Brasas", new Color(0.3f, 0.12f, 0.05f), new Color(1f, 0.4f, 0.1f)), bras.transform);
            var luz = new GameObject("Llama").AddComponent<Light>();
            luz.transform.SetParent(bras.transform); luz.transform.position = bras.transform.position + Vector3.up * 1.4f;
            luz.type = LightType.Point; luz.color = new Color(1f, 0.55f, 0.25f); luz.range = 14f; luz.shadows = LightShadows.Soft;
            var brasero = bras.AddComponent<Brasero>(); brasero.llama = luz; brasero.brasas = brasas.GetComponent<Renderer>();
            return brasero;
        }

        internal static Camera CrearCamara(Combatiente jugador, ControlJugador control)
        {
            var cam = new GameObject("Cámara").AddComponent<Camera>();
            cam.tag = "MainCamera"; cam.nearClipPlane = 0.1f; cam.backgroundColor = RenderSettings.fogColor; cam.clearFlags = CameraClearFlags.SolidColor;
            cam.gameObject.AddComponent<AudioListener>();
            cam.transform.position = jugador.transform.position + new Vector3(0, 2.2f, -4.5f);
            var rig = cam.gameObject.AddComponent<CamaraTercera>(); rig.jugador = jugador;
            control.camara = cam.transform;
            return cam;
        }

        [MenuItem("Midnight Ash/Crear sala de prueba")]
        public static void Construir()
        {
            AssetDatabase.Refresh();
            PrepararTexturas("Elfo"); PrepararTexturas("Lobo");
            var elfo = CrearConjunto("Elfo", TablaElfo());
            var lobo = CrearConjunto("Lobo", TablaLobo());

            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var brasero = CrearEscenario();

            var jugador = Personaje("Elfo", new Vector3(0, 0, -6f), 0f, elfo, 1.75f, 0.32f);
            var control = jugador.gameObject.AddComponent<ControlJugador>();
            var guardian = Personaje("Lobo", new Vector3(0, 0, 6f), 180f, lobo, 2.0f, 0.45f);
            guardian.armaduraAlAtacar = true;
            var atr = guardian.GetComponent<Atributos>(); atr.vidaMax = 450f; atr.posturaMax = 140f; atr.resistenciaMax = 999f;
            var ia = guardian.gameObject.AddComponent<IAGuardian>(); ia.jugador = jugador;

            CrearCamara(jugador, control);

            var partida = new GameObject("Partida").AddComponent<Partida>();
            partida.jugador = jugador; partida.guardian = guardian; partida.control = control; partida.ia = ia; partida.brasero = brasero;
            ia.partida = partida;

            System.IO.Directory.CreateDirectory(System.IO.Path.GetDirectoryName(Escena));
            EditorSceneManager.SaveScene(EditorSceneManager.GetActiveScene(), Escena);
            var escenas = EditorBuildSettings.scenes.Where(s => s.path != Escena).ToList();
            escenas.Insert(0, new EditorBuildSettingsScene(Escena, true));
            EditorBuildSettings.scenes = escenas.ToArray();
            AssetDatabase.SaveAssets();
            Debug.Log("Midnight Ash: sala de prueba creada en " + Escena);
        }
    }
}
