using UnityEngine;

namespace MidnightAsh
{
    /// <summary>Gira sobre un eje (runas de la Barrera y de la Canalización).</summary>
    public class Girar : MonoBehaviour
    {
        public Vector3 eje = Vector3.up; public float velocidad = 40f;
        void Update() => transform.Rotate(eje, velocidad * Time.deltaTime, Space.Self);
    }
}
