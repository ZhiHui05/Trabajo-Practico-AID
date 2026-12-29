PROGRAM ST_Proyecto
VAR

END_VAR

//EmergencyStop MAXIMA PRIORIDAD
IF NOT GVL.xEmergencyStop THEN
	// Seta pulsada: paro forzado
    GVL.xEmergenciaActiva := TRUE;
	GVL.xResetEmergenciaPendiente := FALSE;
ELSIF GVL.xEmergenciaActiva AND NOT GVL.xResetEmergenciaPendiente THEN
	// Seta liberada: reset a condiciones iniciales
    GVL.xResetEmergenciaPendiente := TRUE;
	
	GVL.fbAuto.SFCReset := TRUE;
    GVL.fbAuto();
    GVL.fbAuto.SFCReset := FALSE;

    GVL.fbManual.SFCReset := TRUE;
    GVL.fbManual();
    GVL.fbManual.SFCReset := FALSE;

    GVL.fbFloor0.SFCReset := TRUE;
    GVL.fbFloor0();
    GVL.fbFloor0.SFCReset := FALSE;

    GVL.fbFloor1.SFCReset := TRUE;
    GVL.fbFloor1();
    GVL.fbFloor1.SFCReset := FALSE;

    GVL.fbFloor2.SFCReset := TRUE;
    GVL.fbFloor2();
    GVL.fbFloor2.SFCReset := FALSE;

    GVL.fbFloor3.SFCReset := TRUE;
    GVL.fbFloor3();
    GVL.fbFloor3.SFCReset := FALSE;

    GVL.fbSalida.SFCReset := TRUE;
    GVL.fbSalida();
    GVL.fbSalida.SFCReset := FALSE;
	
	ModoMarcha.SFCReset := TRUE;

    // Variables de estado a condiciones iniciales
    GVL.xParoActivo := FALSE;
    GVL.xResetPendiente := FALSE;
    GVL.xAutoIniciado := FALSE;
    GVL.xManualIniciado := FALSE;
    GVL.xCajaNOK := FALSE;
    GVL.xCajaNOKLote := FALSE;
    GVL.Num_Lotes := 0;
    GVL.HMI_OK := FALSE;
    GVL.HMI_1 := 0;
    GVL.HMI_2 := 0;
    GVL.HMI_3 := 0;
    GVL.wDisplay := 0;
	
	
ELSE
    // Cuando ModoMarcha ya ha procesado su SFCReset, salir de emergencia
    IF GVL.xResetEmergenciaPendiente THEN
        ModoMarcha.SFCReset := FALSE;
        GVL.xResetEmergenciaPendiente := FALSE;
        GVL.xEmergenciaActiva := FALSE;
    END_IF;
END_IF;

//Verificacion si se ha pulsado EmergencyStop o Stop
GVL.xHabilitacionSalidas :=  GVL.xEmergencyStop AND NOT GVL.xEmergenciaActiva AND NOT GVL.xParoActivo;

//Encapsulamiento Modo de Marchas con EmergencyStop
IF NOT GVL.xEmergenciaActiva THEN
	//Reset: Se guarda que se quiere reiniciar y se deja terminar el lote y se deja en condiciones iniciales
	IF ModoMarcha.E0.x THEN
		GVL.xParoActivo := FALSE;
		GVL.xResetPendiente := FALSE;
		GVL.xAutoIniciado := FALSE;
		GVL.xManualIniciado := FALSE;
	ELSE
		IF (ModoMarcha.E2.x OR ModoMarcha.E3.x) AND GVL.xReset THEN
			GVL.xResetPendiente := TRUE;
		END_IF;
	END_IF;
	
	
	// Stop: Congela en la etapa actual hasta que se pulse Start para renaudar en donde se paro
	IF (ModoMarcha.E1.x OR ModoMarcha.E2.x OR ModoMarcha.E3.x) AND NOT GVL.xStop THEN
		GVL.xParoActivo := TRUE;
	ELSIF GVL.xParoActivo AND GVL.xStart THEN
		GVL.xParoActivo := FALSE;
	END_IF;
	
	// Modo Automatico
	IF ModoMarcha.E2.x THEN
		IF NOT GVL.xParoActivo THEN
			GVL.fbAuto();
			IF NOT GVL.fbAuto.E30.x THEN
				GVL.xAutoIniciado := TRUE;
			END_IF;
		END_IF;
	ELSIF NOT GVL.fbAuto.E30.x THEN
		GVL.fbAuto.SFCReset := TRUE;
		GVL.fbAuto();
		GVL.fbAuto.SFCReset := FALSE;
	END_IF;
	
	// Modo Manual
	IF ModoMarcha.E3.x THEN
		IF NOT GVL.xParoActivo THEN
			GVL.fbManual();
			IF NOT GVL.fbManual.E40.x THEN
				GVL.xManualIniciado := TRUE;
			END_IF;
		END_IF;
	ELSIF NOT GVL.fbManual.E40.x THEN
		GVL.fbManual.SFCReset := TRUE;
		GVL.fbManual();
		GVL.fbManual.SFCReset := FALSE;
	END_IF;
