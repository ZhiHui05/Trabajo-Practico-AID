# Trabajo AID — Definición del proyecto (v0.4)

**Célula de empaquetado con elevador multinivel — Factory I/O «Elevator (Advanced)»**

| | |
|---|---|
| Curso | 4.º A · GIIROB · 2026/27 |
| Grupo | _(completar)_ |
| Miembros | _(completar)_ |
| Entrega | 10/01/2027 · poliformaT |
| Versión | v0.4 · 26/11/2026 |

> Documento interno. La idea es que cualquiera del grupo pueda entender qué hacemos, cómo funciona y qué hay que programar, sin leer 40 páginas.

---

## 1. Resumen rápido

- Hacemos una célula de empaquetado con un elevador de **3 pisos + planta baja**.
- Cada piso tiene su tipo de pieza: **P1 azul, P2 metal, P3 verde**. La **tapa de metal** es la pieza defectuosa.
- El PLC llena cajas de hasta **5 piezas** según el lote/receta. Si la caja lleva una tapa de metal, se marca **NOK** y se desvía a la línea de defectuosos.
- Modos: **Auto continuo** y **Manual**. En Manual se edita la receta y, si es válida, **Start arranca la producción sin cambiar de modo**; en Auto la receta es de solo lectura.
- **Stop** conserva la caja y se reanuda; **emergencia** descarta la caja y la manda a defectuosos.
- Entregamos memoria, escena `.factoryio`, proyecto `.project` y vídeo de ≤15 min. PLC: **CODESYS virtual + WebVisu**.

---

## 2. Qué pide el enunciado

**Obligatorio:**

- Modos de marcha: selector de modos. Nosotros hacemos **Auto continuo + Manual** (el enunciado los pone como ejemplo).
- Emergencias y rearme.
- Alarmas: atascos, faltas de material, piezas defectuosas, etc.
- **Robustez física obligatoria**: sensores y actuadores adicionales para evitar bloqueos y colisiones.
- Tabla de E/S, GEMMA y GRAFCET (UNE-EN 60848:2022).
- PLC con **SFC** para etapas/transiciones y **un único POU LD/ST** para acciones.
- HMI por **servidor web del PLC**.
- Vídeo de 15 min, memoria, escena y proyecto.
- Declaración del uso de IA.

**Mejoras opcionales (las cubrimos):** cajas con combinaciones, un tipo por piso, contadores y modo por lotes.

> Ojo: el enunciado pide detectar **faltas de material**. Nosotros hemos decidido no implementarlas (ver §4.5 y §13). Si el profesor lo pide, es una alarma fácil de añadir.

---

## 3. La escena

### 3.1 Qué hay montado

| Zona | Elementos |
|---|---|
| Planta baja | `Conveyor 0` (4 m) → elevador → `Cinta_Salida_GOOD` (4 m) o `Cinta_Salida_Defectuoso` (2 m). `Pusher` en la bifurcación, `Sensor_Pusher` y fines de carrera. |
| Piso 1 | `Emitter 1` + `Conveyor 1` + `At 1` + `Vision Sensor 1` + torre. |
| Piso 2 | `Emitter 2` + `Conveyor 2` + `At 2` + `Vision Sensor 2` + torre. |
| Piso 3 | `Emitter 3` + `Conveyor 3` + `At 3` + `Vision Sensor 3` + torre. |
| Elevador | `Load`, `Unload`, `Up`, `Down`, `Slow`; `At entry`, `At exit`; 2 inductivos por nivel (`low`/`high`). |
| Panel | `Start`, `Stop`, `Reset`, seta, selector Auto/Manual, `Display`, pilotos de piso y torres. |

### 3.2 Cambios que hay que hacer en la escena

| Cambio | Detalle |
|---|---|
| Emisores | `Emitter 1` solo azul; `Emitter 2` solo metal; `Emitter 3` solo verde. |
| Visión | Los 3 sensores pasan de `DetectsBlueBases` a **`Metal Lid`**. Ahora mismo no detectan las piezas. |
| Renombrar | `Cinta_Salida_Defetuoso` → `Cinta_Salida_Defectuoso`. El GUID no cambia; el mapeo se mantiene. |
| Tapa de metal | Para la demo, configurar un emisor para que emita una tapa **en lugar de** una pieza buena, o colocarla a mano. |
| Sin cortina | Decidido: solo seta. |
| Sin topes | Decidido: no se añaden `StopBlade`. |
| Sin sensor de salida | Se usa `Sensor_Pusher` + temporizador. |

