using UnityEditor;
using UnityEditor.PackageManager;
using UnityEngine;

namespace MidnightAsh.Instalacion
{
    /// <summary>Solo compila mientras falta AI Navigation (lo usan las escenas y las herramientas de editor de Midnight Ash):
    /// al importar el paquete en otro proyecto lo añade. Con él instalado este ensamblado deja de compilar.</summary>
    [InitializeOnLoad]
    static class InstalarDependencias
    {
        const string Paquete = "com.unity.ai.navigation@2.0.14";

        static InstalarDependencias()
        {
            if (SessionState.GetBool(Paquete, false)) return;   // una vez por sesión: si falla (sin red), no insiste en cada recarga
            SessionState.SetBool(Paquete, true);
            Debug.Log($"Midnight Ash: instalando {Paquete}, que necesitan las escenas y las herramientas de editor.");
            Client.Add(Paquete);
        }
    }
}
