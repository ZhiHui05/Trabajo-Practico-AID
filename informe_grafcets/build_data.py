"""Construye grafects.json (fuente de verdad del PDF) a partir de raw_sfc.json,
de las ecuaciones de acción de ST_Proyecto.st y de la lógica de supervisión.

Todas las condiciones de transición se toman literalmente del XML exportado
por CODESYS (raw_sfc.json) para evitar errores de transcripción.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent
RAW = json.loads((BASE / "raw_sfc.json").read_text(encoding="utf-8"))


def norm_cond(s: str) -> str:
    s = s.replace("GVL.", "")
    s = re.sub(r"\s+", " ", s).strip()
    return s


def C(pou: str, tid: str) -> str:
    for el in RAW[pou]["elements"]:
        if el["id"] == tid and el["kind"] == "transition":
            return norm_cond(el["cond"])
    raise KeyError((pou, tid))


def step(initial: bool = False, actions: list[str] | None = None, note: str | None = None) -> dict:
    d = {"initial": initial, "actions": actions or []}
    if note:
        d["note"] = note
    return d


# --------------------------------------------------------------------------
# Lógica de supervisión G0 (derivada de ST_Proyecto.st; no es un SFC nativo)
# --------------------------------------------------------------------------
G0 = {
    "id": "G0",
    "title": "G0 · Supervisión y seguridad",
    "subtitle": "Lógica de supervisión, paro, reset y emergencia — ST_Proyecto (Programa ST, MainTask)",
    "kind": "supervision",
    "source": "ST_Proyecto.st (líneas 1-121 y 158-161), ModoMarcha (E0..E3), GVL",
    "steps": {
        "S0": step(True, [
            "A1 · Reposo / CI",
            "E0 ∧ (fbAuto.E30 ∨ fbManual.E40)",
            "Mientras E0 está activo: xParoActivo:=0; xResetPendiente:=0;",
            "xAutoIniciado:=0; xManualIniciado:=0",
        ]),
        "S1": step(False, [
            "F1 · Producción",
            "G_MODO en E1/E2/E3 (Auto o Manual)",
        ]),
        "S2": step(False, [
            "A3/A4 · Paro Stop",
            "xParoActivo := TRUE → H = 0",
            "SFC de producción congelado",
        ]),
        "S3": step(False, [
            "A2 · Reset pendiente",
            "xResetPendiente := TRUE",
            "Termina la caja/lote y vuelve a E0",
        ]),
        "S4": step(False, [
            "D1 · Emergencia (prioridad máx.)",
            "xEmergenciaActiva := TRUE",
            "xResetEmergenciaPendiente := FALSE",
            "H = 0 → salidas a cero",
        ]),
        "S5": step(False, [
            "A5/A6 · Rearme (1 scan)",
            "SFCReset := TRUE en todos los SFC",
            "Resetea variables de estado (ver tabla)",
            "Siguiente scan: xEmergenciaActiva := FALSE",
        ]),
    },
    "transitions": [
        {"from": "S0", "to": "S1", "cond": "xStart ∧ (xAuto ∨ xManual) ∧ xEmergencyStop", "label": "arranque (G_MODO E0→E1)"},
        {"from": "S1", "to": "S2", "cond": "(E1 ∨ E2 ∨ E3) ∧ ¬xStop", "label": "Stop pulsado (NC: xStop=0)"},
        {"from": "S2", "to": "S1", "cond": "xStart ∧ xStop", "label": "reanuda la misma caja (Stop liberado: xStop=1)", "side": "left"},
        {"from": "S1", "to": "S3", "cond": "(E2 ∨ E3) ∧ xReset", "label": "Reset"},
        {"from": "S3", "to": "S0", "cond": "ModoMarcha.E0.x", "label": "fin de caja/lote (G_MODO vuelve a E0)"},
        {"from": "S4", "to": "S5", "cond": "xEmergencyStop ∧ ¬xResetEmergenciaPendiente", "label": "seta liberada"},
        {"from": "S5", "to": "S0", "cond": "TRUE (scan siguiente)", "label": "xEmergenciaActiva := FALSE"},
    ],
    "any_to_emergency": {"to": "S4", "cond": "¬xEmergencyStop", "label": "seta pulsada; prioridad máxima desde cualquier estado (S0..S5)"},
    "notes": [
        "H = xHabilitacionSalidas := xEmergencyStop ∧ ¬xEmergenciaActiva ∧ ¬xParoActivo; todas las salidas de la célula se AND con H.",
        "xStop y xEmergencyStop son entradas NC: 1 = no actuado, 0 = pulsado. En el código la condición de Stop es NOT xStop.",
        "El bloque de emergencia se ejecuta antes que el resto (prioridad máxima). Al liberar la seta se pulsa SFCReset en fbAuto, fbManual, fbFloor0..3, fbSalida y ModoMarcha y se resetean las variables de estado; al scan siguiente se limpia xEmergenciaActiva y se queda en E0 (A1). No hay rearranque automático: hace falta ↑Start.",
        "Reset en Auto: xResetPendiente se evalúa al final de E41 de FB_AUTO (salta a E30). En Manual xResetPendiente no se usa en FB_MANUAL: el fin de receta se decide en E43/E80 por HMI_OK, Num_Lotes≥5 o contadores a cero.",
        "D2 (fallo de proceso) y las alarmas A03/A07/A10 no tienen etapa propia en el SFC activo; no se representan como estado implementado.",
    ],
}

G_HOMING = {
    "id": "G_HOMING",
    "title": "G_Homing · Búsqueda de planta baja",
    "subtitle": "Parcial derivado de la ecuación de yDown en ST_Proyecto (no es un SFC independiente)",
    "kind": "homing",
    "source": "ST_Proyecto.st: yDown := H AND (… OR (ModoMarcha.E0.x AND fbAuto.E30.x AND NOT xAt0_Low) OR (ModoMarcha.E0.x AND fbManual.E40.x AND NOT xAt0_Low))",
    "steps": {
        "H0": step(True, [
            "Reposo en etapa inicial",
            "ModoMarcha.E0 ∧ (fbAuto.E30 ∨ fbManual.E40)",
            "Acción condicional N: yDown si ¬xAt0_Low",
        ]),
        "H1": step(False, [
            "At 0 (low) detectado",
            "Sin acción (yDown = 0)",
        ]),
    },
    "transitions": [
        {"from": "H0", "to": "H1", "cond": "xAt0_Low", "label": "ascensor en planta baja"},
        {"from": "H1", "to": "H0", "cond": "¬xAt0_Low", "label": "pérdida de señal low", "side": "left"},
    ],
    "notes": [
        "La acción yDown queda inhibida si H = 0 (emergencia o paro).",
        "Al energizar, tras emergencia o reset los SFC están en E0/E30/E40 y el ascensor baja hasta At 0 (low); no se usa At 0 (high) en la ecuación.",
    ],
}

CHARTS = {}

# --------------------------------------------------------------------------
# ModoMarcha (SFC activo en MainTask)
# --------------------------------------------------------------------------
CHARTS["ModoMarcha"] = {
    "id": "ModoMarcha",
    "title": "G_MODO · Modo de marcha",
    "subtitle": "PROGRAM ModoMarcha (SFC, MainTask t#20 ms)",
    "pou": "ModoMarcha",
    "source": "codesys_export/ModoMarcha.xml",
    "steps": {
        "E0": step(True, ["Inicial (CI)", "Al estar activo: xParoActivo:=0; xResetPendiente:=0;", "xAutoIniciado:=0; xManualIniciado:=0 (ST_Proyecto)"]),
        "E1": step(False, ["Etapa de tránsito (sin acción)"]),
        "E2": step(False, ["Modo Auto", "Ejecuta G_AUTO (fbAuto) si ¬xParoActivo"]),
        "E3": step(False, ["Modo Manual", "Ejecuta G_MANUAL (fbManual) si ¬xParoActivo"]),
    },
    "transitions": [
        {"from": "E0", "to": "E1", "cond": C("ModoMarcha", "2")},
    ],
    "divergences": [
        {
            "from": "E1",
            "branches": [
                {"cond": C("ModoMarcha", "6"), "to": "E2", "kind": "step"},
                {"cond": C("ModoMarcha", "12"), "to": "E3", "kind": "step"},
            ],
            "merge": None,
        }
    ],
    "loops": [
        {"from": "E2", "to": "E0", "cond": C("ModoMarcha", "9"), "kind": "jump"},
        {"from": "E3", "to": "E0", "cond": C("ModoMarcha", "15"), "kind": "jump"},
    ],
    "notes": [
        "E1 no tiene acción: la divergencia OR elige E2 (xAuto) o E3 (xManual). Si el selector llega incoherente (ni Auto ni Manual) el SFC permanece en E1.",
        "E2/E3 permanecen activas mientras se ejecuta el GRAFCET de producción; vuelven a E0 (por salto) cuando fbAuto.E30.x o fbManual.E40.x y el flag xAutoIniciado / xManualIniciado están a TRUE.",
        "ST_Proyecto solo llama a fbAuto() en E2 y a fbManual() en E3, y solo si ¬xParoActivo (Stop congela el GRAFCET de producción).",
    ],
}

# --------------------------------------------------------------------------
# FB_AUTO
# --------------------------------------------------------------------------
AUTO_STEPS = ["E30", "E31", "E32", "E33", "E34", "E35", "E36", "E37", "E38", "E39", "E40", "E41"]
AUTO_T = ["2", "5", "8", "11", "14", "17", "20", "23", "26", "29", "32"]
CHARTS["FB_AUTO"] = {
    "id": "FB_AUTO",
    "title": "G_AUTO · Funcionamiento automático",
    "subtitle": "FUNCTION_BLOCK FB_AUTO (SFC; instancia GVL.fbAuto, invocada desde ST_Proyecto)",
    "pou": "FB_AUTO",
    "source": "codesys_export/FB_AUTO.xml",
    "steps": {
        "E30": step(True, ["Inicial (CI)", "Homing: yDown si (E0 ∧ ¬xAt0_Low)"]),
        "E31": step(False, ["yConveyor0 · xAtEntry"]),
        "E32": step(False, ["yLoad"]),
        "E33": step(False, ["yUp"]),
        "E34": step(False, ["yConveyor1", "↓Vision1 → xCajaNok:=1"]),
        "E35": step(False, ["yUp"]),
        "E36": step(False, ["yConveyor2", "↓Vision2 → xCajaNok:=1"]),
        "E37": step(False, ["yUp"]),
        "E38": step(False, ["yConveyor3", "↓Vision3 → xCajaNok:=1"]),
        "E39": step(False, ["yDown"]),
        "E40": step(False, ["yLoad", "ySalidaGood"]),
        "E41": step(False, []),
    },
    "main_chain": [
        {"from": AUTO_STEPS[i], "to": AUTO_STEPS[i + 1], "cond": C("FB_AUTO", tid)}
        for i, tid in enumerate(AUTO_T)
    ],
    "divergences": [
        {
            "from": "E41",
            "branches": [
                {"cond": C("FB_AUTO", "36"), "to": "E30", "kind": "jump"},
                {"cond": C("FB_AUTO", "38"), "to": "E31", "kind": "jump"},
            ],
            "merge": None,
        }
    ],
    "notes": [
        "Recorrido fijo del lote automático: PB (caja) → P1 → P2 → P3 → PB (descarga) → decisión en E41.",
        "E41: si NOT xAuto OR xResetPendiente → salto a E30 (fin de lote / reset); si xAuto AND NOT xResetPendiente → salto a E31 (nueva caja).",
        "Las acciones de movimiento se inhiben con H = xHabilitacionSalidas (emergencia o paro): todas las ecuaciones de ST_Proyecto llevan AND H.",
        "El temporizador E34.t / E36.t / E38.t ≥ T#2S supervisa la llegada de la pieza en cada piso antes de pasar a la etapa siguiente.",
        "xCajaNok se activa con el flanco de bajada de Vision i (rtVisioni.Q) mientras E34/E36/E38 está activa, y se congela en xCajaNokLote con FlancoF_AtExit.Q.",
    ],
}

# --------------------------------------------------------------------------
# FB_MANUAL
# --------------------------------------------------------------------------
CHARTS["FB_MANUAL"] = {
    "id": "FB_MANUAL",
    "title": "G_MANUAL · Funcionamiento manual (receta HMI)",
    "subtitle": "FUNCTION_BLOCK FB_MANUAL (SFC; instancia GVL.fbManual, invocada desde ST_Proyecto)",
    "pou": "FB_MANUAL",
    "source": "codesys_export/FB_MANUAL.xml",
    "steps": {
        "E40": step(True, ["Inicial (CI)", "Num_Lotes:=0; HMI_OK:=FALSE"]),
        "E41": step(False, ["yConveyor0 · xAtEntry"]),
        "E42": step(False, []),
        "E43": step(False, ["Decisión según HMI_1..3 / Num_Lotes / HMI_OK"]),
        "E50": step(False, ["yUp"]),
        "E51": step(False, ["yConveyor1 · ¬xAt1", "↓Vision1 → xCajaNok:=1", "↑At1 ∧ HMI_1>0 → HMI_1--"]),
        "E52": step(False, ["↑E52 → Num_Lotes++"]),
        "E60": step(False, ["yUp"]),
        "E61": step(False, ["yConveyor2 · ¬xAt2", "↓Vision2 → xCajaNok:=1", "↑At2 ∧ HMI_2>0 → HMI_2--"]),
        "E62": step(False, ["↑E62 → Num_Lotes++"]),
        "E70": step(False, ["yUp"]),
        "E71": step(False, ["yConveyor3 · ¬xAt3", "↓Vision3 → xCajaNok:=1", "↑At3 ∧ HMI_3>0 → HMI_3--"]),
        "E72": step(False, ["↑E72 → Num_Lotes++"]),
        "E80": step(False, ["yDown"]),
        "E81": step(False, ["yLoad"]),
    },
    "main_chain": [
        {"from": "E40", "to": "E41", "cond": C("FB_MANUAL", "2")},
        {"from": "E41", "to": "E42", "cond": C("FB_MANUAL", "5")},
        {"from": "E42", "to": "E43", "cond": C("FB_MANUAL", "8")},
    ],
    "divergences": [
        {
            "from": "E43",
            "branches": [
                {
                    "id": "P1",
                    "title": "Servicio P1 (azul)",
                    "cond": C("FB_MANUAL", "12"),
                    "to": "E50",
                    "kind": "step",
                    "chain": [
                        {"from": "E50", "to": "E51", "cond": C("FB_MANUAL", "15")},
                        {"from": "E51", "to": "E52", "cond": C("FB_MANUAL", "18")},
                    ],
                    "end_divergence": {
                        "from": "E52",
                        "branches": [
                            {"cond": C("FB_MANUAL", "22"), "to": "E51", "kind": "jump"},
                            {"cond": C("FB_MANUAL", "24"), "to": "E43", "kind": "jump"},
                        ],
                    },
                },
                {
                    "id": "P2",
                    "title": "Servicio P2 (metal)",
                    "cond": C("FB_MANUAL", "29"),
                    "to": "E60",
                    "kind": "step",
                    "chain": [
                        {"from": "E60", "to": "E61", "cond": C("FB_MANUAL", "32")},
                        {"from": "E61", "to": "E62", "cond": C("FB_MANUAL", "35")},
                    ],
                    "end_divergence": {
                        "from": "E62",
                        "branches": [
                            {"cond": C("FB_MANUAL", "39"), "to": "E61", "kind": "jump"},
                            {"cond": C("FB_MANUAL", "41"), "to": "E43", "kind": "jump"},
                        ],
                    },
                },
                {
                    "id": "P3",
                    "title": "Servicio P3 (verde)",
                    "cond": C("FB_MANUAL", "46"),
                    "to": "E70",
                    "kind": "step",
                    "chain": [
                        {"from": "E70", "to": "E71", "cond": C("FB_MANUAL", "49")},
                        {"from": "E71", "to": "E72", "cond": C("FB_MANUAL", "52")},
                    ],
                    "end_divergence": {
                        "from": "E72",
                        "branches": [
                            {"cond": C("FB_MANUAL", "56"), "to": "E71", "kind": "jump"},
                            {"cond": C("FB_MANUAL", "58"), "to": "E43", "kind": "jump"},
                        ],
                    },
                },
                {
                    "id": "FIN",
                    "title": "Cierre y descarga",
                    "cond": C("FB_MANUAL", "63"),
                    "to": "E80",
                    "kind": "step",
                    "chain": [
                        {"from": "E80", "to": "E81", "cond": C("FB_MANUAL", "66")},
                    ],
                    "tail": {"from": "E81", "cond": C("FB_MANUAL", "69"), "to": "E40", "kind": "jump"},
                },
            ],
        }
    ],
    "notes": [
        "Divergencia OR de E43 (condiciones mutuamente excluyentes): P1 si HMI_1>0 y ¬HMI_OK; P2 si HMI_1=0 y HMI_2>0; P3 si HMI_1=HMI_2=0 y HMI_3>0; cierre si HMI_OK, Num_Lotes≥5 o HMI_1=HMI_2=HMI_3=0.",
        "Cada piso repite pieza mientras se cumpla la condición de su divergencia (salto a E51/E61/E71); si se agota el contador o se alcanza Num_Lotes≥5, salta a E43.",
        "E80/E81: bajada a PB (yDown) y carga/descarga (yLoad) y vuelta a E40 por ↑AtExit. En E40 se reinician Num_Lotes:=0 y HMI_OK:=FALSE.",
        "El contador HMI_i se decrementa con FlancoR_Ati.Q y HMI_i>0; Num_Lotes se incrementa con el flanco de subida de E52/E62/E72 (FlancoR_E52/E62/E72).",
        "ySlow e yUnload no tienen asignación en ST_Proyecto (solo aparecen en PRG_Test_IO, que no llama ninguna tarea).",
    ],
}

# --------------------------------------------------------------------------
# FB_FLOOR_0..3
# --------------------------------------------------------------------------
FLOOR_DEFS = [
    ("FB_FLOOR_0", "G_FLOOR_0 · Servicio de planta baja (caja)", "E10", "E11", "E18",
     ["yEmitter0", "yConveyor0"], "2", "5", "9", "11", "14",
     "xStart AND (xAuto OR xManual)", "FlancoR_AtElevator.Q", "NOT xAuto AND (Num_Lotes >= 5)",
     "xAuto AND fbAuto.E31.x OR (xManual AND fbManual.E41.x)"),
    ("FB_FLOOR_1", "G_FLOOR_1 · Servicio de piso 1 (azul)", "E12", "E13", "E19",
     ["yEmitter1 · xAt1", "yConveyor1 · xAt1"], "2", "5", "9", "11", "14",
     "xStart AND (xAuto OR xManual)", "FlancoF_At1.Q AND E13.t >= T#1S", "NOT xAuto AND (Num_Lotes >= 5)",
     "xAuto AND fbAuto.E34.x OR (xManual AND fbManual.E51.x)"),
    ("FB_FLOOR_2", "G_FLOOR_2 · Servicio de piso 2 (metal)", "E14", "E15", "E20",
     ["yEmitter2 · xAt2", "yConveyor2 · xAt2"], "2", "5", "9", "11", "14",
     "xStart AND (xAuto OR xManual)", "FlancoF_At2.Q AND E15.t >= T#1S", "NOT xAuto AND (Num_Lotes >= 5)",
     "xAuto AND fbAuto.E36.x OR (xManual AND fbManual.E61.x)"),
    ("FB_FLOOR_3", "G_FLOOR_3 · Servicio de piso 3 (verde)", "E16", "E17", "E21",
     ["yEmitter3 · xAt3", "yConveyor3 · xAt3"], "2", "5", "9", "11", "14",
     "xStart AND (xAuto OR xManual)", "FlancoF_At3.Q AND E17.t >= T#1S", "NOT xAuto AND (Num_Lotes >= 5)",
     "xAuto AND fbAuto.E38.x OR (xManual AND fbManual.E71.x)"),
]
for pou, title, s0, s1, s2, acts, t_start, t_s1s2, t_a, t_b, t_end, c_start, c_s1s2, c_a, c_b in FLOOR_DEFS:
    # contrasts with raw XML to guarantee fidelity (ignoring whitespace only)
    def _compact(s: str) -> str:
        return re.sub(r"\s+", "", s)
    assert _compact(C(pou, t_start)) == _compact(c_start), (pou, C(pou, t_start))
    assert _compact(C(pou, t_s1s2)) == _compact(c_s1s2), (pou, C(pou, t_s1s2))
    assert _compact(C(pou, t_a)) == _compact(c_a), (pou, C(pou, t_a), c_a)
    assert _compact(C(pou, t_b)) == _compact(c_b), (pou, C(pou, t_b), c_b)
    CHARTS[pou] = {
        "id": pou,
        "title": title,
        "subtitle": f"FUNCTION_BLOCK {pou} (SFC; instancia GVL.fbFloor{pou[-1]}, invocada desde ST_Proyecto)",
        "pou": pou,
        "source": f"codesys_export/{pou}.xml",
        "steps": {
            s0: step(True, ["Inicial (CI)"]),
            s1: step(False, acts),
            s2: step(False, []),
        },
        "main_chain": [
            {"from": s0, "to": s1, "cond": C(pou, t_start)},
            {"from": s1, "to": s2, "cond": C(pou, t_s1s2)},
        ],
        "divergences": [
            {
                "from": s2,
                "branches": [
                    {"cond": C(pou, t_a), "to": s0, "kind": "jump"},
                    {"cond": C(pou, t_b), "to": s1, "kind": "jump"},
                ],
                "merge": None,
            }
        ],
        "notes": [
            "Sin etapa de salida hacia E18/E19/E20/E21: la divergencia OR tras la etapa final decide el salto a la etapa inicial o el reintento de servicio.",
            "Las acciones yEmitter/yConveyor están AND con H (xHabilitacionSalidas); en P1..P3 requieren además xAti=1 según ST_Proyecto." + (
                " OJO: yEmitter1..3 son sobrescritas después por Random_Emmiters (LD, sin AND H); la acción dibujada es la ecuación de ST_Proyecto."
                if pou != "FB_FLOOR_0" else ""),
            "Tras el flanco de bajada de Ati con E13/E15/E17.t ≥ T#1S se desactiva el emisor/cinta del piso.",
        ],
    }

# --------------------------------------------------------------------------
# FB_SALIDA
# --------------------------------------------------------------------------
CHARTS["FB_SALIDA"] = {
    "id": "FB_SALIDA",
    "title": "G_SALIDA · Clasificación y salida GOOD / Defectuoso",
    "subtitle": "FUNCTION_BLOCK FB_SALIDA (SFC; instancia GVL.fbSalida, invocada desde ST_Proyecto)",
    "pou": "FB_SALIDA",
    "source": "codesys_export/FB_SALIDA.xml",
    "steps": {
        "E22": step(True, ["Inicial (CI)"]),
        "E23": step(False, ["ySalidaGood"]),
        "E24": step(False, ["ySalidaGood"]),
        "E25": step(False, ["ySalidaDefective", "yPusher", "yRemoverDefective", "↓E25 → xCajaNok:=0"]),
        "E26": step(False, ["ySalidaGood", "yRemoverGood"]),
    },
    "main_chain": [
        {"from": "E22", "to": "E23", "cond": C("FB_SALIDA", "2")},
    ],
    "divergences": [
        {
            "from": "E23",
            "branches": [
                {
                    "id": "NOK",
                    "title": "Caja NOK (tapa de metal)",
                    "cond": C("FB_SALIDA", "6"),
                    "to": "E24",
                    "kind": "step",
                    "chain": [
                        {"from": "E24", "to": "E25", "cond": C("FB_SALIDA", "9")},
                    ],
                    "tail": {"from": "E25", "cond": C("FB_SALIDA", "12"), "to": "E22", "kind": "jump"},
                },
                {
                    "id": "OK",
                    "title": "Caja OK",
                    "cond": C("FB_SALIDA", "15"),
                    "to": "E26",
                    "kind": "step",
                    "tail": {"from": "E26", "cond": C("FB_SALIDA", "18"), "to": "E22", "kind": "jump"},
                },
            ],
            "merge": "E22 (jump)",
        }
    ],
    "notes": [
        "E22 → E23 con FlancoF_AtExit.Q (flanco de bajada de AtExit). La rama se elige con xCajaNOKLote, congelado en ST_Proyecto con FlancoF_AtExit.Q a partir de xCajaNok.",
        "Rama NOK: E24 (ySalidaGood) → ↑Sensor_Pusher (FlancoR_Pusher.Q) → E25 (yPusher, yRemoverDefective, ySalidaDefective) → Front Limit y E25.t≥3 s → salto E22. Al salir de E25 (flanco de bajada) se limpia xCajaNok.",
        "Rama OK: E26 (ySalidaGood, yRemoverGood) → E26.t≥10 s → salto E22. No hay sensor de salida: se supervisa con temporizador (enunciado §4.4).",
        "FB_SALIDA se llama en ST_Proyecto solo si ¬xEmergenciaActiva y ¬xParoActivo; sus salidas llevan AND H.",
    ],
}

# --------------------------------------------------------------------------
# Tabla de acciones (literal de ST_Proyecto.st, sin prefijo GVL.)
# --------------------------------------------------------------------------
ACTION_TABLE = [
    {"var": "xHabilitacionSalidas (H)", "eq": "xEmergencyStop AND NOT xEmergenciaActiva AND NOT xParoActivo",
     "steps": "habilitación global de todas las salidas"},
    {"var": "ySalidaGood", "eq": "H AND (fbSalida.E23.x OR fbSalida.E24.x OR fbSalida.E26.x OR fbAuto.E40.x)",
     "steps": "E23, E24, E26, E40 (Auto)"},
    {"var": "ySalidaDefective", "eq": "H AND fbSalida.E25.x", "steps": "E25"},
    {"var": "yPusher", "eq": "H AND fbSalida.E25.x", "steps": "E25"},
    {"var": "yRemoverDefective", "eq": "H AND fbSalida.E25.x", "steps": "E25"},
    {"var": "yRemoverGood", "eq": "H AND fbSalida.E26.x", "steps": "E26"},
    {"var": "yLoad", "eq": "H AND (fbAuto.E32.x OR fbAuto.E40.x OR fbManual.E81.x)", "steps": "E32, E40, E81"},
    {"var": "yUp", "eq": "H AND (fbAuto.E33.x OR fbAuto.E35.x OR fbAuto.E37.x OR fbManual.E50.x OR fbManual.E60.x OR fbManual.E70.x)",
     "steps": "E33, E35, E37, E50, E60, E70"},
    {"var": "yDown", "eq": "H AND (fbAuto.E39.x OR fbManual.E80.x OR (ModoMarcha.E0.x AND fbAuto.E30.x AND NOT xAt0_Low) OR (ModoMarcha.E0.x AND fbManual.E40.x AND NOT xAt0_Low))",
     "steps": "E39, E80, E30/E40 con E0 (homing)"},
    {"var": "yConveyor0", "eq": "H AND (fbFloor0.E11.x OR (xAtEntry AND fbAuto.E31.x) OR (xAtEntry AND fbManual.E41.x))",
     "steps": "E11, E31, E41 (cond. xAtEntry)"},
    {"var": "yConveyor1", "eq": "H AND (fbAuto.E34.x OR (fbFloor1.E13.x AND xAt1) OR (fbManual.E51.x AND NOT xAt1))",
     "steps": "E34, E13, E51"},
    {"var": "yConveyor2", "eq": "H AND (fbAuto.E36.x OR (fbFloor2.E15.x AND xAt2) OR (fbManual.E61.x AND NOT xAt2))",
     "steps": "E36, E15, E61"},
    {"var": "yConveyor3", "eq": "H AND (fbAuto.E38.x OR (fbFloor3.E17.x AND xAt3) OR (fbManual.E71.x AND NOT xAt3))",
     "steps": "E38, E17, E71"},
    {"var": "yEmitter0", "eq": "H AND fbFloor0.E11.x", "steps": "E11"},
    {"var": "yEmitter1", "eq": "H AND (fbFloor1.E13.x AND xAt1)", "steps": "E13"},
    {"var": "yEmitter2", "eq": "H AND (fbFloor2.E15.x AND xAt2)", "steps": "E15"},
    {"var": "yEmitter3", "eq": "H AND (fbFloor3.E17.x AND xAt3)", "steps": "E17"},
]

DATA = {
    "meta": {
        "project": "Trabajo_Elevator_LZH_MMC.project",
        "application": "Application",
        "date": "29/12/2026",
        "norm": "UNE-EN 60848:2022",
        "compiler": "CODESYS V3.5 SP22 Patch 2 (3.5.22.20)",
        "build": {"errors": 0, "warnings": 3,
                  "warning_detail": "C195: conversión implícita INT→WORD en Random_Emmiters (GVL.wEmitter1Part..3Part), no bloqueante."},
        "tasks": "MainTask (t#20 ms, prio 1): ModoMarcha, ST_Proyecto, Random_Emmiters. VISU_TASK (100 ms): VisuElems.VISU_PRG.",
        "active_sfc": ["ModoMarcha", "FB_AUTO", "FB_MANUAL", "FB_FLOOR_0", "FB_FLOOR_1", "FB_FLOOR_2", "FB_FLOOR_3", "FB_SALIDA"],
        "legacy_unused": ["PLC_AUTO", "PLC_MANUAL", "FLOOR_0", "FLOOR_1", "FLOOR_2", "FLOOR_3", "SALIDA"],
    },
    "charts": {
        "G0": G0,
        "G_HOMING": G_HOMING,
        "ModoMarcha": CHARTS["ModoMarcha"],
        "FB_AUTO": CHARTS["FB_AUTO"],
        "FB_MANUAL": CHARTS["FB_MANUAL"],
        "FB_FLOOR_0": CHARTS["FB_FLOOR_0"],
        "FB_FLOOR_1": CHARTS["FB_FLOOR_1"],
        "FB_FLOOR_2": CHARTS["FB_FLOOR_2"],
        "FB_FLOOR_3": CHARTS["FB_FLOOR_3"],
        "FB_SALIDA": CHARTS["FB_SALIDA"],
    },
    "action_table": ACTION_TABLE,
}

if __name__ == "__main__":
    (BASE / "grafects.json").write_text(json.dumps(DATA, ensure_ascii=False, indent=2), encoding="utf-8")
    print("grafects.json escrito:", len(DATA["charts"]), "grafcets,", len(ACTION_TABLE), "acciones")