### 3.3 Tipos y lotes

| Piso | Tipo bueno | Defecto |
|---|---|---|
| P1 | Azul (`RawMaterialBlue`) | Tapa de metal (`ProductLidMetal`) |
| P2 | Metal (`RawMaterialMetal`) | Tapa de metal |
| P3 | Verde (`RawMaterialGreen`) | Tapa de metal |
| PB | Caja (`StackableBox`) | — |

**1 lote = 1 caja.** En Auto continuo, tras cada caja se repite el mismo lote hasta Stop/Reset.

| Lote | Azul | Metal | Verde | Total |
|---|---|---|---|---|
| L1 | 1 | 1 | 1 | 3 |
| L2 | 2 | 1 | 1 | 4 |
| L3 | 2 | 2 | 1 | 5 |
| L4 | receta a medida (0–5 por tipo, total 1–5) | | | |

La tapa de metal **sustituye a una pieza buena**: la caja mantiene el número de piezas de la receta, pero una es tapa → NOK.

---

## 4. Cómo funciona

### 4.1 Ciclo normal

1. **Arranque:** se comprueban las condiciones iniciales (seta liberada, elevador en 0, sin caja, cintas paradas, receta válida).
2. **Caja:** `Emitter 0` suelta una caja; `Conveyor 0` la lleva al elevador; `At elevator` confirma; `Load` la mete en la plataforma.
3. **Receta:** se lee el lote/receta y se decide qué piso toca.
4. **Pieza:** se mueve el elevador (`Up`/`Down` + `Slow`), se nivela con `At i (low/high)`, se enciende `Conveyor i`, `At i` confirma la pieza y `Vision Sensor i` mira si es tapa de metal.
5. **Carga:** `Load` mete la pieza en la caja; se cuenta.
6. **Repetir** hasta completar la receta.
7. **Cierre:** si hubo tapa de metal → **NOK**; si no → **OK**.
8. **Descarga:** en planta baja, `Unload` saca la caja. OK → `Cinta_Salida_GOOD` + `Remover_GOOD`. NOK → `Pusher` + `Cinta_Salida_Defectuoso` + `Remover_Defectuosos`.
9. **Siguiente caja** o espera.

### 4.2 Modos

| Selector | Qué hace |
|---|---|
| **AUTO** | Producción continua: caja tras caja con el mismo lote hasta Stop/Reset. |
| **MANUAL** | Edición/validación de la receta. Si es válida, **Start arranca la producción sin cambiar de modo**. |

- En Manual se edita la receta; si es válida, **Start arranca la producción sin cambiar de modo**. Durante la producción, la receta queda bloqueada.
- En Auto la receta es de solo lectura; Start arranca la producción continua. Al terminar una caja, empieza otra con el mismo lote.
- **Validar no cambia de modo**: solo deja la receta lista (`xRecValid = 1`).
- Un cambio de modo con la célula en marcha se ignora y se registra (A09).

### 4.2.1 Cambio de modo: selector físico vs HMI

Aquí hay dos mandos (selector y HMI), así que hay que dejar claro quién manda. La regla es:

- **Ni el selector ni el HMI mandan por nivel.** Los dos son *peticiones*.
- **El modo no decide si se produce**: decide si la receta se puede editar.
- El modo efectivo se guarda en una variable **latched** (`xModeAuto`).
- **Solo se acepta un cambio en A1** (reposo, sin caja, sin alarmas).
- El selector se lee **por flanco**, no por nivel, para que no machaque al HMI en cada scan.
- **El último cambio válido gana.** Si en el mismo scan coinciden, gana el selector físico.
- Al arrancar el PLC, el modo se inicializa con la posición del selector.
- Si el selector llega incoherente (ni Auto ni Manual, o los dos), modo seguro = **Manual** y aviso.

**Señales:**

