using System.Linq;
using UnityEditor;

namespace MidnightAsh.EditorTools
{
    /// <summary>Importa el paquete V5 como espera el juego: rig Generic (reproduce capa, cola, pelo, orejas y torsión
    /// tal como se hornearon), normales del FBX (las ponderadas) y bucles marcados en los clips cíclicos.</summary>
    public class ImportacionPersonajes : AssetPostprocessor
    {
        static readonly string[] Bucles = { "Guardia", "Avance", "Carrera", "Retroceso", "PasoLateral", "Barrera", "Canalizacion", "Amenaza", "Proteccion",
                                            "Reposo", "Deambular", "CarreraTorpe", "Flotar", "Deslizarse" };   // los enemigos

        bool EsPaquete => assetPath.Replace('\\', '/').Contains("/Personajes/PackV5/");
        bool EsArmas => assetPath.Replace('\\', '/').Contains("/MidnightAsh/Armas/") || assetPath.Replace('\\', '/').Contains("/MidnightAsh/Mapa/");
        public override uint GetVersion() => 7;   // al cambiar el postprocesado, Unity reimporta el paquete

        /// <summary>El nodo del armature (y la raíz) no se animan: su curva de escala traería la del FBX de clip y
        /// sobrescribiría la conversión de centímetros a metros del modelo base (el esqueleto crecería ×100).</summary>
        void OnPostprocessAnimation(UnityEngine.GameObject raiz, UnityEngine.AnimationClip clip)
        {
            if (!EsPaquete) return;
            foreach (var b in AnimationUtility.GetCurveBindings(clip))
                if (!b.path.Contains("/")) AnimationUtility.SetEditorCurve(clip, b, null);
        }

        void OnPreprocessModel()
        {
            if (EsArmas)   // armas y adornos del mapa: solo malla y jerarquía (el esqueleto sirve para leer dónde cae cada arma en la mano)
            {
                var ma = (ModelImporter)assetImporter;
                ma.animationType = ModelImporterAnimationType.None; ma.importAnimation = false;
                ma.importNormals = ModelImporterNormals.Import; ma.importBlendShapes = false; ma.isReadable = true;   // las pruebas miden su malla
                return;
            }
            if (!EsPaquete) return;
            var mi = (ModelImporter)assetImporter;
            bool esBase = assetPath.Contains("Char_");
            mi.animationType = ModelImporterAnimationType.Generic;
            mi.avatarSetup = esBase ? ModelImporterAvatarSetup.CreateFromThisModel : ModelImporterAvatarSetup.NoAvatar;
            mi.importAnimation = !esBase;
            mi.isReadable = esBase;   // la Barrera emite partículas desde la piel del personaje y las pruebas leen la malla deformada
            mi.preserveHierarchy = true;   // el FBX de clip solo trae el armature: sin esto Unity lo usa como raíz y las rutas de las curvas no coinciden con el modelo
            mi.importNormals = ModelImporterNormals.Import;
            mi.importBlendShapes = false;
            mi.animationCompression = ModelImporterAnimationCompression.KeyframeReduction;
            mi.animationRotationError = 0.2f; mi.animationPositionError = 0.2f;   // conserva la cascada de los dedos
        }

        void OnPreprocessAnimation()
        {
            if (!EsPaquete) return;
            var mi = (ModelImporter)assetImporter;
            bool bucle = Bucles.Any(b => assetPath.Contains("_" + b + "_IP"));
            var clips = mi.defaultClipAnimations;
            foreach (var c in clips) { c.loopTime = bucle; c.lockRootRotation = c.lockRootHeightY = c.lockRootPositionXZ = false; }
            mi.clipAnimations = clips;
        }
    }
}
