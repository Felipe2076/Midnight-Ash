using System;
using System.Collections.Generic;
using System.Linq;
using Unity.AI.Navigation;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using static MidnightAsh.EditorTools.ConstructorSala;
using Object = UnityEngine.Object;

namespace MidnightAsh.EditorTools
{
    /// <summary>Crea el modo de oleadas: movimientos del Necrófago y la Sombra, armas de la tienda, prefabs de enemigos y jefe,
    /// y la escena Oleadas (capilla, brasero-tienda, puntos de aparición y NavMesh horneado).
    /// Menú Midnight Ash › Crear modo de oleadas, o en modo batch: -executeMethod MidnightAsh.EditorTools.ConstructorOleadas.Construir</summary>
    public static class ConstructorOleadas
    {
        public const string Escena = "Assets/MidnightAsh/Escenas/Oleadas.unity";
        public const string Prefabs = "Assets/MidnightAsh/Prefabs";
        public const string CarpetaArmas = Datos + "/Armas";
        public const string Recursos = "Assets/Resources/MidnightAsh";

        // ------------------------------------------------------------- movimientos (fotogramas de Blender, 30 fps)
        static List<Movimiento> TablaNecrofago() => new()
        {
            M("Reposo", TipoMovimiento.Locomocion, true), M("Deambular", TipoMovimiento.Locomocion, true), M("CarreraTorpe", TipoMovimiento.Locomocion, true),
            M("Grito", TipoMovimiento.Reaccion), M("Mecha", TipoMovimiento.Reaccion), M("Explosion", TipoMovimiento.Reaccion),
            M("Golpe", TipoMovimiento.Reaccion), M("Muerte", TipoMovimiento.Reaccion),
        };

        static List<Movimiento> TablaSombra()
        {
            var zarpazo = M("ZarpazoDoble", TipoMovimiento.Ataque, danio: 14, postura: 18, act0: 10, act1: 13, hueso: "Chest", radio: 0.9f, alcance: 1.0f,
                            desp: new Vector3(0, 0, 0.5f), d0: 6, d1: 12);
            zarpazo.activo2Desde = 17; zarpazo.activo2Hasta = 20;   // el revés con la izquierda (fotograma 19)
            return new()
            {
                M("Flotar", TipoMovimiento.Locomocion, true), M("Deslizarse", TipoMovimiento.Locomocion, true), zarpazo,
                M("Agarre", TipoMovimiento.Ataque, danio: 28, postura: 50, act0: 12, act1: 16, hueso: "Chest", radio: 1.1f, alcance: 0.2f, inv0: 1, inv1: 9),
                M("Emerger", TipoMovimiento.Reaccion, inv0: 1, inv1: 14),       // bajo el suelo no se la puede golpear
                M("Desvanecer", TipoMovimiento.Reaccion, inv0: 6, inv1: 20),
                M("Golpe", TipoMovimiento.Reaccion), M("Muerte", TipoMovimiento.Reaccion),
            };
        }

        static ConjuntoMovimientos Existente(string personaje, Func<List<Movimiento>> tabla)
            => AssetDatabase.LoadAssetAtPath<ConjuntoMovimientos>($"{Datos}/Movimientos_{personaje}.asset") ?? CrearConjunto(personaje, tabla());

        // ------------------------------------------------------------- armas
        static NivelArma N(int coste, float danio, float alcance = 0, float radio = 0, float postura = 1, float potencia = 0, float duracion = 0,
                           float escudo = 1, float curacion = 1)
            => new() { coste = coste, multDanio = danio, alcanceExtra = alcance, radioExtra = radio, multPostura = postura, potencia = potencia,
                       duracion = duracion, multCosteEscudo = escudo, multCuracion = curacion };

        /// <summary>Crea el arma o actualiza la existente (conserva su GUID: la escena y los modelos siguen apuntando a ella).</summary>
        static Arma ArmaAsset(string archivo, Action<Arma> configurar)
        {
            System.IO.Directory.CreateDirectory(CarpetaArmas);
            var path = $"{CarpetaArmas}/{archivo}.asset";
            var a = AssetDatabase.LoadAssetAtPath<Arma>(path);
            if (!a) { a = ScriptableObject.CreateInstance<Arma>(); AssetDatabase.CreateAsset(a, path); }
            var modelo = a.modelo; var pos = a.posicion; var rot = a.rotacion;
            configurar(a);
            if (modelo && !a.modelo) { a.modelo = modelo; a.posicion = pos; a.rotacion = rot; }   // el modelo lo pone el paquete de armas
            EditorUtility.SetDirty(a);
            return a;
        }

