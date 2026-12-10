using System.Collections;
using System.Linq;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace MidnightAsh.Tests
{
    /// <summary>El modo de oleadas: aparición y limpieza de una oleada con su ceniza, tienda (comprar, mejorar, equipar),
    /// la explosión del Necrófago y la debilidad de la Sombra a la luz. Requiere la escena (Midnight Ash › Crear modo de oleadas).</summary>
    public class OleadasTests
    {
        ModoOleadas modo; Combatiente jugador; Bolsa bolsa; Arsenal arsenal;

        // superar una oleada guarda el récord en PlayerPrefs: la prueba no debe tocar el del jugador
        const string ClaveRecord = "MidnightAsh.RecordOleadas";
        int? recordPrevio;
        string rutaGuardado;
        [SetUp] public void GuardarRecord()
        {
            recordPrevio = PlayerPrefs.HasKey(ClaveRecord) ? PlayerPrefs.GetInt(ClaveRecord) : null;
            rutaGuardado = Guardado.Ruta; Guardado.Ruta = System.IO.Path.Combine(Application.temporaryCachePath, "partida_prueba.json");   // la partida del jugador, intacta
        }
        [TearDown] public void RestaurarRecord()
        {
            if (recordPrevio.HasValue) PlayerPrefs.SetInt(ClaveRecord, recordPrevio.Value); else PlayerPrefs.DeleteKey(ClaveRecord);
            Guardado.Borrar(); Guardado.Ruta = rutaGuardado; Time.timeScale = 1f;
        }

        static void Colocar(Combatiente c, Vector3 pos, Vector3 mirarA)
        {
            var cc = c.GetComponent<CharacterController>(); bool on = cc.enabled; cc.enabled = false;
            c.transform.position = pos; c.transform.rotation = Quaternion.LookRotation((mirarA - pos).ToPlanoTest() + Vector3.forward * 1e-4f); cc.enabled = on;
        }

        IEnumerator Cargar()
        {
            MenuPrincipal.Saltar = true;
            SceneManager.LoadScene("Oleadas");
            yield return null; yield return null;
            modo = Object.FindAnyObjectByType<ModoOleadas>();
            Assert.NotNull(modo, "La escena Oleadas no tiene ModoOleadas");
            jugador = modo.jugador; bolsa = jugador.GetComponent<Bolsa>(); arsenal = jugador.GetComponent<Arsenal>();
            jugador.Atributos.Escalar(100f);   // la prueba no depende de esquivar
        }

        [UnityTest]
        public IEnumerator EnPreparacionNoAparecenEnemigosYEmpiezaConLaDaga()
        {
            yield return Cargar();
            Assert.AreEqual(ModoOleadas.Fase.Preparacion, modo.Estado);
            yield return new WaitForSeconds(1f);
            Assert.AreEqual(0, modo.Vivos);
            Assert.NotNull(arsenal.Empunada, "El jugador no empieza con arma");
            Assert.AreEqual("Daga de hueso", arsenal.Empunada.nombre);
            Assert.Greater(modo.Restante, 0f);
        }

        [UnityTest]
        public IEnumerator LaOleadaApareceSeLimpiaYDaCeniza()
        {
            yield return Cargar();
            modo.intervalo = 0.05f;
            modo.EmpezarOleada();
            Assert.AreEqual(ModoOleadas.Fase.Oleada, modo.Estado);
            float t = 0f;
            while (modo.Vivos == 0 && t < 5f) { t += Time.deltaTime; yield return null; }
            Assert.Greater(modo.Vivos, 0, "No apareció ningún enemigo");
            var uno = Enemigo.Vivos[0];
            Assert.AreEqual(1, uno.Combatiente.bando);
            Assert.Greater(Vector3.Distance(uno.transform.position, jugador.transform.position), 5f, "Apareció encima del jugador");
            int ceniza0 = bolsa.Ceniza;
            t = 0f;
            while ((modo.Estado == ModoOleadas.Fase.Oleada) && t < 40f)
            {
                foreach (var e in Enemigo.Vivos.ToList()) e.Combatiente.RecibirGolpe(jugador, 9999f, 0f);
                t += Time.deltaTime; yield return null;
            }
            Assert.AreEqual(ModoOleadas.Fase.Preparacion, modo.Estado, "La oleada no terminó al morir todos");
            Assert.AreEqual(2, modo.Numero);
            t = 0f;
            while (Object.FindObjectsByType<OrbeCeniza>().Length > 0 && t < 8f) { t += Time.deltaTime; yield return null; }
            Assert.Greater(bolsa.Ceniza, ceniza0 + modo.bonoOleada, "Los orbes de ceniza no llegaron a la bolsa");
        }

        [UnityTest]
        public IEnumerator LaTiendaCompraMejoraYEquipa()
        {
            yield return Cargar();
            var tienda = modo.tienda;
            var hoz = tienda.catalogo.First(a => a.nombre == "Hoz de ceniza");
            var orbe = tienda.catalogo.First(a => a.nombre == "Orbe de brasa");
            Assert.IsFalse(tienda.Comprar(hoz), "Compró sin ceniza");
            bolsa.Ganar(2000);
            int c0 = bolsa.Ceniza;
            Assert.IsTrue(tienda.Comprar(hoz));
            Assert.AreEqual(hoz, arsenal.Empunada);
            Assert.AreEqual(1, arsenal.Nivel(hoz));
            Assert.AreEqual(c0 - hoz.Precio, bolsa.Ceniza);
            Assert.AreEqual(hoz.Nivel(1).multDanio, jugador.MultiplicadorDanio, 1e-4f);
            Assert.AreEqual(hoz.Nivel(1).alcanceExtra, jugador.AlcanceExtra, 1e-4f);
            Assert.IsTrue(tienda.Comprar(hoz));
            Assert.AreEqual(2, arsenal.Nivel(hoz));
            Assert.AreEqual(hoz.Nivel(2).multDanio, jugador.MultiplicadorDanio, 1e-4f);
            Assert.IsTrue(tienda.Comprar(hoz));
            Assert.IsFalse(tienda.Comprar(hoz), "Mejoró por encima del máximo");
            Assert.IsTrue(tienda.Comprar(orbe));
            Assert.AreEqual(orbe, arsenal.Magica);
            Assert.AreEqual(orbe.Nivel(1).multDanio, jugador.MultiplicadorConjuro, 1e-4f);
            var daga = tienda.catalogo.First(a => a.nombre == "Daga de hueso");
            Assert.IsTrue(arsenal.Equipar(daga));
            Assert.AreEqual(daga, arsenal.Empunada);
            Assert.AreEqual(1f, jugador.MultiplicadorDanio, 1e-4f);
            Assert.AreEqual(orbe, arsenal.Magica, "Cambiar la empuñada no debe quitar la mágica");
        }

        [UnityTest]
        public IEnumerator CadaArmaSeVeEnSuManoConElMangoEntreLosDedos()
        {
            yield return Cargar();
            bolsa.Ganar(5000);
            foreach (var a in modo.tienda.catalogo)
            {
                Assert.NotNull(a.modelo, $"{a.nombre} no tiene modelo");
                Assert.IsTrue(arsenal.Nivel(a) > 0 ? arsenal.Equipar(a) : modo.tienda.Comprar(a), $"No se pudo equipar {a.nombre}");
                yield return null;
                bool orbita = a.modelo.GetComponent<Orbitar>();   // el orbe gira alrededor del elfo: cuelga de su raíz
                var hueso = orbita ? jugador.transform : jugador.Hueso(a.hueso);
                var modelo = hueso.Cast<Transform>().FirstOrDefault(t => t.name == a.nombre);
                Assert.NotNull(modelo, $"{a.nombre} no cuelga de {hueso.name}");
                float tam = modelo.GetComponent<Renderer>().bounds.size.magnitude;
                Assert.That(tam, Is.InRange(0.08f, 1.2f), $"{a.nombre} mide {tam} m: la escala no es la del elfo");
                if (a.tipo == TipoArma.Empunada)   // el centro del mango cae entre los nudillos del índice y del meñique
                {
                    var nudillos = (jugador.Hueso("Index1.R").position + jugador.Hueso("Little1.R").position) / 2f;
                    Assert.Less(Vector3.Distance(modelo.position, nudillos), 0.05f, $"El mango de {a.nombre} no está en el puño");
                }
                else if (orbita)
                {
                    var d = modelo.position - jugador.transform.position; d.y = 0f;
                    Assert.That(d.magnitude, Is.InRange(0.35f, 1.2f), $"{a.nombre} no orbita alrededor del elfo");
                }
                else Assert.Less(Vector3.Distance(modelo.position, hueso.position), 0.25f, $"{a.nombre} flota lejos de la mano");
            }
        }

        [UnityTest]
        public IEnumerator ElOrbeOrbitaSinAtravesarAlElfoNiSuEspada()
        {
            yield return Cargar();
            bolsa.Ganar(5000);
            foreach (var n in new[] { "Espada del brasero", "Orbe de brasa" }) Assert.IsTrue(modo.tienda.Comprar(modo.tienda.catalogo.First(a => a.nombre == n)));
            yield return null;
            var orbe = jugador.transform.Cast<Transform>().First(t => t.GetComponent<Orbitar>());
            float radio = orbe.GetComponent<MeshFilter>().sharedMesh.vertices.Max(v => v.magnitude) * orbe.lossyScale.x;
            var piel = jugador.GetComponentInChildren<SkinnedMeshRenderer>(); var trisPiel = piel.sharedMesh.triangles; var horneada = new Mesh();
            var espada = arsenal.ModeloEmpunada; var mallaEspada = espada.GetComponent<MeshFilter>().sharedMesh;
            var vEspada = mallaEspada.vertices; var tEspada = mallaEspada.triangles;
            float peor = float.MaxValue; string donde = ""; int cuadros = 0;
            Time.captureFramerate = 30;   // paso fijo: se mide cada fotograma de la animación
            try
            {
                foreach (var mov in new[] { "Ataque", "Conjuro", "Barrera", "Esquiva", "SaltoAtras", "Parry", "Desvio", "Contraataque",
                                            "Barrera", "Ataque", "Contraataque", "Conjuro", "Desvio", "SaltoAtras", "Esquiva", "Parry" })   // dos rondas: otra fase de la órbita
                {
                    if (!jugador.Ejecutar(mov)) continue;
                    for (int f = 0; f < 50; f++)
                    {
                        yield return null; cuadros++;
                        piel.BakeMesh(horneada, true);
                        float hp = Holgura(orbe.position, horneada.vertices, trisPiel, Matrix4x4.TRS(piel.transform.position, piel.transform.rotation, Vector3.one)) - radio;
                        float he = Holgura(orbe.position, vEspada, tEspada, espada.localToWorldMatrix) - radio;
                        if (Mathf.Min(hp, he) < peor) { peor = Mathf.Min(hp, he); donde = $"{mov} f{f} ({(hp < he ? "cuerpo" : "espada")})"; }
                    }
                    jugador.Detener();
                    for (int f = 0; f < 10; f++) yield return null;
                }
            }
            finally { Time.captureFramerate = 0; }
            Debug.Log($"ORBE holgura mínima {peor * 100:0.0} cm en {donde} ({cuadros} cuadros)");
            Assert.Greater(cuadros, 500, "No se ejecutaron los movimientos");
            Assert.Greater(peor, 0f, $"El orbe atravesó al elfo o a su espada: {peor * 100:0.0} cm en {donde}");
        }

        /// <summary>Distancia exacta del punto a la malla (triángulo más cercano), con la malla en mundo según m.</summary>
        static float Holgura(Vector3 p, Vector3[] v, int[] tris, Matrix4x4 m)
        {
            var w = new Vector3[v.Length]; var d2 = new float[v.Length]; float minV = float.MaxValue;
            for (int i = 0; i < v.Length; i++) { w[i] = m.MultiplyPoint3x4(v[i]); d2[i] = (w[i] - p).sqrMagnitude; minV = Mathf.Min(minV, d2[i]); }
            float corte = Mathf.Sqrt(minV) + 0.25f; corte *= corte;   // triángulos con algún vértice cerca
            float mejor = Mathf.Sqrt(minV);
            for (int i = 0; i < tris.Length; i += 3)
            {
                int a = tris[i], b = tris[i + 1], c = tris[i + 2];
                if (d2[a] > corte && d2[b] > corte && d2[c] > corte) continue;
                mejor = Mathf.Min(mejor, Vector3.Distance(p, PuntoEnTriangulo(p, w[a], w[b], w[c])));
            }
            return mejor;
        }

        static Vector3 PuntoEnTriangulo(Vector3 p, Vector3 a, Vector3 b, Vector3 c)   // Ericson, Real-Time Collision Detection 5.1.5
        {
            Vector3 ab = b - a, ac = c - a, ap = p - a;
            float d1 = Vector3.Dot(ab, ap), d2 = Vector3.Dot(ac, ap); if (d1 <= 0f && d2 <= 0f) return a;
            Vector3 bp = p - b; float d3 = Vector3.Dot(ab, bp), d4 = Vector3.Dot(ac, bp); if (d3 >= 0f && d4 <= d3) return b;
            float vc = d1 * d4 - d3 * d2; if (vc <= 0f && d1 >= 0f && d3 <= 0f) return a + ab * (d1 / (d1 - d3));
            Vector3 cp = p - c; float d5 = Vector3.Dot(ab, cp), d6 = Vector3.Dot(ac, cp); if (d6 >= 0f && d5 <= d6) return c;
            float vb = d5 * d2 - d1 * d6; if (vb <= 0f && d2 >= 0f && d6 <= 0f) return a + ac * (d2 / (d2 - d6));
            float va = d3 * d6 - d5 * d4; if (va <= 0f && d4 - d3 >= 0f && d5 - d6 >= 0f) return b + (c - b) * ((d4 - d3) / ((d4 - d3) + (d5 - d6)));
            float den = 1f / (va + vb + vc); return a + ab * (vb * den) + ac * (vc * den);
        }

        [UnityTest]
        public IEnumerator ElNecrofagoRevientaHiereYNoDaCeniza()
        {
            yield return Cargar();
            var n = modo.Aparecer(modo.prefabNecrofago);
            yield return null;
            Colocar(n.Combatiente, jugador.transform.position + jugador.transform.forward * 2f, jugador.transform.position);
            float vida0 = jugador.Atributos.Vida; int ceniza0 = bolsa.Ceniza;
            float t = 0f;
            while (n && n.Combatiente.Atributos.Vivo && t < 8f) { t += Time.deltaTime; yield return null; }
            Assert.IsFalse(n && n.Combatiente.Atributos.Vivo, "El Necrófago no reventó a 2 m del jugador");
            Assert.Less(jugador.Atributos.Vida, vida0, "La explosión no hirió al jugador");
            yield return new WaitForSeconds(1.5f);
            Assert.AreEqual(ceniza0, bolsa.Ceniza, "El Necrófago que revienta no debe dar ceniza");
        }

        [UnityTest]
        public IEnumerator LaSombraSufreMasDentroDeLaLuz()
        {
            yield return Cargar();
            var s = modo.Aparecer(modo.prefabSombra);
            var ia = s.GetComponent<IASombra>();
            yield return new WaitForSeconds(0.6f);
            Colocar(s.Combatiente, modo.brasero.transform.position + Vector3.right * 1.5f, jugador.transform.position);
            yield return null; yield return null;
            Assert.IsTrue(ia.EnLuz, "Junto al brasero la Sombra no está en la luz");
            Assert.AreEqual(1.5f, s.Combatiente.MultiplicadorDanioRecibido, 1e-4f);
            Colocar(s.Combatiente, new Vector3(0f, 0f, 9.5f), jugador.transform.position);
            yield return null; yield return null;
            Assert.IsFalse(ia.EnLuz);
            Assert.AreEqual(1f, s.Combatiente.MultiplicadorDanioRecibido, 1e-4f);
        }

        // Un MonoBehaviour en un archivo con otro nombre se serializa sin script y el efecto no aparece en el juego.
        [Test]
        public void ElCatalogoDeEfectosCargaSinScriptsPerdidos()
        {
            var cat = Resources.Load<CatalogoEfectos>(Efectos.Ruta);
            Assert.IsNotNull(cat, "El catálogo de efectos no carga desde Resources");
            Assert.GreaterOrEqual(cat.efectos.Count, 24);
            foreach (var e in cat.efectos)
            {
                Assert.IsNotNull(e.prefab, $"El efecto {e.nombre} no tiene prefab");
                Assert.IsFalse(e.prefab.GetComponentsInChildren<Component>(true).Any(c => c == null), $"El efecto {e.nombre} tiene un script perdido");
            }
        }
    }

    static class VectorTest { public static Vector3 ToPlanoTest(this Vector3 v) { v.y = 0f; return v; } }
}
