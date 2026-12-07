# Problema 12 — Automatización de un ascensor multinivel para una célula de empaquetado

> Enunciado de funcionamiento para la elaboración de los GRAFCET. La numeración es provisional, por continuidad con `Tema4_Problemas.pdf`, y la referencia principal es `TrabajoAID_v0.5.docx` (§4–§8).

## 1. Planteamiento y descripción de la instalación

Debe realizarse la automatización del ascensor multinivel de una célula de empaquetado. El ascensor comunica la planta baja (PB) con los pisos 1, 2 y 3. En la planta baja se introducen las cajas vacías y se descargan las cajas terminadas; en cada piso hay un emisor de piezas, una cinta transportadora, un detector de llegada de pieza y un sensor de visión. El ascensor dispone de `Load` y `Unload` para cargar y descargar la caja, de `Up` y `Down` para el movimiento vertical y de `Slow` para la aproximación y el nivelado. Además, cuenta con dos sensores inductivos por nivel, `At i (low)` y `At i (high)`, que informan de la llegada y del nivelado, y con los pilotos `Floor 1`, `Floor 2` y `Floor 3`, que indican el piso en el que se encuentra.

La planta baja dispone de `Emitter 0` y `Conveyor 0` para introducir las cajas, de `At entry` y `At exit` para confirmar la entrada y la salida de la caja, y de `At elevator` para confirmar que la caja está centrada en la plataforma. La salida se bifurca: una caja correcta se envía a `Cinta_Salida_GOOD` y se retira con `Remover_GOOD`, mientras que una caja defectuosa se desvía con el `Pusher` a `Cinta_Salida_Defectuoso` y se retira con `Remover_Defectuosos`. El pusher cuenta con `Sensor_Pusher`, que detecta la caja en la posición de desvío, y con los fines de carrera `Pusher (Front Limit)` y `Pusher (Back Limit)`.

El objetivo del automatismo es transportar una caja vacía desde PB hasta los pisos que indique la receta, cargar en ella las piezas correspondientes y devolverla a PB para clasificarla como caja buena (OK) o defectuosa (NOK). La caja se marca NOK únicamente cuando contiene una tapa de metal; en ese caso la tapa se carga y se cuenta dentro del total de la receta, pero el ciclo no se interrumpe y la caja se desvía al final mediante el pusher. El automatismo debe gobernar el ascensor, los emisores, las cintas, el pusher, las cintas de salida, los removedores, los pilotos y el display, y debe integrarse con el selector Auto/Manual, los pulsadores `Start`, `Stop` y `Reset`, la seta de emergencia y el HMI. No se pide una secuencia única de acciones, sino un automatismo jerarquizado con supervisión, modos de marcha, funcionamiento y GRAFCET parciales.

## 2. Tipos de pieza, recetas y lotes

En el piso 1 se sirven piezas azules (`RawMaterialBlue`), en el piso 2 piezas metálicas (`RawMaterialMetal`) y en el piso 3 piezas verdes (`RawMaterialGreen`); la caja es una `StackableBox`. Además de la pieza buena, cada piso puede entregar una tapa de metal (`BaseMaterial`), que constituye el único defecto de calidad contemplado. Los sensores de visión deben configurarse para detectar `Metal Lid`; cuando `Vision Sensor i = 1`, la pieza que llega es una tapa de metal y la caja se marcará NOK.

La caja admite entre una y cinco piezas. El lote L1 está formado por una pieza azul, una metálica y una verde, con un total de tres piezas; el lote L2 por dos azules, una metálica y una verde, con un total de cuatro; y el lote L3 por dos azules, dos metálicas y una verde, con un total de cinco. El lote L4 es una receta a medida en la que se pueden elegir entre cero y cinco piezas de cada tipo, siempre que el total esté comprendido entre una y cinco piezas. Un lote equivale a una caja, de modo que en Auto continuo se repite el mismo lote hasta que se ordene `Stop`, `Reset` o emergencia. La tapa de metal sustituye a una pieza buena, por lo que el número total de piezas de la receta no cambia; si la caja contiene al menos una tapa, se marca NOK.

## 3. Señales del sistema