        public static List<Arma> CrearArmas() => new()
        {
            ArmaAsset("Daga_Hueso", a =>
            {
                a.nombre = "Daga de hueso"; a.tipo = TipoArma.Empunada; a.efecto = EfectoArma.Ninguno; a.hueso = "Hand.R"; a.color = new Color(0.86f, 0.82f, 0.7f);
                a.descripcion = "Un hueso afilado con cuero viejo. Rápida y fiable: con ella despiertas.";
                a.niveles = new[] { N(0, 1f, alcance: 0.12f), N(60, 1.15f, alcance: 0.15f), N(130, 1.3f, alcance: 0.18f, postura: 1.1f) };
            }),
            ArmaAsset("Hoz_Ceniza", a =>
            {
                a.nombre = "Hoz de ceniza"; a.tipo = TipoArma.Empunada; a.efecto = EfectoArma.Siega; a.hueso = "Hand.R"; a.color = new Color(0.75f, 0.72f, 0.68f);
                a.descripcion = "La hoja curva siega en arco: alcanza a los que se te echan encima de lado.";
                a.niveles = new[] { N(150, 1.25f, alcance: 0.35f, radio: 0.3f, postura: 1.1f), N(120, 1.45f, alcance: 0.4f, radio: 0.4f, postura: 1.15f),
                                    N(220, 1.7f, alcance: 0.45f, radio: 0.5f, postura: 1.2f) };
            }),
            ArmaAsset("Espada_Brasero", a =>
            {
                a.nombre = "Espada del brasero"; a.tipo = TipoArma.Empunada; a.efecto = EfectoArma.Quemadura; a.hueso = "Hand.R"; a.color = new Color(1f, 0.5f, 0.15f);
                a.descripcion = "Forjada en la llama de la capilla. Cada tajo deja brasas que siguen quemando.";
                a.niveles = new[] { N(300, 1.5f, alcance: 0.45f, radio: 0.1f, postura: 1.3f, potencia: 6, duracion: 3),
                                    N(200, 1.75f, alcance: 0.5f, radio: 0.15f, postura: 1.35f, potencia: 9, duracion: 3.5f),
                                    N(350, 2f, alcance: 0.55f, radio: 0.2f, postura: 1.4f, potencia: 12, duracion: 4) };
            }),
            ArmaAsset("Orbe_Brasa", a =>
            {
                a.nombre = "Orbe de brasa"; a.tipo = TipoArma.Magica; a.efecto = EfectoArma.Explosion; a.hueso = "Hand.L"; a.color = new Color(1f, 0.45f, 0.1f);
                a.descripcion = "Un corazón de brasa que flota junto a tu mano. El Conjuro estalla al impactar.";
                a.niveles = new[] { N(200, 1.4f, potencia: 1.5f), N(150, 1.7f, potencia: 2f), N(280, 2f, potencia: 2.5f) };
            }),
            ArmaAsset("Farol_Vigilia", a =>
            {
                a.nombre = "Farol de vigilia"; a.tipo = TipoArma.Magica; a.efecto = EfectoArma.Luz; a.hueso = "Hand.L"; a.color = new Color(0.75f, 0.9f, 1f);
                a.descripcion = "Luz que no se apaga. El Conjuro aturde a las Sombras; la Barrera cansa menos y la Canalización cura más.";
                a.niveles = new[] { N(250, 1.2f, escudo: 0.7f, curacion: 1.3f), N(170, 1.35f, escudo: 0.55f, curacion: 1.6f), N(300, 1.5f, escudo: 0.4f, curacion: 2f) };
            }),
        };

        // ------------------------------------------------------------- prefabs
        static T Prefab<T>(Combatiente c, string nombre) where T : Component
        {
            System.IO.Directory.CreateDirectory(Prefabs);
            var go = c.gameObject; go.name = nombre;
            var p = PrefabUtility.SaveAsPrefabAsset(go, $"{Prefabs}/{nombre}.prefab");
            Object.DestroyImmediate(go);
            return p.GetComponent<T>();
        }

        static void ConEfectos(Combatiente c, string impacto) => c.gameObject.AddComponent<EfectosCombatiente>().impacto = impacto;

        static Proyectil ProyectilConjuro()
        {
            System.IO.Directory.CreateDirectory(Prefabs);
            var go = new GameObject("Proyectil_Conjuro");
            go.AddComponent<Proyectil>().aspectoPropio = true;   // su aspecto son las estelas del catálogo de efectos
            var p = PrefabUtility.SaveAsPrefabAsset(go, $"{Prefabs}/Proyectil_Conjuro.prefab");
            Object.DestroyImmediate(go);
            return p.GetComponent<Proyectil>();
        }

