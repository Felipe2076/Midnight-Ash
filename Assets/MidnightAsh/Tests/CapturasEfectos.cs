using System.Collections;
using System.Linq;
using System.IO;
using NUnit.Framework;
using UnityEngine;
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

    public class CapturasEfectos
    {
        const int FPS = 30;
        ModoOleadas modo; Combatiente elfo; Camera cam; string carpeta; int n; Grabadora grab;

        IEnumerator Cargar(string escena = "Oleadas")
        {
            carpeta = System.Environment.GetEnvironmentVariable("MA_CAPTURAS");
            if (string.IsNullOrEmpty(carpeta)) carpeta = Path.Combine(Application.temporaryCachePath, "capturas");
            Directory.CreateDirectory(carpeta);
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

        void Seccion(string titulo) => File.AppendAllText(Path.Combine(carpeta, "secciones.txt"), $"{grab.cuadro}|{titulo}" + System.Environment.NewLine);

        [TearDown]
        public void Restaurar() => Time.captureFramerate = 0;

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
