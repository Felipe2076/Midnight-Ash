using System.Collections;
using System.IO;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace MidnightAsh.Tests
{
    public class MenuTests
    {
        string rutaPrevia;

        [SetUp] public void UsarArchivoTemporal() { rutaPrevia = Guardado.Ruta; Guardado.Ruta = Path.Combine(Application.temporaryCachePath, "partida_menu.json"); Guardado.Borrar(); }
        [TearDown] public void Restaurar() { Guardado.Borrar(); Guardado.Ruta = rutaPrevia; Time.timeScale = 1f; }

        static ModoOleadas Modo() => Object.FindAnyObjectByType<ModoOleadas>();

        [UnityTest]
        public IEnumerator ElMenuEsperaArrancaLaPartidaYContinuarRecuperaLoGuardado()
        {
            MenuPrincipal.Saltar = false;
            SceneManager.LoadScene("Oleadas");
            yield return null; yield return null;
            var modo = Modo(); var menu = modo.GetComponent<MenuPrincipal>();
            Assert.IsTrue(menu.Abierto, "Al abrir el juego se ve el menú");
            Assert.IsFalse(modo.enabled, "La partida espera en el menú (sin cuenta atrás)");
            yield return null;
            Assert.AreEqual(Musica.Tema.Menu, modo.GetComponent<Musica>().tema, "Suena el tema del menú");

            menu.NuevaPartida();
            yield return null; yield return null; yield return null;
            Assert.IsFalse(menu.Abierto); Assert.IsTrue(modo.enabled, "Nueva partida arranca el modo de oleadas");
            Assert.IsTrue(modo.control.Habilitado, "y devuelve el control al jugador");

            var bolsa = modo.jugador.GetComponent<Bolsa>(); var ars = modo.jugador.GetComponent<Arsenal>();
            var hoz = modo.tienda.catalogo.Find(a => a.nombre == "Hoz de ceniza");
            bolsa.Ganar(800); Assert.IsTrue(modo.tienda.Comprar(hoz)); Assert.IsTrue(modo.tienda.Comprar(hoz));
            modo.FijarOleada(4); Guardado.Guardar(modo);
            int ceniza = bolsa.Ceniza;
            Assert.IsTrue(Guardado.Existe, "Se escribió la partida");

            MenuPrincipal.Saltar = false;
            SceneManager.LoadScene("Oleadas");
            yield return null; yield return null;
            modo = Modo(); menu = modo.GetComponent<MenuPrincipal>();
            menu.ContinuarPartida();
            yield return null; yield return null; yield return null;
            bolsa = modo.jugador.GetComponent<Bolsa>(); ars = modo.jugador.GetComponent<Arsenal>();
            Assert.AreEqual(4, modo.Numero, "Continúa en la oleada guardada");
            Assert.AreEqual(ceniza, bolsa.Ceniza, "con su ceniza");
            Assert.AreEqual(2, ars.Nivel(hoz), "con la hoz a nivel 2");
            Assert.IsTrue(ars.Equipada(hoz), "y la hoz en la mano");
        }

        [Test]
        public void UnGuardadoManipuladoSeAcota()
        {
            File.WriteAllText(Guardado.Ruta, "{\"oleada\":-50,\"ceniza\":-9,\"armas\":[\"NoExiste\"],\"niveles\":[99]}");
            var d = Guardado.Leer();
            Assert.NotNull(d);
            Assert.AreEqual(1, Mathf.Clamp(d.oleada, 1, 999));
            File.WriteAllText(Guardado.Ruta, "esto no es json");
            Assert.IsNull(Guardado.Leer(), "Un archivo roto no rompe el menú");
        }
    }
}