        static Enemigo CrearNecrofago(ConjuntoMovimientos mov)
        {
            var c = Personaje("Necrofago", Vector3.zero, 0f, mov, 1.7f, 0.5f);
            ConEfectos(c, "ImpactoPodrido");
            c.reposo = "Reposo"; c.bando = 1;
            var atr = c.GetComponent<Atributos>(); atr.vidaMax = 60f; atr.posturaMax = 40f; atr.resistenciaMax = 999f;
            var e = c.gameObject.AddComponent<Enemigo>(); e.recompensa = 12; e.retirarTras = 2.5f;
            c.gameObject.AddComponent<IANecrofago>();
            return Prefab<Enemigo>(c, "Necrofago");
        }

        static Enemigo CrearSombra(ConjuntoMovimientos mov)
        {
            var c = Personaje("Sombriente", Vector3.zero, 0f, mov, 2.1f, 0.35f);
            ConEfectos(c, "ImpactoSombra");
            c.reposo = "Flotar"; c.bando = 1;
            var atr = c.GetComponent<Atributos>(); atr.vidaMax = 80f; atr.posturaMax = 30f; atr.resistenciaMax = 999f;
            var e = c.gameObject.AddComponent<Enemigo>(); e.recompensa = 18; e.retirarTras = 1.6f; e.hundir = 2.2f;
            c.gameObject.AddComponent<IASombra>();
            return Prefab<Enemigo>(c, "Sombra");
        }

        static Enemigo CrearJefe(ConjuntoMovimientos mov)
        {
            var c = Personaje("Lobo", Vector3.zero, 0f, mov, 2.0f, 0.45f);
            ConEfectos(c, "Impacto");
            c.armaduraAlAtacar = true; c.bando = 1;
            var atr = c.GetComponent<Atributos>(); atr.vidaMax = 450f; atr.posturaMax = 140f; atr.resistenciaMax = 999f;
            var e = c.gameObject.AddComponent<Enemigo>(); e.recompensa = 150; e.esJefe = true; e.retirarTras = 3f;
            c.gameObject.AddComponent<IAGuardian>();
            return Prefab<Enemigo>(c, "Guardian_Jefe");
        }

        // ------------------------------------------------------------- escena
        internal static void Punto(string nombre, Vector3 pos, TipoAparicion tipo, Transform padre, Vector3 mirarA = default)
        {
            var p = new GameObject(nombre).AddComponent<PuntoAparicion>();
            p.transform.SetParent(padre); p.transform.position = pos; p.tipo = tipo;
            var d = mirarA - pos; d.y = 0f;
            p.transform.rotation = Quaternion.LookRotation(d + Vector3.forward * 1e-3f);
        }

        static void Hornear(Transform escenario) => Hornear(escenario.gameObject.AddComponent<NavMeshSurface>(), Escena);

        /// <summary>Hornea el NavMesh con las colisiones de la escena y lo guarda junto a ella.</summary>
        internal static void Hornear(NavMeshSurface nav, string escena)
        {
            nav.collectObjects = CollectObjects.All;
            nav.useGeometry = UnityEngine.AI.NavMeshCollectGeometry.PhysicsColliders;
            nav.BuildNavMesh();
            var carpeta = System.IO.Path.ChangeExtension(escena, null);
            System.IO.Directory.CreateDirectory(carpeta);
            var path = $"{carpeta}/NavMesh.asset";
            AssetDatabase.DeleteAsset(path);
            AssetDatabase.CreateAsset(nav.navMeshData, path);
        }

        /// <summary>Lo que necesita cualquier escenario de oleadas: movimientos, armas, efectos y prefabs de enemigos y jefe.</summary>
        internal sealed class Partida
        {
            public ConjuntoMovimientos elfo; public List<Arma> armas; public Proyectil conjuro;
            public Enemigo necrofago, sombra, jefe;
        }

        /// <summary>Prepara los recursos y crea los prefabs (deja abierta una escena vacía).</summary>
        internal static Partida Preparar()
        {
            AssetDatabase.Refresh();
            foreach (var p in new[] { "Elfo", "Lobo", "Necrofago", "Sombriente" }) PrepararTexturas(p);
            var elfo = Existente("Elfo", TablaElfo);
            var lobo = Existente("Lobo", TablaLobo);
            var necro = CrearConjunto("Necrofago", TablaNecrofago());
            var sombra = CrearConjunto("Sombriente", TablaSombra(), new Dictionary<string, string> { ["Muerte"] = "Disolverse" });
            var armas = CrearArmas();
            ConstructorEfectos.Construir();
            ConstructorArmas.Construir();   // modelo, hueso y colocación de cada arma (usa el material de brasas de los efectos)
            var conjuro = ProyectilConjuro();
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            return new Partida { elfo = elfo, armas = armas, conjuro = conjuro, necrofago = CrearNecrofago(necro), sombra = CrearSombra(sombra), jefe = CrearJefe(lobo) };
        }

