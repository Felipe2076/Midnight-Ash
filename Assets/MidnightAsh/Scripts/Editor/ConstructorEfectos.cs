using System;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;
using MM = UnityEngine.ParticleSystem.MinMaxCurve;
using MG = UnityEngine.ParticleSystem.MinMaxGradient;

namespace MidnightAsh.EditorTools
{
    /// <summary>Crea los efectos del juego: texturas generadas por código, materiales con los shaders de Midnight Ash y los
    /// sistemas de partículas como prefabs, registrados en Resources/MidnightAsh/CatalogoEfectos.
    /// Menú Midnight Ash › Crear efectos (lo llama también el constructor de oleadas).</summary>
    public static class ConstructorEfectos
    {
        const string Raiz = "Assets/MidnightAsh/Efectos";
        const string CarpetaTex = Raiz + "/Texturas", CarpetaPrefabs = Raiz + "/Prefabs";
        internal const string CarpetaMat = Raiz + "/Materiales";

        // ------------------------------------------------------------- texturas
        static float Suave(float a, float b, float x) { float t = Mathf.Clamp01((x - a) / (b - a)); return t * t * (3f - 2f * t); }

        static float RuidoTileable(float x, float y, float periodo, int octavas = 4)
        {
            float v = 0f, amp = 0.5f, f = 1f;
            for (int o = 0; o < octavas; o++)
            {
                float px = x * f, py = y * f, w = periodo * f;
                float a = Mathf.PerlinNoise(px, py), b = Mathf.PerlinNoise(px - w, py), c = Mathf.PerlinNoise(px, py - w), d = Mathf.PerlinNoise(px - w, py - w);
                float tx = px / w, ty = py / w;
                v += amp * Mathf.Lerp(Mathf.Lerp(a, b, tx), Mathf.Lerp(c, d, tx), ty);
                amp *= 0.5f; f *= 2f;
            }
            return v;
        }

