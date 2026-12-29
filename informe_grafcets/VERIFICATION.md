# Informe de verificación independiente — GRAFCETs del sistema (PDF final firmado)

**Documento verificado:** `GRAFCETs_Trabajo_Elevator_LZH_MMC.pdf` (15 páginas, 520.795 bytes, SHA-256 `E9F5FCCBBC893104243FD2D8691762C534C06C98495842C968E27B0A56A04480`)
**Proyecto:** `Trabajo_Elevator_LZH_MMC.project` (aplicación `Application`, CODESYS V3.5 SP22 Patch 2, 3.5.22.20)
**Fecha de revisión:** 29/12/2026
**Agente:** Verificador independiente
**Veredicto final:** **APTO CON OBSERVACIONES**

> **Nota de cierre:** el PDF final firmado (SHA-256 `E9F5FCCBBC893104243FD2D8691762C534C06C98495842C968E27B0A56A04480`, 15 páginas, 520.795 bytes) coincide con el PDF verificado en esta pasada. Las páginas 1–13 no tienen cambios sustantivos respecto al PDF verificado anterior (solo la corrección N1 en p.9); la p.14 incorpora la caja «Informe del agente verificador independiente» con la verificación realizada y la p.15 está cumplimentada y firmada con el veredicto **APTO CON OBSERVACIONES**, las 5 casillas marcadas y los campos Resultado global / Fecha de revisión / Agente completados. El proyecto CODESYS sigue sin cambios y compilando 0 errores / 3 avisos C195 no bloqueantes.

> **Resultado:** `verify_pdf.py`: **31/31 comprobaciones automáticas en PASS** (28 checks de la verificación del PDF + 3 checks nuevos de la sección firmada y N1/N2). 61/61 receptividades literales. **0 hallazgos BLOQUEANTE / MAYOR / MENOR**. **F1–F11, N1 y N2 RESUELTOS**; **F10** es la única **OBSERVACIÓN** no bloqueante pendiente (tipografía compacta en notas).

---

## 1. Metodología y evidencias

No se modificó el PDF, ni los archivos del generador (`content.json`, `grafects.json`, `grafect_svg.py`, `build_pdf.py`) ni el código del proyecto. Solo se actualizaron archivos de verificación en `informe_grafcets/` (`verify_pdf.py`, `verification_auto.json`, `verify_pages/`, este informe y `verification_result.json`).

### 1.1 CODESYS en vivo (MCP `codesys`)
- `get_changes`: “No changes since 'session-start'” — el proyecto sigue sin cambios.
- `compile` con `check_all: true`: **0 errores, 3 avisos C195**, todos en `Random_Emmiters` (Redes 1, 2 y 3; operandos `GVL.wEmitter1Part`, `GVL.wEmitter2Part`, `GVL.wEmitter3Part`; conversión implícita INT→WORD desde `PIEZA_OUT` de `FB_SeleccionAleatoria1..3`). No bloqueantes.
- Sin cambios en `ST_Proyecto`, SFC activos, tareas ni alarmas respecto a las verificaciones anteriores (el proyecto no se ha tocado).

### 1.2 PDF final (PyMuPDF)
- `verify_dump.py` regeneró `verify_pages/page_01..15.txt`, `page_01..15.png` (120 dpi) y `blocks.json`.
- `verify_pdf.py` actualizado: estructura (15 páginas, tamaños, numeración, sin blancos, sin texto fuera de página, sin solapes a nivel de span), XML vs JSON, PDF vs SFC, G0, tabla de acciones, leyenda, F1 y resoluciones F2–F11, sección firmada de p14/p15 y N1/N2. Resultado: **31/31 PASS** (`verification_auto.json`).
- Revisión visual con la herramienta `read` de las páginas modificadas: **pp.9, 14 y 15** rasterizadas a 120 dpi (`verify_pages/page_09.png`, `page_14.png`, `page_15.png`), más la pasada previa sobre el resto de páginas.

---

## 2. Compilación y estructura del proyecto

