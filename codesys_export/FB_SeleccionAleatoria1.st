FUNCTION_BLOCK FB_SeleccionAleatoria1
VAR_INPUT
    EN : BOOL;          // Pulso de activación
    PIEZA1 : INT;       // Primera opción de pieza
    PIEZA2 : INT;       // Segunda opción de pieza
    PERCENT : REAL;     // Probabilidad límite (entre 0.0 y 1.0)
END_VAR

VAR_OUTPUT
    OUT : BOOL;         // Salida activa durante 2 segundos
    PERCENT_OUT : REAL; // Número aleatorio generado (0.0 a 1.0)
    PIEZA_OUT : INT;    // Pieza seleccionada
END_VAR

VAR
    // Variables internas de control
    rtrigEN : R_TRIG;   // Detector de flanco de subida
    tpOut : TP;         // Temporizador de pulso (mantiene salida X tiempo)
    
    // Variables para generar el número pseudoaleatorio (LCG)
    udiSemilla : UDINT := 123456789;
    bIniciado : BOOL := FALSE;
END_VAR

// 1. Inicializar la semilla una única vez usando el reloj del sistema
IF NOT bIniciado THEN
    udiSemilla := TIME_TO_UDINT(TIME());
    IF udiSemilla = 0 THEN 
        udiSemilla := 987654321; // Evitar semilla en cero
    END_IF
    bIniciado := TRUE;
END_IF

// 2. Detectar el flanco de subida en la entrada EN
rtrigEN(CLK := EN);

// 3. Ejecutar la lógica solo en el instante del flanco de subida
IF rtrigEN.Q THEN
    // Algoritmo Congruencial Lineal para generar un número pseudoaleatorio
    udiSemilla := (udiSemilla * 1664525 + 1013904223);
    
    // Normalizar el valor entre 0.0 y 1.0
    PERCENT_OUT := UDINT_TO_REAL(udiSemilla) / 4294967295.0;
    
    // Selección de pieza según el porcentaje
    IF PERCENT_OUT <= PERCENT THEN
        PIEZA_OUT := PIEZA1;
    ELSE
        PIEZA_OUT := PIEZA2;
    END_IF
END_IF

// 4. Activar la salida OUT durante 2 segundos usando un temporizador de pulso (TP)
tpOut(IN := rtrigEN.Q, PT := T#2S);
OUT := tpOut.Q;
