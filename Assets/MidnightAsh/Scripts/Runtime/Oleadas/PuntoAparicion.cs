using UnityEngine;

namespace MidnightAsh
{
    public enum TipoAparicion { Cualquiera, Charco, Jefe }

    /// <summary>Punto de aparición de enemigos. El mapa puede traer los suyos: el modo de oleadas usa los que haya en la escena.
    /// Charco: solo Sombras (y nunca dentro de la luz del brasero) · Jefe: el guardián.</summary>
    public class PuntoAparicion : MonoBehaviour
    {
        public TipoAparicion tipo;

        void OnDrawGizmos()
        {
            Gizmos.color = tipo == TipoAparicion.Charco ? new Color(0.6f, 0.4f, 1f) : tipo == TipoAparicion.Jefe ? Color.red : new Color(1f, 0.6f, 0.2f);
            Gizmos.DrawWireSphere(transform.position + Vector3.up * 0.05f, 0.6f);
            Gizmos.DrawLine(transform.position, transform.position + transform.forward);
        }
    }
}