- `xSelAuto`, `xSelManual`: selector físico (mantenido).
- `xHmiAuto`, `xHmiManual`: botones del HMI (momentáneos). No son tags de Factory I/O; son variables del HMI.
- `xModeAuto`: modo efectivo (latched).

**Lógica:**

```text
// Al arrancar el PLC: xModeAuto := xSelAuto;

rSelAuto   := R_TRIG(xSelAuto);
rSelManual := R_TRIG(xSelManual);
rHmiAuto   := R_TRIG(xHmiAuto);
rHmiManual := R_TRIG(xHmiManual);

IF xState = A1 THEN
    IF rSelAuto THEN
        xModeAuto := TRUE;
    ELSIF rSelManual THEN
        xModeAuto := FALSE;
    ELSIF rHmiAuto THEN
        xModeAuto := TRUE;
    ELSIF rHmiManual THEN
        xModeAuto := FALSE;
    END_IF;
END_IF;
```

- Fuera de A1 (F1/A2/D1/D2) se ignora el cambio y se registra A09.
- El botón del HMI está deshabilitado fuera de A1; si se pulsa, no hace nada.

**En el HMI:**

- Mostrar **“Modo efectivo: AUTO/MANUAL”** y **“Selector: AUTO/MANUAL”**.
- Si `xModeAuto <> xSelAuto`, mostrar un aviso: *“Selector y HMI no coinciden; mueve el selector o cambia el modo.”*
- Así el HMI puede cambiar el modo, el selector sigue siendo un mando físico redundante y no hay duda de cuál manda.

**Escenarios:**

| Acción | Resultado |
|---|---|
| Selector a AUTO en A1 | Modo AUTO. |
| Selector a MANUAL en A1 | Modo MANUAL. |
| HMI a AUTO en A1 | Modo AUTO (aunque el selector siga en MANUAL; aviso). |
| HMI a MANUAL en A1 | Modo MANUAL (aunque el selector siga en AUTO; aviso). |
| Cambio en F1/A2 | Ignorado; A09. |
| Arranque del PLC | Modo = posición del selector. |

**Impacto en GEMMA/GRAFCET:** ninguno. El modo es una condición de A1/F1, no un estado nuevo. En A1, `xModeAuto = 0` habilita la pantalla de receta y `xModeAuto = 1` la deja en solo lectura; **en ambos casos Start arranca F1 si la receta es válida**. Validar no cambia de modo.

### 4.2.2 Ejemplos de funcionamiento

| Modo | Qué hace | Start |
|---|---|---|
| **AUTO** | Producción continua: caja tras caja con el mismo lote hasta Stop/Reset/emergencia. | Arranca la producción. |
| **MANUAL** | Editar y validar la receta; Start produce sin cambiar de modo. | Arranca si la receta es válida. |

**Ejemplo de AUTO (L1 = 1 azul + 1 metal + 1 verde):**

1. Selector en **AUTO**, condiciones iniciales OK y pulsas **Start**.
2. Entra la caja: `Emitter 0` → `Conveyor 0` → `At elevator` → `Load`.
3. La receta pide azul: sube a **P1**, nivela, `Conveyor 1`, `At 1`, visión y `Load`.
4. Luego metal (**P2**) y luego verde (**P3**).
5. Caja completa: `Unload`. Sin tapa de metal → **OK** → `Cinta_Salida_GOOD` + `Remover_GOOD`. El `Display` pasa a la caja 2.
6. Como es continuo, **empieza sola la caja 2 con el mismo L1**. Y así hasta Stop/Reset.

Qué pasa en medio:

- **Stop** a media caja → para en punto seguro; **Start** sigue con la misma caja.
- **Reset** → termina la caja actual y se queda esperando; no empieza la siguiente.
- **Emergencia** → descarta la caja, baja a 0 y la manda a defectuosos; luego espera.
- **Tapa de metal** en vez de una pieza buena → la visión la detecta, la caja se marca **NOK**, sigue hasta completar y al final el pusher la desvía a defectuosos.

**Ejemplo de MANUAL:**

