(*
    PRG_Calidad - Deteccion de la tapa de metal (caja NOK)
    ------------------------------------------------------
    Los 3 sensores de vision deben estar configurados en Factory I/O como
    "Metal Lid". Asi cada sensor solo se activa cuando pasa una tapa de
    metal (Product Lid Metal) y no con materia prima ni con bases.

    El sensor da un pulso de nivel mientras la tapa esta en su cono, por eso
    aqui se detecta el FLANCO y se enclava la marca NOK de la caja.

    La secuencia debe:
        - poner GVL.xNuevaCaja a TRUE al empezar cada caja (pulso o nivel),
        - leer GVL.xCajaNok al terminar para decidir GOOD / Defectuoso.

    Llamar a este POU DESPUES de PLC_PRG.
*)
PROGRAM PRG_Calidad
VAR
    rtVision1   : R_TRIG;
    rtVision2   : R_TRIG;
    rtVision3   : R_TRIG;
    rtNuevaCaja : R_TRIG;
END_VAR

// ------------------------------------------------------------------
// Caja nueva -> se borra la marca NOK de la caja anterior
// ------------------------------------------------------------------
rtNuevaCaja(CLK := GVL.xNuevaCaja);
IF rtNuevaCaja.Q THEN
    GVL.xCajaNok := FALSE;
END_IF;

// ------------------------------------------------------------------
// Un flanco de vision = una tapa de metal ha pasado
// ------------------------------------------------------------------
rtVision1(CLK := GVL.xVision1);   // piso 1
rtVision2(CLK := GVL.xVision2);   // piso 2
rtVision3(CLK := GVL.xVision3);   // piso 3

IF rtVision1.Q THEN
    GVL.xCajaNok    := TRUE;
    GVL.iTapasMetal := GVL.iTapasMetal + 1;
END_IF;

IF rtVision2.Q THEN
    GVL.xCajaNok    := TRUE;
    GVL.iTapasMetal := GVL.iTapasMetal + 1;
END_IF;

IF rtVision3.Q THEN
    GVL.xCajaNok    := TRUE;
    GVL.iTapasMetal := GVL.iTapasMetal + 1;
END_IF;