Para evitar ambigüedades, `i` representa el piso y toma los valores 1, 2 o 3. Los sensores `At i (low)` y `At i (high)` son los inductivos del ascensor y determinan, respectivamente, la llegada y el nivelado. El detector `At i`, sin sufijo, es el sensor de pieza al final de la cinta del piso `i`, por lo que no debe confundirse con los anteriores. `At entry` y `At exit` confirman la entrada y la salida de la caja, mientras que `At elevator` confirma que la caja está centrada en la plataforma. `Sensor_Pusher` detecta la caja en la posición de desvío y los fines de carrera del pusher determinan si está extendido o replegado.

Las señales `Stop` y `Emergency stop` son NC: un valor 1 significa que el pulsador no está actuado o que la seta está liberada, y un valor 0 significa que se ha pulsado o que hay emergencia. Para que las transiciones por flanco sean coherentes, el GRAFCET utiliza las señales normalizadas `xStop = NOT Stop`, que vale 1 cuando se pulsa `Stop`, y `xEmergency = NOT Emergency stop`, que vale 1 cuando hay emergencia. El símbolo `↑` indica flanco de subida, `CI` significa condiciones iniciales, `T` es un tiempo de supervisión configurable y `NOK` identifica una caja con tapa de metal.

La tabla siguiente recoge las entradas y salidas agrupadas por tipo de elemento: cintas, emisores, accionamientos del ascensor, pistón de desvío, sensores, pulsadores, pilotos, removedores, comunicación y display. Las direcciones son las direcciones Modbus de los tags de Factory I/O y la columna CODESYS indica el mapeo previsto en el PLC. Todas las señales son de tipo `Bit` salvo el display, que es `Int`.