| Comprobación | Resultado | Evidencia |
|---|---|---|
| Compilación `check_all=true` | **0 errores / 3 avisos C195** | `Random_Emmiters` Redes 1-3, `GVL.wEmitter1Part..3Part`; INT→WORD desde `PIEZA_OUT` (INT) de `FB_SeleccionAleatoria1..3` a WORD |
| Tareas / orden | Correcto, sin cambios | `MainTask` t#20 ms prio 1: `ModoMarcha`, `ST_Proyecto`, `Random_Emmiters`; `VISU_TASK` 100 ms prio 31: `VisuElems.VISU_PRG` |
| Cambios de código | Ninguno | `get_changes`: sin cambios desde el inicio de sesión |
| SFC activos / legacy | 8 activos; 7 legacy no invocados | `ModoMarcha`, `FB_AUTO`, `FB_MANUAL`, `FB_FLOOR_0..3`, `FB_SALIDA`; legacy excluidos y documentados |
| El PDF refleja la compilación | ✅ | 0 errores y 3 avisos C195 no bloqueantes en `Random_Emmiters` (pp.1, 14, 15) |

---

## 3. Fidelidad de los GRAFCETs

Sin cambios en los diagramas (pp.1–13) respecto al PDF verificado en la pasada anterior, salvo la corrección gramatical N1 en la nota de p.9:
- Parseo independiente de `codesys_export/*.xml` = `raw_sfc.json`; `grafects.json` coincide en aristas y recuentos; todas las etapas, etapas iniciales, receptividades y acciones funcionales del PDF coinciden.
- **61/61 receptividades literales** tras quitar `GVL.` y espacios, incluida `(xAuto)` (p.7 y portada).
- Recuentos: `ModoMarcha` 4/5, `FB_AUTO` 12/13, `FB_MANUAL` 15/21, `FB_FLOOR_0..3` 3/4 cada uno, `FB_SALIDA` 5/6; G0 6/7 y G_HOMING 2/2 derivados.
- G0: S2→S1 = `xStart ∧ xStop` (etiqueta «Stop liberado: xStop=1»), notas de precedencia IF/ELSIF (p.5), S0 «Mientras E0 está activo», reset_vars (12) idénticas a `ST_Proyecto`, emergencia prioritaria.
- Tabla de acciones (p.11): 17 filas = `ST_Proyecto.st` con `H = xHabilitacionSalidas` explícito y excepción `yEmitter1..3` (`Random_Emmiters`).
- GEMMA (pp.12–13): 10 estados y 15 transiciones del §8, 9 parciales / D2 no implementado, estados no usados justificados; sin afirmaciones falsas sobre `xState`/`xStopCause`.

---

## 4. Norma UNE-EN 60848:2022

| Requisito | Resultado |
|---|---|
| Etapa inicial = doble cuadrado (S0, H0, E0, E30, E40, E10/E12/E14/E16, E22); S4 cuadrado simple con borde rojo | ✅ |
| Etapas cuadradas; alternancia etapa-transición | ✅ |
| Transiciones en barra perpendicular con receptividad junto a la barra | ✅ |
| Divergencia/convergencia OR en barra simple; AND incluido en la leyenda (p.2) aunque no se use | ✅ |
| Acciones N a la derecha de la etapa en todos los diagramas (S2 en p.4; E40/E41/E43 en p.8 tras F3) | ✅ |
| Acciones condicionales, saltos pentagonales etiquetados, retorno a la etapa inicial | ✅ |
| Receptividades literales sin `GVL.`; sin etapas/condiciones inventadas | ✅ 61/61 |

---

## 5. Calidad del PDF final