1. Selector en **MANUAL** (o botón MANUAL del HMI, solo en A1).
2. El HMI abre la pantalla de receta. Eliges **L3** o una receta a medida: 2 azul + 2 metal + 1 verde = 5. Validas.
3. **Validar no cambia de modo**: sigues en MANUAL y la receta queda cargada (`xRecValid = 1`).
4. Das **Start** directamente: arranca la producción con esa receta, sin pasar a AUTO. El HMI muestra “MANUAL · Produciendo” y la receta se bloquea.
5. Si el selector físico está en AUTO y cambias a MANUAL desde el HMI, el modo efectivo es MANUAL y el HMI te avisa de que selector y HMI no coinciden. Para sincronizar, mueves el selector a MANUAL o vuelves a pulsar AUTO en el HMI (siempre en A1).

### 4.3 Paradas y reset

| Evento | Qué pasa | Caja |
|---|---|---|
| **Stop** | Parada ordenada en punto seguro. | Se conserva; Start sigue llenándola. |
| **Emergencia** | Paro inmediato, salidas a 0. | Se descarta. Se baja igualmente a 0 y se manda a defectuosos. |
| **Reset normal** | Termina el lote/caja en curso y espera. | Se completa y se descarga. |
| **Reset tras emergencia** | Rearma, hace homing y espera. | Se descarta y se manda a defectuosos. |
| **Fin de lote** | 1 lote = 1 caja; se descarga y se actualiza el contador. | Se descarga. En continuo empieza otra. |

- Nunca hay rearranque automático.
- Si tras una emergencia la caja no está centrada (`At elevator` = 0), **se baja igualmente** y se descarta. Ojo: en la simulación puede caerse o atascarse; es una decisión consciente.
- No hay falta de material ni cajas parciales.

### 4.4 Caja NOK

- Solo hay un motivo: **tapa de metal**.
- La tapa se carga, la caja se marca NOK y el ciclo sigue.
- Al final, el pusher la desvía a la línea de defectuosos.
- No se para la producción por una tapa.

### 4.5 Alarmas (propuesta)

| Cód. | Alarma | Cuándo | Clase | Qué hace |
|---|---|---|---|---|
| A01 | Caja no disponible | `Emitter 0` activo y no llega caja en 8 s | Aviso | Avisa en HMI y reintenta. |
| A02 | Atasco en cinta de piso | Cinta en marcha y `At i` sin cambio 10 s | Fallo | Para en punto seguro (D2). |
| A03 | Atasco en cinta de salida | Cinta en marcha y caja sin avanzar 10 s | Fallo | Para la descarga (D2). |
| A04 | Tapa de metal | `Vision Sensor i` = 1 | Aviso | Marca la caja NOK; no para. |
| A05 | Elevador no nivelado | Inductivos incoherentes 3 s | Emergencia | Paro inmediato (D1). |
| A06 | Salida ocupada | `Sensor_Pusher` activo o timeout | Fallo | Retiene `Unload`. |
| A07 | Pusher no confirmado | Fines de carrera incoherentes 2 s | Fallo | Para la descarga (D2). |
| A08 | Receta inválida | Total 0 o >5 | Aviso | No deja arrancar. |
| A09 | Cambio de modo rechazado | Cambio con ciclo en marcha | Aviso | Ignora y registra. |
| A10 | Comunicación perdida | Sin heartbeat Modbus 2 s | Emergencia | Salidas a 0 (D1). |
| A11 | Homing fallido | No llega a nivel 0 en 10 s | Fallo | Se queda en A5. |

> **Ojo:** el enunciado pide faltas de material. Hemos decidido no meterlas. Si al final hace falta, se añade una A01 de “falta de material” y listo.

---

## 5. Entradas y salidas

- `kind` se mira desde el PLC: **Input** = lo que manda Factory I/O al PLC; **Output** = lo que escribe el PLC.
- `Addr` es la dirección Modbus del tag (`Address`). **No** es el orden de la lista `BitInputN`/`BitOutputN`.
- Entradas → coils del PLC (`%IX`). Salidas → discrete inputs (`%QX`). `Display` → Input Register 0 (`%QW0`).
- Base CODESYS: `%IX20.0`, `%QX20.0`, `%QW0`.

### 5.1 Entradas (27 al PLC + 3 de simulación sin mapear)

