"""Comprobación automática de la fuente de verdad grafects.json frente a
raw_sfc.json y ST_Proyecto.st (no es la verificación independiente final)."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
BASE = Path(__file__).resolve().parent
RAW = json.loads((BASE / "raw_sfc.json").read_text(encoding="utf-8"))
DATA = json.loads((BASE / "grafects.json").read_text(encoding="utf-8"))


def norm(s: str) -> str:
    s = s.replace("GVL.", "")
    return re.sub(r"\s+", "", s)


def collect_conds(obj, out):
    if isinstance(obj, dict):
        if "cond" in obj and isinstance(obj["cond"], str):
            out.append(obj["cond"])
        for v in obj.values():
            collect_conds(v, out)
    elif isinstance(obj, list):
        for v in obj:
            collect_conds(v, out)


errors = []
for pou, raw in RAW.items():
    chart = DATA["charts"][pou]
    xml_steps = [e["name"] for e in raw["elements"] if e["kind"] == "step"]
    if set(xml_steps) != set(chart["steps"].keys()):
        errors.append(f"{pou}: pasos distintos {xml_steps} vs {list(chart['steps'])}")
    xml_initial = [e["name"] for e in raw["elements"] if e["kind"] == "step" and e["initial"]]
    json_initial = [k for k, v in chart["steps"].items() if v.get("initial")]
    if xml_initial != json_initial:
        errors.append(f"{pou}: etapa inicial {xml_initial} vs {json_initial}")
    xml_conds = sorted(norm(e["cond"]) for e in raw["elements"] if e["kind"] == "transition")
    json_conds = []
    collect_conds(chart, json_conds)
    json_conds_n = sorted(norm(c) for c in json_conds)
    # G_HOMING/G0 no están en RAW; para POU activos deben coincidir multiconjuntos
    if xml_conds != json_conds_n:
        missing = [c for c in xml_conds if c not in json_conds_n]
        extra = [c for c in json_conds_n if c not in xml_conds]
        errors.append(f"{pou}: condiciones distintas; faltan={missing}; sobran={extra}")

# Comprobar ecuaciones de acción literales de ST_Proyecto
st = (BASE.parent / "codesys_export" / "ST_Proyecto.st").read_text(encoding="utf-8-sig")
# quitar comentarios de línea y unir asignaciones multilínea hasta el ';'
st_code = re.sub(r"//[^\n]*", "", st)
assign = {}
for m in re.finditer(r"GVL\.(y\w+|xHabilitacionSalidas)\s*:=\s*(.*?);", st_code, re.S):
    assign[m.group(1)] = re.sub(r"\s+", " ", m.group(2)).strip()
for row in DATA["action_table"]:
    var = row["var"].split()[0]
    if var not in assign:
        errors.append(f"Acción sin asignación en ST_Proyecto: {var}")
        continue
    st_eq = assign[var].replace("GVL.xHabilitacionSalidas", "H")
    if norm(st_eq) != norm(row["eq"]):
        errors.append(f"Ecuación distinta para {var}:\n  json={row['eq']}\n  st  ={st_eq}")

if errors:
    print("ERRORES:")
    for e in errors:
        print(" -", e)
    raise SystemExit(1)
print("OK: pasos, etapa inicial, condiciones y tabla de acciones coinciden con CODESYS/ST_Proyecto.")