| Aspecto | Resultado | Evidencia |
|---|---|---|
| Nº de páginas | ✅ 15 | `page_count = 15` |
| Tamaños | ✅ | p.1 A4 retrato 595×841,9; pp.2-6 y 10-15 A4 apaisado 841,9×595; pp.7-9 A3 apaisado 1191,1×841,9 |
| Numeración «Página X / 15» | ✅ | Presente y correcta en las 15 páginas |
| Páginas en blanco | ✅ Ninguna | Mínimo 1.790 caracteres (p.1) |
| Texto fuera de página / solapado | ✅ Ninguno | 0 bloques fuera de límites; 0 solapes a nivel de span |
| Texto cortado / desbordado | ✅ Ninguno | Revisión visual de pp.9, 14 y 15 a 120 dpi (y del resto en la pasada previa): todo dentro de tarjetas y páginas |
| Sección del verificador (p15) | ✅ **Cumplimentada y firmada** | Banda «✓ VEREDICTO: APTO CON OBSERVACIONES», resumen, «Comprobaciones verificadas (5/5)» con 5 casillas marcadas, Resultado global = APTO CON OBSERVACIONES, Fecha de revisión = 29/12/2026, Agente / firma = Verificador independiente; sin texto de «sección reservada»/«permanece abierta» |
| Caja del verificador (p14) | ✅ Actualizada | «Informe del agente verificador independiente — Verificación independiente realizada (29/12/2026): veredicto APTO CON OBSERVACIONES · 28/28 comprobaciones automáticas PASS · 0 BLOQUEANTE/MAYOR/MENOR · única observación no bloqueante: tipografía compacta en notas (F10). Informe completo en la página 15 y en VERIFICATION.md.» |
| N1 (p.9) | ✅ Resuelto | «… yEmitter1..3 son sobrescritas después por Random_Emmiters (LD, sin AND H) y pueden permanecer activas hasta 2 s tras Stop/emergencia.» |
| N2 (p.14) | ✅ Resuelto | «Excepción de alcance documentada: … (observación 11)»; sin «(F1)» |
| Tipografía | ⚠️ OBS (F10) | Notas a 4,6-5,9 pt (pp.2, 3, 5 y 12); legible al 100 % y sin cortes/solapes; reducida para impresión A4. Única observación no bloqueante. |

Nota sobre el recuento «28/28» que muestra el PDF: corresponde a las 28 comprobaciones automáticas de la ronda de verificación del PDF previa a la firma (todas en PASS). En esta pasada final se añadieron 3 comprobaciones (sección firmada de p15, caja de p14 y N1/N2), total **31/31 PASS**; el PDF firmado conserva el recuento 28/28 de la verificación que certifica, sin contradicción.

---

## 6. Requisitos del profesor (Enunciado §8 y §9)

| Requisito | Estado en el PDF final | Valoración |
|---|---|---|
| GRAFCET jerárquico; supervisión/seguridad; modos; funcionamiento; parciales; homing | G0, G_MODO, G_AUTO, G_MANUAL, G_FLOOR_0..3, G_SALIDA, G_HOMING; parciales §9 sin SFC propio explicitados (pp.2, 3, 14, 15 obs. 12) | ✅ |
| Acciones en un único POU ST y acciones inhibidas con emergencia/paro (H) | 16 salidas con ecuación en `ST_Proyecto` con AND H; documentada la excepción `Random_Emmiters` (LD, tras `ST_Proyecto`) que sobrescribe `yEmitter1..3` sin AND H (pp.2, 3, 4, 5, 7, 9, 11, 14, 15 y obs. 11) | ✅ |
| Etapa inicial con retorno | Presente en todos los gráficos | ✅ |
| Sin variables de estado que fuercen acciones fuera del GRAFCET | Acciones derivadas de etapas `.x` + H (tabla p.11) | ✅ |
| GEMMA §8 y honestidad de alcance | Diagrama, correspondencia y notas honestas (D2, alarmas, CI, xState/xStopCause/xModeAuto, etc.) | ✅ |

---

## 7. Estado de hallazgos F1–F11 y N1/N2

