(*
    FB_Emisor - Emision de UNA pieza en un emisor de Factory I/O
    -------------------------------------------------------------
    El emisor esta en modo "Controller defined", asi que expone:
        Emit : BOOL  -> emite mientras este a 1
        Part : WORD  -> mascara de bits de la pieza a emitir
        Base : WORD  -> mascara de bits de la base (0 = sin base)

    Este bloque:
        1. Al recibir una peticion (flanco de xPedir) pone xEmit = TRUE.
        2. Espera a que el sensor "At i" del piso detecte la pieza.
        3. Al detectarla baja xEmit y da un pulso de 1 ciclo en xPiezaOk.
        4. Si la pieza no llega antes de tTimeout, baja xEmit y activa xFallo.
           xFallo se borra con xReset.

    Las mascaras Part/Base las escribe PRG_Emisores, no este FB.
*)
FUNCTION_BLOCK FB_Emisor
VAR_INPUT
    xPedir          : BOOL;           // Peticion de una pieza (nivel; se usa el flanco)
    xPiezaDetectada : BOOL;           // Sensor "At i" del piso
    xReset          : BOOL;           // Reset de fallo
    tTimeout        : TIME := T#25S;  // > "Max Time to Emit" + recorrido de cinta
END_VAR

VAR_OUTPUT
    xEmit    : BOOL;                  // -> GVL.yEmitterN
    xOcupado : BOOL;                  // Emitiendo / esperando la pieza
    xPiezaOk : BOOL;                  // Pulso de 1 ciclo: pieza emitida y detectada
    xFallo   : BOOL;                  // No llego la pieza (se borra con xReset)
END_VAR

VAR
    rtPedir    : R_TRIG;
    tonFallo   : TON;
    iEstado    : INT;                 // 0 = reposo, 10 = emitiendo, 20 = fallo
    xPendiente : BOOL;                // Peticion aceptada, pendiente de emitir
END_VAR

// Vigilancia: cuenta solo mientras se espera la pieza
tonFallo(IN := (iEstado = 10), PT := tTimeout);

// Flanco de la peticion: una peticion = una pieza como maximo
rtPedir(CLK := xPedir);
IF rtPedir.Q THEN
    xPendiente := TRUE;
END_IF;

xPiezaOk := FALSE;

CASE iEstado OF
0:  // ---------- Reposo ----------
    xEmit    := FALSE;
    xOcupado := FALSE;

    IF xReset THEN
        xFallo := FALSE;
    END_IF;

    IF xPendiente AND NOT xFallo THEN
        IF xPiezaDetectada THEN
            // Ya hay una pieza en el sensor: no se emite otra
            xPendiente := FALSE;
            xFallo     := TRUE;
        ELSE
            xPendiente := FALSE;
            xEmit      := TRUE;
            xOcupado   := TRUE;
            iEstado    := 10;
        END_IF;
    END_IF;

10: // ---------- Emitiendo, esperando la pieza ----------
    xEmit    := TRUE;
    xOcupado := TRUE;

    IF xPiezaDetectada THEN
        xEmit    := FALSE;
        xOcupado := FALSE;
        xPiezaOk := TRUE;
        iEstado  := 0;
    ELSIF tonFallo.Q THEN
        xEmit    := FALSE;
        xOcupado := FALSE;
        xFallo   := TRUE;
        iEstado  := 20;
    END_IF;

20: // ---------- Fallo: la pieza no llego ----------
    xEmit    := FALSE;
    xOcupado := FALSE;
    IF xReset THEN
        xFallo  := FALSE;
        iEstado := 0;
    END_IF;
END_CASE;