| Grupo | Tipo | Tag | Addr | CODESYS | Descripción |
|---|---|---|---:|---|---|
| **Cintas transportadoras** | | | | | |
| | Salida | `Conveyor 0` | 11 | `%QX21.3` | Cinta de entrada |
| | Salida | `Conveyor 1` | 8 | `%QX21.0` | Cinta de P1 |
| | Salida | `Conveyor 2` | 10 | `%QX21.2` | Cinta de P2 |
| | Salida | `Conveyor 3` | 24 | `%QX23.0` | Cinta de P3 |
| | Salida | `Cinta_Salida_GOOD` | 14 | `%QX21.6` | Cinta de cajas OK |
| | Salida | `Cinta_Salida_Defectuoso` | 29 | `%QX23.5` | Cinta de cajas NOK |
| **Emisores** | | | | | |
| | Salida | `Emitter 0` | 13 | `%QX21.5` | Emisor de cajas |
| | Salida | `Emitter 1` | 17 | `%QX22.1` | Emisor de P1 |
| | Salida | `Emitter 2` | 9 | `%QX21.1` | Emisor de P2 |
| | Salida | `Emitter 3` | 23 | `%QX22.7` | Emisor de P3 |
| **Accionamientos del ascensor** | | | | | |
| | Salida | `Load` | 0 | `%QX20.0` | Cargar en la cabina |
| | Salida | `Unload` | 1 | `%QX20.1` | Descargar |
| | Salida | `Up` | 2 | `%QX20.2` | Subir |
| | Salida | `Down` | 3 | `%QX20.3` | Bajar |
| | Salida | `Slow` | 4 | `%QX20.4` | Velocidad lenta |
| **Pistón de desvío (pusher) y sus sensores** | | | | | |
| | Salida | `Pusher` | 28 | `%QX23.4` | Extiende el pusher |
| | Entrada | `Pusher (Front Limit)` | 4 | `%IX20.4` | Pusher extendido |
| | Entrada | `Pusher (Back Limit)` | 11 | `%IX21.3` | Pusher replegado |
| | Entrada | `Sensor_Pusher` | 25 | `%IX23.1` | Caja en la posición de desvío |
| **Sensores de posición del ascensor** | | | | | |
| | Entrada | `At 0 (low)` | 16 | `%IX22.0` | Llegada a planta baja |
| | Entrada | `At 0 (high)` | 17 | `%IX22.1` | Nivelado en planta baja |
| | Entrada | `At 1 (low)` | 5 | `%IX20.5` | Llegada a P1 |
| | Entrada | `At 1 (high)` | 6 | `%IX20.6` | Nivelado en P1 |
| | Entrada | `At 2 (low)` | 7 | `%IX20.7` | Llegada a P2 |
| | Entrada | `At 2 (high)` | 8 | `%IX21.0` | Nivelado en P2 |
| | Entrada | `At 3 (low)` | 9 | `%IX21.1` | Llegada a P3 |
| | Entrada | `At 3 (high)` | 10 | `%IX21.2` | Nivelado en P3 |
| **Sensores de presencia de caja** | | | | | |
| | Entrada | `At entry` | 0 | `%IX20.0` | Caja en la entrada de la plataforma |
| | Entrada | `At exit` | 1 | `%IX20.1` | Caja en la salida de la plataforma |
| | Entrada | `At elevator` | 22 | `%IX22.6` | Caja centrada en la plataforma |
| **Sensores de presencia de pieza** | | | | | |
| | Entrada | `At 1` | 20 | `%IX22.4` | Pieza al final de la cinta de P1 |
| | Entrada | `At 2` | 23 | `%IX22.7` | Pieza al final de la cinta de P2 |
| | Entrada | `At 3` | 21 | `%IX22.5` | Pieza al final de la cinta de P3 |
| **Sensores de visión** | | | | | |
| | Entrada | `Vision Sensor 1` | 18 | `%IX22.2` | Tapa de metal en P1 (1 = defecto) |
| | Entrada | `Vision Sensor 2` | 19 | `%IX22.3` | Tapa de metal en P2 |
| | Entrada | `Vision Sensor 3` | 24 | `%IX23.0` | Tapa de metal en P3 |
| **Pulsadores y selector** | | | | | |
| | Entrada | `Start` | 2 | `%IX20.2` | Marcha |
| | Entrada | `Stop` | 3 | `%IX20.3` | Paro (NC: 1 = no pulsado) |
| | Entrada | `Reset` | 12 | `%IX21.4` | Reset |
| | Entrada | `Emergency stop` | 13 | `%IX21.5` | Seta (NC: 1 = liberada) |
| | Entrada | `Manual` | 14 | `%IX21.6` | Selector en Manual |
| | Entrada | `Auto` | 15 | `%IX21.7` | Selector en Auto |
| **Pilotaje y señalización** | | | | | |
| | Salida | `Start light` | 19 | `%QX22.3` | Piloto Start |
| | Salida | `Stop light` | 20 | `%QX22.4` | Piloto Stop |
| | Salida | `Reset light` | 21 | `%QX22.5` | Piloto Reset |
| | Salida | `Warning light` | 18 | `%QX22.2` | Luz de aviso |
| | Salida | `Floor 1` | 31 | `%QX23.7` | Ascensor en P1 |
| | Salida | `Floor 2` | 32 | `%QX24.0` | Ascensor en P2 |
| | Salida | `Floor 3` | 33 | `%QX24.1` | Ascensor en P3 |
| | Salida | `Green 1` | 25 | `%QX23.1` | Torre P1 verde |
| | Salida | `Red 1` | 26 | `%QX23.2` | Torre P1 rojo |
| | Salida | `Yellow 1` | 27 | `%QX23.3` | Torre P1 ámbar |
| | Salida | `Green 2` | 5 | `%QX20.5` | Torre P2 verde |
| | Salida | `Red 2` | 6 | `%QX20.6` | Torre P2 rojo |
| | Salida | `Yellow 2` | 7 | `%QX20.7` | Torre P2 ámbar |
| | Salida | `Green 3` | 12 | `%QX21.4` | Torre P3 verde |
| | Salida | `Red 3` | 15 | `%QX21.7` | Torre P3 rojo |
| | Salida | `Yellow 3` | 22 | `%QX22.6` | Torre P3 ámbar |
| **Removedores de salida** | | | | | |
| | Salida | `Remover_GOOD` | 16 | `%QX22.0` | Retira caja OK |
| | Salida | `Remover_Defectuosos` | 30 | `%QX23.6` | Retira caja NOK |
| **Comunicación** | | | | | |
| | Entrada | `FACTORY I/O (Running)` | 26 | `%IX23.2` | Simulación en marcha |
| **Display** | | | | | |
| | Entrada (IR) | `Display` | 0 | `%QW0` (IR0) | Número de caja/lote (Int) |