| ID | Severidad | Páginas | Estado | Comprobación |
|---|---|---|---|---|
| **F1** | MAYOR | pp. 2, 3, 4, 5, 7, 9, 11, 14, 15 | **RESUELTO** | Excepción `Random_Emmiters`/`yEmitter1..3` documentada en las 9 páginas (check `F1_scope_disclosures` PASS); obs. 11 en p.15; obs. 8 corregida a «POUs activos … Random_Emmiters —este último en LD—». |
| **F2** | MENOR | pp. 4, 5 | **RESUELTO** | S2→S1 = `xStart ∧ xStop` con etiqueta «Stop liberado: xStop=1»; p.5 explica la precedencia IF/ELSIF; pp.12-13 coherentes. |
| **F3** | MENOR | pp. 4, 8 | **RESUELTO** | Cajas N a la derecha de S2 (p.4) y de E40/E41/E43 en la nueva cadena vertical de G_MANUAL (p.8). |
| **F4** | MENOR | pp. 5, 12, 13, 15 | **RESUELTO** | Sin claves `content.*` visibles; solo `content.json` como nombre de archivo fuente en p.14. |
| **F5** | OBSERVACIÓN | pp. 1, 7 | **RESUELTO** | `(xAuto)` literal; 61/61 receptividades literales. |
| **F6** | OBSERVACIÓN | p. 10 | **RESUELTO** | Caja N «Inicial (CI)» en E22. |
| **F7** | OBSERVACIÓN | p. 11 | **RESUELTO** | `H = xHabilitacionSalidas` explícito. |
| **F8** | OBSERVACIÓN | pp. 2, 3, 14, 15 | **RESUELTO** | Parciales §9 sin SFC independiente (G_Elevador, G_Caja, G_Rechazo) explicitados (obs. 12). |
| **F9** | OBSERVACIÓN | p. 7 | **RESUELTO** | Tarjeta FB_AUTO «emergencia / salida de Modo Auto». |
| **F10** | OBSERVACIÓN | pp. 2, 3, 5, 12 | **PENDIENTE** | Única observación no bloqueante: tipografía compacta de notas (4,6-5,9 pt); legible y sin cortes/solapes; no impide la conformidad. |
| **F11** | OBSERVACIÓN | pp. 4, 5, 13 | **RESUELTO** | «Mientras E0 está activo» / «Mientras ModoMarcha.E0 está activo». |
| **N1** | OBSERVACIÓN | p. 9 | **RESUELTO** | «yEmitter1..3 **son sobrescritas** … y **pueden** permanecer activas» (check `N1_p9_grammar` PASS). |
| **N2** | OBSERVACIÓN | p. 14 | **RESUELTO** | Checklist sin «(F1)»: usa «(observación 11)» y «(observación 12)» (check `N2_p14_reference` PASS). |

**Pendiente:** solo F10 (OBSERVACIÓN no bloqueante). **BLOQUEANTE / MAYOR / MENOR pendientes:** ninguno.

---

## 8. Veredicto final y texto de la página 15

**APTO CON OBSERVACIONES.**

El PDF final firmado es conforme con observaciones no bloqueantes. La sección del verificador de la p.15 está cumplimentada y firmada con el veredicto **APTO CON OBSERVACIONES**, las 5 comprobaciones marcadas (5/5), Resultado global, Fecha de revisión (29/12/2026) y Agente / firma; la p.14 recoge la verificación realizada. El texto impreso en p.15 coincide con el `summary` de `verification_result.json`:

> Verificación independiente conforme con observaciones no bloqueantes. Los 8 SFC activos y los derivados G0/G_HOMING coinciden con el proyecto CODESYS (etapas, 61 receptividades literales, acciones y topología), la simbología UNE-EN 60848:2022 es correcta, el PDF tiene 15 páginas legibles sin cortes ni solapes y la compilación da 0 errores y 3 avisos C195 no bloqueantes en Random_Emmiters. Se documenta correctamente la excepción de Random_Emmiters (yEmitter1..3 sobrescritas sin AND H), los parciales §9 sin SFC propio, D2/alarmas/CI no implementados y el resto de observaciones de alcance. Observación no bloqueante: tipografía compacta en algunas notas (pp. 2, 3, 5 y 12).

**Nota de cierre:** el PDF final firmado coincide con el verificado en hash SHA-256 `E9F5FCCBBC893104243FD2D8691762C534C06C98495842C968E27B0A56A04480` (15 páginas, 520.795 bytes). No se modificó el PDF ni el generador durante esta verificación.

### Reproducción
- `python informe_grafcets/verify_dump.py` — extrae texto, rasteriza las 15 páginas a 120 dpi en `verify_pages/` y genera `blocks.json`.
- `python informe_grafcets/verify_pdf.py` — 31 comprobaciones automáticas; escribe `verification_auto.json`. Resultado actual: **31/31 PASS**.
- `python informe_grafcets/verify_crop.py ...` — recortes ampliados para inspección visual en `verify_pages/`.