| Tag | Addr | CODESYS | Tipo | Para qué |
|---|---:|---|---|---|
| `At entry` | 0 | `%IX20.0` | Bit | Carga en la plataforma. |
| `At exit` | 1 | `%IX20.1` | Bit | Descarga de la plataforma. |
| `Start` | 2 | `%IX20.2` | Bit | Marcha. |
| `Stop` | 3 | `%IX20.3` | Bit | Paro (NC: 1 = no pulsado). |
| `Pusher(Front Limit)` | 4 | `%IX20.4` | Bit | Pusher extendido. |
| `At 1 (low)` | 5 | `%IX20.5` | Bit | Llegada a P1. |
| `At 1 (high)` | 6 | `%IX20.6` | Bit | Nivelado en P1. |
| `At 2 (low)` | 7 | `%IX20.7` | Bit | Llegada a P2. |
| `At 2 (high)` | 8 | `%IX21.0` | Bit | Nivelado en P2. |
| `At 3 (low)` | 9 | `%IX21.1` | Bit | Llegada a P3. |
| `At 3 (high)` | 10 | `%IX21.2` | Bit | Nivelado en P3. |
| `Pusher (Back Limit)` | 11 | `%IX21.3` | Bit | Pusher replegado. |
| `Reset` | 12 | `%IX21.4` | Bit | Reset. |
| `Emergency stop` | 13 | `%IX21.5` | Bit | Seta (NC: 1 = liberada). |
| `Manual` | 14 | `%IX21.6` | Bit | Selector en Manual. |
| `Auto` | 15 | `%IX21.7` | Bit | Selector en Auto. |
| `At 0 (low)` | 16 | `%IX22.0` | Bit | Llegada a planta baja. |
| `At 0 (high)` | 17 | `%IX22.1` | Bit | Nivelado en planta baja. |
| `Vision Sensor 1` | 18 | `%IX22.2` | Bit | Tapa de metal en P1 (1 = defecto). |
| `Vision Sensor 2` | 19 | `%IX22.3` | Bit | Tapa de metal en P2. |
| `At 1` | 20 | `%IX22.4` | Bit | Pieza al final de la cinta de P1. |
| `At 3` | 21 | `%IX22.5` | Bit | Pieza al final de la cinta de P3. |
| `At elevator` | 22 | `%IX22.6` | Bit | Caja centrada en la plataforma. |
| `At 2` | 23 | `%IX22.7` | Bit | Pieza al final de la cinta de P2. |
| `Vision Sensor 3` | 24 | `%IX23.0` | Bit | Tapa de metal en P3. |
| `Sensor_Pusher` | 25 | `%IX23.1` | Bit | Caja en la posición de desvío. |
| `FACTORY I/O (Running)` | 26 | `%IX23.2` | Bit | Simulación en marcha. |

> Sin mapear: `FACTORY I/O (Paused)` (497), `(Reset)` (498) y `(Time Scale)` (240). Solo `(Running)` está en el PLC.

### 5.2 Salidas (34 bits + Display al PLC + 4 de simulación sin mapear)

