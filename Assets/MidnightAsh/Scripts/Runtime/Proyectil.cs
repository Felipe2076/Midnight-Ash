using UnityEngine;

namespace MidnightAsh
{
    /// <summary>Proyectil del Conjuro: vuela recto con un leve guiado hacia el objetivo fijado.</summary>
    public class Proyectil : MonoBehaviour
    {
        public float velocidad = 14f, guiado = 2.5f, radio = 0.35f, vida = 2.5f;
        [Tooltip("El prefab trae su propio aspecto (partículas): no se tiñe ni se le añade luz.")] public bool aspectoPropio;
        [Header("Lo cambian las armas mágicas")]
        [Tooltip("Radio de la explosión al impactar (0 = solo el golpeado).")] public float radioExplosion;
        [Tooltip("Proyectil de luz: aturde a las criaturas de sombra.")] public bool luz;
        public float aturdimientoLuz = 1.5f;
        /// <summary>Al impactar o caducar: (posición, golpeó a alguien). Lo usan los efectos.</summary>
        public System.Action<Vector3, bool> AlTerminar;
        Combatiente autor, objetivo; Vector3 dir; float danio, danioPostura, nacido; GameObject estela;

        public void Configurar(Combatiente autor, Combatiente objetivo, Vector3 dir, float danio, float danioPostura)
        {
            this.autor = autor; this.objetivo = objetivo; this.dir = dir.normalized;
            this.danio = danio; this.danioPostura = danioPostura; nacido = Time.time;
            if (aspectoPropio) return;
            var r = GetComponent<Renderer>();
            if (r) { r.material.color = new Color(0.55f, 0.85f, 1f); r.material.EnableKeyword("_EMISSION"); r.material.SetColor("_EmissionColor", new Color(0.4f, 0.8f, 1.6f)); }
            var luz = gameObject.AddComponent<Light>(); luz.color = new Color(0.5f, 0.8f, 1f); luz.range = 3f; luz.intensity = 2f;
        }

        // la estela se elige al empezar: para entonces las armas mágicas ya han marcado luz o explosión
        void Start()
        {
            if (aspectoPropio) estela = Efectos.Reproducir(luz ? "EstelaLuz" : radioExplosion > 0f ? "EstelaBrasa" : "EstelaConjuro", transform.position, transform.rotation, transform, 0f);
        }

        /// <summary>La estela se suelta y se apaga sola en lugar de desaparecer de golpe con el proyectil.</summary>
        void SoltarEstela(Vector3 pos, bool golpe)
        {
            if (aspectoPropio) Efectos.Reproducir(golpe && radioExplosion > 0f ? "ExplosionConjuro" : luz ? "ImpactoLuz" : "ImpactoConjuro", pos, Quaternion.identity);
            if (!estela) return;
            estela.transform.SetParent(null);
            foreach (var ps in estela.GetComponentsInChildren<ParticleSystem>()) ps.Stop(true, ParticleSystemStopBehavior.StopEmitting);
            foreach (var l in estela.GetComponentsInChildren<Light>()) l.enabled = false;
            Destroy(estela, 1f);
        }

        void Update()
        {
            if (objetivo && objetivo.Atributos.Vivo)
            {
                var hacia = (objetivo.Hueso("Chest").position - transform.position).normalized;
                dir = Vector3.RotateTowards(dir, hacia, guiado * Time.deltaTime, 0f);
            }
            transform.position += dir * velocidad * Time.deltaTime;
            foreach (var col in Physics.OverlapSphere(transform.position, radio, ~0, QueryTriggerInteraction.Ignore))
            {
                var c = col.GetComponentInParent<Combatiente>();
                if (c == null || c == autor || autor.Aliado(c)) continue;
                Impactar(c);
                return;
            }
            if (Time.time - nacido > vida) { SoltarEstela(transform.position, false); AlTerminar?.Invoke(transform.position, false); Destroy(gameObject); }
        }

        void Impactar(Combatiente c)
        {
            c.RecibirGolpe(autor, danio, danioPostura);
            AudioCapilla.Sonar("Conjuro_Impacto", transform.position, 0.9f);
            if (luz && c.GetComponent<IASombra>()) c.Aturdir(aturdimientoLuz);
            if (radioExplosion > 0f)
                foreach (var col in Physics.OverlapSphere(transform.position, radioExplosion, ~0, QueryTriggerInteraction.Ignore))
                {
                    var o = col.GetComponentInParent<Combatiente>();
                    if (o && o != autor && o != c && !autor.Aliado(o) && o.Atributos.Vivo) o.RecibirGolpe(autor, danio * 0.5f, danioPostura * 0.5f);
                }
            SoltarEstela(transform.position, true);
            AlTerminar?.Invoke(transform.position, true);
            Destroy(gameObject);
        }
    }
}
