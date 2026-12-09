using UnityEngine;
#if MIDNIGHT_INPUTSYSTEM && ENABLE_INPUT_SYSTEM
using UnityEngine.InputSystem;
#endif

namespace MidnightAsh
{
    /// <summary>Lectura de controles con teclado y ratón o mando. Usa el Input System si está instalado y,
    /// si no, el Input Manager clásico, sin necesitar un recurso de acciones.</summary>
    public static class Entrada
    {
#if MIDNIGHT_INPUTSYSTEM && ENABLE_INPUT_SYSTEM
        static Keyboard K => Keyboard.current;
        static Mouse M => Mouse.current;
        static Gamepad G => Gamepad.current;

        public static Vector2 Mover
        {
            get
            {
                var v = G != null ? G.leftStick.ReadValue() : Vector2.zero;
                if (K != null)
                    v += new Vector2((K.dKey.isPressed ? 1 : 0) - (K.aKey.isPressed ? 1 : 0), (K.wKey.isPressed ? 1 : 0) - (K.sKey.isPressed ? 1 : 0));
                return Vector2.ClampMagnitude(v, 1f);
            }
        }
        public static Vector2 Mirar => (M != null ? M.delta.ReadValue() * 0.1f : Vector2.zero) + (G != null ? G.rightStick.ReadValue() * 3f : Vector2.zero);
        public static bool Correr => (K?.leftShiftKey.isPressed ?? false) || (G?.leftStickButton.isPressed ?? false);
        public static bool AtaqueLigero => (M?.leftButton.wasPressedThisFrame ?? false) || (G?.buttonWest.wasPressedThisFrame ?? false);
        public static bool AtaquePesado => (M?.rightButton.wasPressedThisFrame ?? false) || (G?.buttonNorth.wasPressedThisFrame ?? false);
        public static bool Esquivar => (K?.spaceKey.wasPressedThisFrame ?? false) || (G?.buttonSouth.wasPressedThisFrame ?? false);
        public static bool Parry => (K?.qKey.wasPressedThisFrame ?? false) || (G?.leftShoulder.wasPressedThisFrame ?? false);
        public static bool Fijar => (K?.tabKey.wasPressedThisFrame ?? false) || (G?.rightStickButton.wasPressedThisFrame ?? false);
        public static bool Habilidad1 => (K?.digit1Key.wasPressedThisFrame ?? false) || (G?.rightShoulder.wasPressedThisFrame ?? false);
        public static bool Habilidad2 => (K?.digit2Key.isPressed ?? false) || (G != null && G.leftTrigger.ReadValue() > 0.5f);
        public static bool Habilidad3 => (K?.digit3Key.isPressed ?? false) || (G != null && G.rightTrigger.ReadValue() > 0.5f);
        public static bool Interactuar => (K?.eKey.wasPressedThisFrame ?? false) || (G?.buttonEast.wasPressedThisFrame ?? false);
        public static bool Reiniciar => (K?.rKey.wasPressedThisFrame ?? false) || (G?.startButton.wasPressedThisFrame ?? false);
        public static bool Listo => (K?.gKey.wasPressedThisFrame ?? false) || (G?.selectButton.wasPressedThisFrame ?? false);
        public static bool Cerrar => (K?.escapeKey.wasPressedThisFrame ?? false) || (G?.buttonEast.wasPressedThisFrame ?? false);
#else
        public static Vector2 Mover => Vector2.ClampMagnitude(new Vector2(Input.GetAxisRaw("Horizontal"), Input.GetAxisRaw("Vertical")), 1f);
        public static Vector2 Mirar => new Vector2(Input.GetAxis("Mouse X"), Input.GetAxis("Mouse Y")) * 2f;
        public static bool Correr => Input.GetKey(KeyCode.LeftShift);
        public static bool AtaqueLigero => Input.GetMouseButtonDown(0);
        public static bool AtaquePesado => Input.GetMouseButtonDown(1);
        public static bool Esquivar => Input.GetKeyDown(KeyCode.Space);
        public static bool Parry => Input.GetKeyDown(KeyCode.Q);
        public static bool Fijar => Input.GetKeyDown(KeyCode.Tab);
        public static bool Habilidad1 => Input.GetKeyDown(KeyCode.Alpha1);
        public static bool Habilidad2 => Input.GetKey(KeyCode.Alpha2);
        public static bool Habilidad3 => Input.GetKey(KeyCode.Alpha3);
        public static bool Interactuar => Input.GetKeyDown(KeyCode.E);
        public static bool Reiniciar => Input.GetKeyDown(KeyCode.R);
        public static bool Listo => Input.GetKeyDown(KeyCode.G);
        public static bool Cerrar => Input.GetKeyDown(KeyCode.Escape);
#endif
    }
}