Las direcciones 0 a 26 de entrada y 0 a 33 de salida son las utilizadas por el PLC; la dirección 34 de salida queda libre. No se mapean al PLC `FACTORY I/O (Paused)`, `FACTORY I/O (Reset)`, `FACTORY I/O (Time Scale)`, `FACTORY I/O (Run)`, `FACTORY I/O (Pause)` ni `FACTORY I/O (Camera Position)`. El display se lee como registro de entrada y muestra el número de caja o lote en curso. Los pilotos de las torres indican el estado de la célula: verde cuando está en marcha, ámbar cuando está parada y rojo cuando hay emergencia; `Warning light` parpadea mientras exista una alarma activa, y `Start light`, `Stop light` y `Reset light` reflejan el estado de sus pulsadores.

## 4. Funcionamiento

### 4.1 Condiciones iniciales y homing

El sistema solo puede arrancar cuando la seta de emergencia está liberada (`Emergency stop = 1`), el ascensor está en planta baja y nivelado (`At 0 (low) = 1` y `At 0 (high) = 1`), no hay caja en la plataforma (`At elevator = 0`, `At entry = 0` y `At exit = 0`), las cintas y los emisores están parados, el pusher está replegado (`Pusher (Back Limit) = 1` y `Pusher (Front Limit) = 0`), la receta es válida (`xRecValid = 1`), no hay alarmas activas, `FACTORY I/O (Running) = 1` y el modo seleccionado es Auto o Manual.

Al energizar el PLC, o después de una emergencia o un fallo, se realiza una secuencia de homing que lleva el ascensor a planta baja, comprueba los sensores de nivel y deja la célula en condiciones iniciales. Hasta que no se alcanzan las condiciones iniciales no se permite entrar en producción. La producción se ordena con un flanco de subida de `Start` y solo si las condiciones iniciales y la receta son válidas.

### 4.2 Ciclo normal de una caja

El ciclo comienza cuando `Emitter 0` suelta una caja y `Conveyor 0` la traslada a la entrada del ascensor. `At entry` confirma la llegada de la caja y `Load` la introduce en la plataforma; `At elevator` confirma que la caja ha quedado centrada. A continuación, la receta indica la siguiente pieza que hay que cargar y el ascensor se dirige al piso correspondiente: P1 para las piezas azules, P2 para las metálicas y P3 para las verdes.

El movimiento se realiza con `Up` o `Down` según el sentido y con `Slow` en la aproximación. La llegada se detecta con `At i (low)` y el nivelado con `At i (high)`, y el movimiento se detiene al alcanzar este último. Una vez nivelado el ascensor, se activa `Conveyor i`; cuando `At i` detecta la pieza al final de la cinta, `Vision Sensor i` comprueba si es una tapa de metal y, a continuación, `Load` introduce la pieza en la caja e incrementa el contador. Si la pieza es una tapa de metal, la caja se marca NOK, pero la pieza se carga igualmente y el ciclo continúa sin detenerse.

Los pasos anteriores se repiten para cada pieza de la receta. Si la siguiente pieza corresponde al mismo piso, no es necesario un nuevo movimiento; si corresponde a otro piso, el ascensor se desplaza al nuevo nivel. Completada la receta, el ascensor baja a planta baja y se nivela con `At 0 (high)`. `Unload` extrae la caja de la plataforma y `At exit` confirma la descarga. Si la caja no contiene tapa de metal, pasa a `Cinta_Salida_GOOD` y se retira con `Remover_GOOD`; si contiene tapa de metal, se marca NOK y el `Pusher` la desvía a `Cinta_Salida_Defectuoso` para retirarla con `Remover_Defectuosos`. Finalmente se actualiza el display con el número de caja o lote y, en Auto continuo, comienza otra caja con el mismo lote.

### 4.3 Movimiento y nivelado del ascensor

`Up` y `Down` son mutuamente excluyentes y no pueden activarse a la vez. `Slow` se utiliza en la aproximación al piso y durante el nivelado. La llegada se detecta con `At i (low)` y el nivelado se confirma con `At i (high)`; el ascensor solo se considera detenido en un piso cuando `At i (high) = 1` y `Up = Down = 0`. El piloto `Floor i` se activa cuando el ascensor está nivelado en el piso `i`. Si el ascensor ya se encuentra en el piso solicitado, no se ordena movimiento y se pasa directamente al servicio de pieza.

