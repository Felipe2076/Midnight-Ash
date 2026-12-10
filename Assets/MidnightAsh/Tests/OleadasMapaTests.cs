using System.Collections;
using System.Linq;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.AI;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace MidnightAsh.Tests
{
    /// <summary>El modo de oleadas sobre el escenario gótico de Yorkaz (Midnight Ash › Crear oleadas en el mapa): puntos de
    /// aparición con camino hasta el elfo junto al brasero, el elfo de pie sobre el mapa y una oleada cuyos enemigos llegan hasta él.</summary>
    public class OleadasMapaTests
    {
        [UnityTest]
        public IEnumerator ElMapaDeYorkazTieneElModoDeOleadasCompleto()
        {
            // el paquete no lleva el mapa de Yorkaz: sin él la escena no existe (se crea con Midnight Ash › Crear oleadas en el mapa)
            if (!Application.CanStreamedLevelBeLoaded("Oleadas_Mapa")) Assert.Ignore("Falta la escena Oleadas_Mapa: este proyecto no tiene el mapa de Yorkaz");
            MenuPrincipal.Saltar = true;
            SceneManager.LoadScene("Oleadas_Mapa");
            yield return null; yield return null;
            var modo = Object.FindAnyObjectByType<ModoOleadas>();
            Assert.NotNull(modo, "La escena Oleadas_Mapa no tiene ModoOleadas");
            var jugador = modo.jugador; jugador.Atributos.Escalar(100f);
            var brasero = modo.brasero.transform.position;
            var puntos = Object.FindObjectsByType<PuntoAparicion>();
            Assert.GreaterOrEqual(puntos.Count(p => p.tipo == TipoAparicion.Cualquiera), 6, "Faltan puntos de aparición");
            Assert.AreEqual(1, puntos.Count(p => p.tipo == TipoAparicion.Jefe), "Falta la entrada del jefe");
            // el brasero recorta su hueco en el NavMesh (los enemigos lo rodean): se mide el camino hasta el elfo, que está a su lado
            Assert.IsTrue(NavMesh.SamplePosition(jugador.transform.position, out var suelo, 1.5f, NavMesh.AllAreas), "El elfo no está sobre el NavMesh");
            foreach (var p in puntos)
            {
                var camino = new NavMeshPath();
                Assert.IsTrue(NavMesh.CalculatePath(p.transform.position, suelo.position, NavMesh.AllAreas, camino) && camino.status == NavMeshPathStatus.PathComplete,
                              $"{p.name} no tiene camino hasta el elfo");
            }
            Assert.Less(Vector3.Distance(jugador.transform.position, brasero), 6f, "El elfo no empieza junto al brasero");

            yield return new WaitForSeconds(1f);
            Assert.Greater(jugador.transform.position.y, brasero.y - 1.5f, "El elfo se cayó del mapa");

            // el puesto del herrero: se llega a pie desde el inicio y, delante de él, se abre la tienda
            Assert.NotNull(modo.puestoTienda, "El mapa no tiene puesto del herrero");
            Assert.IsTrue(NavMesh.SamplePosition(modo.puestoTienda.position, out var frente, 1.5f, NavMesh.AllAreas), "El frente del puesto no está sobre el NavMesh");
            var aPuesto = new NavMeshPath();
            Assert.IsTrue(NavMesh.CalculatePath(suelo.position, frente.position, NavMesh.AllAreas, aPuesto) && aPuesto.status == NavMeshPathStatus.PathComplete, "No se llega al puesto");
            Assert.IsFalse(modo.CercaDeLaTienda, "La tienda se abre desde el inicio: el puesto está demasiado cerca");
            var inicio = jugador.transform.position; var cc = jugador.GetComponent<CharacterController>();
            cc.enabled = false; jugador.transform.position = frente.position; cc.enabled = true;
            yield return null;
            Assert.IsTrue(modo.CercaDeLaTienda, "Delante del puesto no se puede comprar");
            modo.tienda.Abrir(); Assert.IsTrue(modo.tienda.Abierta, "La tienda del puesto no se abre"); modo.tienda.Cerrar();
            cc.enabled = false; jugador.transform.position = inicio; cc.enabled = true;
            yield return null;

            modo.intervalo = 0.05f;
            modo.EmpezarOleada();
            float t = 0f;
            while (modo.Vivos == 0 && t < 5f) { t += Time.deltaTime; yield return null; }
            Assert.Greater(modo.Vivos, 0, "No apareció ningún enemigo en el mapa");
            var enemigo = Enemigo.Vivos.OrderBy(e => Vector3.Distance(e.transform.position, jugador.transform.position)).Last();
            float d0 = Vector3.Distance(enemigo.transform.position, jugador.transform.position);
            yield return new WaitForSeconds(4f);
            if (enemigo) Assert.Less(Vector3.Distance(enemigo.transform.position, jugador.transform.position), d0 - 2f, "Los enemigos no avanzan hacia el elfo por el mapa");
        }
    }
}
