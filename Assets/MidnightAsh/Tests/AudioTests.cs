using System.Collections;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace MidnightAsh.Tests
{
    public class AudioTests
    {
        static readonly string[] Claves =
        {
            "Elfo_Esfuerzo", "Elfo_Golpe", "Elfo_Dolor", "Elfo_Muerte", "Elfo_Cansado",
            "Necro_Gemido", "Necro_Dolor", "Necro_Ataque", "Necro_Grito", "Necro_Muerte", "Necro_Mecha", "Necro_Estallido",
            "Lobo_Grunido", "Lobo_Rugido", "Lobo_Dolor", "Lobo_Muerte", "Guardian_Golpe",
            "Sombra_Susurro", "Sombra_Emerger", "Sombra_Aviso", "Sombra_Dolor", "Sombra_Muerte", "Sombra_Zarpazo",
            "Arma_Filo", "Arma_Siega", "Arma_Brasa", "Arma_Impacto", "Arma_Parry", "Arma_Bloqueo", "Arma_Orbe", "Arma_Luz",
            "Conjuro_Impacto", "Paso", "Ropa", "Barrera_Alzar", "Ceniza", "Compra", "Mejora",
            "UI_Click", "UI_Mover", "UI_Abrir", "UI_Cerrar", "UI_Error", "UI_Confirmar", "Brasero_Fuego", "Viento",
            "Musica_Calma", "Musica_Epica", "Musica_Jefe", "Musica_Menu", "Musica_Inicio", "Musica_Superada", "Musica_Derrota",
        };

        [Test]
        public void CadaSonidoDelJuegoTieneArchivo()
        {
            foreach (var k in Claves) Assert.IsTrue(AudioCapilla.Existe(k), $"Falta el sonido {k}");
            Assert.Greater(AudioCapilla.Existe("Elfo_Dolor") ? 1 : 0, 0);
        }

        [UnityTest]
        public IEnumerator LaMusicaYLasVocesSiguenLaPartida()
        {
            MenuPrincipal.Saltar = true;
            SceneManager.LoadScene("Oleadas");
            yield return null; yield return null;
            var modo = Object.FindAnyObjectByType<ModoOleadas>();
            var musica = modo.GetComponent<Musica>();
            Assert.NotNull(musica, "El modo de oleadas no tiene música");
            Assert.AreEqual(Musica.Tema.Calma, musica.tema, "En la preparación suena la música tranquila");

            var voz = modo.jugador.GetComponent<VozCombatiente>();
            Assert.NotNull(voz, "El elfo no tiene voz");
            Assert.AreEqual("Elfo_Dolor", voz.dolor);
            Assert.AreEqual("Elfo_Cansado", voz.cansado);

            modo.EmpezarOleada();
            yield return null;
            Assert.AreEqual(Musica.Tema.Epica, musica.tema, "Al empezar la oleada suena la música épica");

            var necro = modo.Aparecer(modo.prefabNecrofago);
            var sombra = modo.Aparecer(modo.prefabSombra);
            yield return null;
            Assert.AreEqual("Necro_Dolor", necro.GetComponent<VozCombatiente>().dolor);
            Assert.AreEqual("Sombra_Susurro", sombra.GetComponent<VozCombatiente>().reposo);
            Assert.AreEqual(0f, sombra.GetComponent<VozCombatiente>().zancada, "La Sombra flota: sin pasos");

            var jefe = modo.Aparecer(modo.prefabJefe);
            yield return null;
            Assert.AreEqual(Musica.Tema.Jefe, musica.tema, "Con el guardián vivo suena su tema");
            Object.Destroy(jefe.gameObject); Object.Destroy(necro.gameObject); Object.Destroy(sombra.gameObject);
        }
    }
}
