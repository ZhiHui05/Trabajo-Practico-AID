# Diagnóstico: el PLC de CODESYS no arranca

**Fecha del diagnóstico:** 07/12/2026
**Equipo:** LAPTOP-N66K9HR8 (Windows 11 Pro 26H2, 64 bits)
**Software implicado:** CODESYS Development System 3.5.22.20 (x64), CODESYS Control Win V3 - x64 3.5.22.20, CodeMeter Runtime 9.10.8166, Factory I/O 2.5.x
**Proyecto:** `Trabajo_Elevator_LZH_MMC.project` (dispositivo *CODESYS Control Win V3 x64*)

---

## 1. Resumen ejecutivo

El PLC virtual de CODESYS no arrancaba porque **faltaba la licencia "Patch Protection" de CODESYS en CodeMeter**. Sin ese contenedor, el ejecutable del runtime aborta en el arranque y el servicio de Windows queda detenido; Windows lo interpreta como que "el servicio no respondió a tiempo".

No era un problema de red, de Gateway ni del firewall: la Gateway y el servicio de control ya estaban en ejecución. Se ha solucionado importando el fichero de licencia que la propia instalación de CODESYS incluye en su carpeta `Temp` y arrancando el servicio con permisos de administrador.

---

## 2. Síntomas observados

- Al pulsar **Start PLC** en el icono de CODESYS de la bandeja del sistema, el PLC no arrancaba.
- Tras unos 30 segundos aparecía un error del tipo:

  > `CODESYSControlService.exe: Start Error`
  > `One of the following licenses is required:`
  > `- CodeMeter 101597:13 — Failure reason: CmContainer Entry not found, Error 200.`
  > `- CodeMeterAct 5000304:13 — Failure reason: CmContainer Entry not found, Error 200.`

- El servicio **CODESYS Control Win V3 - x64** aparecía como *Detenido* en Windows.

---

## 3. Evidencias recogidas

### 3.1 Estado de los servicios

| Servicio | Estado inicial |
|---|---|
| CODESYS Control Win V3 - x64 | **Stopped** |
| CODESYS Gateway V3 | Running |
| CODESYS ServiceControl | Running |
| CodeMeter.exe (runtime de licencias) | Running |

Configuración del servicio del PLC (`sc qc`):

- Tipo de inicio: `DEMAND_START` (manual, es lo normal: lo arranca la bandeja o el IDE).
- Binario: `C:\Program Files\CODESYS 3.5.22.20\GatewayPLC\CODESYSControlService.exe`
- Dependencia: `CodeMeter.exe`
- Cuenta: `LocalSystem`

### 3.2 Registro de eventos de Windows (System)

Errores **7000** y **7009** del *Service Control Manager*:

| Fecha | Hora | Eventos |
|---|---|---|
| 24/11/2026 | 15:19 | 7000 + 7009 |
| 26/11/2026 | 23:40 y 23:41 | 7000 + 7009 |
| 07/12/2026 | 18:04:18, 18:04:47 y 18:05:38 | 7000 + 7009 |

Mensajes:

- **7000:** "El servicio CODESYS Control Win V3 - x64 no pudo iniciarse... El servicio no respondió a tiempo a la solicitud de inicio o de control."
- **7009:** "Se agotó el tiempo de espera (30000 ms) para la conexión con el servicio..."

Y el evento de aplicación **ID 26** (Application Popup) con la causa real:

> `CODESYSControlService.exe: Start Error : One of the following licenses is required:`
> `- CodeMeter 101597:13  Failure reason: CmContainer Entry not found, Error 200.`
> `- CodeMeterAct 5000304:13  Failure reason: CmContainer Entry not found, Error 200.`

El fallo ya se había producido los días 24 y 26 de noviembre, es decir, **no era puntual**.

### 3.3 Contenido de CodeMeter

`cmu.exe -l` / `cmu.exe -x` mostraban únicamente:

- Contenedor `130-2600963298-521171568` con licencias de **ABB RobotStudio** (FC 6002785): RobotStudio Education/Premium y PowerPacs.
- Un contenedor UFC vacío.

**No existía ningún contenedor de CODESYS** (ni "Patch Protection", ni licencia completa). Por eso el runtime no encontraba ni `CodeMeter 101597:13` ni `CodeMeterAct 5000304:13`.

### 3.4 Puertos

| Puerto | Estado inicial | Significado |
|---|---|---|
| 1217 | Escuchando | Comunicación del runtime / Gateway |
| 11740 | Cerrado | Servicio del runtime (estaba caído) |
| 502 | Cerrado | Servidor Modbus TCP (PLC no ejecutándose) |

---

## 4. Causa raíz

