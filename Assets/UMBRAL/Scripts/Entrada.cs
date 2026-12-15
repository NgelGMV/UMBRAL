using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.Controls;
using UnityEngine.InputSystem.DualShock;

/// <summary>
/// Punto único de entrada del juego: junta teclado/ratón y control (Xbox, PlayStation o genérico).
/// Recuerda cuál fue el último dispositivo usado para que los textos en pantalla muestren la tecla o el botón correcto.
///
/// Control:  stick izq. moverse · stick der. mirar · LT o clic en stick izq. correr · A/Cruz interactuar
///           B/Círculo soltar el teclado · Start/Options pausa · View/Share menú principal
///           En el teclado de código: cruceta arriba/abajo cambia el número, A lo escribe, X borra.
/// </summary>
public static class Entrada
{
    /// <summary>Verdadero si lo último que se tocó fue el control.</summary>
    public static bool UsandoMando { get { Actualizar(); return usandoMando; } }

    static bool usandoMando;
    static int ultimoFrame = -1;

    static Gamepad Mando { get { return Gamepad.current; } }

    static void Actualizar()
    {
        if (ultimoFrame == Time.frameCount) return;
        ultimoFrame = Time.frameCount;

        var gp = Mando;
        if (gp == null) { usandoMando = false; return; }
        if (MandoTocado(gp)) { usandoMando = true; return; }

        var kb = Keyboard.current;
        var raton = Mouse.current;
        if ((kb != null && kb.anyKey.wasPressedThisFrame) ||
            (raton != null && (raton.leftButton.wasPressedThisFrame || raton.delta.ReadValue().sqrMagnitude > 9f)))
            usandoMando = false;
    }

    static bool MandoTocado(Gamepad gp)
    {
        if (gp.leftStick.ReadValue().sqrMagnitude > 0.09f || gp.rightStick.ReadValue().sqrMagnitude > 0.09f) return true;
        foreach (var c in gp.allControls)
        {
            var b = c as ButtonControl;
            if (b != null && b.wasPressedThisFrame) return true;
        }
        return false;
    }

    // ---------------- Movimiento ----------------

    /// <summary>Dirección de movimiento (x = lado, y = adelante), con magnitud máxima 1.</summary>
    public static Vector2 Mover()
    {
        Vector2 v = Vector2.zero;
        var kb = Keyboard.current;
        if (kb != null)
        {
            v.x = (kb.dKey.isPressed || kb.rightArrowKey.isPressed ? 1f : 0f) - (kb.aKey.isPressed || kb.leftArrowKey.isPressed ? 1f : 0f);
            v.y = (kb.wKey.isPressed || kb.upArrowKey.isPressed ? 1f : 0f) - (kb.sKey.isPressed || kb.downArrowKey.isPressed ? 1f : 0f);
        }
        var gp = Mando;
        if (gp != null) v += gp.leftStick.ReadValue();
        return Vector2.ClampMagnitude(v, 1f);
    }

    /// <summary>Shift o gatillo izquierdo mantenidos.</summary>
    public static bool CorrerMantenido()
    {
        var kb = Keyboard.current;
        var gp = Mando;
        return (kb != null && (kb.leftShiftKey.isPressed || kb.rightShiftKey.isPressed)) ||
               (gp != null && gp.leftTrigger.ReadValue() > 0.4f);
    }

    /// <summary>Clic en el stick izquierdo: activa o desactiva correr.</summary>
    public static bool AlternarCorrer()
    {
        var gp = Mando;
        return gp != null && gp.leftStickButton.wasPressedThisFrame;
    }

    /// <summary>Movimiento del ratón en píxeles este frame.</summary>
    public static Vector2 MirarRaton()
    {
        var raton = Mouse.current;
        return raton != null ? raton.delta.ReadValue() : Vector2.zero;
    }

    /// <summary>Stick derecho, de -1 a 1 (ya con zona muerta).</summary>
    public static Vector2 MirarMando()
    {
        var gp = Mando;
        return gp != null ? gp.rightStick.ReadValue() : Vector2.zero;
    }

    // ---------------- Acciones ----------------

    static bool Tecla(Key k)
    {
        var kb = Keyboard.current;
        return kb != null && kb[k].wasPressedThisFrame;
    }

    static bool Boton(System.Func<Gamepad, ButtonControl> elegir)
    {
        var gp = Mando;
        return gp != null && elegir(gp).wasPressedThisFrame;
    }

    public static bool Interactuar()   { return InteractuarTecla() || InteractuarMando(); }
    public static bool InteractuarTecla() { return Tecla(Key.E); }
    public static bool InteractuarMando() { return Boton(g => g.buttonSouth); }
    public static bool Pausa()         { return Tecla(Key.Escape) || Boton(g => g.startButton); }
    public static bool IrAlMenu()      { return Tecla(Key.M) || Boton(g => g.selectButton); }
    public static bool Reintentar()    { return Tecla(Key.R) || Boton(g => g.buttonSouth); }
    public static bool Confirmar()     { return Tecla(Key.Enter) || Tecla(Key.NumpadEnter) || Boton(g => g.buttonSouth) || Boton(g => g.startButton); }
    public static bool SalirDelJuego() { return Tecla(Key.Escape) || Boton(g => g.selectButton); }

    // Solo control (el teclado de código usa los números del teclado directamente)
    public static bool MandoSoltar()      { return Boton(g => g.buttonEast); }
    public static bool MandoEscribir()    { return Boton(g => g.buttonSouth); }
    public static bool MandoBorrar()      { return Boton(g => g.buttonWest); }
    public static bool MandoDigitoArriba(){ return Boton(g => g.dpad.up) || Boton(g => g.leftStick.up); }
    public static bool MandoDigitoAbajo() { return Boton(g => g.dpad.down) || Boton(g => g.leftStick.down); }

    // ---------------- Textos para la pantalla ----------------

    static bool EsPlayStation { get { return Mando is DualShockGamepad; } }

    /// <summary>Nombre de la tecla o botón de interactuar ("E", "A" o "Cruz").</summary>
    public static string BtnInteractuar { get { return UsandoMando ? (EsPlayStation ? "Cruz" : "A") : "E"; } }
    public static string BtnPausa       { get { return UsandoMando ? (EsPlayStation ? "Options" : "Start") : "Esc"; } }
    public static string BtnMenu        { get { return UsandoMando ? (EsPlayStation ? "Share" : "View") : "M"; } }
    public static string BtnReintentar  { get { return UsandoMando ? (EsPlayStation ? "Cruz" : "A") : "R"; } }
    public static string BtnConfirmar   { get { return UsandoMando ? (EsPlayStation ? "Cruz" : "A") : "Enter"; } }
    public static string BtnSoltar      { get { return UsandoMando ? (EsPlayStation ? "Círculo" : "B") : "E"; } }
    public static string BtnBorrar      { get { return EsPlayStation ? "Cuadrado" : "X"; } }

    /// <summary>"Presiona E" / "Presiona A" / "Presiona Cruz".</summary>
    public static string Presiona { get { return "Presiona " + BtnInteractuar; } }

    /// <summary>Resumen de controles para la pista inicial y el menú.</summary>
    public static string ResumenControles(string separador)
    {
        if (UsandoMando)
            return "Stick izq.: moverte" + separador + "LT o clic en stick: correr" + separador + "Stick der.: mirar" + separador +
                   BtnInteractuar + ": interactuar" + separador + BtnPausa + ": pausa";
        return "WASD: moverte" + separador + "Shift: correr" + separador + "Ratón: mirar" + separador +
               "E: interactuar" + separador + "Esc: pausa";
    }
}