El diseño debe impedir el cambio de sentido mientras el ascensor no se haya detenido y nivelado. Tras una emergencia, si la caja no ha quedado centrada, el ascensor baja igualmente a planta baja y la caja se envía a defectuosos.

### 4.4 Carga, descarga y clasificación

`Load` solo se activa cuando hay una caja en la posición de entrada y el ascensor está preparado para recibirla. `Unload` solo se activa cuando el ascensor está nivelado en planta baja. `At entry` confirma la entrada de la caja y `At exit` confirma su salida, mientras que `At elevator` confirma que la caja está centrada en la plataforma. El `Pusher` solo se extiende cuando `Sensor_Pusher` detecta la caja en la posición de desvío; se mantiene extendido hasta `Pusher (Front Limit)` y se repliega hasta `Pusher (Back Limit)`. No existe sensor de salida de caja, por lo que la salida se supervisa con `Sensor_Pusher` y un temporizador.

### 4.5 Gestión de piezas y cajas NOK

Cuando `Vision Sensor i = 1`, la pieza es una tapa de metal. La tapa se carga en la caja y se cuenta dentro del total de la receta, y la caja se marca NOK en cuanto se detecta. La producción no se detiene por una tapa de metal; la desviación de la caja NOK se realiza al final del ciclo mediante el pusher. Una caja solo es NOK por contener una tapa de metal, ya que no se contemplan otros defectos de calidad, y la tapa sustituye a una pieza buena, de modo que el total de piezas de la caja no cambia.

## 5. Modos de marcha

En Auto continuo la receta es de solo lectura. `Start` arranca la producción si las condiciones iniciales y la receta son válidas y, al terminar una caja, esta se descarga, se actualiza el display y comienza automáticamente otra caja con el mismo lote. La producción continúa hasta `Stop`, `Reset` o emergencia.

En Manual la receta es editable desde el HMI. El operario puede elegir L1, L2, L3 o una receta a medida, y debe validarla; `Start` solo se habilita si la receta es válida. Validar la receta no cambia de modo, y `Start` arranca la producción sin pasar a Auto. Durante la producción la receta queda bloqueada. No hay modo de ajuste manual ni submodos, y el HMI muestra «MANUAL · Produciendo» mientras la célula está en marcha.

Existen dos mandos de modo: el selector físico `Auto`/`Manual` y los botones Auto/Manual del HMI. Ninguno manda por nivel, sino que ambos son peticiones. El modo efectivo se guarda en una variable latch `xModeAuto` y solo se acepta un cambio en A1, es decir, en reposo, sin caja y sin alarmas. Las señales del selector se leen por flanco, el último cambio válido gana y, si en el mismo scan coinciden selector y HMI, gana el selector físico. Al arrancar el PLC, el modo efectivo se inicializa con la posición del selector; si el selector llega incoherente, el modo seguro es Manual y se genera un aviso. Fuera de A1 el cambio de modo se ignora y se registra como A09, y si el modo efectivo y el selector no coinciden, el HMI muestra un aviso de discrepancia.

## 6. Paradas, reset y emergencia

Un `Stop` produce una parada ordenada en punto seguro: se pasa de A3 a A4, se congela la etapa activa del GRAFCET de producción y las cintas y el ascensor se detienen donde estén. La caja se conserva y `Start` vuelve a F1 para continuar la misma caja. Un `Reset` normal, en cambio, pasa de A2 a F3 y después a A4 y A1: termina la caja en curso, la descarga, apaga los emisores y deja el ascensor en planta baja, pero no empieza otra caja. Por tanto, `Stop` y `Reset` no son el mismo evento: `Stop` conserva la caja y se reanuda con `Start`, mientras que `Reset` termina la caja y deja la célula en condiciones iniciales.

La emergencia se activa cuando `xEmergency = 1` y lleva al estado D1, con parada inmediata y salidas a cero. La caja se descarta, se baja igualmente a planta baja y se envía a defectuosos. Tras liberar la seta y pulsar `Reset`, se pasa por A5 y A6, se realiza el homing y se limpian las alarmas; después se exige `Start` para reanudar. Un fallo de proceso lleva de F1 a D2, con parada segura y alarma; una vez resuelto el fallo y pulsado `Reset`, se pasa por A5 y A6 y se vuelve a A1. En ningún caso hay rearranque automático.

