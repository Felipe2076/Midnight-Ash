using System.Collections;
using System.Collections.Generic;
using System.Linq;
using System.IO;
using NUnit.Framework;
using Unity.Collections;
using UnityEngine;
using UnityEngine.AI;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace MidnightAsh.Tests
{
    /// <summary>Capturas de revisión de los efectos en la escena de oleadas (no es una prueba: se lanza a mano con
    /// --filter CapturasEfectos). Guarda PNG en la carpeta de la variable MA_CAPTURAS.</summary>
    /// <summary>Guarda cada cuadro de la cámara como JPG (con Time.captureFramerate el video sale a tiempo real).</summary>
    class Grabadora : MonoBehaviour
    {
        public const int W = 960, H = 540;
        public Camera cam; public string carpeta; public int cuadro;

        public void Guardar(string ruta, bool png)
        {
            var rt = RenderTexture.GetTemporary(W, H, 24);
            var prev = cam.targetTexture; cam.targetTexture = rt; cam.Render(); cam.targetTexture = prev;
            RenderTexture.active = rt;
            var tex = new Texture2D(W, H, TextureFormat.RGB24, false); tex.ReadPixels(new Rect(0, 0, W, H), 0, 0); tex.Apply();
            RenderTexture.active = null; RenderTexture.ReleaseTemporary(rt);
            File.WriteAllBytes(ruta, png ? tex.EncodeToPNG() : tex.EncodeToJPG(92));
            Destroy(tex);
        }

        void LateUpdate() => Guardar(Path.Combine(carpeta, $"{cuadro++:0000}.jpg"), false);
    }

    /// <summary>Graba la pantalla del juego tal cual se ve, con el HUD y la tienda (solo con ventana: en batchmode
    /// WaitForEndOfFrame no vuelve y la interfaz IMGUI no se dibuja).</summary>
    class GrabadoraPantalla : MonoBehaviour
    {
        public string carpeta; public int cuadro; public string foto;
        [Tooltip("Graba también el sonido mezclado (AudioRenderer: va a tiempo con Time.captureFramerate) en audio.wav.")] public bool audio;
        readonly List<float> muestras = new(); int canales = 2;

        IEnumerator Start()
        {
            if (audio) { canales = AudioSettings.speakerMode == AudioSpeakerMode.Mono ? 1 : 2; AudioRenderer.Start(); }
            var fin = new WaitForEndOfFrame();
            while (true)
            {
                yield return fin;
                var tex = ScreenCapture.CaptureScreenshotAsTexture();
                File.WriteAllBytes(Path.Combine(carpeta, $"{cuadro++:0000}.jpg"), tex.EncodeToJPG(92));
                if (foto != null) { File.WriteAllBytes(foto, tex.EncodeToPNG()); foto = null; }
                Destroy(tex);
                if (audio)
                {
                    var b = new NativeArray<float>(AudioRenderer.GetSampleCountForCaptureFrame() * canales, Allocator.Temp);
                    AudioRenderer.Render(b); muestras.AddRange(b); b.Dispose();
                }
            }
        }

        void OnDestroy()
        {
            if (!audio) return;
            AudioRenderer.Stop();
            int sr = AudioSettings.outputSampleRate; var ruta = Path.Combine(Path.GetDirectoryName(carpeta), "audio.wav");
            using var w = new BinaryWriter(File.Create(ruta));
            int datos = muestras.Count * 2;
            w.Write(System.Text.Encoding.ASCII.GetBytes("RIFF")); w.Write(36 + datos); w.Write(System.Text.Encoding.ASCII.GetBytes("WAVEfmt "));
            w.Write(16); w.Write((short)1); w.Write((short)canales); w.Write(sr); w.Write(sr * canales * 2); w.Write((short)(canales * 2)); w.Write((short)16);
            w.Write(System.Text.Encoding.ASCII.GetBytes("data")); w.Write(datos);
            foreach (var m in muestras) w.Write((short)Mathf.RoundToInt(Mathf.Clamp(m * 0.85f, -1f, 1f) * 32767f));   // margen: sin picos recortados
        }
    }

    public class CapturasEfectos
    {
        const int FPS = 30;
        ModoOleadas modo; Combatiente elfo; Camera cam; string carpeta; int n; Grabadora grab;

        IEnumerator Cargar(string escena = "Oleadas", bool menu = false)
        {
            carpeta = System.Environment.GetEnvironmentVariable("MA_CAPTURAS");
            if (string.IsNullOrEmpty(carpeta)) carpeta = Path.Combine(Application.temporaryCachePath, "capturas");
            Directory.CreateDirectory(carpeta);
            MenuPrincipal.Saltar = !menu; HUD.SinEntrada = true;   // el ratón y el teclado del escritorio no tocan la grabación
            SceneManager.LoadScene(escena);
            yield return null; yield return null;
            modo = Object.FindAnyObjectByType<ModoOleadas>();
            elfo = modo.jugador; elfo.Atributos.Escalar(100f);
            modo.control.Habilitado = false;
            Object.Destroy(modo.control.camara.GetComponent<CamaraTercera>());
            cam = modo.control.camara.GetComponent<Camera>();
            cam.allowHDR = false;
            Time.captureFramerate = FPS;
            var video = Path.Combine(carpeta, "video"); Directory.CreateDirectory(video);
            File.WriteAllText(Path.Combine(carpeta, "secciones.txt"), "");
            grab = cam.gameObject.AddComponent<Grabadora>(); grab.cam = cam; grab.carpeta = video;
        }

        GrabadoraPantalla pantalla;
        int Cuadro => pantalla ? pantalla.cuadro : grab.cuadro;
        void Seccion(string titulo) => File.AppendAllText(Path.Combine(carpeta, "secciones.txt"), $"{Cuadro}|{titulo}" + System.Environment.NewLine);

        // superar oleadas guarda el récord en PlayerPrefs: las capturas no deben tocar el del jugador
        const string ClaveRecord = "MidnightAsh.RecordOleadas";
        int? recordPrevio;

        string rutaGuardado;
        [SetUp]
        public void GuardarRecord()
        {
            recordPrevio = PlayerPrefs.HasKey(ClaveRecord) ? PlayerPrefs.GetInt(ClaveRecord) : null;
            rutaGuardado = Guardado.Ruta; Guardado.Ruta = Path.Combine(Application.temporaryCachePath, "partida_capturas.json");
        }

        [TearDown]
        public void Restaurar()
        {
            Time.captureFramerate = 0;
            if (recordPrevio.HasValue) PlayerPrefs.SetInt(ClaveRecord, recordPrevio.Value); else PlayerPrefs.DeleteKey(ClaveRecord);
            Guardado.Borrar(); Guardado.Ruta = rutaGuardado; HUD.SinEntrada = false;
        }

        void Mirar(Vector3 desde, Vector3 hacia, float fov = 45f)
        {
            cam.transform.position = desde; cam.transform.LookAt(hacia); cam.fieldOfView = fov;
        }

        // En batchmode WaitForEndOfFrame nunca vuelve: se renderiza a mano tras un cuadro normal.
        IEnumerator Foto(string nombre)
        {
            yield return null;
            grab.Guardar(Path.Combine(carpeta, $"{n++:00}_{nombre}.png"), true);
        }

        static void Colocar(Combatiente c, Vector3 pos, Vector3 mirarA)
        {
            var cc = c.GetComponent<CharacterController>(); bool on = cc && cc.enabled; if (cc) cc.enabled = false;
            var d = mirarA - pos; d.y = 0f;
            c.transform.SetPositionAndRotation(pos, Quaternion.LookRotation(d.sqrMagnitude > 1e-4f ? d : Vector3.forward)); if (cc) cc.enabled = on;
        }

        [UnityTest, Explicit, Category("Capturas")]
        public IEnumerator CapturarEfectos()
        {
            yield return Cargar();
            var e0 = elfo.transform.position;
            // ---- brasero y elfo
            Seccion("Brasero de vigilia");
            Mirar(e0 + new Vector3(2.6f, 1.7f, -2.4f), new Vector3(0f, 1f, -4.2f));
            yield return new WaitForSeconds(1f);
            yield return Foto("brasero");

            // ---- Barrera bloqueando: aparece, onda del golpe, cúpula estable
            Seccion("Barrera: aparece, recibe el golpe y se disuelve");
            var lobo = modo.Aparecer(modo.prefabJefe).Combatiente;
            lobo.GetComponent<IAGuardian>().Despierto = false;
            Colocar(lobo, e0 + elfo.transform.forward * 2.1f, e0);
            Mirar(e0 + new Vector3(-3.4f, 1.6f, -2.2f), e0 + Vector3.up * 1f);
            Assert.IsTrue(elfo.Ejecutar("Barrera"));
            yield return new WaitForSeconds(0.12f); yield return Foto("barrera_aparece");
            yield return new WaitForSeconds(0.5f); yield return Foto("barrera");
            elfo.RecibirGolpe(lobo, 20f, 20f);
            yield return new WaitForSeconds(0.08f); yield return Foto("barrera_golpe");
            yield return new WaitForSeconds(0.15f); yield return Foto("barrera_onda");
            Mirar(e0 + new Vector3(-1.6f, 1.5f, -1.2f), e0 + Vector3.up * 1.1f);
            yield return Foto("barrera_cerca");
            elfo.Detener();
            yield return new WaitForSeconds(0.2f); yield return Foto("barrera_disuelve");
            Object.Destroy(lobo.gameObject);
            yield return new WaitForSeconds(0.8f);

            // ---- Conjuro contra un Necrófago
            Seccion("Conjuro: estela e impacto");
            var necro = modo.Aparecer(modo.prefabNecrofago);
            necro.GetComponent<IANecrofago>().enabled = false;
            Colocar(necro.Combatiente, e0 + elfo.transform.forward * 6f, e0);
            elfo.Objetivo = necro.Combatiente;
            Mirar(e0 + new Vector3(3.5f, 1.8f, 1.5f), e0 + elfo.transform.forward * 3f + Vector3.up * 1.2f);
            Assert.IsTrue(elfo.Ejecutar("Conjuro"));
            yield return new WaitForSeconds(Movimiento.Tiempo(24) + 0.12f); yield return Foto("conjuro_vuela");
            yield return new WaitForSeconds(0.22f); yield return Foto("conjuro_impacto");
            yield return new WaitForSeconds(0.9f);

            // ---- explosión del Necrófago
            Seccion("Necrófago: revienta");
            necro.GetComponent<IANecrofago>().enabled = true;
            var pn = necro.transform.position;
            Mirar(pn + new Vector3(4.5f, 2.2f, -4.5f), pn + Vector3.up * 1f, 55f);
            necro.GetComponent<IANecrofago>().Reventar();
            yield return null; yield return Foto("explosion_0");
            yield return new WaitForSeconds(0.12f); yield return Foto("explosion_1");
            yield return new WaitForSeconds(0.35f); yield return Foto("explosion_2");
            yield return new WaitForSeconds(1.2f); yield return Foto("explosion_3");
            yield return new WaitForSeconds(1.5f);

            // ---- Sombra: emerge del charco, aviso del agarre y se disuelve
            Seccion("Sombra: charco, aviso de agarre, ojos y disolución");
            var sombra = modo.Aparecer(modo.prefabSombra);
            var ps = new Vector3(3f, 0f, 4f);
            Colocar(sombra.Combatiente, ps, e0);
            Mirar(ps + new Vector3(-3.5f, 1.8f, -3.2f), ps + Vector3.up * 1.1f);
            sombra.GetComponent<IASombra>().enabled = false;
            Efectos.Reproducir("CharcoSombra", ps + Vector3.up * 0.02f, Quaternion.identity, null, 2.5f);
            sombra.Combatiente.Ejecutar("Emerger");
            yield return new WaitForSeconds(0.45f); yield return Foto("sombra_emerge");
            yield return new WaitForSeconds(0.6f); yield return Foto("sombra_emerge2");
            var aviso = Efectos.Reproducir("AvisoAgarre", e0 + Vector3.up * 0.02f, Quaternion.identity, null, 0f);
            Mirar(e0 + new Vector3(2.2f, 2.4f, -2.6f), e0);
            yield return new WaitForSeconds(0.5f); yield return Foto("aviso_agarre");
            Object.Destroy(aviso);
            var ojos = Efectos.Reproducir("OjosSombra", ps + Vector3.up * 1.9f, Quaternion.LookRotation(e0 - ps), null, 0f);
            Mirar(ps + new Vector3(-1.6f, 1.9f, -1.6f), ps + Vector3.up * 1.9f);
            yield return new WaitForSeconds(0.3f); yield return Foto("ojos_sombra");
            Object.Destroy(ojos);
            sombra.Combatiente.RecibirGolpe(elfo, 9999f, 0f);
            Mirar(ps + new Vector3(-3.5f, 1.8f, -3.2f), ps + Vector3.up * 1f);
            yield return new WaitForSeconds(0.5f); yield return Foto("sombra_disuelve");
            yield return new WaitForSeconds(0.8f); yield return Foto("sombra_disuelve2");

            // ---- parry, postura rota, golpe y ceniza
            Seccion("Parry, postura rota, golpe y ceniza");
            var objetivo = modo.Aparecer(modo.prefabNecrofago);
            objetivo.GetComponent<IANecrofago>().enabled = false;
            Colocar(objetivo.Combatiente, e0 + elfo.transform.forward * 1.3f, e0);
            Mirar(e0 + new Vector3(2.4f, 1.6f, -1.2f), e0 + elfo.transform.forward * 0.6f + Vector3.up * 1.1f);
            Assert.IsTrue(elfo.Ejecutar("Parry"));
            yield return new WaitForSeconds(Movimiento.Tiempo(6));
            elfo.RecibirGolpe(objetivo.Combatiente, 10f, 10f);
            yield return new WaitForSeconds(0.04f); yield return Foto("parry");
            yield return new WaitForSeconds(0.8f);
            objetivo.Combatiente.RecibirGolpe(elfo, 5f, 999f);
            yield return new WaitForSeconds(0.05f); yield return Foto("postura_rota");
            yield return new WaitForSeconds(1.4f);
            objetivo.Combatiente.RecibirGolpe(elfo, 5f, 1f);
            yield return new WaitForSeconds(0.03f); yield return Foto("impacto_podrido");
            objetivo.Combatiente.RecibirGolpe(elfo, 9999f, 0f);
            yield return new WaitForSeconds(0.45f); yield return Foto("ceniza_orbes");
            yield return new WaitForSeconds(0.45f); yield return Foto("ceniza_vuela");

            // ---- compra en la tienda (efecto de mejora)
            Seccion("Compra de arma: Hoz de ceniza");
            modo.jugador.GetComponent<Bolsa>().Ganar(500);
            var hoz = modo.tienda.catalogo.Find(a => a.nombre == "Hoz de ceniza");
            modo.tienda.Comprar(hoz);
            Mirar(e0 + new Vector3(0f, 1.5f, 3.2f), e0 + Vector3.up * 1f);
            yield return new WaitForSeconds(0.35f); yield return Foto("mejora");
            yield return new WaitForSeconds(1.2f);

            // ---- Canalización
            Seccion("Canalización");
            Assert.IsTrue(elfo.Ejecutar("Canalizacion"));
            Mirar(e0 + new Vector3(2.6f, 2f, -2.6f), e0 + Vector3.up * 0.8f);
            yield return new WaitForSeconds(0.9f); yield return Foto("canalizacion");
            yield return new WaitForSeconds(1.6f);
        }

        [UnityTest, Explicit, Category("Capturas")]
        public IEnumerator CapturarMapa()
        {
            yield return Cargar("Oleadas_Mapa");
            var e0 = elfo.transform.position; var fw = elfo.transform.forward; var de = elfo.transform.right;
            var br = modo.brasero.transform.position;
            elfo.GetComponent<Bolsa>().Ganar(5000);
            foreach (var n in new[] { "Espada del brasero", "Orbe de brasa" }) modo.tienda.Comprar(modo.tienda.catalogo.Find(x => x.nombre == n));

            Seccion("El mapa de Yorkaz: vista general");
            var puntos = Object.FindObjectsByType<PuntoAparicion>();
            var centro = puntos.Aggregate(br, (a, p) => a + p.transform.position) / (puntos.Length + 1);
            Mirar(centro + new Vector3(-14f, 17f, -16f), centro, 60f);
            yield return new WaitForSeconds(1f); yield return Foto("mapa_general");
            Mirar(centro + new Vector3(16f, 14f, 9f), centro, 60f);
            yield return Foto("mapa_general2");

            Seccion("El brasero delante del altar y el elfo");
            Mirar(e0 - fw * 5.5f + Vector3.up * 3.6f, br + Vector3.up * 0.6f, 50f);   // desde la entrada, por encima de las columnas
            yield return new WaitForSeconds(0.8f); yield return Foto("brasero_altar");
            Mirar(e0 - fw * 2.4f - de * 1.2f + Vector3.up * 1.9f, br + Vector3.up * 0.9f, 45f);
            yield return Foto("elfo_brasero");

            Seccion("El puesto del herrero");
            var frente = modo.puestoTienda; var puesto = frente ? frente.parent : null;
            if (puesto)
            {
                var haciaPuesto = puesto.position - frente.position; haciaPuesto.y = 0f; haciaPuesto.Normalize();
                var ladoP = Vector3.Cross(Vector3.up, haciaPuesto);
                Mirar(frente.position - haciaPuesto * 3.5f + ladoP * 2.2f + Vector3.up * 2.4f, puesto.position + Vector3.up * 1.2f, 50f);
                yield return new WaitForSeconds(0.8f); yield return Foto("puesto_herrero");
                Colocar(elfo, frente.position, puesto.position);
                var plano = modo.tienda.enfoque;
                if (plano) { cam.transform.SetPositionAndRotation(plano.position, plano.rotation); cam.fieldOfView = 50f; }
                yield return new WaitForSeconds(0.6f); yield return Foto("puesto_comprando");
                Colocar(elfo, e0, br);
            }

            Seccion("Movimiento: arranca, se inclina en la curva y frena con inercia");
            Colocar(elfo, e0, e0 + fw);
            for (int f = 0; f < 150; f++)   // 5 s: andar, correr en curva y frenar
            {
                float t = f / 30f;
                var dir = Quaternion.Euler(0f, t < 1.2f ? 0f : (t - 1.2f) * 75f, 0f) * fw;
                if (t < 4f)
                {
                    bool corre = t > 1f;
                    elfo.Encarar(elfo.transform.position + dir);
                    elfo.Locomocion(corre ? "Carrera" : "Avance", 1f);
                    elfo.Mover(dir * (corre ? 3.2f : 0.95f));
                }
                else elfo.Locomocion("Guardia", 1f);
                var pe = elfo.transform.position;
                cam.transform.position = Vector3.Lerp(cam.transform.position, pe - elfo.transform.forward * 4.2f + elfo.transform.right * 1.6f + Vector3.up * 2.1f, f == 0 ? 1f : 0.12f);
                cam.transform.LookAt(pe + Vector3.up * 1.1f); cam.fieldOfView = 50f;
                yield return null;
                if (f == 75) yield return Foto("curva");
            }
            yield return Foto("frenada");
            Colocar(elfo, e0, br);

            Seccion("Cementerios, ánimas y braseros del camino");
            var animas = Object.FindObjectsByType<ParticleSystem>().Where(x => x.name == "Ánimas").Select(x => x.transform.position).ToList();
            if (animas.Count > 0)
            {
                var g = animas[0]; var haciaG = g - br; haciaG.y = 0f; haciaG.Normalize();
                Mirar(g - haciaG * 6f + Vector3.up * 3f, g, 55f);
                yield return new WaitForSeconds(1.5f); yield return Foto("cementerio");
            }
            var jefe = Object.FindObjectsByType<PuntoAparicion>().FirstOrDefault(x => x.tipo == TipoAparicion.Jefe);
            if (jefe) { Mirar(jefe.transform.position + Vector3.up * 2.4f - (e0 - jefe.transform.position).normalized * 2f, e0 + Vector3.up * 1f, 55f); yield return Foto("camino_braseros"); }

            Seccion("Primera oleada: entran por las ruinas");
            modo.intervalo = 0.3f; modo.EmpezarOleada();
            yield return new WaitForSeconds(2.5f);
            Mirar(e0 + Vector3.up * 9f - fw * 9f, e0 + fw * 6f, 60f);
            yield return Foto("oleada_entra");
            yield return new WaitForSeconds(6f);
            var cerca = Enemigo.Vivos.OrderBy(x => Vector3.Distance(x.transform.position, e0)).FirstOrDefault();
            if (cerca)
            {
                Mirar(e0 - fw * 4f + de * 2.5f + Vector3.up * 2.6f, Vector3.Lerp(e0, cerca.transform.position, 0.5f) + Vector3.up, 55f);
                yield return Foto("oleada_cerca");
                elfo.Objetivo = cerca.Combatiente;
                for (int i = 0; i < 3; i++) { elfo.Ejecutar("Ataque"); yield return new WaitForSeconds(0.9f); }
                yield return Foto("combate");
            }
            yield return new WaitForSeconds(1.5f);
        }

        // ------------------------------------------------------------- recorrido jugable, con la interfaz
        Vector3 velCam;

        static bool Cruza(float t, float marca) => t <= marca && t + Time.deltaTime > marca;

        /// <summary>Foto fija sin parar el recorrido: con ventana sale de la pantalla (con HUD), en batchmode de la cámara.</summary>
        void Toma(string nombre)
        {
            var ruta = Path.Combine(carpeta, $"{n++:00}_{nombre}.png");
            if (pantalla) pantalla.foto = ruta; else grab.Guardar(ruta, true);
        }

        /// <summary>Cámara de tercera persona: detrás del foco, mirando hacia la acción, sin meterse en las ruinas.</summary>
        float ladoCam = 1f;

        /// <summary>Qué parte del tramo ojo→meta está libre de escenario (los personajes no cuentan); punto, hasta dónde se puede ir.</summary>
        static float Libre(Vector3 ojo, Vector3 meta, out Vector3 punto)
        {
            var rayo = meta - ojo; float largo = rayo.magnitude; punto = meta;
            foreach (var h in Physics.SphereCastAll(ojo, 0.3f, rayo / largo, largo, ~0, QueryTriggerInteraction.Ignore).OrderBy(h => h.distance))
                if (!h.collider.GetComponentInParent<Combatiente>()) { float d = Mathf.Max(0.8f, h.distance - 0.1f); punto = ojo + rayo / largo * d; return d / largo; }
            return 1f;
        }

        /// <summary>El primer punto de vista sin escenario delante, girando alrededor del foco desde detrás (respecto a hacia).</summary>
        Vector3 Vista(Vector3 foco, Vector3 hacia, float dist, float alto)
        {
            var dir = (hacia - foco).ToPlanoTest().normalized; var ojo = foco + Vector3.up * 1.4f;
            foreach (float g in new[] { 0f, 30f, -30f, 60f, -60f, 90f, -90f, 120f, -120f })
            {
                var p = foco - Quaternion.Euler(0f, g, 0f) * dir * dist + Vector3.up * alto;
                if (Libre(ojo, p, out _) > 0.98f) return p;
            }
            return foco - dir * dist * 0.5f + Vector3.up * (alto + 3f);
        }

        void Seguir(Vector3 foco, Vector3 hacia, float dist = 5.2f, float alto = 2.4f, float lado = 1.1f, float suave = 0.35f)
        {
            var dir = (hacia - foco).ToPlanoTest(); if (dir.sqrMagnitude < 0.04f) dir = elfo.transform.forward; dir.Normalize();
            var ojo = foco + Vector3.up * 1.4f; var lat = Vector3.Cross(Vector3.up, dir);
            // si una columna tapa, antes que pegarse a la nuca: el otro lado, o más alto
            float fA = Libre(ojo, foco - dir * dist + lat * lado * ladoCam + Vector3.up * alto, out var meta);
            if (fA < 0.9f)
            {
                float fB = Libre(ojo, foco - dir * dist - lat * lado * ladoCam + Vector3.up * alto, out var pB);
                float fC = Libre(ojo, foco - dir * dist * 0.75f + Vector3.up * (alto + 2.2f), out var pC);
                if (fB > fA + 0.2f && fB >= fC) { ladoCam = -ladoCam; meta = pB; }
                else if (fC > fA + 0.2f) meta = pC;
            }
            cam.transform.position = Vector3.SmoothDamp(cam.transform.position, meta, ref velCam, suave);
            var mira = Quaternion.LookRotation(Vector3.Lerp(foco, hacia, 0.4f) + Vector3.up * 1.1f - cam.transform.position);
            cam.transform.rotation = Quaternion.Slerp(cam.transform.rotation, mira, 1f - Mathf.Exp(-Time.deltaTime / 0.15f));
            cam.fieldOfView = Mathf.Lerp(cam.fieldOfView, 55f, 0.1f);
        }

        IEnumerator Plano(Vector3 pos, Quaternion rot, float seg, float fov = 55f)
        {
            Vector3 p0 = cam.transform.position; var r0 = cam.transform.rotation; float f0 = cam.fieldOfView;
            for (float t = 0f; t < seg; t += Time.deltaTime)
            {
                float k = Mathf.SmoothStep(0f, 1f, t / seg);
                cam.transform.SetPositionAndRotation(Vector3.Lerp(p0, pos, k), Quaternion.Slerp(r0, rot, k)); cam.fieldOfView = Mathf.Lerp(f0, fov, k);
                yield return null;
            }
            cam.transform.SetPositionAndRotation(pos, rot); cam.fieldOfView = fov; velCam = Vector3.zero;
        }

        /// <summary>Como ControlJugador.Andar: desplazamiento y animación al mismo ritmo, para que los pies no patinen.</summary>
        void Andar(string clip, Vector3 dir, float vel)
        {
            var c = modo.control; float clipVel = clip == "Carrera" ? c.correr : c.andar;
            elfo.Encarar(elfo.transform.position + dir);
            elfo.Locomocion(clip, c.ritmo * Mathf.Max(vel / clipVel, 0.5f));
            elfo.Mover(dir.normalized * vel * c.ritmo);
        }

        /// <summary>Lleva al elfo por la NavMesh hasta el destino, corriendo y andando al final, con la cámara detrás.</summary>
        IEnumerator Ir(Vector3 destino, float maxSeg = 14f)
        {
            var camino = new NavMeshPath();
            NavMesh.CalculatePath(elfo.transform.position, destino, NavMesh.AllAreas, camino);
            var esquinas = camino.corners.Length > 0 ? camino.corners.ToList() : new List<Vector3> { destino };
            int i = 0;
            for (float t = 0f; i < esquinas.Count && t < maxSeg; t += Time.deltaTime)
            {
                var d = (esquinas[i] - elfo.transform.position).ToPlanoTest();
                if (d.magnitude < (i == esquinas.Count - 1 ? 0.35f : 0.6f)) { i++; continue; }
                float queda = d.magnitude; for (int k = i; k < esquinas.Count - 1; k++) queda += Vector3.Distance(esquinas[k], esquinas[k + 1]);
                if (queda > 2.5f) Andar("Carrera", d, modo.control.correr); else Andar("Avance", d, modo.control.andar);
                Seguir(elfo.transform.position, elfo.transform.position + elfo.transform.forward * 4f);
                yield return null;
            }
            elfo.Locomocion("Guardia", 1f);
        }

        /// <summary>Pelea como un jugador: corre al enemigo más cercano, conjuro a media distancia, tajos de cerca,
        /// parry cuando el enemigo golpea y réplica si lo deja aturdido. Se cura si baja del 40 % (es un recorrido, no una prueba).</summary>
        IEnumerator Pelear(float maxSeg, System.Func<bool> fin, Combatiente preferido = null)
        {
            float conjuro = 0f, parry = 0f; int golpe = 0;
            for (float t = 0f; t < maxSeg && !fin(); t += Time.deltaTime)
            {
                var yo = elfo.transform.position;
                var obj = preferido && preferido.Atributos.Vivo && Vector3.Distance(preferido.transform.position, yo) < 12f ? preferido
                        : Enemigo.Vivos.Where(e => e && e.Combatiente.Atributos.Vivo).Select(e => e.Combatiente).OrderBy(c => Vector3.Distance(c.transform.position, yo)).FirstOrDefault();
                var a = elfo.Atributos; if (a.Vida < a.vidaMax * 0.4f) a.Curar(a.vidaMax * 0.5f);
                if (obj)
                {
                    elfo.Objetivo = obj;
                    var d = (obj.transform.position - yo).ToPlanoTest(); float dist = d.magnitude;
                    var acc = obj.Accion;
                    if (elfo.PuedeReplicar) elfo.Replicar();
                    else if (acc != null && acc.tipo == TipoMovimiento.Ataque && dist < 2.8f && t > parry) { elfo.Ejecutar("Parry"); parry = t + 1.5f; }
                    else if (elfo.Libre)
                    {
                        elfo.Encarar(obj.transform.position);
                        if (dist > 3f && dist < 10f && t > conjuro && elfo.Ejecutar("Conjuro")) conjuro = t + 4f;
                        else if (dist > 6f) Andar("Carrera", d, modo.control.correr);
                        else if (dist > 2f) Andar("Avance", d, modo.control.andar * 1.3f);
                        else if (!elfo.Ejecutar(++golpe % 4 == 0 ? "Contraataque" : "Ataque")) elfo.Locomocion("Guardia", 1f);
                    }
                    Seguir(yo, obj.transform.position, 5.6f, 2.7f);
                }
                else { elfo.Locomocion("Guardia", 1f); Seguir(yo, yo + elfo.transform.forward * 4f, 6f, 3f); }
                yield return null;
            }
        }

        IEnumerator Elegir(Tienda t, Arma a)
        {
            var col = t.catalogo.Where(x => x && x.tipo == a.tipo).ToList();
            for (int i = 0; i < 10 && t.Seleccionada != a; i++)
            {
                var sel = t.Seleccionada;
                t.Navegar(!sel || sel.tipo != a.tipo ? new Vector2Int(a.tipo == TipoArma.Magica ? 1 : -1, 0)
                                                     : new Vector2Int(0, col.IndexOf(sel) < col.IndexOf(a) ? -1 : 1));
                yield return new WaitForSeconds(0.45f);
            }
        }

        /// <summary>Con ventana (sin -batchmode) graba la pantalla del juego a 1600x900, con la interfaz; en batchmode sigue la cámara.</summary>
        IEnumerator Pantalla(bool audio = false)
        {
            if (Application.isBatchMode) yield break;
#if UNITY_EDITOR
            UnityEditor.PlayModeWindow.SetCustomRenderingResolution(1600, 900, "Recorrido Midnight Ash");
            var vista = System.Type.GetType("UnityEditor.GameView,UnityEditor.CoreModule") ?? System.Type.GetType("UnityEditor.GameView,UnityEditor");
            if (vista != null) UnityEditor.EditorWindow.GetWindow(vista).Focus();
#endif
            Object.Destroy(grab);
            for (int i = 0; i < 5; i++) yield return null;
            var video = Path.Combine(carpeta, "video");
            foreach (var f in Directory.GetFiles(video)) File.Delete(f);
            pantalla = cam.gameObject.AddComponent<GrabadoraPantalla>(); pantalla.carpeta = video; pantalla.audio = audio;
        }

        static void Menu(MenuPrincipal m, string metodo, params object[] args) =>
            typeof(MenuPrincipal).GetMethod(metodo, System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance).Invoke(m, args);

        /// <summary>Las pantallas de la interfaz: HUD en la preparación, la tienda, una oleada con objetivo y habilidades en
        /// espera, el guardián y la derrota.</summary>
        [UnityTest, Explicit, Category("Capturas")]
        public IEnumerator CapturarInterfaz()
        {
            yield return Cargar("Oleadas_Mapa", menu: true);
            yield return Pantalla();
            var menu = modo.GetComponent<MenuPrincipal>();
            yield return new WaitForSeconds(2.5f); Toma("menu_titulo"); yield return null;
            Menu(menu, "Elegir", "Opciones");
            yield return new WaitForSeconds(0.8f); Toma("menu_opciones"); yield return null;
            Menu(menu, "Elegir", "Volver");
            menu.NuevaPartida(); for (int i = 0; i < 4; i++) yield return null;
            modo.control.Habilitado = false;
            elfo.Atributos.Escalar(0.01f);   // de ×100 a la vida normal: así las barras muestran cifras de partida
            var frente = modo.puestoTienda; var puesto = frente.parent; var e0 = elfo.transform.position; var br = modo.brasero.transform.position;
            var tienda = modo.tienda; elfo.GetComponent<Bolsa>().Ganar(780);
            tienda.Comprar(tienda.catalogo.Find(x => x.nombre == "Hoz de ceniza"));
            tienda.Comprar(tienda.catalogo.Find(x => x.nombre == "Orbe de brasa"));

            Colocar(elfo, frente.position, puesto.position);
            var fw = (puesto.position - frente.position).ToPlanoTest().normalized;
            Mirar(frente.position - fw * 3.6f + Vector3.Cross(Vector3.up, fw) * 1.2f + Vector3.up * 2.2f, frente.position + fw * 2f + Vector3.up * 1.2f, 55f);
            yield return new WaitForSeconds(1.2f); Toma("hud_preparacion"); yield return null;

            tienda.Abrir();
            cam.transform.SetPositionAndRotation(tienda.enfoque.position, tienda.enfoque.rotation);
            tienda.Navegar(new Vector2Int(0, -1));
            yield return new WaitForSeconds(1.0f); Toma("tienda"); yield return null;
            tienda.Cerrar(); modo.control.Habilitado = false;

            Colocar(elfo, e0, br);
            modo.EmpezarOleada();
            var sombra = modo.Aparecer(modo.prefabSombra); var necro = modo.Aparecer(modo.prefabNecrofago);
            var fe = (br - e0).ToPlanoTest().normalized; var de = Vector3.Cross(Vector3.up, fe);
            yield return new WaitForSeconds(0.3f);
            Colocar(sombra.Combatiente, e0 + fe * 3.2f + de * 0.8f, e0); Colocar(necro.Combatiente, e0 + fe * 5f - de * 1.6f, e0);
            sombra.GetComponent<IASombra>().enabled = false; necro.GetComponent<IANecrofago>().enabled = false;
            elfo.Objetivo = sombra.Combatiente; elfo.Encarar(sombra.transform.position, true);
            elfo.Atributos.RecibirDanio(elfo.Atributos.vidaMax * 0.22f, 0f); elfo.Atributos.Gastar(elfo.Atributos.resistenciaMax * 0.45f);
            sombra.Combatiente.Atributos.RecibirDanio(sombra.Combatiente.Atributos.vidaMax * 0.3f, 0f);
            typeof(ControlJugador).GetField("listoProyectil", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance)?.SetValue(modo.control, Time.time + 2.6f);
            Mirar(e0 - fe * 4.4f + de * 1.3f + Vector3.up * 2.3f, e0 + fe * 3f + Vector3.up * 1.1f, 55f);
            yield return new WaitForSeconds(0.9f); Toma("hud_oleada"); yield return null;

            var jefe = modo.Aparecer(modo.prefabJefe); jefe.GetComponent<IAGuardian>().Despierto = false;
            yield return null; Colocar(jefe.Combatiente, e0 + fe * 6f, e0);
            jefe.Combatiente.Atributos.RecibirDanio(jefe.Combatiente.Atributos.vidaMax * 0.35f, 0f);
            Mirar(e0 - fe * 4.6f + Vector3.up * 2.6f, e0 + fe * 4f + Vector3.up * 1.4f, 55f);
            yield return new WaitForSeconds(1.0f); Toma("hud_jefe"); yield return null;

            Menu(menu, "Pausar", true);
            yield return null; yield return null; Toma("pausa"); yield return null;
            Menu(menu, "Pausar", false);
            elfo.Matar();
            yield return new WaitForSeconds(1.6f); Toma("derrota"); yield return null;
            yield return null; yield return null;
        }

        /// <summary>Un minuto y medio de partida en el mapa de Yorkaz: vista aérea, el puesto y su tienda, la primera
        /// oleada y el guardián de la quinta. Lanzado con ventana (sin -batchmode) graba la pantalla con el HUD.</summary>
        [UnityTest, Explicit, Category("Capturas")]
        public IEnumerator CapturarRecorrido() => Recorrido(false);

        /// <summary>El tráiler: empieza en el menú principal (la cámara gira sobre el altar con su tema), pulsa «Nueva partida» y
        /// sigue el recorrido. Graba imagen y sonido (audio.wav) para montarlo con Art/Audio/trailer.py.</summary>
        [UnityTest, Explicit, Category("Capturas")]
        public IEnumerator CapturarTrailer() => Recorrido(true);

        IEnumerator Recorrido(bool trailer)
        {
            yield return Cargar("Oleadas_Mapa", menu: trailer);
            yield return Pantalla(audio: trailer);
            var e0 = elfo.transform.position; var br = modo.brasero.transform.position;
            elfo.Atributos.Escalar(0.06f);   // Cargar lo dejó ×100: con ×6 el HUD enseña los golpes
            var restante = typeof(ModoOleadas).GetProperty(nameof(ModoOleadas.Restante));
            var numero = typeof(ModoOleadas).GetProperty(nameof(ModoOleadas.Numero));
            var puntos = Object.FindObjectsByType<PuntoAparicion>();
            var centro = puntos.Aggregate(br, (a, p) => a + p.transform.position) / (puntos.Length + 1);
            var frente = modo.puestoTienda; var puesto = frente.parent;
            var haciaEntrada = (e0 - br).ToPlanoTest().normalized;
            float ang0 = Mathf.Atan2(haciaEntrada.x, haciaEntrada.z) * Mathf.Rad2Deg;

            if (trailer)
            {
                Seccion("Menú");
                yield return new WaitForSeconds(3f); Toma("menu"); yield return new WaitForSeconds(4.5f);
                modo.GetComponent<MenuPrincipal>().NuevaPartida();
                for (int i = 0; i < 4; i++) yield return null;
                modo.control.Habilitado = false; restante.SetValue(modo, 45f);
            }
            else
            {
            Seccion("El mapa de Yorkaz");
            for (float t = 0f; t < 7f; t += Time.deltaTime)
            {
                restante.SetValue(modo, 45f);
                float a = (ang0 - 35f + t * 9f) * Mathf.Deg2Rad;
                Mirar(centro + new Vector3(Mathf.Sin(a), 0f, Mathf.Cos(a)) * 36f + Vector3.up * 21f, centro, 55f);
                if (Cruza(t, 3.5f)) Toma("vista_aerea");
                yield return null;
            }
            }

            Seccion("Preparación: la oleada llega en 45 s");
            var fw = elfo.transform.forward; var detras = e0 - fw * 5f + elfo.transform.right * 1.1f + Vector3.up * 2.4f;
            yield return Plano(detras, Quaternion.LookRotation(e0 + fw * 2f + Vector3.up * 1.1f - detras), 2.4f);
            yield return new WaitForSeconds(0.6f); Toma("preparacion");

            Seccion("Camino al puesto del herrero");
            elfo.GetComponent<Bolsa>().Ganar(1200);   // la ceniza de varias oleadas, para enseñar la tienda
            yield return Ir(frente.position);
            for (float t = 0f; t < 0.8f; t += Time.deltaTime) { elfo.Encarar(puesto.position); Seguir(elfo.transform.position, puesto.position, 4.2f, 2.2f); yield return null; }
            Toma("puesto_llegada");

            Seccion("La tienda: elegir, comprar, mejorar y equipar");
            var tienda = modo.tienda;
            tienda.Abrir();
            yield return Plano(tienda.enfoque.position, tienda.enfoque.rotation, 1.3f, 50f);
            Toma("tienda_abierta");
            var hoz = tienda.catalogo.Find(x => x.nombre == "Hoz de ceniza");
            var orbe = tienda.catalogo.Find(x => x.nombre == "Orbe de brasa");
            yield return Elegir(tienda, hoz); yield return new WaitForSeconds(0.5f);
            tienda.Comprar(hoz); yield return new WaitForSeconds(1.2f); Toma("tienda_compra");
            tienda.Comprar(hoz); yield return new WaitForSeconds(1.2f);   // mejora a nivel 2
            yield return Elegir(tienda, orbe); yield return new WaitForSeconds(0.5f);
            tienda.Comprar(orbe); yield return new WaitForSeconds(1.5f); Toma("tienda_orbe");
            tienda.Cerrar(); modo.control.Habilitado = false;   // Cerrar devuelve el control al jugador: aquí lo lleva el recorrido

            Seccion("Hoz de ceniza y orbe de brasa");
            var e1 = elfo.transform.position; var haciaAltar = (br - e1).ToPlanoTest().normalized;
            for (float t = 0f; t < 4.5f; t += Time.deltaTime)
            {
                elfo.Encarar(e1 + haciaAltar);
                float a = (-50f + t * 22f) * Mathf.Deg2Rad;
                var p = e1 + (haciaAltar * Mathf.Cos(a) + Vector3.Cross(Vector3.up, haciaAltar) * Mathf.Sin(a)) * 2.7f + Vector3.up * 1.5f;
                var r = Quaternion.LookRotation(e1 + Vector3.up * 1.05f - p);
                float k = Mathf.SmoothStep(0f, 1f, t / 1.2f);
                cam.transform.SetPositionAndRotation(Vector3.Lerp(cam.transform.position, p, k), Quaternion.Slerp(cam.transform.rotation, r, k));
                cam.fieldOfView = Mathf.Lerp(cam.fieldOfView, 50f, k);
                if (Cruza(t, 1.6f)) Toma("armas");
                if (Cruza(t, 2.4f)) elfo.Ejecutar("Ataque");
                yield return null;
            }
            yield return Ir(Vector3.Lerp(e0, br, 0.3f), 6f);

            Seccion("Primera oleada: Necrófagos y Sombras");
            modo.EmpezarOleada();
            for (int i = 0; i < 2; i++) modo.Aparecer(modo.prefabSombra);   // la tabla trae Sombras desde la oleada 3
            var yo0 = elfo.transform.position; var alto = Vista(yo0, centro, 7f, 6.5f);
            yield return Plano(alto, Quaternion.LookRotation(Vector3.Lerp(yo0, centro, 0.5f) - alto), 1.6f, 60f);
            yield return new WaitForSeconds(1.2f); Toma("oleada_llega");
            float t0 = Time.time; bool tomas = false;
            yield return Pelear(32f, () =>
            {
                if (!tomas && Time.time - t0 > 7f) { tomas = true; Toma("combate"); }
                return modo.Estado != ModoOleadas.Fase.Oleada;
            });
            foreach (var e in Enemigo.Vivos.ToList()) if (e) e.Combatiente.Matar();   // por si alguna Sombra se queda en su charco

            Seccion("Oleada superada");
            for (float t = 0f; t < 3f; t += Time.deltaTime)
            {
                elfo.Locomocion("Guardia", 1f); var yo = elfo.transform.position;
                Seguir(yo, yo + elfo.transform.forward * 4f, 6.5f, 3.2f);
                if (Cruza(t, 1.2f)) Toma("oleada_superada");
                yield return null;
            }

            Seccion("Oleada 5: el guardián despierta");
            numero.SetValue(modo, 5); modo.EmpezarOleada();
            Combatiente lobo = null;
            for (float t = 0f; t < 3f && !lobo; t += Time.deltaTime) { lobo = modo.Jefe ? modo.Jefe.Combatiente : null; elfo.Locomocion("Guardia", 1f); yield return null; }
            if (lobo)
            {
                lobo.Atributos.Escalar(0.45f);   // para que el combate quepa en el video
                for (float t = 0f; t < 2.5f; t += Time.deltaTime)
                {
                    var yo = elfo.transform.position; elfo.Encarar(lobo.transform.position); elfo.Locomocion("Guardia", 1f);
                    Seguir(yo, lobo.transform.position, 5f, 2.2f);
                    if (Cruza(t, 1.5f)) Toma("jefe_llega");
                    yield return null;
                }
                float tj = Time.time; bool foto = false;
                yield return Pelear(28f, () =>
                {
                    if (!foto && Time.time - tj > 5f) { foto = true; Toma("jefe_combate"); }
                    return modo.Estado != ModoOleadas.Fase.Oleada;
                }, lobo);
                Toma("jefe_final");
            }

            Seccion("Midnight Ash");
            float af = (ang0 + 40f) * Mathf.Deg2Rad;
            var final = centro + new Vector3(Mathf.Sin(af), 0f, Mathf.Cos(af)) * 30f + Vector3.up * 16f;
            yield return Plano(final, Quaternion.LookRotation(centro - final), 3.5f, 55f);
            yield return new WaitForSeconds(1.5f); Toma("final");
            yield return null; yield return null;
        }

        [UnityTest, Explicit, Category("Capturas")]
        public IEnumerator CapturarEscudoYOrbe()
        {
            yield return Cargar();
            var e0 = elfo.transform.position; var fw = elfo.transform.forward; var de = elfo.transform.right;
            var arsenal = elfo.GetComponent<Arsenal>();
            elfo.GetComponent<Bolsa>().Ganar(5000);
            foreach (var n in new[] { "Espada del brasero", "Orbe de brasa" }) Assert.IsTrue(modo.tienda.Comprar(modo.tienda.catalogo.Find(x => x.nombre == n)), n);
            var ancho = e0 + fw * 3f + de * 1.6f + Vector3.up * 1.7f;

            // ---- el orbe orbita y se aparta del brazo y de la espada
            Seccion("Orbe de brasa: orbita alrededor del elfo");
            Mirar(ancho, e0 + Vector3.up * 1.1f);
            yield return new WaitForSeconds(1.5f); yield return Foto("orbe_orbita");
            yield return new WaitForSeconds(0.6f); yield return Foto("orbe_orbita2");
            Seccion("Orbe de brasa: se aparta al atacar y esquivar");
            foreach (var mov in new[] { "Ataque", "Esquiva", "Conjuro", "SaltoAtras" })
            {
                Assert.IsTrue(elfo.Ejecutar(mov), mov);
                yield return new WaitForSeconds(0.45f); yield return Foto($"orbe_{mov}");
                yield return new WaitForSeconds(1.1f);
                Colocar(elfo, e0, e0 + fw);
            }
            Mirar(e0 + fw * 1.2f + de * 0.9f + Vector3.up * 1.4f, e0 + Vector3.up * 1.2f, 50f);
            yield return new WaitForSeconds(1f); yield return Foto("orbe_cerca");

            // ---- Barrera: piel de energía ceñida al cuerpo
            Seccion("Barrera: se alza de los pies a la cabeza");
            var lobo = modo.Aparecer(modo.prefabJefe).Combatiente;
            lobo.GetComponent<IAGuardian>().Despierto = false;
            Colocar(lobo, e0 + fw * 2.1f, e0);
            Mirar(e0 + fw * 2.6f - de * 1.8f + Vector3.up * 1.5f, e0 + Vector3.up * 1f);
            Assert.IsTrue(elfo.Ejecutar("Barrera"));
            yield return new WaitForSeconds(0.1f); yield return Foto("barrera_0");
            yield return new WaitForSeconds(0.15f); yield return Foto("barrera_1");
            yield return new WaitForSeconds(0.6f); yield return Foto("barrera_alzada");
            Seccion("Barrera: aguanta los golpes");
            for (int i = 0; i < 3; i++)
            {
                elfo.RecibirGolpe(lobo, 20f, 20f);
                yield return new WaitForSeconds(0.07f); yield return Foto($"barrera_golpe{i}");
                yield return new WaitForSeconds(0.55f);
            }
            Mirar(e0 + fw * 0.7f - de * 1.5f + Vector3.up * 1.5f, e0 + Vector3.up * 1.15f, 45f);   // desde su izquierda: el lobo no tapa
            yield return new WaitForSeconds(0.6f); yield return Foto("barrera_cerca");
            Seccion("Barrera: se retira");
            Mirar(e0 + fw * 2.6f - de * 1.8f + Vector3.up * 1.5f, e0 + Vector3.up * 1f);
            elfo.Detener();
            yield return new WaitForSeconds(0.15f); yield return Foto("barrera_retira");
            yield return new WaitForSeconds(0.6f);
            Object.Destroy(lobo.gameObject);

            // ---- brasas de la espada al tajar
            Seccion("Espada del brasero: brasas al tajar");
            Mirar(e0 + fw * 1.8f + de * 1.4f + Vector3.up * 1.4f, e0 + Vector3.up * 1.1f, 50f);
            for (int i = 0; i < 2; i++)
            {
                Assert.IsTrue(elfo.Ejecutar("Ataque"));
                yield return new WaitForSeconds(Movimiento.Tiempo(16)); yield return Foto($"espada_brasas{i}");
                yield return new WaitForSeconds(1.1f);
            }
        }

        [UnityTest, Explicit, Category("Capturas")]
        public IEnumerator CapturarArmas()
        {
            yield return Cargar();
            var e0 = elfo.transform.position; var fw = elfo.transform.forward; var de = elfo.transform.right;
            var arsenal = elfo.GetComponent<Arsenal>();
            elfo.GetComponent<Bolsa>().Ganar(5000);
            foreach (var (emp, mag) in new[] { ("Daga de hueso", "Orbe de brasa"), ("Hoz de ceniza", "Farol de vigilia"), ("Espada del brasero", "Orbe de brasa") })
            {
                foreach (var a in new[] { modo.tienda.catalogo.Find(x => x.nombre == emp), modo.tienda.catalogo.Find(x => x.nombre == mag) })
                    Assert.IsTrue(arsenal.Nivel(a) > 0 ? arsenal.Equipar(a) : modo.tienda.Comprar(a), a.nombre);
                Seccion($"{emp} y {mag}");
                Mirar(e0 + fw * 2.4f + de * 1.3f + Vector3.up * 1.5f, e0 + Vector3.up * 1f);
                yield return new WaitForSeconds(1.2f); yield return Foto($"{emp}_guardia");
                var mano = elfo.Hueso("Hand.R").position;
                Mirar(mano + fw * 0.55f + de * 0.35f + Vector3.up * 0.12f, mano, 40f);
                yield return new WaitForSeconds(0.4f); yield return Foto($"{emp}_mano");
                var izq = elfo.Hueso("Hand.L").position;
                Mirar(izq + fw * 0.7f - de * 0.45f + Vector3.up * 0.2f, izq, 45f);
                yield return new WaitForSeconds(0.4f); yield return Foto($"{mag}_flota");
                Mirar(e0 + fw * 2.4f + de * 1.3f + Vector3.up * 1.5f, e0 + Vector3.up * 1f);
                Assert.IsTrue(elfo.Ejecutar("Ataque"));
                yield return new WaitForSeconds(Movimiento.Tiempo(14)); yield return Foto($"{emp}_ataque");
                yield return new WaitForSeconds(1f);
                Assert.IsTrue(elfo.Ejecutar("Barrera"));
                yield return new WaitForSeconds(0.7f); yield return Foto($"{emp}_barrera");
                elfo.Detener();
                yield return new WaitForSeconds(0.8f);
            }
        }
    }
}