| Tag | Addr | CODESYS | Tipo | Para qué |
|---|---:|---|---|---|
| `Load` | 0 | `%QX20.0` | Bit | Cargar en la cabina. |
| `Unload` | 1 | `%QX20.1` | Bit | Descargar. |
| `Up` | 2 | `%QX20.2` | Bit | Subir. |
| `Down` | 3 | `%QX20.3` | Bit | Bajar. |
| `Slow` | 4 | `%QX20.4` | Bit | Velocidad lenta. |
| `Green 2` | 5 | `%QX20.5` | Bit | Torre P2 verde. |
| `Red 2` | 6 | `%QX20.6` | Bit | Torre P2 rojo. |
| `Yellow 2` | 7 | `%QX20.7` | Bit | Torre P2 ámbar. |
| `Conveyor 1` | 8 | `%QX21.0` | Bit | Cinta de P1. |
| `Emitter 2` | 9 | `%QX21.1` | Bit | Emisor de P2. |
| `Conveyor 2` | 10 | `%QX21.2` | Bit | Cinta de P2. |
| `Conveyor 0` | 11 | `%QX21.3` | Bit | Cinta de entrada. |
| `Green 3` | 12 | `%QX21.4` | Bit | Torre P3 verde. |
| `Emitter 0` | 13 | `%QX21.5` | Bit | Emisor de cajas. |
| `Cinta_Salida_GOOD` | 14 | `%QX21.6` | Bit | Cinta de cajas OK. |
| `Red 3` | 15 | `%QX21.7` | Bit | Torre P3 rojo. |
| `Remover_GOOD` | 16 | `%QX22.0` | Bit | Retira caja OK. |
| `Emitter 1` | 17 | `%QX22.1` | Bit | Emisor de P1. |
| `Warning light` | 18 | `%QX22.2` | Bit | Luz de aviso. |
| `Start light` | 19 | `%QX22.3` | Bit | Piloto Start. |
| `Stop light` | 20 | `%QX22.4` | Bit | Piloto Stop. |
| `Reset light` | 21 | `%QX22.5` | Bit | Piloto Reset. |
| `Yellow 3` | 22 | `%QX22.6` | Bit | Torre P3 ámbar. |
| `Emitter 3` | 23 | `%QX22.7` | Bit | Emisor de P3. |
| `Conveyor 3` | 24 | `%QX23.0` | Bit | Cinta de P3. |
| `Green 1` | 25 | `%QX23.1` | Bit | Torre P1 verde. |
| `Red 1` | 26 | `%QX23.2` | Bit | Torre P1 rojo. |
| `Yellow 1` | 27 | `%QX23.3` | Bit | Torre P1 ámbar. |
| `Pusher` | 28 | `%QX23.4` | Bit | Extiende el pusher. |
| `Cinta_Salida_Defectuoso` | 29 | `%QX23.5` | Bit | Cinta de cajas NOK. |
| `Remover_Defectuosos` | 30 | `%QX23.6` | Bit | Retira caja NOK. |
| `Floor 1` | 31 | `%QX23.7` | Bit | Elevador en P1. |
| `Floor 2` | 32 | `%QX24.0` | Bit | Elevador en P2. |
| `Floor 3` | 33 | `%QX24.1` | Bit | Elevador en P3. |
| `Display` | 0 | `%QW0` (IR0) | Int | Número de caja/lote. |

> La dirección 34 queda libre. Sin mapear: `FACTORY I/O (Run)`, `(Pause)`, `(Reset)` y `(Camera Position)`.

---

## 6. Luces y display

| Elemento | Qué significa |
|---|---|
| Torres (verde/ámbar/rojo) | Verde = en marcha; ámbar = parado; rojo = emergencia. |
| `Warning light` | Aviso global; parpadea con alarma. |
| `Start/Stop/Reset light` | Estado del pulsador correspondiente. |
| `Floor 1/2/3` | El elevador está en ese piso. |
| `Display` | Número de caja/lote en curso. |

---

## 7. GEMMA (propuesta)

| Estado | Qué es | Sale a |
|---|---|---|
| **A1** | Reposo / condiciones iniciales (Auto o Manual con receta). | F1 con Start. |
| **A2** | Parada ordenada (Stop) con caja. | F1 con Start. |
| **F1** | Producción continua (Auto o Manual). | F3 (fin de caja), A2 (Stop), D1/D2. |
| **F3** | Fin de caja / fin de lote (1 caja). | F1 (continuo) o A1 (Reset). |
| **A5** | Rearme / fallo. | A1 tras homing/descarte. |
| **D1** | Emergencia (seta). | A5. |
| **D2** | Fallo de proceso (atasco, pusher...). | A5. |

- **F2, F4, F5, A3, A4, A6, A7 y D3 no se usan**; se justifican en la memoria.
- **Auto/Manual** no son estados GEMMA: son modos de edición. Ambos pueden entrar en F1 con Start si la receta es válida.

---

## 8. GRAFCET (propuesta)

- **G0 — Supervisión** (paralela): seta, alarmas, modo, HMI.
- **G1 — Inicio/homing**: llevar el elevador a nivel 0 si hace falta.
- **G2 — Preparar caja**: `Emitter 0`, `Conveyor 0`, `At elevator`, `Load`.
- **G3 — Servir pieza** (se repite): elegir piso, mover, nivelar, `Conveyor i`, `At i`, visión, `Load`.
- **G4 — Cerrar y descargar**: `Unload`; OK → GOOD; NOK → pusher → Defectuoso.
- **G5 — Siguiente caja / fin de lote**: contador, display, siguiente caja o espera.