El fin de lote se gestiona dentro de F1: se descarga la caja y se actualiza el contador. En Auto continuo empieza otra caja, mientras que con `Reset` se pasa a A2. La caja no se pierde en ningún caso: toda caja debe terminar en la línea GOOD o en la línea de Defectuosos.

## 7. Alarmas, fallos y robustez

La alarma A01 corresponde a la tapa de metal: cuando `Vision Sensor i = 1` se marca la caja NOK, pero no se detiene la producción. La alarma A02 corresponde a una receta inválida y bloquea la transición A1 → F1. La alarma A03 corresponde a un atasco o timeout, cuando no llega `At i` o `At elevator` en un tiempo T, y provoca parada segura y paso a D2. La alarma A07 corresponde a un fallo del pusher, cuando no se alcanza `Front Limit` o `Back Limit` en un tiempo T, y provoca parada de descarga y paso a D2. La alarma A09 corresponde a un cambio de modo en marcha: se ignora y se registra. La alarma A10 corresponde a una pérdida de comunicación, cuando no hay heartbeat Modbus o `FACTORY I/O (Running) = 0`, y lleva las salidas a cero y el sistema a D2.

Para garantizar la robustez, deben supervisarse con temporizador la llegada de la caja (`At elevator`) y de la pieza (`At i`), así como los fines de carrera del pusher. Debe impedirse la activación simultánea de `Up` y `Down`, utilizarse `Slow` en la aproximación y el nivelado y no cambiarse de sentido hasta que el ascensor esté detenido y nivelado. También debe supervisarse el heartbeat de Modbus, llevarse las salidas a cero ante emergencia o fallo, impedir el rearranque automático, no perder cajas, mantener coherentes los contadores de cajas y piezas y permitir el rearme y registro de las alarmas. `Warning light` parpadea mientras haya una alarma activa.

## 8. Modelo GEMMA

El automatismo debe representarse con un modelo GEMMA y con GRAFCET jerárquicos. Los estados que deben cubrirse son A1, parada de la P.O. en estado inicial, con el ascensor en planta baja, sin caja, cintas paradas y seta liberada; A2, parada solicitada en fin de ciclo, que corresponde a `Reset` y termina la caja en curso sin empezar otra; A3, parada solicitada en estado determinado, que corresponde a `Stop` y conserva la caja; A4, parada obtenida, con el movimiento detenido y posibilidad de reanudar o volver a A1; A5, preparación para la reanudación tras un fallo, con seta liberada y `Reset`, descarte de la caja, homing y limpieza de alarmas; A6, puesta de la P.O. en estado inicial, con homing al energizar o tras A5; F1, producción normal, con el ciclo completo de caja en Auto continuo o Manual; F3, maniobras de cierre en la rama de `Reset`, con descarga o desvío, apagado de emisores y ascensor en planta baja; D1, parada de urgencia por seta, con salidas a cero; y D2, diagnóstico y tratamiento de fallo, por atasco, pusher o Modbus, con parada segura y alarma.

Las transiciones principales son las siguientes: A6 → A1 cuando se alcanzan las condiciones iniciales; A1 → F1 con `↑Start`, condiciones iniciales y receta válida; F1 → A3 con `↑xStop`; A3 → A4 cuando se alcanza el punto seguro; A4 → F1 con `↑Start` y la misma caja si la parada fue por `Stop`; F1 → A2 con `↑Reset`; A2 → F3 al terminar el lote o la caja; F3 → A4 cuando terminan las maniobras de cierre; A4 → A1 cuando se alcanzan las condiciones iniciales en la rama de `Reset`; cualquier estado → D1 cuando `xEmergency = 1`; D1 → A5 cuando `xEmergency = 0` y no hay fallo; D1 → D2 cuando el fallo persiste tras el rearme; D2 → A5 cuando el fallo se resuelve y `xEmergency = 0`; A5 → A6 cuando `xEmergency = 0` y no se está en condiciones iniciales; y F1 → D2 cuando se detecta un fallo de proceso.

