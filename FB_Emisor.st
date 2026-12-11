(*
    FB_Emisor - Emision de UNA pieza en un emisor de Factory I/O
    -------------------------------------------------------------
    El emisor esta en modo "Controller defined", asi que expone:
        Emit : BOOL  -> emite mientras este a 1
        Part : WORD  -> mascara de bits de la pieza a emitir
        Base : WORD  -> mascara de bits de la base (0 = sin base)

    Este bloque:
        1. Al recibir una peticion (flanco de xPedir) SORTEA la pieza:
           con probabilidad lrProbNok elige wPartNok (tapa de metal) y
           si no, wPartOk (materia prima buena).
        2. Pone xEmit = TRUE y espera a que el sensor "At i" detecte la pieza.
        3. Al detectarla baja xEmit y da un pulso de 1 ciclo en xPiezaOk.
        4. Si la pieza no llega antes de tTimeout, baja xEmit y activa xFallo.
           xFallo se borra con xReset.

    El numero pseudoaleatorio se genera con un LCG (Linear Congruential
    Generator), el mismo metodo que el proyecto de ejemplo:
        semilla := semilla * 1664525 + 1013904223
        aleatorio := semilla / 2^32          -> [0.0 , 1.0)

    Este FB NO escribe las mascaras en el GVL: saca la elegida por wPart
    y PRG_Emisores la copia a GVL.wEmitterNPart.
*)
FUNCTION_BLOCK FB_Emisor
VAR_INPUT
    xPedir          : BOOL;           // Peticion de una pieza (nivel; se usa el flanco)
    xPiezaDetectada : BOOL;           // Sensor "At i" del piso
    xReset          : BOOL;           // Reset de fallo
    tTimeout        : TIME := T#25S;  // > "Max Time to Emit" + recorrido de cinta
    wPartOk         : WORD;           // Mascara de la pieza buena
    wPartNok        : WORD;           // Mascara de la pieza defectuosa (tapa metal)
    lrProbNok       : REAL := 0.5;    // Probabilidad de defecto (0.0 .. 1.0)
END_VAR

VAR_OUTPUT
    xEmit       : BOOL;               // -> GVL.yEmitterN
    xOcupado    : BOOL;               // Emitiendo / esperando la pieza
    xPiezaOk    : BOOL;               // Pulso de 1 ciclo: pieza emitida y detectada
    xFallo      : BOOL;               // No llego la pieza (se borra con xReset)
    wPart       : WORD;               // Mascara elegida -> GVL.wEmitterNPart
    xNok        : BOOL;               // TRUE si la pieza elegida es la defectuosa
    lrAleatorio : REAL;               // Ultimo numero generado (0.0 .. 1.0)
END_VAR

VAR
    rtPedir    : R_TRIG;
    tonFallo   : TON;
    iEstado    : INT;                 // 0 = reposo, 10 = emitiendo, 20 = fallo
    xPendiente : BOOL;                // Peticion aceptada, pendiente de emitir
    udiSemilla : UDINT;               // Estado del generador pseudoaleatorio (LCG)
    bIniciado  : BOOL;                // Semilla inicializada
END_VAR

// Semilla del generador (solo la primera vez)
IF NOT bIniciado THEN
    udiSemilla := UDINT#123456789;
    wPart      := wPartOk;
    bIniciado  := TRUE;
END_IF;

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
            // ----- Sorteo de la pieza (LCG) -----
            udiSemilla  := udiSemilla * UDINT#1664525 + UDINT#1013904223;
            lrAleatorio := UDINT_TO_REAL(udiSemilla) / 4294967296.0;

            IF (lrProbNok > 0.0) AND (wPartNok <> 0)
               AND (lrAleatorio < lrProbNok) THEN
                wPart := wPartNok;    // defectuosa
                xNok  := TRUE;
            ELSE
                wPart := wPartOk;     // buena
                xNok  := FALSE;
            END_IF;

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
