(*
    PRG_Test_IO - Prueba de E/S del escenario Elevator
    ---------------------------------------------------
    xEnable = TRUE  -> prueba secuencial: activa una salida cada 1,5 s
                       y muestra el numero de paso en el Display (1..34).
    xEnable = FALSE -> no toca las salidas (deja mandar a PLC_PRG).

    xMirrorInputs = TRUE -> modo espejo: refleja las entradas principales
                            en luces/salidas y pone el Display a 99.

    El POU esta en MainTask DESPUES de PLC_PRG, por lo que mientras
    xEnable sea TRUE manda sobre las salidas.
*)

PROGRAM PRG_Test_IO
VAR
    xEnable       : BOOL := TRUE;   // TRUE = prueba secuencial de salidas
    xMirrorInputs : BOOL := FALSE;  // TRUE = refleja entradas en luces/salidas
    tonStep       : TON;
    iStep         : INT := 1;
END_VAR

IF NOT xEnable THEN
    RETURN;
END_IF;

// Apagar todas las salidas
GVL.yConveyor0 := FALSE;
GVL.yConveyor1 := FALSE;
GVL.yConveyor2 := FALSE;
GVL.yConveyor3 := FALSE;
GVL.yLoad := FALSE;
GVL.yUnload := FALSE;
GVL.yUp := FALSE;
GVL.yDown := FALSE;
GVL.ySlow := FALSE;
GVL.yWarningLight := FALSE;
GVL.yStartLight := FALSE;
GVL.yResetLight := FALSE;
GVL.yStopLight := FALSE;
GVL.yFloor1 := FALSE;
GVL.yFloor2 := FALSE;
GVL.yFloor3 := FALSE;
GVL.yGreen1 := FALSE;
GVL.yYellow1 := FALSE;
GVL.yRed1 := FALSE;
GVL.yGreen2 := FALSE;
GVL.yYellow2 := FALSE;
GVL.yRed2 := FALSE;
GVL.yGreen3 := FALSE;
GVL.yYellow3 := FALSE;
GVL.yRed3 := FALSE;
GVL.yEmitter0 := FALSE;
GVL.yEmitter1 := FALSE;
GVL.yEmitter2 := FALSE;
GVL.yEmitter3 := FALSE;
GVL.yPusher := FALSE;
GVL.ySalidaGood := FALSE;
GVL.ySalidaDefective := FALSE;
GVL.yRemoverGood := FALSE;
GVL.yRemoverDefective := FALSE;

// Modo espejo: entradas -> luces/salidas
IF xMirrorInputs THEN
    GVL.yStartLight := GVL.xStart;
    GVL.yStopLight := GVL.xStop;
    GVL.yResetLight := GVL.xReset;
    GVL.yWarningLight := GVL.xEmergencyStop;
    GVL.yGreen1 := GVL.xAuto;
    GVL.yRed1 := GVL.xManual;
    GVL.yFloor1 := (GVL.xAt1 OR GVL.xAt1_Low OR GVL.xAt1_High);
    GVL.yFloor2 := (GVL.xAt2 OR GVL.xAt2_Low OR GVL.xAt2_High);
    GVL.yFloor3 := (GVL.xAt3 OR GVL.xAt3_Low OR GVL.xAt3_High);
    GVL.yYellow1 := GVL.xAtElevator;
    GVL.yYellow2 := GVL.xAtEntry;
    GVL.yYellow3 := GVL.xAtExit;
    GVL.yGreen2 := GVL.xVision1;
    GVL.yGreen3 := GVL.xVision2;
    GVL.yRed2 := GVL.xVision3;
    GVL.yRed3 := GVL.xSensorPusher;
    GVL.yLoad := GVL.xPusherFrontLimit;
    GVL.yUnload := GVL.xPusherBackLimit;
    GVL.ySlow := GVL.xFIORunning;
    GVL.wDisplay := 99;
    RETURN;
END_IF;

// Prueba secuencial: una salida cada 1.5 s
tonStep(IN := NOT tonStep.Q, PT := T#1500MS);
IF tonStep.Q THEN
    iStep := iStep + 1;
    IF iStep > 34 THEN
        iStep := 1;
    END_IF;
END_IF;

CASE iStep OF
    1:  GVL.yConveyor0 := TRUE;
    2:  GVL.yConveyor1 := TRUE;
    3:  GVL.yConveyor2 := TRUE;
    4:  GVL.yConveyor3 := TRUE;
    5:  GVL.yLoad := TRUE;
    6:  GVL.yUnload := TRUE;
    7:  GVL.yUp := TRUE;
    8:  GVL.yDown := TRUE;
    9:  GVL.ySlow := TRUE;
    10: GVL.yWarningLight := TRUE;
    11: GVL.yStartLight := TRUE;
    12: GVL.yResetLight := TRUE;
    13: GVL.yStopLight := TRUE;
    14: GVL.yFloor1 := TRUE;
    15: GVL.yFloor2 := TRUE;
    16: GVL.yFloor3 := TRUE;
    17: GVL.yGreen1 := TRUE;
    18: GVL.yYellow1 := TRUE;
    19: GVL.yRed1 := TRUE;
    20: GVL.yGreen2 := TRUE;
    21: GVL.yYellow2 := TRUE;
    22: GVL.yRed2 := TRUE;
    23: GVL.yGreen3 := TRUE;
    24: GVL.yYellow3 := TRUE;
    25: GVL.yRed3 := TRUE;
    26: GVL.yEmitter0 := TRUE;
    27: GVL.yEmitter1 := TRUE;
    28: GVL.yEmitter2 := TRUE;
    29: GVL.yEmitter3 := TRUE;
    30: GVL.yPusher := TRUE;
    31: GVL.ySalidaGood := TRUE;
    32: GVL.ySalidaDefective := TRUE;
    33: GVL.yRemoverGood := TRUE;
    34: GVL.yRemoverDefective := TRUE;
END_CASE;

GVL.wDisplay := INT_TO_WORD(iStep);
