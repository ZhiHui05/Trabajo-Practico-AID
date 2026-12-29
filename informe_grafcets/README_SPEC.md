# Especificación del PDF de GRAFCETs — Trabajo Elevator (LZH_MMC)

## Objetivo
Generar un PDF profesional, sin errores y fiel al proyecto CODESYS abierto
(`D:\Escritorio\AID\Trabajo_AID\Trabajo_Elevator_LZH_MMC.project`), dibujando los
GRAFCETs del trabajo según UNE-EN 60848:2022 y los requisitos del profesor
(`Enunciado_Ascensor.md` §8 y §9). Idioma: español.

Salida final: `D:\Escritorio\AID\Trabajo_AID\GRAFCETs_Trabajo_Elevator_LZH_MMC.pdf`

## Fuentes de verdad
- `informe_grafcets/grafects.json` — datos normalizados de todos los GRAFCETs
  (generado por `parse_sfc.py` + `build_data.py` desde los XML exportados por
  CODESYS `codesys_export/*.xml` y desde `codesys_export/ST_Proyecto.st`).
- `codesys_export/raw_sfc.json` — condiciones literales del XML de CODESYS.
- `codesys_export/ST_Proyecto.st` — ecuaciones de acción y lógica de supervisión.
- `codesys_export/project.txt` — tareas, POU, dispositivos.
- `Enunciado_Ascensor.md` — enunciado, GEMMA (§8) y requisitos GRAFCET (§9).
- Compilación CODESYS verificada: 0 errores, 3 avisos C195 (INT→WORD en
  `Random_Emmiters`), no bloqueantes.

## Contenido y orden de páginas (propuesta)
1. **Portada** (A4 retrato): título, subtítulo, proyecto, fecha 29/12/2026,
   norma UNE-EN 60848:2022, resultado de compilación 0 errores, versión.
2. **Normativa y simbología** (A4 apaisado): leyenda de símbolos GRAFCET
   (etapa inicial doble cuadrado, etapa, transición + receptividad, divergencia
   y convergencia OR, divergencia/convergencia AND, caja de acción con
   cualificador N, acción condicional, salto a etapa, retorno) y convenciones
   (se omite prefijo GVL., ↑/↓ flancos R_TRIG/F_TRIG, `E.t` temporizador de
   etapa, `T#2S`, entradas NC `xStop`/`xEmergencyStop`, `H`).
3. **Arquitectura jerárquica y trazabilidad** (A4 apaisado): esquema anidado
   G0 (ST_Proyecto) ⊃ G_MODO (ModoMarcha) ⊃ G_AUTO (FB_AUTO) / G_MANUAL
   (FB_MANUAL) ⊃ parciales G_FLOOR_0..3 (FB_FLOOR_0..3), G_SALIDA (FB_SALIDA),
   G_HOMING (derivado de yDown en ST_Proyecto). Tabla POU/instancia/tarea.
   Nota: `PLC_AUTO`, `PLC_MANUAL`, `FLOOR_0..3`, `SALIDA` son copias no
   invocadas por MainTask; no se dibujan.
4. **G0 · Supervisión y seguridad** (A4 apaisado): GRAFCET S0..S5 derivado de
   ST_Proyecto, con acciones, notas y ecuaciones de reset/emergencia.
5. **G_MODO · Modo de marcha + G_Homing** (A4 apaisado): SFC ModoMarcha
   E0..E3 y parcial G_Homing H0..H1.
6. **G_AUTO · Funcionamiento automático** (A3 apaisado): FB_AUTO E30..E41
   completo con acciones por etapa y notas.
7. **G_MANUAL · Funcionamiento manual** (A3 apaisado): FB_MANUAL E40..E81
   completo (4 ramas OR desde E43) con acciones y notas.
8. **G_FLOOR_0..3** (A3 apaisado o A4 apaisado): los 4 SFC de piso completos.
9. **G_SALIDA** (A4 apaisado): FB_SALIDA E22..E26 completo con notas.
10. **Tabla de acciones (ST_Proyecto)** (A4 apaisado, 17 filas; si no cabe,
    repartir en 2 páginas): variable, ecuación literal (sin prefijo `GVL.`),
    etapas que la activan, `H`.
11. **Modelo GEMMA de referencia (enunciado §8) y correspondencia con la
    implementación** (A4 apaisado): diagrama GEMMA + tabla de correspondencia
    + notas honestas (D2 no tiene etapa SFC propia en el código activo).
12. **Verificación y trazabilidad** (A4 apaisado): fuentes, tabla de SFC
    activos (pasos/transiciones), resultado de compilación, checklist de
    verificación, agentes intervinientes, observaciones de alcance.

## Requisitos de dibujo GRAFCET (UNE-EN 60848:2022)
- Etapa = cuadrado; etapa inicial = doble cuadrado; identificador dentro
  (`E30`, etc.). Transición = barra horizontal perpendicular al enlace;
  receptividad escrita junto a la barra (texto legible, sin solapes).
- Enlaces verticales con flecha hacia abajo; saltos con símbolo de salto
  (flecha/pentágono) etiquetado con la etapa destino.
- Divergencia OR = barra horizontal simple que reparte ramas; cada rama lleva
  su transición con condición. Convergencia OR = barra horizontal simple.
- Divergencia/convergencia AND = doble barra (mostrar en leyenda; no se usan
  en los SFC activos).
- Acciones: caja unida a la derecha de la etapa por línea horizontal, con
  cualificador `N` (no almacenada) y texto de acción; acciones condicionales
  indicadas como `N · cond` o `si cond`. Respetar las acciones de
  `grafects.json` (derivadas literalmente de ST_Proyecto).
- No inventar etapas, transiciones ni condiciones: todo debe coincidir con
  `grafects.json` / XML CODESYS. Las condiciones se muestran sin `GVL.`.
- Los diagramas no deben tener texto cortado, solapado ni fuera de página.

## Implementación técnica acordada
- Python 3.13 + Playwright (Python) + Chrome del sistema:
  `C:\Program Files\Google\Chrome\Application\chrome.exe`.
- HTML UTF-8 + CSS `@page` + SVG inline (coordenadas en mm) → `page.pdf()`
  con `print_background=True`, `margin=0`, `prefer_css_page_size=True`.
  Para tamaños mixtos: imprimir grupos por tamaño/orientación y unir con
  `pypdf.PdfWriter` (append), respetando numeración global `Página X / Y`.
- Fuentes locales en `informe_grafcets/fonts/` (DejaVuSans, Bold, Oblique,
  Mono, Mono-Bold) con `@font-face` por URL relativa. No usar pipes de
  PowerShell para texto no ASCII (usar write tool / archivos UTF-8).
- Cada `.page` debe tener `height` exacta y `overflow:hidden`; última página sin
  `page-break-after` para evitar páginas en blanco.
- Verificar el PDF final: `pymupdf` para contar páginas, extraer texto y
  rasterizar miniaturas; revisar visualmente todas las páginas.

## Archivos y propietarios (evitar conflictos)
- `content.json` — agente de contenido.
- `grafect_svg.py`, `build_pdf.py`, `pages/` — agente de diagramas/PDF.
- `verify_*.py`, `VERIFICATION.md` — agente verificador (no edita el PDF).
- `grafects.json`, `raw_sfc.json`, `parse_sfc.py`, `build_data.py` — base fija.