        /// <summary>El brasero de la tienda: luz que debilita a las Sombras y fuego de partículas.</summary>
        internal static void EncenderBrasero(Brasero brasero)
        {
            brasero.radioLuz = 7f;
            var fuego = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>("Assets/MidnightAsh/Efectos/Prefabs/FuegoBrasero.prefab"), brasero.transform);
            fuego.transform.position = brasero.transform.position + Vector3.up * 1.0f;
        }

        /// <summary>El jugador (elfo con su arsenal), la cámara, la tienda y el modo de oleadas. Con una cámara ya puesta en la
        /// escena (la del mapa, con su postprocesado) la reutiliza en vez de crear otra.</summary>
        internal static ModoOleadas MontarJuego(Partida p, Brasero brasero, Vector3 inicio, float yaw, Camera camara = null)
        {
            var jugador = Personaje("Elfo", inicio, yaw, p.elfo, 1.75f, 0.32f);
            var control = jugador.gameObject.AddComponent<ControlJugador>();
            ConEfectos(jugador, "Impacto");
            jugador.proyectilPrefab = p.conjuro;
            jugador.gameObject.AddComponent<Bolsa>();
            var arsenal = jugador.gameObject.AddComponent<Arsenal>(); arsenal.empunadaInicial = p.armas[0];
            if (camara)
            {
                if (!camara.GetComponent<AudioListener>()) camara.gameObject.AddComponent<AudioListener>();
                var rig = camara.gameObject.AddComponent<CamaraTercera>(); rig.jugador = jugador;
                control.camara = camara.transform; camara.tag = "MainCamera";
            }
            else CrearCamara(jugador, control);
            var tienda = new GameObject("Tienda del brasero").AddComponent<Tienda>();
            tienda.arsenal = arsenal; tienda.control = control; tienda.catalogo = p.armas;
            var modo = new GameObject("Modo oleadas").AddComponent<ModoOleadas>();
            modo.jugador = jugador; modo.control = control; modo.brasero = brasero; modo.tienda = tienda;
            modo.prefabNecrofago = p.necrofago; modo.prefabSombra = p.sombra; modo.prefabJefe = p.jefe;
            modo.gameObject.AddComponent<MenuPrincipal>();   // menú principal sobre el mapa y pausa con Esc
            return modo;
        }

        /// <summary>Guarda la escena y la pone primera (o en 'indice') en Build Settings.</summary>
        internal static void Guardar(string escena, int indice = 0)
        {
            System.IO.Directory.CreateDirectory(System.IO.Path.GetDirectoryName(escena));
            EditorSceneManager.SaveScene(EditorSceneManager.GetActiveScene(), escena);
            var escenas = EditorBuildSettings.scenes.Where(s => s.path != escena).ToList();
            escenas.Insert(System.Math.Min(indice, escenas.Count), new EditorBuildSettingsScene(escena, true));
            EditorBuildSettings.scenes = escenas.ToArray();
            AssetDatabase.SaveAssets();
        }

        [MenuItem("Midnight Ash/Crear modo de oleadas")]
        public static void Construir() => Construir(Preparar());

        internal static void Construir(Partida p)
        {
            var brasero = CrearEscenario();
            EncenderBrasero(brasero);
            var escenario = GameObject.Find("Capilla en ruinas").transform;
            var apariciones = new GameObject("Puntos de aparición").transform;
            for (int i = 0; i < 8; i++)
            {
                float a = (i * 45f + 22.5f) * Mathf.Deg2Rad;   // entre columnas
                Punto($"Aparición {i + 1}", new Vector3(Mathf.Cos(a) * 9.8f, 0, Mathf.Sin(a) * 9.8f), TipoAparicion.Cualquiera, apariciones);
            }
            foreach (var (n, pos) in new[] { ("Charco 1", new Vector3(-6f, 0, 7f)), ("Charco 2", new Vector3(6f, 0, 7f)), ("Charco 3", new Vector3(0, 0, 9.5f)),
                                           ("Charco 4", new Vector3(-9f, 0, 2f)), ("Charco 5", new Vector3(9f, 0, 2f)) })
                Punto(n, pos, TipoAparicion.Charco, apariciones);
            Punto("Jefe", new Vector3(0, 0, 8f), TipoAparicion.Jefe, apariciones);
            Hornear(escenario);
            MontarJuego(p, brasero, new Vector3(0, 0, -6f), 0f);
            Guardar(Escena);
            Debug.Log("Midnight Ash: modo de oleadas creado en " + Escena);
        }
    }
}