END_IF;

//----------------------------------------------
//Declaracion de Flancos de PLC_AUTO
GVL.FlancoF_AtEntry(CLK := GVL.xAtEntry);
GVL.FlancoR_AtElevator(CLK := GVL.xAtElevator);
GVL.FlancoF_AtElevator(CLK := GVL.xAtElevator);
GVL.FlancoR_AtExit(CLK := GVL.xAtExit);

GVL.FlancoF_At1(CLK := GVL.xAt1);
GVL.FlancoF_At2(CLK := GVL.xAt2);
GVL.FlancoF_At3(CLK := GVL.xAt3);
GVL.FlancoF_AtExit(CLK := GVL.xAtExit);

GVL.rtVision1(CLK := GVL.xVision1);
GVL.rtVision2(CLK := GVL.xVision2);
GVL.rtVision3(CLK := GVL.xVision3);

//Declaracion de Flancos de PLC_MANUAL
GVL.FlancoR_At1(CLK := GVL.xAt1);
GVL.FlancoR_At2(CLK := GVL.xAt2);
GVL.FlancoR_At3(CLK := GVL.xAt3);
GVL.FlancoR_E52(CLK := GVL.fbManual.E52.x);
GVL.FlancoR_E62(CLK := GVL.fbManual.E62.x);
GVL.FlancoR_E72(CLK := GVL.fbManual.E72.x);
//---------------------------------------------------

// Grafcets parciales de conveyors, activos solo cuando no hay paro
IF NOT GVL.xEmergenciaActiva THEN
	IF NOT GVL.xParoActivo THEN
		GVL.fbFloor0();
		GVL.fbFloor1();
		GVL.fbFloor2();
		GVL.fbFloor3();
		GVL.fbSalida();
	END_IF;
END_IF;

//Salidas de la Celula
GVL.FlancoR_Pusher(CLK := GVL.xSensorPusher);
GVL.FlancoF_Pusher(CLK := GVL.xSensorPusher);

GVL.ySalidaGood := GVL.xHabilitacionSalidas AND (GVL.fbSalida.E23.x OR GVL.fbSalida.E24.x 
OR GVL.fbSalida.E26.x OR GVL.fbAuto.E40.x);
GVL.ySalidaDefective := GVL.xHabilitacionSalidas AND GVL.fbSalida.E25.x;
GVL.yPusher := GVL.xHabilitacionSalidas AND GVL.fbSalida.E25.x;
GVL.yRemoverDefective := GVL.xHabilitacionSalidas AND GVL.fbSalida.E25.x;
GVL.yRemoverGood := GVL.xHabilitacionSalidas AND GVL.fbSalida.E26.x;

IF NOT GVL.xEmergenciaActiva THEN
	//Deteccion Defectuosos
	IF (GVL.rtVision1.Q AND (GVL.fbAuto.E34.x OR GVL.fbManual.E51.x)) 
	OR (GVL.rtVision2.Q AND (GVL.fbAuto.E36.x OR GVL.fbManual.E61.x)) 
	OR (GVL.rtVision3.Q AND (GVL.fbAuto.E38.x OR GVL.fbManual.E71.x)) THEN
		GVL.xCajaNok := TRUE;
	END_IF;
	//IF (GVL.xVision1 AND PLC_AUTO.E34.x) OR (GVL.xVision2 AND PLC_AUTO.E36.x) OR (GVL.xVision3 AND PLC_AUTO.E38.x) THEN
	//    GVL.xCajaNok := TRUE;
	//END_IF;
	
	//Reset: al entrar en E25 (caja ya clasificada y retirada)
	GVL.FlancoF_E25(CLK := GVL.fbSalida.E25.x);
	IF GVL.FlancoF_E25.Q THEN
		GVL.xCajaNok := FALSE;
	END_IF;
	
	//Congela Resultado de la vision 
	IF GVL.FlancoF_AtExit.Q THEN
		GVL.xCajaNokLote := GVL.xCajaNok;
	END_IF;