**Parciales:** `G_Elevador` (Up/Down/Slow y `low/high`), `G_Piso_i` (emisor, cinta, `At i`, visión), `G_Caja` (Load/Unload, `At entry/exit`, `At elevator`), `G_Rechazo` (pusher y fines de carrera), `G_Salida` (cintas y removedores) y `G_Homing`.

- **No hay modo paso a paso**: el GRAFCET corre solo. Start habilita F1 en Auto o Manual si la receta es válida; Stop lo detiene en un punto seguro; Reset termina la caja y vuelve a A1. Validar no cambia de modo.
- En Auto continuo, G5 vuelve a G2 automáticamente para la siguiente caja; con Reset, G5 → A1.
- Todo en SFC, con **un único POU de acciones en LD/ST**.
- Símbolos y reglas de **UNE-EN 60848:2022**.

---

## 9. HMI (propuesta)

Seis pantallas:

1. **Principal**: estado, modo (Auto/Manual), piso, caja/lote, receta, alarma activa.
2. **Recetas/lotes**: elegir L1–L4, editar cantidades, validar.
3. **Alarmas**: activas e histórico, reconocer.
4. **Contadores**: cajas OK/NOK, piezas por tipo, piezas/hora.
5. **Diagnóstico/GEMMA**: E/S activas, heartbeat Modbus, estado GEMMA.
6. **Manual**: edición de receta; Start habilitado si la receta es válida.

- El HMI **no tiene submodos**: solo indicador Auto/Manual, botones Auto/Manual (solo en A1), receta, alarmas, contadores y diagnóstico. En Manual la receta es editable y Start está habilitado si es válida; en Auto es solo lectura.
- Si el HMI y el selector no coinciden, mostrar el aviso de §4.2.1.
- Debe verse el estado GEMMA y las E/S activas.

---

## 10. PLC / CODESYS

**Estado actual (auditado):** el proyecto es un esqueleto. No hay variables mapeadas, `GVL` vacía, `PLC_PRG` SFC vacío, servidor Modbus 20 coils / 26 discrete inputs, librerías 4.6 sin instalar y runtime parado.

**Lo que hay que hacer:**

1. Instalar `IoDrvModbus 4.6.0.0`, `IoDrvModbusBase 4.6.0.0` y `ModbusTCP Server 4.6.0.0`, o bajar el dispositivo a 4.5.
2. Arrancar `CODESYS Control Win V3 - x64` y comprobar `127.0.0.1:502`.
3. Poner el servidor en **27 coils / 35 discrete inputs / 1 input register**.
4. Crear la `GVL` con 27 BOOL de entrada, 35 BOOL de salida y `wDisplay : WORD`.
5. Mapear los canales (CSV) y revisar las direcciones.
6. Hacer `PLC_PRG` en SFC + un POU de acciones.
7. Corregir el test: `At 1` = `%IX22.4`; `Conveyor 0` = `%QX21.3`.

> El proyecto CODESYS actual no está operativo. La definición sí queda cerrada; la implementación es el siguiente paso.

---

## 11. Pruebas (propuesta)

| Test | Qué se prueba | Resultado esperado |
|---|---|---|
| T01 | Start sin condiciones | No arranca; aviso. |
| T02 | Lote L1 | Caja OK de 3 piezas. |
| T03 | Lotes L2/L3 | Caja OK de 4/5 piezas. |
| T04 | Auto continuo | Repite cajas hasta Stop. |
| T05 | Cambio de modo en marcha | Se ignora; A09. |
| T06 | Cambio HMI/selector en A1 | Cambia el modo; aviso si no coinciden. |
| T07 | Manual | Edita receta; Start arranca sin cambiar de modo. |
| T08 | Tapa de metal | Caja NOK → pusher → defectuosos. |
| T09 | Stop a media caja | Se reanuda la misma caja. |
| T10 | Emergencia | Descarta caja, homing y defectuosos. |
| T11 | Reset normal | Termina la caja y espera. |
| T12 | Atasco | A02 y parada segura. |
| T13 | Fallo de pusher | A07 y parada de descarga. |
| T14 | Pérdida de comunicación | A10 y salidas a 0. |
| T15 | Validar receta | No cambia de modo; deja la receta lista. |

