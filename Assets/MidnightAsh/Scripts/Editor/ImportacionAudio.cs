using UnityEditor;
using UnityEngine;

namespace MidnightAsh.EditorTools
{
    /// <summary>La música se reproduce en streaming (son pistas largas); los efectos se descomprimen al cargar para
    /// sonar sin retraso en el golpe.</summary>
    class ImportacionAudio : AssetPostprocessor
    {
        void OnPreprocessAudio()
        {
            if (!assetPath.Contains("/Resources/AudioCeniza/")) return;
            var imp = (AudioImporter)assetImporter;
            var s = imp.defaultSampleSettings;
            bool musica = System.IO.Path.GetFileName(assetPath).StartsWith("Musica_");
            s.loadType = musica ? AudioClipLoadType.Streaming : AudioClipLoadType.DecompressOnLoad;
            s.compressionFormat = AudioCompressionFormat.Vorbis;
            s.quality = musica ? 0.7f : 0.6f;
            imp.defaultSampleSettings = s;
            imp.loadInBackground = musica;
        }
    }
}