CODESYS Control Win V3 exige al arrancar una licencia válida en CodeMeter. Si no encuentra ni la licencia completa ni el contenedor **Patch Protection** (el que habilita el modo demo), el proceso `CODESYSControlService.exe` finaliza inmediatamente con el error de licencia.

Windows, al no recibir la confirmación de arranque del servicio en 30 s, registra los errores 7000/7009 y deja el servicio detenido. El PLC nunca llega a ejecutarse y, por tanto, tampoco abre el puerto 502 que necesita Factory I/O.

En este equipo el instalador de CODESYS no dejó registrada la licencia "Patch Protection" (o se perdió posteriormente). No era un problema de:

- Gateway (estaba corriendo),
- firewall (la comunicación es en localhost),
- configuración de Factory I/O,
- ni del proyecto de CODESYS.

### 4.1 Por qué el doble clic no funcionaba

Al hacer doble clic sobre el fichero `.WibuCmRaU`, Windows preguntaba "¿Cómo quieres abrir este archivo?". Es un efecto secundario, no la causa: **CodeMeter 9.x ya no incluye el "CodeMeter Control Center" ni registra la asociación de los ficheros de licencia**. Hay que importarlos desde la WebAdmin de CodeMeter (`http://localhost:22350`) o desde la línea de comandos con `cmu.exe`.

---

## 5. Solución aplicada

### Paso 1 — Importar la licencia "Patch Protection"

Se importó el fichero que trae la instalación de CODESYS:

```
C:\Program Files\CODESYS 3.5.22.20\Temp\Patch_Protection_Only_License.WibuCmRaU
```

Mediante:

```powershell
& "C:\Program Files\CodeMeter\Runtime\bin\cmu.exe" --import `
  --file "C:\Program Files\CODESYS 3.5.22.20\Temp\Patch_Protection_Only_License.WibuCmRaU"
```

Resultado:

```
CmActLicense update: Serial number 128-27929013, FirmCode 5000304.
--> successful
```

Se creó el contenedor `128-27929013` con el producto **Patch Protection Only** (FC 5000304, PC 13).

### Paso 2 — Arrancar el servicio del PLC

Con permisos de administrador:

```powershell
Start-Service "CODESYS Control Win V3 - x64"
```

### Alternativa manual (si se repite)

1. Abrir `http://localhost:22350` (CodeMeter WebAdmin) → **Licenses / Import**.
2. Seleccionar `Patch_Protection_Only_License.WibuCmRaU`.
3. Si diera error 101, importar primero `C:\Program Files\CODESYS 3.5.22.20\Temp\.SoftContainer_CmRuntime.wbb` y repetir.
4. Clic derecho en el icono de CODESYS de la bandeja → **Start PLC**.

---

## 6. Verificación final

| Comprobación | Resultado |
|---|---|
| Contenedor `128-27929013` — Patch Protection Only | ✅ Presente y habilitado |
| Servicio `CODESYS Control Win V3 - x64` | ✅ **Running** |
| Puerto 11740 (runtime) | ✅ Escuchando (`CODESYSControlService`, PID 11756) |
| Puerto 502 (Modbus TCP) | ✅ Escuchando en `0.0.0.0:502` |
| Puerto 1217 (Gateway) | ✅ Escuchando |

Con el puerto 502 abierto, Factory I/O ya puede conectarse como cliente Modbus TCP en `127.0.0.1:502`.

---

## 7. Recomendaciones

1. **Modo demo:** sin licencia completa, el runtime funciona 2 horas y luego se detiene. Basta con volver a pulsar **Start PLC** para reiniciar el periodo. Para uso continuado hace falta una licencia (o la que facilite el laboratorio, normalmente un `.WibuCmRaC`).
2. **Guardar el fichero de licencia** `Patch_Protection_Only_License.WibuCmRaU` junto al proyecto o en una copia de seguridad: si se pierde el contenedor, se reimporta y listo.
3. **Antivirus:** añadir exclusiones para `C:\Program Files\CodeMeter` y `C:\ProgramData\CodeMeter`; se han documentado casos en los que el antivirus impide crear el contenedor (error 101).
4. **Cambios de hardware:** los contenedores CmActLicense (SmartBind) pueden quedar inválidos si cambian componentes del equipo; en ese caso hay que reactivar/reimportar la licencia.
5. **Si vuelve a fallar:** ejecutar el instalador de CODESYS y elegir **Repair**, que reinstala el contenedor de licencias. Revisar siempre el Visor de eventos (eventos 7000/7009 + popup de licencia) antes de tocar red o firewall.
6. **Factory I/O:** driver *Modbus TCP/IP Client*, Host `127.0.0.1`, puerto `502`, **Read Digital: Inputs** y **Read Register: Input Registers**, tal como indica el tutorial de la asignatura.
