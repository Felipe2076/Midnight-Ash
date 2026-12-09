using System.Collections;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace MidnightAsh.Tests
{
    /// <summary>Recorre el bucle de la sala de prueba: brasero, resistencia, golpe con daño, invulnerabilidad,
    /// parry con réplica y temporizador. Requiere haber creado la escena (Midnight Ash › Crear sala de prueba).</summary>
    public class SalaPruebaTests
    {
        Partida partida; Combatiente jugador, guardian;

        static void Colocar(Combatiente c, Vector3 pos, Vector3 mirarA)
        {
            var cc = c.GetComponent<CharacterController>(); cc.enabled = false;
            c.transform.position = pos; c.transform.rotation = Quaternion.LookRotation(mirarA - pos); cc.enabled = true;
        }

        IEnumerator Cargar()
        {
            SceneManager.LoadScene("SalaPrueba");
            yield return null; yield return null;
            partida = Object.FindFirstObjectByType<Partida>();
            Assert.NotNull(partida, "La escena SalaPrueba no tiene Partida");
            jugador = partida.jugador; guardian = partida.guardian;
        }

        IEnumerator EsperarLibre(Combatiente c, float max = 3f)
        {
            float t = 0f;
            while (!c.Libre && t < max) { t += Time.deltaTime; yield return null; }
            Assert.IsTrue(c.Libre, $"{c.name} no vuelve a estar libre");
        }

        [UnityTest]
        public IEnumerator BucleDeCombate()
        {
            yield return Cargar();
            Assert.AreEqual(EstadoPartida.Esperando, partida.Estado);
            partida.Encender();
            partida.ia.Despierto = false;   // el guardián quieto: la prueba controla cada golpe
            Assert.AreEqual(EstadoPartida.Combate, partida.Estado);

            // ataque: gasta resistencia y el golpe conecta con el guardián a un metro
            Colocar(guardian, jugador.transform.position + jugador.transform.forward * 1.1f, jugador.transform.position);
            float vida0 = guardian.Atributos.Vida, res0 = jugador.Atributos.Resistencia;
            Assert.AreNotEqual(jugador.transform, jugador.Hueso("Hand.R"), "No se encuentra el hueso Hand.R en el modelo importado");
            var manoReposo = jugador.Hueso("Hand.R").position;
            Assert.IsTrue(jugador.Ejecutar("Ataque"));
            Assert.Less(jugador.Atributos.Resistencia, res0);
            yield return new WaitForSeconds(Movimiento.Tiempo(11));
            var mano = jugador.Hueso("Hand.R").position;
            Assert.Greater(Vector3.Distance(mano, manoReposo), 0.25f, "La animación no mueve la mano: el clip no se está aplicando");
            Assert.Less(Vector3.Distance(mano, jugador.transform.position), 2.5f, "La mano se sale del personaje: escala del clip incorrecta");
            string diag = $"mano {mano} · guardián {guardian.transform.position} · tiempo de clip {jugador.Animacion.Tiempo:0.00}";
            yield return EsperarLibre(jugador);
            Assert.Less(guardian.Atributos.Vida, vida0, "El ataque no conectó: " + diag);
            yield return EsperarLibre(guardian);

            // esquiva: invulnerable dentro de su ventana, el golpe no hace daño
            Assert.IsTrue(jugador.Ejecutar("Esquiva"));
            yield return new WaitForSeconds(Movimiento.Tiempo(9));
            Assert.IsTrue(jugador.Invulnerable);
            float vida1 = jugador.Atributos.Vida;
            jugador.RecibirGolpe(guardian, 20f, 20f);
            Assert.AreEqual(vida1, jugador.Atributos.Vida);
            yield return EsperarLibre(jugador);

            // parry de frente: aturde al atacante y abre la réplica con daño multiplicado
            Colocar(guardian, jugador.transform.position + jugador.transform.forward * 1.2f, jugador.transform.position);
            Assert.IsTrue(jugador.Ejecutar("Parry"));
            yield return new WaitForSeconds(Movimiento.Tiempo(6));
            Assert.IsTrue(jugador.EnParry);
            jugador.RecibirGolpe(guardian, 20f, 20f);
            Assert.AreEqual(EstadoCombate.Aturdido, guardian.Estado);
            Assert.IsTrue(jugador.PuedeReplicar);
            yield return EsperarLibre(jugador);
            float vida2 = guardian.Atributos.Vida;
            Assert.IsTrue(jugador.Replicar());
            yield return EsperarLibre(jugador);
            Assert.Less(guardian.Atributos.Vida, vida2 - 30f, "La réplica no aplicó el multiplicador");

            // temporizador y fases
            Assert.Less(partida.Restante, partida.duracion);
            Assert.AreEqual(1, partida.Fase);
        }

        [UnityTest]
        public IEnumerator ElGuardianAtacaSoloTrasEncenderElBrasero()
        {
            yield return Cargar();
            Colocar(guardian, jugador.transform.position + jugador.transform.forward * 2f, jugador.transform.position);
            yield return new WaitForSeconds(1.5f);
            Assert.IsTrue(guardian.Libre, "El guardián actuó con el brasero apagado");
            partida.Encender();
            float t = 0f;
            while (guardian.Accion == null && t < 6f) { t += Time.deltaTime; yield return null; }
            Assert.NotNull(guardian.Accion, "El guardián no atacó tras despertar");
        }
    }
}