**Criterios:** sin bloqueos, contadores coherentes, alarmas rearmables y ninguna caja perdida.

---

## 12. Plan y reparto

| Semana | Fechas | Entregable |
|---|---|---|
| S1 | 24–30 nov | Definición cerrada, escena configurada y E/S mapeadas. |
| S2 | 1–7 dic | GVL, mapeo y prueba de comunicación. |
| S3 | 8–14 dic | SFC base: caja, pieza y elevador. |
| S4 | 15–21 dic | Modos (selector/HMI), alarmas y HMI. |
| S5 | 22–28 dic | Visión, pusher y pruebas. |
| S6 | 29 dic–4 ene | Vídeo, memoria y revisión. |
| S7 | 5–10 ene | Entrega (10/01/2027). |

**Roles (a completar):**

| Persona | Rol |
|---|---|
| _(completar)_ | PLC / SFC |
| _(completar)_ | HMI |
| _(completar)_ | Escena / pruebas |
| _(completar)_ | Memoria / vídeo |

---

## 13. Decisiones cerradas

| ID | Decisión |
|---|---|
| D1 | 3 tipos buenos: azul (P1), metal (P2), verde (P3). La tapa de metal es el defecto. |
| D2 | La tapa se carga, la caja se marca NOK y se desvía al final con el pusher. |
| D3 | Solo seta; sin cortina de luz. |
| D4 | Selector Auto/Manual; sin submodos. Auto = receta solo lectura; Manual = receta editable. El HMI puede cambiar el modo solo en A1. |
| D5 | Manual = edición de receta; Start arranca producción sin cambiar de modo. Sin jog. |
| D6 | CODESYS virtual 3.5.22.20 + WebVisu. |
| D7 | 1 lote = 1 caja; en continuo se repite. |
| D8 | Stop conserva la caja; emergencia la descarta. |
| D9 | Reset normal termina el lote; tras emergencia rearma y descarta. |
| D10 | Caja NOK = contiene tapa de metal. |
| D11 | Display = número de caja/lote. |
| D12 | Torres: verde en marcha, ámbar parado, rojo emergencia. |
| D13 | Sin cajas parciales ni falta de material. |
| D14 | La tapa sustituye a una pieza buena (el conteo no cambia). |
| D15 | Si la caja no está centrada tras emergencia, se baja igualmente. |
| D16 | No se implementa falta de material (riesgo con el enunciado). |
| D17 | Sin topes `StopBlade`. |
| D18 | Renombrar `Cinta_Salida_Defetuoso` → `Cinta_Salida_Defectuoso`. |
| D19 | Ahora solo definición; la implementación va después. |
| D20 | Miembros y roles: placeholders hasta completar. |
| D21 | Cambio de modo latched, por flanco y solo en A1; último cambio válido gana; el selector gana en empate. |
| D22 | Validar no cambia de modo; Start funciona en Auto y en Manual si la receta es válida. |

---

## 14. Pendientes de ejecución (no son dudas de diseño)

- [ ] Reconfigurar emisores y visión en Factory I/O.
- [ ] Renombrar el tag de la cinta de defectuosos.
- [ ] Instalar librerías CODESYS y arrancar el runtime.
- [ ] Poner el servidor Modbus en 27/35 y mapear la GVL.
- [ ] Rellenar nombres y roles.
- [ ] Grabar el vídeo y cerrar la memoria.
- [ ] Completar la tabla de uso de IA.

---

## 15. Uso de IA

| Apartado | Herramienta | Uso |
|---|---|---|
| Análisis de la escena y tablas de E/S | OpenCode / DeepSeek | Leer la API de Factory I/O, mapear tags y Modbus. |
| Redacción y revisión del documento | OpenCode / DeepSeek | Estructura, decisiones y estilo. |
| _(completar)_ | _(completar)_ | _(completar)_ |

Las decisiones, la implementación y las pruebas son del grupo. La IA no se usa como fuente de resultados experimentales.

---

*Fin del documento · v0.4 · 26/11/2026*
