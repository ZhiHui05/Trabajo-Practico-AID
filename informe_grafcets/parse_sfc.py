"""Extrae la estructura exacta de los SFC activos exportados desde CODESYS.

Genera raw_sfc.json con, para cada POU SFC: pasos, transiciones con su
receptividad, divergencias/convergencias OR y saltos. Las condiciones se
copian literalmente del XML de exportación de CODESYS.
"""
from __future__ import annotations

import json
from pathlib import Path
import xml.etree.ElementTree as ET

NS = {"p": "http://www.plcopen.org/xml/tc6_0200"}
BASE = Path(__file__).resolve().parent
EXPORT = BASE.parent / "codesys_export"

ACTIVE_SFC = [
    "ModoMarcha",
    "FB_AUTO",
    "FB_MANUAL",
    "FB_FLOOR_0",
    "FB_FLOOR_1",
    "FB_FLOOR_2",
    "FB_FLOOR_3",
    "FB_SALIDA",
]


def parse_sfc(name: str) -> dict:
    root = ET.parse(EXPORT / f"{name}.xml").getroot()
    sfc = root.find(".//p:body/p:SFC", NS)
    expressions = {
        iv.get("localId"): (iv.findtext("p:expression", default="", namespaces=NS) or "").strip()
        for iv in sfc.findall("p:inVariable", NS)
    }
    elements = []
    for el in sfc:
        tag = el.tag.split("}")[1]
        if tag not in (
            "step",
            "transition",
            "selectionDivergence",
            "selectionConvergence",
            "simultaneousDivergence",
            "simultaneousConvergence",
            "jumpStep",
        ):
            continue
        lid = el.get("localId")
        inputs = [
            c.get("refLocalId")
            for c in el.findall("p:connectionPointIn/p:connection", NS)
        ]
        item = {"id": lid, "kind": tag, "inputs": inputs}
        if tag == "step":
            item["name"] = el.get("name")
            item["initial"] = el.get("initialStep") == "true"
        elif tag == "transition":
            refs = [
                c.get("refLocalId")
                for c in el.findall("p:condition/p:connectionPointIn/p:connection", NS)
            ]
            item["cond"] = " AND ".join(expressions.get(r, f"<ref {r}>") for r in refs)
        elif tag == "jumpStep":
            item["target"] = el.get("targetName")
        elements.append(item)
    return {"pou": name, "elements": elements}


def main() -> None:
    out = {name: parse_sfc(name) for name in ACTIVE_SFC}
    (BASE / "raw_sfc.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    for name, data in out.items():
        steps = [e for e in data["elements"] if e["kind"] == "step"]
        trans = [e for e in data["elements"] if e["kind"] == "transition"]
        print(f"{name}: {len(steps)} pasos, {len(trans)} transiciones")
        for s in steps:
            print("   ", s["name"], "inicial" if s["initial"] else "")


if __name__ == "__main__":
    main()
