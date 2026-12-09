using System.Linq;
using UnityEditor;

namespace MidnightAsh.EditorTools
{
    /// <summary>Al importar el paquete en otro proyecto, las escenas del juego quedan en Build Settings (las oleadas primero):
    /// el juego y las pruebas las cargan por nombre.</summary>
    [InitializeOnLoad]
    static class RegistrarEscenas
    {
        static RegistrarEscenas()
        {
            var lista = EditorBuildSettings.scenes.ToList();
            bool cambio = false;
            foreach (var (ruta, indice) in new[] { (ConstructorOleadas.Escena, 0), (ConstructorSala.Escena, 1) })
            {
                if (lista.Any(s => s.path == ruta) || AssetDatabase.AssetPathToGUID(ruta) == "") continue;
                lista.Insert(System.Math.Min(indice, lista.Count), new EditorBuildSettingsScene(ruta, true)); cambio = true;
            }
            if (cambio) EditorBuildSettings.scenes = lista.ToArray();
        }
    }
}
