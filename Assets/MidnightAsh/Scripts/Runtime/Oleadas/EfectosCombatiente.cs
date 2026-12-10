using UnityEngine;

namespace MidnightAsh
{
    /// <summary>Efectos de un personaje: chispas al recibir golpes, destello del parry, rotura de postura, la Barrera mientras
    /// bloquea (una piel de energía ceñida al cuerpo, con su onda en el punto del golpe) y el círculo de la Canalización.</summary>
    [RequireComponent(typeof(Combatiente))]
    public class EfectosCombatiente : MonoBehaviour
    {
        [Tooltip("Efecto al recibir un golpe: Impacto, ImpactoPodrido (Necrófago), ImpactoSombra.")] public string impacto = "Impacto";
        [Tooltip("Distancia del pecho a la piel de la Barrera donde nace la onda del golpe.")] public float radioPiel = 0.22f;

        Combatiente yo; GameObject barrera, canal; Material cupula; float aparicion, impactoT = 10f, pulso;
        static readonly int pAparicion = Shader.PropertyToID("_Aparicion"), pImpactoPos = Shader.PropertyToID("_ImpactoPos"),
                            pImpactoT = Shader.PropertyToID("_ImpactoTiempo"), pPulso = Shader.PropertyToID("_Pulso"), pCentro = Shader.PropertyToID("_Centro");

        void Awake() { yo = GetComponent<Combatiente>(); yo.AlEvento += Evento; }
        void OnDestroy() { if (yo) yo.AlEvento -= Evento; }

        Vector3 Pecho => yo.Hueso("Chest").position;
        Quaternion HaciaAtacante
        {
            get
            {
                var a = yo.UltimoAtacante;
                var d = a ? a.transform.position - transform.position : transform.forward; d.y = 0f;
                return Quaternion.LookRotation(d.sqrMagnitude > 1e-4f ? d : transform.forward);
            }
        }

        void Evento(string e)
        {
            switch (e)
            {
                case "Golpe": Efectos.Reproducir(impacto, Pecho, HaciaAtacante); break;
                case "Postura rota":
                case "Guardia rota": Efectos.Reproducir("PosturaRota", Pecho, HaciaAtacante); break;
                case "¡Parry!": Efectos.Reproducir("Parry", Pecho + transform.forward * 0.45f, transform.rotation); break;
                case "Bloqueado":
                    impactoT = 0f; pulso = 1f;
                    var p = Pecho + HaciaAtacante * Vector3.forward * radioPiel;
                    if (cupula) cupula.SetVector(pImpactoPos, p);
                    Efectos.Reproducir("Bloqueo", p, HaciaAtacante);
                    break;
            }
        }

        void Update()
        {
            // Barrera: la piel aparece de los pies a la cabeza al bloquear y se retira al soltar
            bool bloquea = yo.Bloqueando;
            aparicion = Mathf.MoveTowards(aparicion, bloquea ? 1f : 0f, Time.deltaTime * (bloquea ? 4.5f : 2.8f));
            if (aparicion > 0f && !barrera)
            {
                barrera = Efectos.Reproducir("Barrera", transform.position, transform.rotation, transform, 0f);
                var piel = barrera ? barrera.GetComponentInChildren<EscudoCuerpo>() : null;
                cupula = piel ? piel.Instancia : null;
            }
            if (barrera)
            {
                foreach (var ps in barrera.GetComponentsInChildren<ParticleSystem>())
                {
                    var em = ps.emission; em.enabled = bloquea;
                }
                foreach (var l in barrera.GetComponentsInChildren<Light>()) l.intensity = 1.1f * aparicion * (1f + pulso);
                if (cupula)
                {
                    impactoT += Time.deltaTime; pulso = Mathf.MoveTowards(pulso, 0f, Time.deltaTime * 3f);
                    cupula.SetFloat(pAparicion, Mathf.SmoothStep(0f, 1f, aparicion));
                    cupula.SetVector(pCentro, transform.position);
                    cupula.SetFloat(pImpactoT, impactoT);
                    cupula.SetFloat(pPulso, pulso * 0.45f + 0.06f * Mathf.Sin(Time.time * 5f));
                }
                if (aparicion <= 0f) { Destroy(barrera); barrera = null; cupula = null; }
            }
            // Canalización: círculo y motas mientras cura
            bool cura = yo.Accion != null && yo.Accion.tipo == TipoMovimiento.Curacion;
            if (cura && !canal) canal = Efectos.Reproducir("Canalizacion", transform.position, transform.rotation, transform, 0f);
            if (!cura && canal)
            {
                foreach (var ps in canal.GetComponentsInChildren<ParticleSystem>()) ps.Stop(true, ParticleSystemStopBehavior.StopEmitting);
                foreach (var l in canal.GetComponentsInChildren<Light>()) l.enabled = false;
                Destroy(canal, 1.2f); canal = null;
            }
        }
    }
}