END_IF;

//------------------Salidas------------------------

//Ascensor
GVL.yLoad	:= GVL.xHabilitacionSalidas AND (GVL.fbAuto.E32.x OR GVL.fbAuto.E40.x OR GVL.fbManual.E81.x);
GVL.yUp 	:= GVL.xHabilitacionSalidas AND (GVL.fbAuto.E33.x OR GVL.fbAuto.E35.x OR GVL.fbAuto.E37.x OR 
GVL.fbManual.E50.x OR GVL.fbManual.E60.x OR GVL.fbManual.E70.x);

//GVL.ySlow	:= PLC_AUTO.E33.x OR PLC_AUTO.E35.x OR PLC_AUTO.E37.x  OR PLC_AUTO.E39.x;
GVL.yDown	:= GVL.xHabilitacionSalidas AND (GVL.fbAuto.E39.x OR GVL.fbManual.E80.x 
OR (ModoMarcha.E0.x AND GVL.fbAuto.E30.x AND NOT GVL.xAt0_Low)
OR (ModoMarcha.E0.x AND GVL.fbManual.E40.x AND NOT GVL.xAt0_Low));
//GVL.yDown	:= GVL.xHabilitacionSalidas AND (GVL.fbAuto.E39.x OR GVL.fbManual.E80.x);
	
//Conveyors
GVL.yConveyor0	:= GVL.xHabilitacionSalidas AND (GVL.fbFloor0.E11.x OR ( GVL.xAtEntry AND GVL.fbAuto.E31.x) 
OR ( GVL.xAtEntry AND GVL.fbManual.E41.x));
GVL.yConveyor1	:= GVL.xHabilitacionSalidas AND (GVL.fbAuto.E34.x OR (GVL.fbFloor1.E13.x AND GVL.xAt1) 
OR (GVL.fbManual.E51.x AND NOT GVL.xAt1));
GVL.yConveyor2	:= GVL.xHabilitacionSalidas AND (GVL.fbAuto.E36.x OR (GVL.fbFloor2.E15.x AND GVL.xAt2) 
OR (GVL.fbManual.E61.x AND NOT GVL.xAt2));
GVL.yConveyor3	:= GVL.xHabilitacionSalidas AND (GVL.fbAuto.E38.x OR (GVL.fbFloor3.E17.x AND GVL.xAt3) 
OR (GVL.fbManual.E71.x AND NOT GVL.xAt3));

//Emitters
GVL.yEmitter0	:= GVL.xHabilitacionSalidas AND GVL.fbFloor0.E11.x;
GVL.yEmitter1	:= GVL.xHabilitacionSalidas AND (GVL.fbFloor1.E13.x AND GVL.xAt1);
GVL.yEmitter2	:= GVL.xHabilitacionSalidas AND (GVL.fbFloor2.E15.x AND GVL.xAt2);//Si los sensores At_i detectan objeto no emittiremos objeto 
GVL.yEmitter3	:= GVL.xHabilitacionSalidas AND (GVL.fbFloor3.E17.x AND GVL.xAt3);//ni moveremos la cinta
//--------------------------------------------------

IF NOT GVL.xEmergenciaActiva THEN
	//Manual
	IF GVL.fbManual.E40.x THEN
		GVL.Num_Lotes := 0;
		GVL.HMI_OK	:= FALSE;
	END_IF;
	
	IF GVL.FlancoR_E52.Q OR GVL.FlancoR_E62.Q OR GVL.FlancoR_E72.Q THEN
		GVL.Num_Lotes := GVL.Num_Lotes + 1;
	END_IF;;
	
	IF GVL.FlancoR_At1.Q AND (GVL.HMI_1 > 0) THEN
		GVL.HMI_1 := GVL.HMI_1 - 1;
	END_IF;
	
	IF GVL.FlancoR_At2.Q AND (GVL.HMI_2 > 0) THEN
		GVL.HMI_2 := GVL.HMI_2 - 1;
	END_IF;
	
	IF GVL.FlancoR_At3.Q AND (GVL.HMI_3 > 0) THEN
		GVL.HMI_3 := GVL.HMI_3 - 1;
	END_IF;
END_IF;
