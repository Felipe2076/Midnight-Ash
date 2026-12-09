using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace MidnightAsh
{
    /// <summary>La Barrera como una piel de energía ceñida al cuerpo: añade su material (una copia) a las mallas del personaje
    /// mientras existe, y hace que las partículas de forma "malla" salgan de su superficie. Al destruirse lo deja como estaba.</summary>
    public class EscudoCuerpo : MonoBehaviour
    {
        public Material material;
        public Material Instancia { get; private set; }
        readonly List<(SkinnedMeshRenderer r, Material[] antes)> pieles = new();

        void Awake()
        {
            if (!material) return;
            Instancia = new Material(material);
            var dueno = GetComponentInParent<Combatiente>();
            if (!dueno) return;
            foreach (var r in dueno.GetComponentsInChildren<SkinnedMeshRenderer>())
            {
                pieles.Add((r, r.sharedMaterials));
                r.sharedMaterials = r.sharedMaterials.Append(Instancia).ToArray();   // el material de más vuelve a dibujar la malla
            }
            if (pieles.Count == 0) return;
            foreach (var ps in GetComponentsInChildren<ParticleSystem>(true))
            {
                var sh = ps.shape;
                if (sh.shapeType == ParticleSystemShapeType.SkinnedMeshRenderer) sh.skinnedMeshRenderer = pieles[0].r;
            }
        }

        void OnDestroy()
        {
            foreach (var (r, antes) in pieles) if (r) r.sharedMaterials = antes;
            if (Instancia) Destroy(Instancia);
        }
    }
}