        static Texture2D Textura(string nombre, int w, int h, Func<float, float, Color> pixel, bool repetir = false)
        {
            System.IO.Directory.CreateDirectory(CarpetaTex);
            var t = new Texture2D(w, h, TextureFormat.RGBA32, false);
            var px = new Color[w * h];
            for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) px[y * w + x] = pixel((x + 0.5f) / w, (y + 0.5f) / h);
            t.SetPixels(px); t.Apply();
            var path = $"{CarpetaTex}/{nombre}.png";
            System.IO.File.WriteAllBytes(path, t.EncodeToPNG());
            Object.DestroyImmediate(t);
            AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport);
            var ti = (TextureImporter)AssetImporter.GetAtPath(path);
            ti.alphaSource = TextureImporterAlphaSource.FromInput; ti.alphaIsTransparency = true;
            ti.wrapMode = repetir ? TextureWrapMode.Repeat : TextureWrapMode.Clamp; ti.mipmapEnabled = true;
            ti.SaveAndReimport();
            return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
        }

        static Color Blanco(float a) => new(1f, 1f, 1f, Mathf.Clamp01(a));

        static Dictionary<string, Texture2D> CrearTexturas()
        {
            var t = new Dictionary<string, Texture2D>();
            t["Brillo"] = Textura("Brillo", 64, 64, (u, v) => { float r = Vector2.Distance(new(u, v), new(0.5f, 0.5f)) * 2f; return Blanco(Mathf.Pow(Mathf.Clamp01(1f - r), 2.2f)); });
            t["Destello"] = Textura("Destello", 128, 128, (u, v) =>
            {
                float x = u - 0.5f, y = v - 0.5f, r = Mathf.Sqrt(x * x + y * y) * 2f;
                float centro = Mathf.Pow(Mathf.Clamp01(1f - r), 3f);
                float cruz = Mathf.Exp(-Mathf.Abs(x) * 90f) * Mathf.Clamp01(1f - Mathf.Abs(y) * 2f) + Mathf.Exp(-Mathf.Abs(y) * 90f) * Mathf.Clamp01(1f - Mathf.Abs(x) * 2f);
                return Blanco(centro + cruz * 0.8f);
            });
            t["Anillo"] = Textura("Anillo", 128, 128, (u, v) => { float r = Vector2.Distance(new(u, v), new(0.5f, 0.5f)) * 2f; return Blanco(Mathf.Exp(-Mathf.Pow((r - 0.82f) / 0.07f, 2f)) * Suave(1f, 0.95f, r)); });
            t["Humo"] = Textura("Humo", 128, 128, (u, v) =>
            {
                float x = u - 0.5f, y = v - 0.5f, r = Mathf.Sqrt(x * x + y * y) * 2f;
                float n = RuidoTileable(u * 4f, v * 4f, 4f);
                float borde = 0.75f + 0.35f * (n - 0.5f);
                return Blanco(Suave(borde, borde * 0.35f, r) * (0.55f + 0.45f * n));
            });
            t["Ruido"] = Textura("Ruido", 128, 128, (u, v) => { float n = RuidoTileable(u * 6f, v * 6f, 6f); return new Color(n, n, n, 1f); }, true);
            // celdas hexagonales: bordes de Voronoi de una red triangular, repetible (8 × 4 períodos en 256 × 224)
            t["Hexagonos"] = Textura("Hexagonos", 256, 224, (u, v) =>
            {
                float px = u * 8f, py = v * 4f * 2f;   // 2 filas por período vertical
                float d1 = 99f, d2 = 99f;
                for (int fila = -1; fila <= 9; fila++)
                    for (int col = -1; col <= 9; col++)
                    {
                        float cx = col + (fila % 2 == 0 ? 0f : 0.5f), cy = fila;
                        float dx = Mathf.Repeat(px - cx + 4f, 8f) - 4f, dy = Mathf.Repeat(py - cy + 4f, 8f) - 4f;
                        float d = Mathf.Sqrt(dx * dx + dy * dy * 0.75f);
                        if (d < d1) { d2 = d1; d1 = d; } else if (d < d2) d2 = d;
                    }
                float linea = Suave(0.07f, 0f, d2 - d1);
                return new Color(1f, 1f, 1f, Mathf.Clamp01(linea + 0.12f * Suave(0.5f, 0f, d1)));
            }, true);
            // círculo de runas: dos anillos, 24 signos entre ellos y una estrella de seis puntas
            var azar = new System.Random(11);
            var trazos = new List<(Vector2 a, Vector2 b)>[24];
            for (int s = 0; s < 24; s++)
            {
                trazos[s] = new List<(Vector2, Vector2)>();
                int n = 2 + azar.Next(3);
                for (int k = 0; k < n; k++)
                    trazos[s].Add((new Vector2((float)azar.NextDouble(), (float)azar.NextDouble()), new Vector2((float)azar.NextDouble(), (float)azar.NextDouble())));
            }
            Vector2[] estrella = new Vector2[6];
            for (int i = 0; i < 6; i++) { float a = i * Mathf.PI / 3f + Mathf.PI / 2f; estrella[i] = new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * 0.68f; }
            float Segmento(Vector2 p, Vector2 a, Vector2 b) { var ab = b - a; float k = Mathf.Clamp01(Vector2.Dot(p - a, ab) / Mathf.Max(ab.sqrMagnitude, 1e-6f)); return Vector2.Distance(p, a + ab * k); }
            t["Runas"] = Textura("Runas", 512, 512, (u, v) =>
            {
                var p = new Vector2(u * 2f - 1f, v * 2f - 1f); float r = p.magnitude, ang = Mathf.Atan2(p.y, p.x);
                float a = 0f;
                a += Mathf.Exp(-Mathf.Pow((r - 0.95f) / 0.012f, 2f)) + Mathf.Exp(-Mathf.Pow((r - 0.76f) / 0.01f, 2f)) + 0.6f * Mathf.Exp(-Mathf.Pow((r - 0.22f) / 0.01f, 2f));
                if (r > 0.79f && r < 0.92f)
                {
                    float sector = Mathf.Repeat(ang / (Mathf.PI * 2f) * 24f, 24f); int s = Mathf.FloorToInt(sector) % 24;
                    var q = new Vector2((sector - s) * 0.26f / 0.13f, (r - 0.79f) / 0.13f);   // espacio local del signo, aproximadamente isótropo
                    foreach (var (ta, tb) in trazos[s])
                        a += Suave(0.06f, 0.02f, Segmento(q, new Vector2(0.15f + ta.x * 1.7f, 0.15f + ta.y * 0.7f), new Vector2(0.15f + tb.x * 1.7f, 0.15f + tb.y * 0.7f)));
                }
                for (int i = 0; i < 6; i++) a += 0.8f * Suave(0.008f, 0f, Segmento(p, estrella[i], estrella[(i + 2) % 6]));
                return Blanco(a);
            });
            return t;
        }

        // ------------------------------------------------------------- materiales
        static Material CrearMaterial(string nombre, string shader, Texture2D tex, Action<Material> extra = null)
        {
            System.IO.Directory.CreateDirectory(CarpetaMat);
            var path = $"{CarpetaMat}/{nombre}.mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            var sh = Shader.Find(shader);
            if (!sh) throw new Exception($"Midnight Ash: no se encuentra el shader {shader}");
            if (!m) { m = new Material(sh); AssetDatabase.CreateAsset(m, path); }
            m.shader = sh; if (tex) m.mainTexture = tex;
            extra?.Invoke(m);
            EditorUtility.SetDirty(m);
            return m;
        }

        // ------------------------------------------------------------- piezas de partículas
        static GameObject raizActual;

        internal static ParticleSystem PS(string nombre, Material mat, Transform padre = null)
        {
            var go = new GameObject(nombre); go.transform.SetParent(padre ? padre : raizActual.transform, false);
            var ps = go.AddComponent<ParticleSystem>();
            ps.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            var r = go.GetComponent<ParticleSystemRenderer>(); r.sharedMaterial = mat; r.renderMode = ParticleSystemRenderMode.Billboard;
            var main = ps.main; main.playOnAwake = true; main.loop = false; main.duration = 1f; main.simulationSpace = ParticleSystemSimulationSpace.World;
            main.startRotation = new MM(0f, Mathf.PI * 2f); main.scalingMode = ParticleSystemScalingMode.Hierarchy;
            var sh = ps.shape; sh.enabled = false;
            var em = ps.emission; em.rateOverTime = 0f;
            return ps;
        }

        internal static ParticleSystem Base(this ParticleSystem ps, float vida0, float vida1, float vel0, float vel1, float tam0, float tam1, Color c0, Color c1,
                                   float gravedad = 0f, int max = 200, float duracion = 1f, bool bucle = false)
        {
            var m = ps.main; m.duration = duracion; m.loop = bucle;
            m.startLifetime = new MM(vida0, vida1); m.startSpeed = new MM(vel0, vel1); m.startSize = new MM(tam0, tam1);
            m.startColor = new MG(c0, c1); m.gravityModifier = gravedad; m.maxParticles = max;
            return ps;
        }

        static ParticleSystem Rafaga(this ParticleSystem ps, int n, float t = 0f) { var e = ps.emission; e.SetBursts(new[] { new ParticleSystem.Burst(t, (short)n) }); return ps; }
        internal static ParticleSystem Ritmo(this ParticleSystem ps, float r) { var e = ps.emission; e.rateOverTime = r; return ps; }
        internal static ParticleSystem Local(this ParticleSystem ps) { var m = ps.main; m.simulationSpace = ParticleSystemSimulationSpace.Local; return ps; }
        static ParticleSystem Retraso(this ParticleSystem ps, float d) { var m = ps.main; m.startDelay = d; return ps; }

        internal static ParticleSystem Forma(this ParticleSystem ps, ParticleSystemShapeType tipo, float radio, float angulo = 25f, float grosor = 1f, Vector3 rot = default, float arco = 360f)
        {
            var s = ps.shape; s.enabled = true; s.shapeType = tipo; s.radius = radio; s.angle = angulo; s.radiusThickness = grosor; s.rotation = rot; s.arc = arco;
            return ps;
        }

        internal static ParticleSystem Caja(this ParticleSystem ps, Vector3 tam, Vector3 pos) { var s = ps.shape; s.scale = tam; s.position = pos; return ps; }

        internal static Gradient Grad(params (Color c, float a, float t)[] p)
        {
            var g = new Gradient();
            var cs = new GradientColorKey[p.Length]; var al = new GradientAlphaKey[p.Length];
            for (int i = 0; i < p.Length; i++) { cs[i] = new GradientColorKey(p[i].c, p[i].t); al[i] = new GradientAlphaKey(p[i].a, p[i].t); }
            g.SetKeys(cs, al); return g;
        }

        internal static ParticleSystem ColorVida(this ParticleSystem ps, Gradient g) { var c = ps.colorOverLifetime; c.enabled = true; c.color = new MG(g); return ps; }
        internal static ParticleSystem Tam(this ParticleSystem ps, params (float t, float v)[] k)
        {
            var s = ps.sizeOverLifetime; s.enabled = true;
            var curva = new AnimationCurve(); foreach (var (t, v) in k) curva.AddKey(t, v);
            s.size = new MM(1f, curva); return ps;
        }
        internal static ParticleSystem Ruido(this ParticleSystem ps, float fuerza, float frecuencia = 0.8f) { var n = ps.noise; n.enabled = true; n.strength = fuerza; n.frequency = frecuencia; n.scrollSpeed = 0.4f; return ps; }
        static ParticleSystem Freno(this ParticleSystem ps, float arrastre) { var l = ps.limitVelocityOverLifetime; l.enabled = true; l.drag = arrastre; l.multiplyDragByParticleSize = false; return ps; }
        /// <summary>Sale de la superficie del personaje (EscudoCuerpo le asigna su malla al aparecer).</summary>
        static ParticleSystem DePiel(this ParticleSystem ps, float separacion = 0.02f)
        {
            var s = ps.shape; s.enabled = true; s.shapeType = ParticleSystemShapeType.SkinnedMeshRenderer; s.meshShapeType = ParticleSystemMeshShapeType.Triangle;
            s.useMeshColors = false; s.normalOffset = separacion; return ps;
        }
        internal static ParticleSystem Vel(this ParticleSystem ps, Vector3 v, float orbitaY = 0f, bool local = true)
        {
            var o = ps.velocityOverLifetime; o.enabled = true; o.space = local ? ParticleSystemSimulationSpace.Local : ParticleSystemSimulationSpace.World;
            o.x = new MM(v.x); o.y = new MM(v.y); o.z = new MM(v.z);
            o.orbitalX = new MM(0f); o.orbitalY = new MM(orbitaY); o.orbitalZ = new MM(0f);
            return ps;
        }
        static ParticleSystem Giro(this ParticleSystem ps, float a, float b) { var r = ps.rotationOverLifetime; r.enabled = true; r.z = new MM(a * Mathf.Deg2Rad, b * Mathf.Deg2Rad); return ps; }
        internal static ParticleSystem Estirar(this ParticleSystem ps, float porVelocidad, float largo = 1f)
        {
            var r = ps.GetComponent<ParticleSystemRenderer>(); r.renderMode = ParticleSystemRenderMode.Stretch; r.velocityScale = porVelocidad; r.lengthScale = largo; return ps;
        }
        static ParticleSystem Plano(this ParticleSystem ps) { ps.GetComponent<ParticleSystemRenderer>().renderMode = ParticleSystemRenderMode.HorizontalBillboard; return ps; }
        static ParticleSystem Choque(this ParticleSystem ps, float rebote = 0.25f)
        {
            var c = ps.collision; c.enabled = true; c.type = ParticleSystemCollisionType.World; c.mode = ParticleSystemCollisionMode.Collision3D;
            c.bounce = rebote; c.dampen = 0.6f; c.lifetimeLoss = 0.1f; c.quality = ParticleSystemCollisionQuality.Medium; return ps;
        }
        static ParticleSystem Orden(this ParticleSystem ps, int o) { ps.GetComponent<ParticleSystemRenderer>().sortingFudge = o; return ps; }

        internal static Light Luz(string nombre, Color c, float intensidad, float rango, Vector3 pos, float fugaz = 0f, bool parpadeo = false, Transform padre = null)
        {
            var go = new GameObject(nombre); go.transform.SetParent(padre ? padre : raizActual.transform, false); go.transform.localPosition = pos;
            var l = go.AddComponent<Light>(); l.type = LightType.Point; l.color = c; l.intensity = intensidad; l.range = rango; l.shadows = LightShadows.None;
            if (fugaz > 0f) { var f = go.AddComponent<LuzFugaz>(); f.intensidad = intensidad; f.duracion = fugaz; }
            if (parpadeo) { var p = go.AddComponent<Parpadeo>(); p.intensidad = intensidad; }
            return l;
        }

        static GameObject Plano(string nombre, Material mat, float tam, Vector3 pos, float giro = 0f, Transform padre = null)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Quad); go.name = nombre;
            Object.DestroyImmediate(go.GetComponent<Collider>());
            go.transform.SetParent(padre ? padre : raizActual.transform, false);
            go.transform.localPosition = pos; go.transform.localRotation = Quaternion.Euler(90f, 0f, 0f); go.transform.localScale = Vector3.one * tam;
            var r = go.GetComponent<MeshRenderer>(); r.sharedMaterial = mat; r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; r.receiveShadows = false;
            if (giro != 0f) { var g = go.AddComponent<Girar>(); g.eje = Vector3.forward; g.velocidad = giro; }
            return go;
        }

        static readonly List<CatalogoEfectos.Entrada> entradas = new();

        static void Efecto(string nombre, float vida, Action construir)
        {
            raizActual = new GameObject(nombre);
            construir();
            System.IO.Directory.CreateDirectory(CarpetaPrefabs);
            var prefab = PrefabUtility.SaveAsPrefabAsset(raizActual, $"{CarpetaPrefabs}/{nombre}.prefab");
            Object.DestroyImmediate(raizActual); raizActual = null;
            entradas.Add(new CatalogoEfectos.Entrada { nombre = nombre, prefab = prefab, vida = vida });
        }

        static Color C(float r, float g, float b, float a = 1f) => new(r, g, b, a);

        // ------------------------------------------------------------- efectos
        [MenuItem("Midnight Ash/Crear efectos")]
        public static void Construir()
        {
            var tex = CrearTexturas();
            var brillo = CrearMaterial("Aditiva_Brillo", "MidnightAsh/ParticulaAditiva", tex["Brillo"]);
            var destello = CrearMaterial("Aditiva_Destello", "MidnightAsh/ParticulaAditiva", tex["Destello"], m => m.SetFloat("_Intensidad", 2.2f));
            var anillo = CrearMaterial("Aditiva_Anillo", "MidnightAsh/ParticulaAditiva", tex["Anillo"]);
            var runas = CrearMaterial("Aditiva_Runas", "MidnightAsh/ParticulaAditiva", tex["Runas"], m => { m.SetFloat("_Intensidad", 1.8f); m.SetColor("_Color", C(0.55f, 0.85f, 1f)); });
            var runasVerdes = CrearMaterial("Aditiva_RunasCuracion", "MidnightAsh/ParticulaAditiva", tex["Runas"], m => { m.SetFloat("_Intensidad", 1.4f); m.SetColor("_Color", C(0.55f, 1f, 0.7f)); });
            var humo = CrearMaterial("Alfa_Humo", "MidnightAsh/ParticulaAlfa", tex["Humo"]);
            var cupula = CrearMaterial("Barrera", "MidnightAsh/Barrera", null, m =>
            {
                m.SetTexture("_Ruido", tex["Ruido"]);
                m.SetColor("_Color", C(0.42f, 0.78f, 1f)); m.SetColor("_ColorBorde", C(1f, 0.9f, 0.68f));
                m.SetFloat("_Grosor", 0.022f); m.SetFloat("_Fresnel", 2.8f); m.SetFloat("_Intensidad", 1.25f); m.SetFloat("_Alto", 1.85f);
            });
            var charco = CrearMaterial("Charco", "MidnightAsh/Charco", null, m => m.SetTexture("_Ruido", tex["Ruido"]));
            entradas.Clear();
            var azulMagia = C(0.55f, 0.85f, 1f); var oro = C(1f, 0.8f, 0.4f); var violeta = C(0.62f, 0.42f, 1f);

            // ---- golpes
            Efecto("Impacto", 1.2f, () =>
            {
                PS("Chispas", brillo).Base(0.12f, 0.32f, 3f, 8f, 0.03f, 0.07f, C(1f, 0.95f, 0.8f), C(1f, 0.7f, 0.35f), 0.8f).Rafaga(18)
                    .Forma(ParticleSystemShapeType.Cone, 0.05f, 40f, rot: new Vector3(0f, 180f, 0f)).Estirar(0.05f, 1.5f).Freno(3f)
                    .ColorVida(Grad((C(1f, 1f, 0.9f), 1f, 0f), (C(1f, 0.6f, 0.2f), 1f, 0.5f), (C(0.8f, 0.2f, 0.05f), 0f, 1f)));
                PS("Fogonazo", destello).Base(0.06f, 0.1f, 0f, 0f, 0.5f, 0.7f, C(1f, 0.9f, 0.7f), C(1f, 0.8f, 0.6f)).Rafaga(1).Tam((0f, 0.6f), (1f, 1.2f)).ColorVida(Grad((UnityEngine.Color.white, 1f, 0f), (UnityEngine.Color.white, 0f, 1f)));
                PS("Polvo", humo).Base(0.35f, 0.6f, 0.4f, 1.2f, 0.25f, 0.45f, C(0.45f, 0.42f, 0.4f, 0.5f), C(0.3f, 0.28f, 0.27f, 0.4f)).Rafaga(4)
                    .Forma(ParticleSystemShapeType.Sphere, 0.1f).Tam((0f, 0.6f), (1f, 1.6f)).ColorVida(Grad((UnityEngine.Color.white, 0.6f, 0f), (UnityEngine.Color.white, 0f, 1f)));
            });
            Efecto("ImpactoPodrido", 1.4f, () =>
            {
                PS("Salpicadura", humo).Base(0.5f, 0.9f, 2f, 5f, 0.06f, 0.14f, C(0.42f, 0.45f, 0.18f), C(0.3f, 0.12f, 0.1f), 1.6f).Rafaga(16)
                    .Forma(ParticleSystemShapeType.Cone, 0.08f, 50f, rot: new Vector3(0f, 180f, 0f)).Choque(0.1f).ColorVida(Grad((UnityEngine.Color.white, 1f, 0f), (UnityEngine.Color.white, 1f, 0.7f), (UnityEngine.Color.white, 0f, 1f)));
                PS("Chispas", brillo).Base(0.1f, 0.25f, 2f, 5f, 0.03f, 0.05f, C(0.85f, 1f, 0.4f), C(1f, 0.75f, 0.3f), 0.5f).Rafaga(10)
                    .Forma(ParticleSystemShapeType.Cone, 0.05f, 45f, rot: new Vector3(0f, 180f, 0f)).Estirar(0.05f, 1.2f);
                PS("Gas", humo).Base(0.6f, 1f, 0.3f, 0.8f, 0.35f, 0.6f, C(0.55f, 0.6f, 0.3f, 0.35f), C(0.4f, 0.45f, 0.2f, 0.3f)).Rafaga(5).Forma(ParticleSystemShapeType.Sphere, 0.15f)
                    .Tam((0f, 0.6f), (1f, 1.8f)).ColorVida(Grad((UnityEngine.Color.white, 0.5f, 0f), (UnityEngine.Color.white, 0f, 1f)));
            });
            Efecto("ImpactoSombra", 1.2f, () =>
            {
                PS("Jirones", humo).Base(0.4f, 0.8f, 1f, 3f, 0.25f, 0.5f, C(0.05f, 0.03f, 0.09f, 0.85f), C(0.12f, 0.06f, 0.2f, 0.8f)).Rafaga(10)
                    .Forma(ParticleSystemShapeType.Sphere, 0.15f).Freno(2f).Ruido(0.6f).Tam((0f, 0.5f), (1f, 1.5f)).ColorVida(Grad((UnityEngine.Color.white, 0.9f, 0f), (UnityEngine.Color.white, 0f, 1f)));
                PS("Chispas violetas", brillo).Base(0.2f, 0.45f, 2f, 6f, 0.03f, 0.06f, violeta, C(0.8f, 0.6f, 1f)).Rafaga(14)
                    .Forma(ParticleSystemShapeType.Sphere, 0.1f).Estirar(0.05f, 1.2f).Freno(2.5f).ColorVida(Grad((UnityEngine.Color.white, 1f, 0f), (UnityEngine.Color.white, 0f, 1f)));
            });
            Efecto("PosturaRota", 1.5f, () =>
            {
                PS("Onda", anillo).Base(0.3f, 0.3f, 0f, 0f, 0.4f, 0.4f, oro, oro).Rafaga(1).Tam((0f, 0.3f), (1f, 4.5f)).ColorVida(Grad((UnityEngine.Color.white, 1f, 0f), (UnityEngine.Color.white, 0f, 1f)));
                PS("Esquirlas", brillo).Base(0.25f, 0.55f, 4f, 10f, 0.04f, 0.08f, C(1f, 0.95f, 0.75f), oro, 1f).Rafaga(32)
                    .Forma(ParticleSystemShapeType.Sphere, 0.1f).Estirar(0.04f, 2f).Freno(2.5f).ColorVida(Grad((UnityEngine.Color.white, 1f, 0f), (C(1f, 0.6f, 0.2f), 0f, 1f)));
                PS("Fogonazo", destello).Base(0.1f, 0.14f, 0f, 0f, 1.4f, 1.6f, oro, UnityEngine.Color.white).Rafaga(1).ColorVida(Grad((UnityEngine.Color.white, 1f, 0f), (UnityEngine.Color.white, 0f, 1f)));
                Luz("Luz", oro, 5f, 5f, Vector3.zero, 0.3f);
            });
            Efecto("Parry", 1.2f, () =>
            {
                PS("Destello", destello).Base(0.14f, 0.18f, 0f, 0f, 1.6f, 1.8f, C(1f, 0.95f, 0.75f), C(1f, 0.85f, 0.5f)).Rafaga(1).Tam((0f, 0.5f), (0.3f, 1.2f), (1f, 0.8f))
                    .ColorVida(Grad((UnityEngine.Color.white, 1f, 0f), (UnityEngine.Color.white, 0f, 1f)));
                PS("Onda", anillo).Base(0.28f, 0.28f, 0f, 0f, 0.3f, 0.3f, oro, oro).Rafaga(1).Tam((0f, 0.3f), (1f, 3.2f)).ColorVida(Grad((UnityEngine.Color.white, 1f, 0f), (UnityEngine.Color.white, 0f, 1f)));
                PS("Chispas", brillo).Base(0.2f, 0.45f, 3f, 9f, 0.03f, 0.06f, C(1f, 0.98f, 0.85f), oro, 0.6f).Rafaga(26)
                    .Forma(ParticleSystemShapeType.Sphere, 0.05f).Estirar(0.05f, 1.6f).Freno(3f).ColorVida(Grad((UnityEngine.Color.white, 1f, 0f), (C(1f, 0.6f, 0.2f), 0f, 1f)));
                Luz("Luz", C(1f, 0.85f, 0.5f), 6f, 6f, Vector3.zero, 0.3f);
            });

            // ---- Barrera del elfo
            Efecto("Barrera", 0f, () =>
            {
                // piel de energía ceñida al cuerpo (la malla del personaje otra vez, hinchada): EscudoCuerpo la pone y la quita
                var piel = new GameObject("Piel"); piel.transform.SetParent(raizActual.transform, false);
                piel.AddComponent<EscudoCuerpo>().material = cupula;
                PS("Corrientes", brillo).Base(0.4f, 0.75f, 0.02f, 0.08f, 0.02f, 0.042f, azulMagia, C(1f, 0.95f, 0.85f), -0.14f, 500, 1f, true).Ritmo(120)
                    .DePiel().Estirar(0.12f, 1.1f).Ruido(0.06f, 1.4f)
                    .ColorVida(Grad((UnityEngine.Color.white, 0f, 0f), (UnityEngine.Color.white, 1f, 0.2f), (azulMagia, 0f, 1f)));
                PS("Chispas doradas", brillo).Base(0.25f, 0.55f, 0.25f, 0.7f, 0.008f, 0.016f, oro, C(1f, 0.95f, 0.7f), 0.35f, 90, 1f, true).Ritmo(12)
                    .DePiel(0.03f).Estirar(0.06f, 1.2f).Freno(2f)
                    .ColorVida(Grad((UnityEngine.Color.white, 1f, 0f), (oro, 0.8f, 0.5f), (C(1f, 0.5f, 0.2f), 0f, 1f)));
                PS("Alzar", brillo).Base(0.3f, 0.55f, 0.5f, 1.4f, 0.014f, 0.03f, azulMagia, UnityEngine.Color.white, -0.3f, 220).Rafaga(130)
                    .DePiel().Estirar(0.1f, 1.3f).Freno(2.5f)
                    .ColorVida(Grad((UnityEngine.Color.white, 1f, 0f), (azulMagia, 0.7f, 0.5f), (azulMagia, 0f, 1f)));
                Plano("Suelo", anillo, 1.25f, new Vector3(0f, 0.025f, 0f));
                Luz("Luz", azulMagia, 1.1f, 3.5f, new Vector3(0f, 1f, 0f));
            });
            Efecto("Bloqueo", 1f, () =>
            {
                PS("Chispas", brillo).Base(0.15f, 0.35f, 2f, 6f, 0.03f, 0.06f, azulMagia, UnityEngine.Color.white, 0.4f).Rafaga(16)
                    .Forma(ParticleSystemShapeType.Hemisphere, 0.05f, rot: new Vector3(0f, 180f, 0f)).Estirar(0.05f, 1.4f).Freno(3f);
                PS("Onda", anillo).Base(0.22f, 0.22f, 0f, 0f, 0.2f, 0.2f, azulMagia, UnityEngine.Color.white).Rafaga(1).Tam((0f, 0.3f), (1f, 1.6f)).ColorVida(Grad((UnityEngine.Color.white, 1f, 0f), (UnityEngine.Color.white, 0f, 1f)));
                PS("Fogonazo", destello).Base(0.06f, 0.08f, 0f, 0f, 0.32f, 0.38f, azulMagia, UnityEngine.Color.white).Rafaga(1);   // breve: la onda de la piel cuenta el golpe
                PS("Astillas doradas", brillo).Base(0.2f, 0.45f, 1.5f, 4f, 0.01f, 0.02f, oro, C(1f, 0.95f, 0.7f), 0.8f).Rafaga(10)
                    .Forma(ParticleSystemShapeType.Hemisphere, 0.05f, rot: new Vector3(0f, 180f, 0f)).Estirar(0.04f, 1.3f).Freno(2f);
            });

            // ---- Conjuro (estelas y explosiones)
            void Estela(string nombre, Color nucleo, Color cola, bool brasas)
            {
                Efecto(nombre, 0f, () =>
                {
                    PS("Nucleo", destello).Base(0.06f, 0.08f, 0f, 0f, 0.55f, 0.65f, nucleo, UnityEngine.Color.white, 0f, 20, 1f, true).Ritmo(60).Local();
                    PS("Cola", brillo).Base(0.18f, 0.32f, 0f, 0.2f, 0.18f, 0.3f, nucleo, cola, 0f, 200, 1f, true).Ritmo(140)
                        .Forma(ParticleSystemShapeType.Sphere, 0.06f).Tam((0f, 1f), (1f, 0f)).ColorVida(Grad((UnityEngine.Color.white, 1f, 0f), (cola, 0f, 1f)));
                    var ch = PS("Chispas", brillo).Base(0.2f, 0.45f, 0.5f, 2f, 0.02f, 0.045f, nucleo, cola, brasas ? -0.3f : 0f, 80, 1f, true).Ritmo(brasas ? 45 : 25)
                        .Forma(ParticleSystemShapeType.Sphere, 0.12f).Ruido(0.8f).ColorVida(Grad((UnityEngine.Color.white, 1f, 0f), (UnityEngine.Color.white, 0f, 1f)));
                    if (brasas) ch.Estirar(0.08f, 1f);
                    Luz("Luz", nucleo, 2.5f, 3.5f, Vector3.zero);
                });
            }
            Estela("EstelaConjuro", azulMagia, C(0.25f, 0.45f, 1f), false);
            Estela("EstelaLuz", C(1f, 0.97f, 0.85f), C(1f, 0.85f, 0.5f), false);
            Estela("EstelaBrasa", C(1f, 0.6f, 0.2f), C(0.9f, 0.2f, 0.05f), true);
            void ImpactoMagico(string nombre, Color c, Color c2)
            {
                Efecto(nombre, 1.5f, () =>
                {
                    PS("Fogonazo", destello).Base(0.1f, 0.12f, 0f, 0f, 1.6f, 1.8f, c, UnityEngine.Color.white).Rafaga(1).ColorVida(Grad((UnityEngine.Color.white, 1f, 0f), (UnityEngine.Color.white, 0f, 1f)));
                    PS("Onda", anillo).Base(0.3f, 0.3f, 0f, 0f, 0.3f, 0.3f, c, c2).Rafaga(1).Tam((0f, 0.3f), (1f, 2.8f)).ColorVida(Grad((UnityEngine.Color.white, 1f, 0f), (UnityEngine.Color.white, 0f, 1f)));
                    PS("Chispas", brillo).Base(0.25f, 0.6f, 2f, 7f, 0.03f, 0.07f, c, c2, 0.3f).Rafaga(30).Forma(ParticleSystemShapeType.Sphere, 0.08f)
                        .Estirar(0.05f, 1.4f).Freno(2.5f).ColorVida(Grad((UnityEngine.Color.white, 1f, 0f), (UnityEngine.Color.white, 0f, 1f)));
                    PS("Motas", brillo).Base(0.6f, 1.1f, 0.2f, 0.8f, 0.04f, 0.08f, c, c2, -0.1f).Rafaga(14).Forma(ParticleSystemShapeType.Sphere, 0.3f).Ruido(0.5f)
                        .ColorVida(Grad((UnityEngine.Color.white, 1f, 0f), (UnityEngine.Color.white, 0f, 1f)));
                    Luz("Luz", c, 4f, 5f, Vector3.zero, 0.35f);
                });
            }
            ImpactoMagico("ImpactoConjuro", azulMagia, C(0.3f, 0.5f, 1f));
            ImpactoMagico("ImpactoLuz", C(1f, 0.96f, 0.85f), oro);
            Efecto("ExplosionConjuro", 2.5f, () =>
            {
                PS("Fogonazo", destello).Base(0.12f, 0.14f, 0f, 0f, 3f, 3.4f, C(1f, 0.8f, 0.5f), UnityEngine.Color.white).Rafaga(1);
                PS("Bola de fuego", brillo).Base(0.35f, 0.7f, 1f, 4f, 0.5f, 1f, C(1f, 0.75f, 0.3f), C(1f, 0.4f, 0.1f)).Rafaga(22).Forma(ParticleSystemShapeType.Sphere, 0.25f)
                    .Freno(4f).Tam((0f, 0.5f), (0.3f, 1.2f), (1f, 1.6f)).ColorVida(Grad((C(1f, 0.95f, 0.7f), 1f, 0f), (C(1f, 0.45f, 0.1f), 0.8f, 0.4f), (C(0.4f, 0.1f, 0.05f), 0f, 1f)));
                PS("Brasas", brillo).Base(0.5f, 1.2f, 3f, 9f, 0.03f, 0.07f, C(1f, 0.8f, 0.4f), C(1f, 0.4f, 0.1f), 0.9f).Rafaga(40).Forma(ParticleSystemShapeType.Sphere, 0.2f)
                    .Estirar(0.04f, 1.2f).Freno(1.5f).Choque(0.3f);
                PS("Humo", humo).Base(1.2f, 2f, 0.5f, 1.5f, 0.7f, 1.2f, C(0.2f, 0.17f, 0.15f, 0.6f), C(0.12f, 0.1f, 0.1f, 0.5f), -0.05f).Rafaga(8).Forma(ParticleSystemShapeType.Sphere, 0.4f)
                    .Retraso(0.08f).Tam((0f, 0.5f), (1f, 2.2f)).Ruido(0.3f).ColorVida(Grad((UnityEngine.Color.white, 0f, 0f), (UnityEngine.Color.white, 0.8f, 0.15f), (UnityEngine.Color.white, 0f, 1f)));
                PS("Onda", anillo).Base(0.4f, 0.4f, 0f, 0f, 0.5f, 0.5f, C(1f, 0.6f, 0.2f), C(1f, 0.6f, 0.2f)).Rafaga(1).Tam((0f, 0.3f), (1f, 6f)).ColorVida(Grad((UnityEngine.Color.white, 1f, 0f), (UnityEngine.Color.white, 0f, 1f)));
                Luz("Luz", C(1f, 0.6f, 0.25f), 7f, 7f, Vector3.zero, 0.45f);
            });

            // ---- armas y curación
            Efecto("Quemadura", 4f, () =>
            {
                PS("Llamas", brillo).Base(0.35f, 0.6f, 0.3f, 0.8f, 0.12f, 0.26f, C(1f, 0.7f, 0.25f), C(1f, 0.35f, 0.08f), -0.4f, 80, 1f, true).Ritmo(22)
                    .Forma(ParticleSystemShapeType.Sphere, 0.25f).Tam((0f, 0.5f), (0.3f, 1f), (1f, 0f)).ColorVida(Grad((C(1f, 0.9f, 0.5f), 0f, 0f), (C(1f, 0.5f, 0.1f), 1f, 0.2f), (C(0.6f, 0.1f, 0.05f), 0f, 1f)));
                PS("Brasas", brillo).Base(0.6f, 1.2f, 0.5f, 1.5f, 0.02f, 0.04f, C(1f, 0.8f, 0.4f), C(1f, 0.4f, 0.1f), -0.25f, 60, 1f, true).Ritmo(10)
                    .Forma(ParticleSystemShapeType.Sphere, 0.3f).Ruido(1f, 1.2f).ColorVida(Grad((UnityEngine.Color.white, 1f, 0f), (UnityEngine.Color.white, 0f, 1f)));
                Luz("Luz", C(1f, 0.5f, 0.15f), 1.6f, 2.5f, Vector3.zero, 0f, true);
            });
            Efecto("Canalizacion", 0f, () =>
            {
                var verde = C(0.55f, 1f, 0.7f);
                var r = Plano("Runas", runasVerdes, 2.2f, new Vector3(0f, 0.03f, 0f), -25f);
                r.GetComponent<MeshRenderer>().sharedMaterial = runasVerdes;
                PS("Motas", brillo).Base(1f, 1.6f, 0.4f, 1f, 0.03f, 0.07f, verde, C(1f, 1f, 0.85f), -0.1f, 150, 1f, true).Ritmo(45)
                    .Forma(ParticleSystemShapeType.Circle, 0.85f, rot: new Vector3(-90f, 0f, 0f)).Vel(new Vector3(0f, 0.4f, 0f), 1.4f).Local().Ruido(0.2f)
                    .ColorVida(Grad((UnityEngine.Color.white, 0f, 0f), (UnityEngine.Color.white, 1f, 0.25f), (UnityEngine.Color.white, 0f, 1f)));
                Luz("Luz", verde, 1.6f, 3.5f, new Vector3(0f, 0.6f, 0f));
            });
            Efecto("Mejora", 2.2f, () =>
            {
                PS("Espiral", brillo).Base(0.9f, 1.4f, 0.1f, 0.3f, 0.04f, 0.08f, oro, C(1f, 0.95f, 0.8f), -0.2f).Rafaga(45)
                    .Forma(ParticleSystemShapeType.Circle, 0.6f, rot: new Vector3(-90f, 0f, 0f)).Vel(new Vector3(0f, 1.6f, 0f), 3.5f).Local()
                    .ColorVida(Grad((UnityEngine.Color.white, 1f, 0f), (UnityEngine.Color.white, 1f, 0.6f), (UnityEngine.Color.white, 0f, 1f))).transform.localPosition = new Vector3(0f, -1.05f, 0f);
                PS("Destello", destello).Base(0.25f, 0.3f, 0f, 0f, 0.8f, 0.95f, oro, UnityEngine.Color.white).Rafaga(1).ColorVida(Grad((UnityEngine.Color.white, 1f, 0f), (UnityEngine.Color.white, 0f, 1f)));
                PS("Onda", anillo).Base(0.5f, 0.5f, 0f, 0f, 0.5f, 0.5f, oro, oro).Rafaga(1).Plano().Tam((0f, 0.3f), (1f, 4f)).ColorVida(Grad((UnityEngine.Color.white, 1f, 0f), (UnityEngine.Color.white, 0f, 1f)))
                    .transform.localPosition = new Vector3(0f, -1.05f, 0f);
                Luz("Luz", oro, 1.8f, 3.5f, Vector3.zero, 0.8f);
            });

            // ---- ceniza
            Efecto("OrbeCeniza", 0f, () =>
            {
                PS("Nucleo", destello).Base(0.08f, 0.1f, 0f, 0f, 0.3f, 0.36f, C(1f, 0.85f, 0.5f), C(1f, 0.7f, 0.3f), 0f, 20, 1f, true).Ritmo(40).Local();
                PS("Estela", brillo).Base(0.2f, 0.35f, 0f, 0.1f, 0.1f, 0.16f, C(1f, 0.7f, 0.3f), C(1f, 0.45f, 0.1f), 0f, 100, 1f, true).Ritmo(60)
                    .Tam((0f, 1f), (1f, 0f)).ColorVida(Grad((UnityEngine.Color.white, 1f, 0f), (UnityEngine.Color.white, 0f, 1f)));
                Luz("Luz", C(1f, 0.6f, 0.25f), 1.2f, 1.8f, Vector3.zero);
            });
            Efecto("RecogerCeniza", 1f, () =>
            {
                PS("Chispas", brillo).Base(0.2f, 0.4f, 1f, 3f, 0.03f, 0.05f, C(1f, 0.85f, 0.5f), C(1f, 0.6f, 0.2f), -0.2f).Rafaga(10).Forma(ParticleSystemShapeType.Sphere, 0.1f)
                    .ColorVida(Grad((UnityEngine.Color.white, 1f, 0f), (UnityEngine.Color.white, 0f, 1f)));
                PS("Destello", destello).Base(0.1f, 0.12f, 0f, 0f, 0.5f, 0.6f, oro, UnityEngine.Color.white).Rafaga(1);
            });

            // ---- Necrófago
            Efecto("ExplosionNecrofago", 6f, () =>
            {
                var acido = C(0.85f, 1f, 0.3f);
                PS("Fogonazo", destello).Base(0.12f, 0.15f, 0f, 0f, 5f, 5.5f, C(1f, 1f, 0.7f), UnityEngine.Color.white).Rafaga(1);
                PS("Bola", brillo).Base(0.45f, 0.85f, 2f, 6.5f, 0.7f, 1.4f, C(1f, 0.95f, 0.5f), acido).Rafaga(34).Forma(ParticleSystemShapeType.Sphere, 0.4f)
                    .Freno(4.5f).Tam((0f, 0.4f), (0.3f, 1.3f), (1f, 1.8f))
                    .ColorVida(Grad((C(1f, 1f, 0.75f), 1f, 0f), (C(0.85f, 0.95f, 0.25f), 0.9f, 0.3f), (C(0.9f, 0.45f, 0.1f), 0.6f, 0.6f), (C(0.25f, 0.2f, 0.1f), 0f, 1f)));
                PS("Restos", humo).Base(1f, 1.7f, 4f, 10f, 0.07f, 0.16f, C(0.38f, 0.34f, 0.2f), C(0.35f, 0.1f, 0.08f), 1.6f, 60).Rafaga(26).Forma(ParticleSystemShapeType.Sphere, 0.3f)
                    .Choque(0.2f).ColorVida(Grad((UnityEngine.Color.white, 1f, 0f), (UnityEngine.Color.white, 1f, 0.8f), (UnityEngine.Color.white, 0f, 1f)));
                PS("Chispas", brillo).Base(0.4f, 0.9f, 5f, 12f, 0.03f, 0.07f, acido, C(1f, 0.6f, 0.2f), 1f).Rafaga(45).Forma(ParticleSystemShapeType.Sphere, 0.3f)
                    .Estirar(0.04f, 1.5f).Freno(1.5f);
                PS("Humo", humo).Base(1.6f, 2.8f, 0.6f, 2f, 1f, 1.8f, C(0.3f, 0.32f, 0.18f, 0.75f), C(0.18f, 0.18f, 0.12f, 0.7f), -0.06f, 40).Rafaga(14)
                    .Forma(ParticleSystemShapeType.Sphere, 0.6f).Retraso(0.1f).Freno(1.2f).Ruido(0.4f).Tam((0f, 0.5f), (1f, 2.6f))
                    .ColorVida(Grad((UnityEngine.Color.white, 0f, 0f), (UnityEngine.Color.white, 0.85f, 0.12f), (UnityEngine.Color.white, 0f, 1f)));
                PS("Gas", humo).Base(3f, 4f, 0.1f, 0.4f, 2f, 3.4f, C(0.6f, 0.7f, 0.25f, 0.3f), C(0.45f, 0.5f, 0.2f, 0.25f), -0.01f, 20).Rafaga(9)
                    .Forma(ParticleSystemShapeType.Circle, 2f, rot: new Vector3(-90f, 0f, 0f)).Retraso(0.25f).Ruido(0.2f)
                    .ColorVida(Grad((UnityEngine.Color.white, 0f, 0f), (UnityEngine.Color.white, 0.6f, 0.2f), (UnityEngine.Color.white, 0f, 1f))).transform.localPosition = new Vector3(0f, -0.6f, 0f);
                PS("Onda", anillo).Base(0.45f, 0.45f, 0f, 0f, 0.6f, 0.6f, acido, acido).Rafaga(1).Plano().Tam((0f, 0.2f), (1f, 7.5f))
                    .ColorVida(Grad((UnityEngine.Color.white, 1f, 0f), (UnityEngine.Color.white, 0f, 1f))).transform.localPosition = new Vector3(0f, -0.95f, 0f);
                Luz("Luz", C(0.9f, 1f, 0.5f), 9f, 10f, Vector3.zero, 0.55f);
            });

            // ---- Sombra
            GameObject Puddle(Transform padre, float tam, float aviso)
            {
                var q = Plano("Charco", charco, tam, new Vector3(0f, 0.015f, 0f), 0f, padre);
                var c = q.AddComponent<Charco>(); c.aviso = aviso;
                return q;
            }
            Efecto("CharcoSombra", 2.5f, () =>
            {
                Puddle(raizActual.transform, 2.4f, 0f);
                PS("Volutas", humo).Base(1f, 1.6f, 0.4f, 0.9f, 0.3f, 0.6f, C(0.04f, 0.03f, 0.07f, 0.9f), C(0.16f, 0.08f, 0.28f, 0.8f), -0.03f, 60, 2f, true).Ritmo(14)
                    .Forma(ParticleSystemShapeType.Circle, 0.7f, rot: new Vector3(-90f, 0f, 0f)).Ruido(0.5f).Tam((0f, 0.5f), (1f, 1.4f))
                    .ColorVida(Grad((UnityEngine.Color.white, 0f, 0f), (UnityEngine.Color.white, 0.9f, 0.25f), (UnityEngine.Color.white, 0f, 1f)));
                PS("Chispas", brillo).Base(0.6f, 1.1f, 0.3f, 1f, 0.02f, 0.04f, violeta, C(0.85f, 0.7f, 1f), -0.1f, 40, 2f, true).Ritmo(10)
                    .Forma(ParticleSystemShapeType.Circle, 0.9f, rot: new Vector3(-90f, 0f, 0f)).Ruido(0.4f);
            });
            Efecto("AvisoAgarre", 0f, () =>
            {
                Puddle(raizActual.transform, 2.2f, 1f);
                PS("Chispas en círculo", brillo).Base(0.6f, 0.9f, 0f, 0.1f, 0.03f, 0.06f, violeta, C(0.85f, 0.7f, 1f), 0f, 60, 1f, true).Ritmo(30)
                    .Forma(ParticleSystemShapeType.Circle, 1f, rot: new Vector3(-90f, 0f, 0f), grosor: 0f).Vel(new Vector3(0f, 0.5f, 0f), 2.5f).Local();
                Luz("Luz", violeta, 1.5f, 3f, new Vector3(0f, 0.3f, 0f));
            });
            Efecto("OjosSombra", 0f, () =>
            {
                foreach (var x in new[] { -0.045f, 0.045f })
                    PS(x < 0 ? "Ojo izquierdo" : "Ojo derecho", destello).Base(0.08f, 0.1f, 0f, 0f, 0.13f, 0.16f, C(0.75f, 0.55f, 1f), UnityEngine.Color.white, 0f, 10, 1f, true).Ritmo(30).Local()
                        .transform.localPosition = new Vector3(x, 0f, 0f);
                PS("Bruma", humo).Base(0.8f, 1.2f, 0.1f, 0.3f, 0.3f, 0.5f, C(0.06f, 0.04f, 0.1f, 0.7f), C(0.12f, 0.06f, 0.2f, 0.6f), -0.02f, 20, 1f, true).Ritmo(6)
                    .Forma(ParticleSystemShapeType.Sphere, 0.15f).ColorVida(Grad((UnityEngine.Color.white, 0f, 0f), (UnityEngine.Color.white, 0.7f, 0.3f), (UnityEngine.Color.white, 0f, 1f)));
                Luz("Luz", violeta, 0.8f, 1.5f, Vector3.zero);
            });
            Efecto("DisolverSombra", 4f, () =>
            {
                PS("Humo negro", humo).Base(1.6f, 2.6f, 0.6f, 2f, 0.5f, 1f, C(0.03f, 0.02f, 0.05f, 0.95f), C(0.12f, 0.06f, 0.2f, 0.85f), -0.15f, 60).Rafaga(22)
                    .Forma(ParticleSystemShapeType.Circle, 0.5f, rot: new Vector3(-90f, 0f, 0f)).Ruido(0.6f).Tam((0f, 0.6f), (1f, 2f))
                    .ColorVida(Grad((UnityEngine.Color.white, 0.9f, 0f), (UnityEngine.Color.white, 0f, 1f)));
                PS("Brasas violetas", brillo).Base(1f, 1.8f, 0.6f, 2.2f, 0.02f, 0.05f, violeta, C(0.85f, 0.7f, 1f), -0.2f, 60).Rafaga(32)
                    .Forma(ParticleSystemShapeType.Circle, 0.6f, rot: new Vector3(-90f, 0f, 0f)).Ruido(0.8f);
                PS("Onda", anillo).Base(0.6f, 0.6f, 0f, 0f, 0.5f, 0.5f, violeta, violeta).Rafaga(1).Plano().Tam((0f, 0.3f), (1f, 3.5f))
                    .ColorVida(Grad((UnityEngine.Color.white, 1f, 0f), (UnityEngine.Color.white, 0f, 1f))).transform.localPosition = new Vector3(0f, 0.03f, 0f);
                Puddle(raizActual.transform, 2.6f, 0f);
            });

            // ---- brasero
            Efecto("FuegoBrasero", 0f, () =>
            {
                PS("Llamas", brillo).Base(0.5f, 0.9f, 0.4f, 1f, 0.35f, 0.6f, C(1f, 0.75f, 0.3f), C(1f, 0.45f, 0.1f), -0.5f, 200, 1f, true).Ritmo(45)
                    .Forma(ParticleSystemShapeType.Circle, 0.32f, rot: new Vector3(-90f, 0f, 0f)).Ruido(0.35f, 1.4f).Tam((0f, 0.6f), (0.3f, 1f), (1f, 0.1f))
                    .ColorVida(Grad((C(1f, 0.95f, 0.6f), 0f, 0f), (C(1f, 0.6f, 0.15f), 1f, 0.15f), (C(0.9f, 0.25f, 0.05f), 0.6f, 0.6f), (C(0.3f, 0.05f, 0.02f), 0f, 1f)));
                PS("Brasas", brillo).Base(1.4f, 2.6f, 0.5f, 1.6f, 0.02f, 0.045f, C(1f, 0.8f, 0.4f), C(1f, 0.45f, 0.1f), -0.15f, 120, 1f, true).Ritmo(14)
                    .Forma(ParticleSystemShapeType.Circle, 0.3f, rot: new Vector3(-90f, 0f, 0f)).Ruido(1.1f, 1f).ColorVida(Grad((UnityEngine.Color.white, 1f, 0f), (UnityEngine.Color.white, 1f, 0.7f), (UnityEngine.Color.white, 0f, 1f)));
                PS("Humo", humo).Base(2.5f, 3.5f, 0.4f, 0.8f, 0.5f, 0.8f, C(0.12f, 0.1f, 0.1f, 0.5f), C(0.08f, 0.07f, 0.07f, 0.4f), -0.04f, 40, 1f, true).Ritmo(4)
                    .Forma(ParticleSystemShapeType.Circle, 0.25f, rot: new Vector3(-90f, 0f, 0f)).Ruido(0.3f).Tam((0f, 0.5f), (1f, 2.6f))
                    .ColorVida(Grad((UnityEngine.Color.white, 0f, 0f), (UnityEngine.Color.white, 0.7f, 0.2f), (UnityEngine.Color.white, 0f, 1f))).transform.localPosition = new Vector3(0f, 0.5f, 0f);
            });

            // ---- catálogo
            var path = $"{ConstructorOleadas.Recursos}/CatalogoEfectos.asset";
            System.IO.Directory.CreateDirectory(ConstructorOleadas.Recursos);
            var cat = AssetDatabase.LoadAssetAtPath<CatalogoEfectos>(path);
            if (!cat) { cat = ScriptableObject.CreateInstance<CatalogoEfectos>(); AssetDatabase.CreateAsset(cat, path); }
            cat.efectos = new List<CatalogoEfectos.Entrada>(entradas);
            EditorUtility.SetDirty(cat);
            AssetDatabase.SaveAssets();
            Debug.Log($"Midnight Ash: {entradas.Count} efectos en {path}");
        }
    }
}
