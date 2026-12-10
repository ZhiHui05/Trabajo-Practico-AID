(*
    PRG_Emisores - Control de los 3 emisores de piezas (P1, P2, P3)
    ---------------------------------------------------------------
    Escena: Elevator (Advanced) LZH_MMC
    Driver: Modbus TCP/IP Client
    Emisores configurados en "Controller defined".

    Mapeo (Tabla_IO_Elevator.md / GVL_Elevator.st):
        Emitter 1 -> Emit %QX23.3 | Part %QW2 | Base %QW1   (piso 1)
        Emitter 2 -> Emit %QX23.4 | Part %QW4 | Base %QW3   (piso 2)
        Emitter 3 -> Emit %QX23.5 | Part %QW6 | Base %QW5   (piso 3)

    IMPORTANTE:
        - Llamar a este POU DESPUES de la secuencia principal (PLC_PRG),
          igual que PRG_Test_IO, porque escribe GVL.yEmitterN.
        - Si PRG_Test_IO tiene xEnable = TRUE, desactivalo: tambien
          escribe GVL.yEmitterN y se pelearian.
*)
PROGRAM PRG_Emisores
VAR
    fbEmisor1 : FB_Emisor;
    fbEmisor2 : FB_Emisor;
    fbEmisor3 : FB_Emisor;
END_VAR

// ------------------------------------------------------------------
// 1) Pieza que emite cada piso (mascara de bits de "Part")
//    Se escribe cada ciclo para que nadie la deje a 0.
// ------------------------------------------------------------------
GVL.wEmitter1Base := GVL.BASE_NONE;
GVL.wEmitter1Part := GVL.PART_RAW_BLUE;    // piso 1 -> azul

GVL.wEmitter2Base := GVL.BASE_NONE;
GVL.wEmitter2Part := GVL.PART_RAW_GREEN;   // piso 2 -> verde

GVL.wEmitter3Base := GVL.BASE_NONE;
GVL.wEmitter3Part := GVL.PART_RAW_METAL;   // piso 3 -> metal

// ------------------------------------------------------------------
// 2) Logica de emision: una pieza por peticion
// ------------------------------------------------------------------
fbEmisor1(
    xPedir          := GVL.xPedirPieza1,
    xPiezaDetectada := GVL.xAt1,
    xReset          := GVL.xReset,
    tTimeout        := T#25S);

fbEmisor2(
    xPedir          := GVL.xPedirPieza2,
    xPiezaDetectada := GVL.xAt2,
    xReset          := GVL.xReset,
    tTimeout        := T#25S);

fbEmisor3(
    xPedir          := GVL.xPedirPieza3,
    xPiezaDetectada := GVL.xAt3,
    xReset          := GVL.xReset,
    tTimeout        := T#25S);

// ------------------------------------------------------------------
// 3) Salidas hacia Factory I/O y avisos para la secuencia
// ------------------------------------------------------------------
GVL.yEmitter1 := fbEmisor1.xEmit;
GVL.yEmitter2 := fbEmisor2.xEmit;
GVL.yEmitter3 := fbEmisor3.xEmit;

GVL.xEmisor1Ocupado := fbEmisor1.xOcupado;
GVL.xEmisor2Ocupado := fbEmisor2.xOcupado;
GVL.xEmisor3Ocupado := fbEmisor3.xOcupado;

GVL.xPiezaLista1 := fbEmisor1.xPiezaOk;
GVL.xPiezaLista2 := fbEmisor2.xPiezaOk;
GVL.xPiezaLista3 := fbEmisor3.xPiezaOk;

GVL.xFalloEmisor1 := fbEmisor1.xFallo;
GVL.xFalloEmisor2 := fbEmisor2.xFallo;
GVL.xFalloEmisor3 := fbEmisor3.xFallo;