Los estados A7, F2, F4, F5, F6 y D3 no se utilizan. A7 no se usa porque no se reanuda en un estado determinado, sino que tras el fallo se pasa por A6 y A1. F2 no se usa como estado propio porque preparar la caja y mover el ascensor forman parte de F1, y el homing corresponde a A5 y A6. F4 y F5 no se usan porque no hay verificación en desorden ni en orden, ya que la visión es un control de calidad dentro de F1. F6 no se usa porque no hay modo de pruebas ni jog. D3 no se usa porque ante cualquier fallo de máquina se para en D2 y no se produce en degradado; la tapa NOK es un problema de calidad, no un fallo. El estado GEMMA se implementará en una variable `xState` con los valores A1, A2, A3, A4, A5, A6, F1, F3, D1 y D2, y la variable `xStopCause` registrará si la parada en A4 proviene de `Stop` o de `Reset` para decidir si se reanuda F1 o se pasa a A1.

## 9. Requisitos del GRAFCET y del PLC

El diseño debe ser un automatismo jerarquizado, no un único GRAFCET plano. Debe incluir un GRAFCET de supervisión y seguridad que contemple la seta, los fallos, el modo, el HMI y las alarmas y que permanezca activo en todo momento; un GRAFCET de modos de marcha que gestione la selección Auto/Manual, el latch y el cambio solo en A1; un GRAFCET de funcionamiento que desarrolle el ciclo de caja desde la entrada hasta la clasificación; y GRAFCET parciales para el gobierno del ascensor, el servicio de pieza en cada piso, la carga y descarga de la caja, el rechazo mediante el pusher, la salida GOOD/Defectuoso y el homing.

Como nomenclatura de referencia, puede utilizarse G0 para la supervisión, G1 para el inicio y homing, G2 para preparar la caja, G3 para servir la pieza, G4 para cerrar y descargar y G5 para la siguiente caja o el fin de lote. Los parciales pueden denominarse `G_Elevador`, que gobierna `Up`, `Down`, `Slow` y los sensores `low/high`; `G_Piso_i`, que gobierna el emisor, la cinta, `At i`, la visión y la carga de pieza; `G_Caja`, que gobierna `Load`/`Unload`, `At entry`, `At exit` y `At elevator`; `G_Rechazo`, que gobierna el pusher, `Sensor_Pusher` y los fines de carrera; `G_Salida`, que gobierna las cintas y los removedores GOOD/Defectuoso; y `G_Homing`, que busca la planta baja y comprueba los sensores.

El GRAFCET debe utilizar la simbología y las reglas de la norma UNE-EN 60848:2022. Las etapas y transiciones se implementarán en SFC y las acciones en un único POU en LD/ST. Cada acción debe estar asociada a su etapa, sin utilizar variables de estado para forzar acciones fuera del GRAFCET, y debe existir una etapa inicial con retorno a la misma. No hay modo paso a paso: el GRAFCET corre solo. Las acciones de movimiento deben quedar inhibidas en emergencia y en fallo. La estructura mínima del GRAFCET de funcionamiento debe cubrir la preparación de la caja, el servicio de pieza repetible por piso, el cierre y la descarga, la siguiente caja o fin de lote, el homing y el gobierno del ascensor.

## 10. Supuestos y límites

Se considera que un lote equivale a una caja y que la caja admite entre una y cinco piezas. El único defecto de calidad es la tapa de metal, que sustituye a una pieza buena y no añade una pieza extra. No se implementan faltas de material ni cajas parciales, no hay cortina de luz y la única parada de emergencia es la seta. No se añaden topes `StopBlade` ni un sensor de salida de caja; la salida se supervisa con `Sensor_Pusher` y un temporizador. El display muestra el número de caja o lote, las torres indican en verde que la célula está en marcha, en ámbar que está parada y en rojo que hay emergencia, y el tag `Cinta_Salida_Defetuoso` se renombra a `Cinta_Salida_Defectuoso` sin cambiar su GUID.

Los emisores se configuran de modo que `Emitter 1` emita solo piezas azules, `Emitter 2` solo piezas metálicas y `Emitter 3` solo piezas verdes, y los sensores de visión se configuran para detectar `Metal Lid`. Si tras una emergencia la caja no está centrada, se baja igualmente a planta baja y se envía a defectuosos. Si el selector y el HMI no coinciden, se muestra un aviso y el modo efectivo es el último cambio válido. El PLC es CODESYS virtual con WebVisu y la comunicación es Modbus TCP. No hay jog ni modo de ajuste manual y nunca hay rearranque automático.

## 11. Pruebas de aceptación

El diseño debe superar, al menos, las siguientes pruebas. T01 comprueba que `Start` sin condiciones iniciales no arranca y genera un aviso. T02 comprueba que el lote L1 produce una caja OK de tres piezas, y T03 que L2 y L3 producen cajas OK de cuatro y cinco piezas. T04 verifica que en Auto continuo se repiten cajas hasta `Stop`. T05 comprueba que un cambio de modo en marcha se ignora y se registra como A09, y T06 que un cambio HMI/selector en A1 cambia el modo y avisa si no coinciden. T07 verifica que en Manual se edita la receta y `Start` arranca sin cambiar de modo. T08 comprueba que una tapa de metal produce una caja NOK que se desvía con el pusher a Defectuosos.

T09 verifica que un `Stop` a media caja permite reanudar la misma caja con `Start`, y T10 que una emergencia descarta la caja, realiza el homing y la envía a Defectuosos. T11 comprueba que un `Reset` normal termina la caja y espera en A1. T12 verifica que un atasco genera A03 y parada segura, T13 que un fallo de pusher genera A07 y parada de descarga, y T14 que una pérdida de comunicación genera A10 y salidas a cero. T15 comprueba que validar la receta no cambia de modo, T16 que `Stop` en F1 pasa por A3 y A4 y que `Start` vuelve a F1 con la misma caja, y T17 que `Reset` en F1 pasa por A2, F3, A4 y A1 sin empezar otra caja. T18 comprueba que un fallo de proceso lleva de F1 a D2 y que, una vez resuelto y pulsado `Reset`, se pasa por A5 y A6 hasta A1.

Los criterios globales de aceptación son la ausencia de bloqueos, la coherencia de los contadores, el rearme correcto de las alarmas, la no pérdida de cajas y que toda caja termine en GOOD o en Defectuoso.

## 12. HMI y supervisión

El HMI debe incluir una pantalla principal con el estado GEMMA, el modo Auto/Manual, el piso del ascensor, la caja o lote, la receta y la alarma activa; una pantalla de recetas y lotes para seleccionar L1–L4, editar cantidades y validar; una pantalla de alarmas con activas e histórico y reconocimiento; una pantalla de contadores con cajas OK/NOK, piezas por tipo y piezas por hora; una pantalla de diagnóstico y GEMMA con las E/S activas, el heartbeat Modbus y el estado GEMMA; y una pantalla Manual para editar la receta, con `Start` habilitado si la receta es válida.

El HMI debe mostrar «Modo efectivo: AUTO/MANUAL» y «Selector: AUTO/MANUAL», y avisar si no coinciden. Los botones Auto/Manual del HMI solo están habilitados en A1. En Auto la receta es de solo lectura y en Manual es editable, y validar no cambia de modo. El HMI no tiene submodos: solo indicador Auto/Manual, botones Auto/Manual en A1, receta, alarmas, contadores y diagnóstico. Debe verse el estado GEMMA y las E/S activas.

## 13. Entregables

Debe entregarse una memoria con este enunciado, la tabla de E/S, el modelo GEMMA, los GRAFCET y la justificación de los estados no utilizados; un proyecto CODESYS con SFC para etapas y transiciones y un único POU LD/ST para acciones; un HMI WebVisu con las pantallas indicadas; la escena de Factory I/O configurada; un vídeo de demostración de duración igual o inferior a quince minutos; y la declaración del uso de IA. La numeración del problema es provisional y puede ajustarse al documento final.

## 14. Referencias

Se toman como referencia `TrabajoAID_v0.5.docx` para la definición del proyecto, `Tema4_Problemas.pdf` para el estilo y la estructura del enunciado, la norma UNE-EN 60848:2022 para la especificación de GRAFCET y la escena «Elevator (Advanced)» de Factory I/O junto con CODESYS Control Win V3 x64 y WebVisu para la implementación.
