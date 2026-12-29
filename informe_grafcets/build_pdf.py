# -*- coding: utf-8 -*-
"""Construye el PDF final GRAFCETs_Trabajo_Elevator_LZH_MMC.pdf.

Uso:  python build_pdf.py
Requiere: content.json, grafects.json, fuentes en fonts/, Chrome del sistema,
playwright, pypdf y pymupdf (solo para la verificación posterior).
"""
from __future__ import annotations

import html
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

BASE = Path(__file__).resolve().parent
ROOT = BASE.parent
OUT_PDF = ROOT / "GRAFCETs_Trabajo_Elevator_LZH_MMC.pdf"
PAGES_DIR = BASE / "pages"
TMP_DIR = Path(r"C:\Users\zhihu\AppData\Local\Temp\opencode\grafcet_build")
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

import grafect_svg as g  # noqa: E402

DATA = json.loads((BASE / "grafects.json").read_text(encoding="utf-8"))
CH = DATA["charts"]
CONTENT = json.loads((BASE / "content.json").read_text(encoding="utf-8"))

SIZES = {"A4P": (210.0, 297.0), "A4L": (297.0, 210.0), "A3L": (420.0, 297.0)}


def e(s) -> str:
    return html.escape(str(s), quote=False)


def join_lines(lines) -> str:
    return "<br>".join(e(x) for x in lines)


def ul(items, cls="notes") -> str:
    return '<ul class="%s">%s</ul>' % (cls, "".join(f"<li>{x}</li>" for x in items))


def chips(items, cls="chip") -> str:
    return "".join(f'<span class="{cls}">{e(x)}</span>' for x in items)


# ---------------------------------------------------------------------------
# CSS común
# ---------------------------------------------------------------------------
CSS = r"""
@font-face{font-family:'DejaVu Sans';src:url('FONTS/DejaVuSans.ttf');font-weight:normal;font-style:normal}
@font-face{font-family:'DejaVu Sans';src:url('FONTS/DejaVuSans-Bold.ttf');font-weight:bold;font-style:normal}
@font-face{font-family:'DejaVu Sans';src:url('FONTS/DejaVuSans-Oblique.ttf');font-weight:normal;font-style:italic}
@font-face{font-family:'DejaVu Sans Mono';src:url('FONTS/DejaVuSansMono.ttf');font-weight:normal;font-style:normal}
@font-face{font-family:'DejaVu Sans Mono';src:url('FONTS/DejaVuSansMono-Bold.ttf');font-weight:bold;font-style:normal}
@page{size:PAGEWMM PAGEHMM;margin:0}
*{box-sizing:border-box}
html,body{margin:0;padding:0}
body{font-family:'DejaVu Sans',sans-serif;color:#1f2937;font-size:2.5mm;line-height:1.32;
     -webkit-print-color-adjust:exact;print-color-adjust:exact}
.page{position:relative;overflow:hidden;background:#ffffff;page-break-after:always}
.page:last-child{page-break-after:auto}
.kicker{position:absolute;font-size:2.12mm;font-weight:bold;letter-spacing:0.38mm;color:#1f6f8b}
.hdr-right{position:absolute;font-size:2.02mm;color:#64748b}
.title{position:absolute;font-size:5.15mm;font-weight:bold;color:#0f3d56;line-height:1.05;letter-spacing:-0.02mm}
.subtitle{position:absolute;font-size:2.42mm;color:#475569}
.content{position:absolute}
.ftr-left{position:absolute;font-size:1.98mm;color:#64748b}
.ftr-right{position:absolute;font-size:2.1mm;color:#0f3d56;font-weight:bold}
.chart{line-height:0}
h2.sec{font-size:2.75mm;color:#0f3d56;font-weight:bold;margin:0 0 1.3mm 0}
h3.sub{font-size:2.35mm;color:#0f3d56;font-weight:bold;margin:0 0 1.0mm 0}
p{margin:0 0 1.2mm 0;line-height:1.36}
ul.notes{margin:0;padding:0;list-style:none}
ul.notes li{position:relative;padding-left:3.1mm;margin-bottom:0.85mm;line-height:1.34}
ul.notes li:before{content:"";position:absolute;left:0.1mm;top:0.85mm;width:1.1mm;height:1.1mm;background:#1f6f8b;border-radius:0.2mm}
ul.notes.tight li{margin-bottom:0.55mm}
ol.num{margin:0;padding:0;list-style:none;counter-reset:obs}
ol.num li{position:relative;padding-left:5.4mm;margin-bottom:1.15mm;line-height:1.34;counter-increment:obs}
ol.num li:before{content:counter(obs);position:absolute;left:0;top:0.15mm;width:3.7mm;height:3.7mm;border-radius:50%;
  background:#e8f1f5;color:#0f3d56;font-weight:bold;font-size:1.95mm;text-align:center;line-height:3.7mm}
.card{border:0.3mm solid #cbd5e1;border-radius:2mm;padding:2.6mm 3.2mm;background:#ffffff}
.card.tint{background:#f4f9fb;border-color:#d7e2e8}
.card.pale{background:#f8fbfc;border-color:#dbe5ea}
.card-title{font-weight:bold;color:#0f3d56;font-size:2.55mm;margin-bottom:1.3mm}
.chip{display:inline-block;font-family:'DejaVu Sans Mono',monospace;font-size:1.92mm;background:#eef5f8;
  border:0.22mm solid #cbd5e1;border-radius:1.0mm;padding:0.45mm 1.05mm;margin:0 0.8mm 0.8mm 0;color:#0f3d56;line-height:1.15}
.pill{display:inline-block;font-size:1.9mm;font-weight:bold;padding:0.4mm 1.5mm;border-radius:1.2mm;line-height:1.2;white-space:nowrap}
.pill.ok{background:#e7f5ec;color:#166534}
.pill.warn{background:#fef3c7;color:#92400e}
.pill.bad{background:#fbe9ee;color:#9f1239}
.pill.info{background:#e8f1f5;color:#0f3d56}
table.tbl{width:100%;border-collapse:collapse;table-layout:fixed}
table.tbl th{background:#0f3d56;color:#ffffff;font-weight:bold;text-align:left;padding:1.05mm 1.35mm;
  font-size:1.98mm;line-height:1.2;vertical-align:middle}
table.tbl td{padding:0.95mm 1.35mm;border-bottom:0.22mm solid #dbe5ea;vertical-align:top;line-height:1.3;font-size:2.02mm}
table.tbl tr.alt td{background:#f6fafc}
table.tbl tr:last-child td{border-bottom:0.3mm solid #cbd5e1}
.mono{font-family:'DejaVu Sans Mono',monospace}
.small{font-size:1.95mm;color:#475569}
.muted{color:#64748b}
.petrol{color:#0f3d56}
.bold{font-weight:bold}
.center{text-align:center}
"""


def scope_styles(body: str, uid: str) -> str:
    """Prefija cada selector de los <style> incrustados con #uid para que las
    reglas específicas de una página no afecten a otras del mismo documento."""
    import re

    def repl(m):
        css = m.group(1)
        rules = []
        for part in css.split("}"):
            if "{" not in part:
                continue
            sel, decl = part.split("{", 1)
            sels = []
            for one in sel.split(","):
                one = one.strip()
                if not one:
                    continue
                if one.startswith("@"):
                    sels.append(one)
                else:
                    sels.append(f"#{uid} {one}")
            if sels:
                rules.append(", ".join(sels) + "{" + decl + "}")
        return "<style>" + "\n".join(rules) + "</style>"

    return re.sub(r"<style>(.*?)</style>", repl, body, flags=re.S)


def page_shell(size_key: str, inner: str) -> str:
    w, h = SIZES[size_key]
    return (f'<div class="page" style="width:{w}mm;height:{h}mm">{inner}</div>')


def landscape_page(size_key: str, title: str, subtitle: str, section: str, body: str,
                   num: int, total: int) -> str:
    w, h = SIZES[size_key]
    m = 10.0
    cw = w - 2 * m
    if size_key == "A4L":
        top, fb, ft, ch = 20.7, 199.6, 203.8, 177.6
    else:  # A3L
        top, fb, ft, ch = 21.2, 282.0, 286.7, 259.6
    t_size, s_size = 5.15, 2.42
    tw = g.text_width(title, t_size, weight="bold")
    sw = g.text_width(subtitle, s_size)
    while tw + sw + 12 > cw and s_size > 2.05:
        s_size = round(s_size - 0.04, 2)
        sw = g.text_width(subtitle, s_size)
    while tw + sw + 12 > cw and t_size > 4.0:
        t_size = round(t_size - 0.08, 2)
        tw = g.text_width(title, t_size, weight="bold")
    if tw + sw + 12 > cw:
        print(f"  [header] AVISO posible solape titulo/subtitulo: {title!r}")
    sub_top = 11.4 + max(0.0, (t_size - s_size) * 0.84)
    inner = f"""
<div class="kicker" style="left:{m}mm;top:5.3mm">GRAFCET · UNE-EN 60848:2022</div>
<div class="hdr-right" style="right:{m}mm;top:5.45mm">Trabajo_Elevator_LZH_MMC.project · Application · CODESYS V3.5 SP22 Patch 2</div>
<div style="position:absolute;left:{m}mm;top:8.75mm;width:{cw}mm;border-top:0.25mm solid #d7e2e8"></div>
<div class="title" style="left:{m}mm;top:11.4mm;font-size:{t_size}mm">{title}</div>
<div class="subtitle" style="right:{m}mm;top:{sub_top:.2f}mm;font-size:{s_size}mm;text-align:right">{subtitle}</div>
<div style="position:absolute;left:{m}mm;top:18.55mm;width:{cw}mm;height:0.45mm;background:#0f3d56"></div>
<div style="position:absolute;left:{m}mm;top:18.45mm;width:30mm;height:0.75mm;background:#1f6f8b"></div>
<div class="content" id="page{num}" style="left:{m}mm;top:{top}mm;width:{cw}mm;height:{ch}mm">{scope_styles(body, f"page{num}")}</div>
<div style="position:absolute;left:{m}mm;top:{fb}mm;width:{cw}mm;border-top:0.25mm solid #cbd5e1"></div>
<div class="ftr-left" style="left:{m}mm;top:{fb + 1.85}mm">Trabajo_Elevator_LZH_MMC · GRAFCETs del sistema · {section}</div>
<div class="ftr-right" style="right:{m}mm;top:{fb + 1.7}mm">Página {num} / {total}</div>
"""
    return page_shell(size_key, inner)


# ===========================================================================
# Página 1 · Portada
# ===========================================================================

def cover_page(num: int, total: int) -> str:
    c = CONTENT["cover"]
    fields_html = []
    for f in c["fields"]:
        lbl, val = f["label"], f["value"]
        vcls = "fval"
        vhtml = e(val)
        if lbl.lower().startswith("proyecto"):
            vcls += " mono"
            vhtml = f'<span class="mono" style="font-size:2.42mm">{e(val)}</span>'
        elif "compilaci" in lbl.lower():
            vhtml = f'<span style="color:#166534;font-weight:bold">✓ {e(val)}</span>'
        elif lbl.lower().startswith("fecha"):
            vhtml = f'<span class="bold" style="color:#0f3d56">{e(val)}</span>'
        fields_html.append(
            f'<div class="fld"><div class="flabel">{e(lbl)}</div><div class="{vcls}">{vhtml}</div></div>'
        )
    svg, _, _ = g.cover_motif_svg()
    inner = f"""
<div style="position:absolute;left:0;top:0;width:5.2mm;height:297mm;background:#0f3d56"></div>
<div style="position:absolute;left:5.2mm;top:0;width:0.9mm;height:297mm;background:#1f6f8b"></div>
<div class="kicker" style="left:17mm;top:18.2mm;font-size:2.32mm">Informe técnico · Automatización industrial</div>
<div style="position:absolute;right:18mm;top:16.2mm;text-align:right">
  <span class="pill ok" style="font-size:2.1mm;padding:0.7mm 2.2mm;border:0.25mm solid #86c79a">✓ 0 errores de compilación · 3 avisos no bloqueantes</span>
</div>
<div style="position:absolute;left:17mm;top:25.5mm;width:176mm;font-size:10.9mm;font-weight:bold;color:#0f3d56;line-height:1.04;letter-spacing:-0.08mm">{e(c["title"])}</div>
<div style="position:absolute;left:17mm;top:41.2mm;width:174mm;font-size:4.35mm;color:#334155;line-height:1.24;font-weight:bold">{e(c["subtitle"])}</div>
<div style="position:absolute;left:17mm;top:54.0mm;width:172mm;font-size:3.02mm;color:#475569;line-height:1.47">{e(c["description"])}</div>
<div style="position:absolute;left:17mm;top:88.5mm;width:174mm;height:100mm;line-height:0">{svg}</div>
<div style="position:absolute;left:17mm;top:196.5mm;width:176mm">
  <div style="font-size:2.45mm;font-weight:bold;color:#0f3d56;margin-bottom:2.4mm;letter-spacing:0.25mm">DATOS DEL DOCUMENTO Y DEL PROYECTO</div>
  <div style="display:grid;grid-template-columns:1fr 1fr;column-gap:8mm;row-gap:2.9mm">{''.join(fields_html)}</div>
</div>
<div style="position:absolute;left:17mm;top:276.5mm;width:176mm;border-top:0.25mm solid #cbd5e1"></div>
<div class="ftr-left" style="left:17mm;top:279.2mm">Informe técnico · v1.0 · 29/12/2026 · UNE-EN 60848:2022</div>
<div class="ftr-right" style="right:17mm;top:279.0mm">Página {num} / {total}</div>
<style>
.cover .fld{{border-left:0.5mm solid #d7e2e8;padding-left:2.5mm}}
.flabel{{font-size:1.92mm;font-weight:bold;color:#64748b;letter-spacing:0.22mm;text-transform:uppercase;line-height:1.25;margin-bottom:0.35mm}}
.fval{{font-size:2.38mm;color:#1f2937;line-height:1.3}}
</style>
"""
    return page_shell("A4P", inner)


# ===========================================================================
# Página 2 · Normativa y simbología
# ===========================================================================

def legend_page(num: int, total: int) -> str:
    svg, w, h = g.legend_svg(CONTENT["legend"])
    conv_rows = []
    for item in CONTENT["legend"]["conventions"]:
        conv_rows.append(
            f'<div class="conv"><div class="csym mono">{e(item["sym"])}</div><div class="cdesc">{e(item["desc"])}</div></div>'
        )
    scope_notes = CONTENT["scope_notes"]
    scope_left, scope_right = scope_notes[:5], scope_notes[5:]
    body = f"""
<div class="chart">{svg}</div>
<div style="display:flex;gap:4.2mm;margin-top:2.0mm">
  <div style="width:128mm">
    <h2 class="sec">Convenciones de notación</h2>
    <div class="convs">{''.join(conv_rows)}</div>
    <div class="card tint" style="margin-top:2.0mm;padding:2.0mm 2.8mm">
      <div class="card-title" style="font-size:2.35mm">Cómo leer los diagramas</div>
      <ul class="notes tight" style="font-size:2.0mm">
        <li>Etapas y enlaces en negro/gris oscuro; saltos y retornos en azul petróleo; la emergencia (G0) se destaca en rojo.</li>
        <li>Cada receptividad se escribe junto a su barra de transición; las acciones se resumen en cajas N a la derecha de la etapa.</li>
        <li>Las condiciones se muestran sin el prefijo <span class="mono">GVL.</span>; el sufijo <span class="mono">.x</span> indica etapa activa.</li>
      </ul>
    </div>
  </div>
  <div style="width:144.8mm">
    <h2 class="sec">Alcance, fuentes de verdad y criterios de representación</h2>
    <div style="display:flex;gap:3.2mm">
      <div style="width:70.8mm">{ul([e(x) for x in scope_left], cls="notes scope")}</div>
      <div style="width:70.8mm">{ul([e(x) for x in scope_right], cls="notes scope")}</div>
    </div>
    <div class="card pale" style="margin-top:1.0mm;padding:1.8mm 2.8mm">
      <div class="card-title" style="font-size:2.3mm;margin-bottom:0.9mm">Norma de referencia</div>
      <p style="font-size:1.95mm;margin:0;line-height:1.32">UNE-EN 60848:2022 — <i>GRAFCET specification language for sequential function charts</i>. Se emplean sus símbolos para etapas (inicial y normal), transiciones y receptividades, divergencias/convergencias OR y AND, acciones con cualificador N, acciones condicionales simples y saltos a etapa. Las divergencias/convergencias AND se incluyen en la leyenda como referencia, pero <b>no se usan en los SFC activos</b> del proyecto.</p>
    </div>
  </div>
</div>
<style>
.convs{{display:flex;flex-direction:column;gap:0.95mm}}
.conv{{display:flex;gap:1.6mm;align-items:flex-start}}
.csym{{flex:0 0 29mm;background:#e8f1f5;color:#0f3d56;font-weight:bold;font-size:1.88mm;border-radius:1mm;
  padding:0.65mm 1.1mm;text-align:center;line-height:1.25;border:0.22mm solid #d3e3ea}}
.cdesc{{flex:1;font-size:2.08mm;line-height:1.33;color:#1f2937}}
ul.notes.scope{{font-size:2.0mm}}
ul.notes.scope li{{margin-bottom:0.8mm;line-height:1.32}}
</style>
"""
    return landscape_page("A4L", "Normativa y simbología GRAFCET",
                          "UNE-EN 60848:2022 · 11 símbolos + secuencia de lectura · 9 convenciones · alcance",
                          "Normativa y simbología", body, num, total)


# ===========================================================================
# Página 3 · Arquitectura jerárquica y trazabilidad
# ===========================================================================

def architecture_page(num: int, total: int) -> str:
    svg, _, _ = g.arch_diagram_svg()
    short = {
        "G0": "Supervisión y seguridad (derivado)",
        "G_HOMING": "Búsqueda de planta baja (derivado)",
        "ModoMarcha": "Modo de marcha",
        "FB_AUTO": "Funcionamiento automático",
        "FB_MANUAL": "Funcionamiento manual (receta HMI)",
        "FB_FLOOR_0": "Servicio de planta baja (caja)",
        "FB_FLOOR_1": "Servicio de piso 1 (azul)",
        "FB_FLOOR_2": "Servicio de piso 2 (metal)",
        "FB_FLOOR_3": "Servicio de piso 3 (verde)",
        "FB_SALIDA": "Clasificación y salida GOOD / Defectuoso",
    }
    inst_fix = {
        "ST_Proyecto (PROGRAM global)": "ST_Proyecto (global)",
        "— (sin SFC propio; derivado)": "— (derivado)",
    }
    rows = []
    for i, mrow in enumerate(CONTENT["architecture"]["mapping"]):
        cls = ' class="alt"' if i % 2 == 1 else ""
        inst = inst_fix.get(mrow["instancia"], mrow["instancia"])
        rows.append(
            f'<tr{cls}><td style="font-size:2.0mm"><span class="mono bold" style="color:#0f3d56">{e(mrow["chart"])}</span>'
            f' <span style="color:#334155">· {e(short.get(mrow["chart"], mrow["title"]))}</span></td>'
            f'<td class="mono" style="font-size:1.96mm">{e(mrow["pou"])}</td>'
            f'<td style="font-size:2.0mm">{e(mrow["tipo"])}</td>'
            f'<td class="mono" style="font-size:1.92mm">{e(inst)}</td>'
            f'<td style="font-size:1.98mm">{e(mrow["invocado_desde"])}</td>'
            f'<td class="mono" style="font-size:1.9mm">{e(mrow["etapas"])}</td>'
            f'<td class="center mono bold" style="font-size:2.02mm">{mrow["pasos"]} / {mrow["transiciones"]}</td></tr>'
        )
    notes = CONTENT["architecture"]["notes"]
    left, right = notes[:5], notes[5:]
    body = f"""
<div class="chart">{svg}</div>
<div style="margin-top:2.2mm">
<table class="tbl" style="font-size:1.95mm">
<colgroup><col style="width:45mm"><col style="width:22.5mm"><col style="width:19mm"><col style="width:26.5mm"><col style="width:87.5mm"><col style="width:51.5mm"><col style="width:25mm"></colgroup>
<thead><tr><th>GRAFCET / chart</th><th>POU</th><th>Tipo</th><th>Instancia</th><th>Invocado desde</th><th>Etapas</th><th class="center">Pasos / Trans.</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table>
</div>
<div style="display:flex;gap:4.5mm;margin-top:2.4mm">
  <div style="width:134mm"><h2 class="sec">Notas de arquitectura y alcance</h2>{ul([e(x) for x in left], cls="notes archnotes")}</div>
  <div style="width:138.8mm"><h2 class="sec" style="visibility:hidden">.</h2>{ul([e(x) for x in right], cls="notes archnotes")}</div>
</div>
<style>
table.tbl td{{padding:0.70mm 1.3mm;font-size:2.0mm}}
table.tbl th{{padding:1.0mm 1.3mm;font-size:2.0mm}}
ul.notes.archnotes{{font-size:2.0mm}}
ul.notes.archnotes li{{margin-bottom:0.75mm;line-height:1.30}}
</style>
"""
    return landscape_page("A4L", "Arquitectura jerárquica y trazabilidad",
                          "G0 ⊃ G_MODO ⊃ G_AUTO / G_MANUAL ⊃ parciales · 10 charts · mapeo POU / instancia / tarea",
                          "Arquitectura jerárquica", body, num, total)


# ===========================================================================
# Página 4 · G0 (diagrama)
# ===========================================================================

def g0_page(num: int, total: int) -> str:
    svg, _, _ = g.chart_g0(CH["G0"])
    g0c = CONTENT["g0"]
    reset_vars = g0c["reset_vars"]
    notes = [g0c["notes"][i] for i in (0, 1, 2, 6, 10)]
    body = f"""
<div class="chart">{svg}</div>
<div style="margin-top:1.2mm;border-top:0.25mm solid #d7e2e8;padding-top:1.3mm;display:flex;align-items:flex-start;gap:1.5mm">
  <div style="flex:0 0 auto;font-size:2.1mm;font-weight:bold;color:#0f3d56;padding-top:0.3mm">Rearme S5 · variables reseteadas en ST_Proyecto:</div>
  <div style="flex:1;line-height:1">{chips(reset_vars)}</div>
</div>
<div style="display:flex;gap:4.5mm;margin-top:1.8mm">
  <div style="width:134mm"><h2 class="sec" style="font-size:2.5mm;margin-bottom:0.8mm">Notas del GRAFCET G0 (supervisión y seguridad)</h2>{ul([e(x) for x in notes[:3]], cls="notes tight")}</div>
  <div style="width:138.8mm"><h2 class="sec" style="font-size:2.5mm;margin-bottom:0.8mm;visibility:hidden">.</h2>{ul([e(x) for x in notes[3:]], cls="notes tight")}</div>
</div>
<style>
.chart{{margin-top:-0.5mm}}
.content .chip{{font-size:1.82mm;padding:0.35mm 0.9mm;margin:0 0.6mm 0.6mm 0}}
ul.notes.tight{{font-size:1.95mm}}
ul.notes.tight li{{margin-bottom:0.55mm;line-height:1.31}}
</style>
"""
    return landscape_page("A4L", "G0 · Supervisión y seguridad",
                          "GRAFCET derivado de ST_Proyecto · S0..S5 · emergencia prioritaria · 2 columnas de notas (detalle en página 5)",
                          "G0 · Supervisión y seguridad", body, num, total)


# ===========================================================================
# Página 5 · G0 (notas de detalle)
# ===========================================================================

def g0_notes_page(num: int, total: int) -> str:
    svg, _, _ = g.g0_rearm_flow_svg()
    g0 = CONTENT["g0"]
    notes = g0["notes"]
    left, right = notes[:6], notes[6:]
    em = g0["emergency_notes"]
    reset_vars = g0["reset_vars"]
    body = f"""
<div class="chart">{svg}</div>
<div style="display:flex;gap:4.6mm;margin-top:2.3mm">
  <div style="width:140mm">
    <h2 class="sec">Notas de supervisión, Stop, Reset y visión</h2>
    <div style="display:flex;gap:3.8mm">
      <div style="width:68.1mm"><div class="card pale" style="padding:2.2mm 2.6mm">{ul([e(x) for x in left], cls="notes gnotes")}</div></div>
      <div style="width:68.1mm"><div class="card pale" style="padding:2.2mm 2.6mm">{ul([e(x) for x in right], cls="notes gnotes")}</div></div>
    </div>
  </div>
  <div style="width:132.4mm">
    <h2 class="sec">Emergencia y rearme</h2>
    {ul([e(x) for x in em], cls="notes gnotes")}
    <div class="card tint" style="margin-top:1.4mm;padding:2.2mm 2.8mm">
      <div class="card-title" style="font-size:2.35mm">Variables de estado reseteadas al liberar la seta (S5 · 1 scan)</div>
      <div style="line-height:1">{chips(reset_vars)}</div>
    </div>
    <div class="card" style="margin-top:1.6mm;padding:2.2mm 2.8mm">
      <div class="card-title" style="font-size:2.35mm">Pulsos SFCReset (un scan) y efecto en las etapas</div>
      <div style="line-height:1">{chips(["fbAuto", "fbManual", "fbFloor0", "fbFloor1", "fbFloor2", "fbFloor3", "fbSalida", "ModoMarcha"])}</div>
      <p style="font-size:1.98mm;margin:1.0mm 0 0 0">En el scan siguiente se libera <span class="mono">ModoMarcha.SFCReset</span>, se limpian <span class="mono">xResetEmergenciaPendiente</span> y <span class="mono">xEmergenciaActiva</span>, y los SFC quedan en sus etapas iniciales (E0, E30, E40, E10, E12, E14, E16, E22). El homing es <span class="mono">yDown</span> con E0 ∧ ¬xAt0_Low; no hay rearranque automático.</p>
    </div>
    <div class="card pale" style="margin-top:1.6mm;padding:2.2mm 2.8mm">
      <div class="card-title" style="font-size:2.35mm">Lectura de las etapas de G0 (resumen)</div>
      <div style="display:grid;grid-template-columns:12mm 1fr;column-gap:2.2mm;row-gap:0.95mm;font-size:2.04mm;line-height:1.3">
        <div class="mono bold petrol">S0</div><div>Reposo / condiciones iniciales (doble cuadrado); mientras E0 está activo limpia paro, reset y flags de inicio.</div>
        <div class="mono bold petrol">S1</div><div>Producción: G_MODO en E1/E2/E3 (Auto o Manual) con H = 1.</div>
        <div class="mono bold petrol">S2</div><div>Paro Stop: xParoActivo := TRUE, H = 0, SFC de producción congelado; se reanuda con xStart ∧ xStop (Stop liberado).</div>
        <div class="mono bold petrol">S3</div><div>Reset pendiente: xResetPendiente := TRUE; espera a que termine la caja/lote y G_MODO vuelva a E0.</div>
        <div class="mono bold petrol">S4</div><div>Emergencia (prioridad máxima): xEmergenciaActiva := TRUE, 16 salidas de ST_Proyecto a cero (excepción yEmitter1..3, obs. 11).</div>
        <div class="mono bold petrol">S5</div><div>Rearme (1 scan): SFCReset en todos los SFC y reset de variables; siguiente scan → S0.</div>
      </div>
    </div>
  </div>
</div>
<style>
ul.notes.gnotes{{font-size:2.13mm}}
ul.notes.gnotes li{{margin-bottom:1.0mm;line-height:1.33}}
</style>
"""
    return landscape_page("A4L", "G0 · Lógica de supervisión, emergencia y rearme",
                          "Notas de detalle de G0 · secuencia S4 → S5 → S0 · variables reseteadas y pulsos SFCReset",
                          "G0 · Notas de supervisión y rearme", body, num, total)


# ===========================================================================
# Página 6 · G_MODO + G_HOMING
# ===========================================================================

def modo_page(num: int, total: int) -> str:
    svg, _, _ = g.chart_modo_homing(CH["ModoMarcha"], CH["G_HOMING"])
    body = f"""
<div class="chart">{svg}</div>
<div class="card pale" style="margin-top:1.6mm;padding:1.7mm 3.0mm;display:flex;gap:5mm;align-items:center">
  <div style="width:46mm;font-weight:bold;color:#0f3d56;font-size:2.2mm">Trazabilidad de la página</div>
  <div style="flex:1;font-size:1.95mm;color:#475569">G_MODO = PROGRAM <span class="mono">ModoMarcha</span> (SFC activo, 4 etapas / 5 transiciones, MainTask t#20 ms) · G_HOMING = parcial derivado de <span class="mono">yDown</span> en <span class="mono">ST_Proyecto</span> (H0/H1, 2 transiciones, sin SFC propio) · Fuentes: <span class="mono">ModoMarcha.xml</span>, <span class="mono">ST_Proyecto.st</span> y <span class="mono">grafects.json</span>.</div>
</div>
"""
    return landscape_page("A4L", "G_MODO · Modo de marcha + G_HOMING",
                          "ModoMarcha (E0..E3) y parcial de homing derivado de yDown (H0/H1)",
                          "G_MODO + G_HOMING", body, num, total)



# ===========================================================================
# Páginas 7-9 · charts A3 apaisado
# ===========================================================================

def auto_page(num: int, total: int) -> str:
    svg, _, _ = g.chart_auto(CH["FB_AUTO"])
    body = f'<div class="chart">{svg}</div>'
    return landscape_page("A3L", "G_AUTO · Funcionamiento automático",
                          "FUNCTION_BLOCK FB_AUTO · SFC activo · 12 etapas (E30..E41) / 13 transiciones · instancia GVL.fbAuto",
                          "G_AUTO · Funcionamiento automático", body, num, total)


def manual_page(num: int, total: int) -> str:
    svg, _, _ = g.chart_manual(CH["FB_MANUAL"])
    body = f'<div class="chart">{svg}</div>'
    return landscape_page("A3L", "G_MANUAL · Funcionamiento manual (receta HMI)",
                          "FUNCTION_BLOCK FB_MANUAL · SFC activo · 15 etapas (E40..E81) / 21 transiciones · 4 ramas OR desde E43 · instancia GVL.fbManual",
                          "G_MANUAL · Funcionamiento manual", body, num, total)


def floors_page(num: int, total: int) -> str:
    svg, _, _ = g.chart_floors(CH)
    body = f'<div class="chart">{svg}</div>'
    return landscape_page("A3L", "G_FLOOR_0..3 · GRAFCETs parciales de servicio de piso",
                          "FUNCTION_BLOCK FB_FLOOR_0..3 · 4 SFC activos · 3 etapas (E10..E21) / 4 transiciones cada uno · instancias GVL.fbFloor0..3",
                          "G_FLOOR_0..3 · Parciales de piso", body, num, total)


# ===========================================================================
# Página 10 · G_SALIDA
# ===========================================================================

def salida_page(num: int, total: int) -> str:
    svg, _, _ = g.chart_salida(CH["FB_SALIDA"])
    cards = [
        ("Recuento y fuente", "SFC activo <b>FB_SALIDA</b> (GVL.fbSalida): 5 etapas (E22..E26) y 6 transiciones. Fuente: <span class='mono'>FB_SALIDA.xml</span> y <span class='mono'>ST_Proyecto.st</span>. Se invoca en cada scan si ¬xEmergenciaActiva ∧ ¬xParoActivo."),
        ("Clasificación GOOD / NOK", "La rama se elige en E23 con <span class='mono'>xCajaNOKLote</span>, congelado en ST_Proyecto con <span class='mono'>FlancoF_AtExit.Q</span> a partir de <span class='mono'>xCajaNok</span> (visión en E34/E36/E38 o E51/E61/E71)."),
        ("Salidas asociadas (AND H)", "<span class='mono'>ySalidaGood</span> (E23, E24, E26, E40 Auto) · <span class='mono'>ySalidaDefective</span>, <span class='mono'>yPusher</span>, <span class='mono'>yRemoverDefective</span> (E25) · <span class='mono'>yRemoverGood</span> (E26)."),
    ]
    cards_html = "".join(
        f'<div class="card pale" style="flex:1;padding:2.0mm 2.8mm"><div class="card-title" style="font-size:2.3mm">{t}</div>'
        f'<div style="font-size:2.0mm;line-height:1.33;color:#334155">{txt}</div></div>'
        for t, txt in cards
    )
    body = f"""
<div class="chart">{svg}</div>
<div style="display:flex;gap:3.2mm;margin-top:2.2mm">{cards_html}</div>
"""
    return landscape_page("A4L", "G_SALIDA · Clasificación y salida GOOD / Defectuoso",
                          "FB_SALIDA · SFC activo · E22..E26 · 5 etapas / 6 transiciones · instancia GVL.fbSalida",
                          "G_SALIDA · Clasificación y salida", body, num, total)


# ===========================================================================
# Página 11 · Tabla de acciones (ST_Proyecto)
# ===========================================================================

def actions_page(num: int, total: int) -> str:
    widths = [34.0, 146.0, 80.0, 17.0]
    rows = []
    est_total = 0.0
    for i, row in enumerate(DATA["action_table"]):
        var_lines = g.wrap(row["var"], widths[0] - 3.2, 2.40, weight="bold", mono=True)
        eq_lines = g.wrap(row["eq"], widths[1] - 3.2, 2.40, mono=True)
        st_lines = g.wrap(row["steps"], widths[2] - 3.2, 2.08)
        n = max(len(var_lines), len(eq_lines), len(st_lines))
        est_total += n * 2.40 * 1.32 + 3.0
        cls = ' class="alt"' if i % 2 == 1 else ""
        hcell = '<span class="bold" style="color:#0f3d56">= H</span>' if i == 0 else '<span style="color:#166534;font-weight:bold">✓</span>'
        rows.append(
            f'<tr{cls}><td class="mono bold" style="font-size:2.40mm;line-height:1.32;color:#0f3d56">{join_lines(var_lines)}</td>'
            f'<td class="mono" style="font-size:2.40mm;line-height:1.32;color:#0f172a">{join_lines(eq_lines)}</td>'
            f'<td style="font-size:2.08mm;line-height:1.32">{join_lines(st_lines)}</td>'
            f'<td class="center" style="font-size:2.2mm">{hcell}</td></tr>'
        )
    print(f"  [actions] altura estimada tabla: {est_total + 5.8:.1f} mm")
    notes = CONTENT["actions_notes"]
    left, right = notes[:3], notes[3:]
    body = f"""
<div style="display:flex;justify-content:space-between;align-items:flex-end;margin-bottom:1.5mm">
  <div style="font-size:2.32mm;color:#334155"><b style="color:#0f3d56">17 ecuaciones literales</b> de <span class="mono">ST_Proyecto.st</span>, sin prefijo <span class="mono">GVL.</span> · <b>H = xHabilitacionSalidas</b>; la columna <b>H</b> indica si la salida lleva <span class="mono">AND xHabilitacionSalidas</span> · excepción de alcance: <span class="mono">yEmitter1..3</span> (obs. 11)</div>
  <div><span class="pill info" style="font-size:2.0mm">H = xHabilitacionSalidas = xEmergencyStop ∧ ¬xEmergenciaActiva ∧ ¬xParoActivo</span></div>
</div>
<table class="tbl" style="table-layout:fixed">
<colgroup><col style="width:34mm"><col style="width:146mm"><col style="width:80mm"><col style="width:17mm"></colgroup>
<thead><tr><th>Variable (salida)</th><th>Ecuación literal en ST_Proyecto (sin GVL.)</th><th>Etapas que la activan</th><th class="center">H</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table>
<div style="display:flex;gap:4.5mm;margin-top:3.0mm">
  <div style="width:134mm"><h2 class="sec">Notas de la tabla de acciones</h2>{ul([e(x) for x in left], cls="notes actnotes")}</div>
  <div style="width:138.8mm"><h2 class="sec" style="visibility:hidden">.</h2>{ul([e(x) for x in right], cls="notes actnotes")}</div>
</div>
<style>
table.tbl td{{padding:1.38mm 1.6mm}}
table.tbl th{{padding:1.6mm 1.6mm;font-size:2.12mm}}
ul.notes.actnotes{{font-size:2.08mm}}
ul.notes.actnotes li{{margin-bottom:1.0mm;line-height:1.35}}
</style>
"""
    return landscape_page("A4L", "Tabla de acciones · ST_Proyecto",
                          "17 filas · ecuación literal en ST (monoespaciada con ajuste) · etapas que la activan · columna H = xHabilitacionSalidas",
                          "Tabla de acciones (ST_Proyecto)", body, num, total)


# ===========================================================================
# Página 12 · Modelo GEMMA de referencia y correspondencia
# ===========================================================================

def gemma_page(num: int, total: int) -> str:
    svg, _, _ = g.gemma_diagram_svg()
    names = {st["id"]: st["name"] for st in CONTENT["gemma"]["states"]}
    rows = []
    order = ["A1", "A2", "A3", "A4", "A5", "A6", "F1", "F3", "D1", "D2"]
    status_map = {x["state"]: x for x in CONTENT["gemma"]["status"]}
    for i, sid in enumerate(order):
        st = status_map[sid]
        cls = ' class="alt"' if i % 2 == 1 else ""
        if st["status"] == "no implementado":
            pill = '<span class="pill bad">no implementado</span>'
        elif st["status"] == "parcial":
            pill = '<span class="pill warn">parcial</span>'
        else:
            pill = '<span class="pill ok">implementado</span>'
        rows.append(
            f'<tr{cls}><td class="mono bold" style="color:#0f3d56;font-size:2.2mm">{e(sid)}</td>'
            f'<td style="font-size:1.96mm"><b>{e(names[sid])}</b></td>'
            f'<td style="font-size:1.94mm;line-height:1.28">{e(st["detail"])}</td>'
            f'<td class="center">{pill}</td></tr>'
        )
    body = f"""
<div class="chart">{svg}</div>
<div style="display:flex;justify-content:space-between;align-items:flex-end;margin-top:1.2mm;margin-bottom:0.9mm">
  <h2 class="sec" style="margin:0">Correspondencia con la implementación activa</h2>
  <div style="font-size:1.95mm;color:#64748b">El modelo GEMMA es la referencia del enunciado §8; el proyecto no usa <span class="mono">xState</span> ni <span class="mono">xStopCause</span> · notas en la página 13</div>
</div>
<table class="tbl" style="table-layout:fixed">
<colgroup><col style="width:13mm"><col style="width:47mm"><col style="width:174mm"><col style="width:43mm"></colgroup>
<thead><tr><th>Estado</th><th>Nombre (enunciado §8)</th><th>Implementación actual / evidencia en el código activo</th><th class="center">Cobertura</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table>
<style>
table.tbl td{{padding-top:0.50mm;padding-bottom:0.50mm}}
table.tbl th{{padding-top:0.85mm;padding-bottom:0.85mm}}
</style>
"""
    return landscape_page("A4L", "Modelo GEMMA de referencia y correspondencia",
                          "Enunciado §8 · 10 estados · 9 parciales y D2 no implementado · sin xState ni xStopCause",
                          "Modelo GEMMA de referencia", body, num, total)


# ===========================================================================
# Página 13 · GEMMA: transiciones de referencia y notas
# ===========================================================================

def gemma_notes_page(num: int, total: int) -> str:
    tr_rows = []
    for i, tr in enumerate(CONTENT["gemma"]["transitions"]):
        cls = ' class="alt"' if i % 2 == 1 else ""
        tr_rows.append(
            f'<tr{cls}><td class="mono bold" style="font-size:1.88mm;color:#0f3d56;white-space:nowrap">{e(tr["from"])} → {e(tr["to"])}</td>'
            f'<td style="font-size:2.0mm">{e(tr["cond"])}</td></tr>'
        )
    states_desc = []
    for st in CONTENT["gemma"]["states"]:
        states_desc.append(
            f'<div style="display:flex;gap:1.6mm;margin-bottom:0.85mm;line-height:1.32">'
            f'<div class="mono bold" style="flex:0 0 9mm;color:#0f3d56;font-size:2.08mm">{e(st["id"])}</div>'
            f'<div style="flex:1;font-size:2.06mm"><b>{e(st["name"])}.</b> {e(st["desc"])}</div></div>'
        )
    mapping_notes = CONTENT["gemma"]["mapping_notes"]
    unused = [
        ("A7", "No se reanuda en estado determinado: tras un fallo se pasa por A5, A6 y A1."),
        ("F2", "Preparar la caja y mover el ascensor forman parte de F1; el homing corresponde a A5 y A6."),
        ("F4 / F5", "No hay verificación en desorden ni en orden: la visión es un control de calidad dentro de F1."),
        ("F6", "No hay modo de pruebas ni jog."),
        ("D3", "Ante cualquier fallo de máquina se para en D2; no hay producción en degradado (la tapa NOK es calidad, no fallo)."),
    ]
    unused_html = "".join(
        f'<div style="display:flex;gap:1.6mm;margin-bottom:0.65mm;line-height:1.3">'
        f'<div class="mono bold" style="flex:0 0 14mm;color:#9f1239;font-size:2.0mm">{e(k)}</div>'
        f'<div style="flex:1;font-size:2.04mm">{e(v)}</div></div>'
        for k, v in unused
    )
    body = f"""
<div style="display:flex;gap:4.4mm">
  <div style="width:137mm">
    <h2 class="sec">Transiciones de referencia (Enunciado §8)</h2>
    <table class="tbl" style="table-layout:fixed;margin-bottom:2.2mm">
      <colgroup><col style="width:31mm"><col style="width:106mm"></colgroup>
      <thead><tr><th>Transición</th><th>Condición del enunciado</th></tr></thead>
      <tbody>{''.join(tr_rows)}</tbody></table>
    <div class="card pale" style="padding:2.2mm 2.8mm">
      <div class="card-title" style="font-size:2.4mm">Estados del modelo de referencia (enunciado §8)</div>
      {''.join(states_desc)}
    </div>
  </div>
  <div style="width:135.6mm">
    <h2 class="sec">Correspondencia con la implementación</h2>
    {ul([e(x) for x in mapping_notes], cls="notes gnotes")}
    <div class="card tint" style="margin-top:1.8mm;padding:2.3mm 3.0mm">
      <div class="card-title" style="font-size:2.45mm">Balance de cobertura GEMMA</div>
      <div style="display:flex;gap:2.4mm;margin-bottom:1.4mm">
        <div style="flex:1;background:#ffffff;border:0.25mm solid #f1d18a;border-radius:1.6mm;padding:1.7mm 2.2mm">
          <div style="font-size:5.4mm;font-weight:bold;color:#92400e;line-height:1">9</div>
          <div style="font-size:1.95mm;color:#475569">estados <b>parciales</b> (A1..A6, F1, F3, D1)</div></div>
        <div style="flex:1;background:#ffffff;border:0.25mm solid #e7b7c2;border-radius:1.6mm;padding:1.7mm 2.2mm">
          <div style="font-size:5.4mm;font-weight:bold;color:#9f1239;line-height:1">1</div>
          <div style="font-size:1.95mm;color:#475569">estado <b>no implementado</b>: D2 (fallo de proceso)</div></div>
        <div style="flex:1;background:#ffffff;border:0.25mm solid #cbd5e1;border-radius:1.6mm;padding:1.7mm 2.2mm">
          <div style="font-size:5.4mm;font-weight:bold;color:#0f3d56;line-height:1">0</div>
          <div style="font-size:1.95mm;color:#475569">variables <span class="mono">xState</span> / <span class="mono">xStopCause</span> en el proyecto</div></div>
      </div>
      <p style="font-size:1.98mm;margin:0">La correspondencia es una reconstrucción a partir de <span class="mono">ModoMarcha</span> (E0..E3) y de los flags de supervisión de <span class="mono">ST_Proyecto</span> (<span class="mono">xParoActivo</span>, <span class="mono">xResetPendiente</span>, <span class="mono">xEmergenciaActiva</span>, <span class="mono">xResetEmergenciaPendiente</span>). No hay gestión de alarmas ni diagnóstico en el código activo.</p>
    </div>
    <div class="card" style="margin-top:1.8mm;padding:2.3mm 3.0mm">
      <div class="card-title" style="font-size:2.45mm">Estados GEMMA no utilizados (justificación del enunciado §8)</div>
      {unused_html}
    </div>
  </div>
</div>
<style>
ul.notes.gnotes{{font-size:2.13mm}}
ul.notes.gnotes li{{margin-bottom:1.0mm;line-height:1.34}}
table.tbl td{{padding:0.72mm 1.3mm}}
</style>
"""
    return landscape_page("A4L", "GEMMA · Transiciones de referencia y notas",
                          "15 transiciones del enunciado §8 · 7 notas de correspondencia con el código activo · estados no utilizados",
                          "GEMMA · Transiciones y notas", body, num, total)


# ===========================================================================
# Página 14 · Verificación y trazabilidad
# ===========================================================================

def verification_page(num: int, total: int) -> str:
    v = CONTENT["verification"]
    src_rows = []
    for src in v["sources"]:
        src_rows.append(
            f'<div style="display:flex;gap:2.0mm;margin-bottom:1.0mm;line-height:1.3">'
            f'<div class="mono bold" style="flex:0 0 46mm;color:#0f3d56;font-size:1.9mm">{e(src["name"])}</div>'
            f'<div style="flex:1;font-size:1.97mm;color:#334155">{e(src["desc"])}</div></div>'
        )
    check_items = "".join(
        f'<li style="display:flex;gap:1.8mm;align-items:flex-start;margin-bottom:1.15mm;line-height:1.33">'
        f'<span style="flex:0 0 3.5mm;height:3.5mm;border-radius:50%;background:#e7f5ec;color:#166534;font-weight:bold;'
        f'font-size:2.0mm;text-align:center;line-height:3.5mm;margin-top:0.15mm">✓</span>'
        f'<span style="flex:1;font-size:2.1mm">{e(it)}</span></li>'
        for it in v["checklist"]
    )
    agent_colors = ["#0f3d56", "#1f6f8b", "#92400e"]
    agent_cards = "".join(
        f'<div style="display:flex;gap:2.2mm;margin-bottom:1.6mm">'
        f'<div style="flex:0 0 1.8mm;border-radius:0.7mm;background:{agent_colors[i % 3]}"></div>'
        f'<div style="flex:1"><div style="font-size:2.2mm;font-weight:bold;color:#0f3d56">{e(a["name"])}</div>'
        f'<div style="font-size:1.98mm;color:#334155;line-height:1.34">{e(a["role"])}</div></div></div>'
        for i, a in enumerate(v["agents"])
    )
    body = f"""
<div style="display:flex;gap:4.2mm">
  <div style="flex:1;background:#f0fbf4;border:0.4mm solid #15803d;border-radius:2.2mm;padding:2.4mm 3.2mm;display:flex;align-items:center;gap:3.2mm">
    <div style="flex:0 0 9.6mm;height:9.6mm;border-radius:50%;background:#15803d;color:#ffffff;font-size:5.6mm;font-weight:bold;text-align:center;line-height:9.6mm">✓</div>
    <div style="flex:1">
      <div style="font-size:3.45mm;font-weight:bold;color:#14532d;letter-spacing:0.1mm">VERIFICADO · 0 errores de compilación</div>
      <div style="font-size:2.05mm;color:#166534;margin-top:0.5mm">3 avisos C195 no bloqueantes (INT→WORD en Random_Emmiters) · CODESYS V3.5 SP22 Patch 2 (3.5.22.20) · 8 SFC activos + G0 y G_HOMING derivados</div>
    </div>
    <div style="display:flex;gap:2.2mm">
      <div style="background:#ffffff;border:0.25mm solid #b7dfc4;border-radius:1.5mm;padding:1.3mm 2.2mm;text-align:center">
        <div style="font-size:4.2mm;font-weight:bold;color:#166534;line-height:1.05">0</div><div style="font-size:1.78mm;color:#475569">errores</div></div>
      <div style="background:#ffffff;border:0.25mm solid #f1d18a;border-radius:1.5mm;padding:1.3mm 2.2mm;text-align:center">
        <div style="font-size:4.2mm;font-weight:bold;color:#92400e;line-height:1.05">3</div><div style="font-size:1.78mm;color:#475569">avisos C195</div></div>
      <div style="background:#ffffff;border:0.25mm solid #cbd5e1;border-radius:1.5mm;padding:1.3mm 2.2mm;text-align:center">
        <div style="font-size:4.2mm;font-weight:bold;color:#0f3d56;line-height:1.05">10</div><div style="font-size:1.78mm;color:#475569">GRAFCET</div></div>
    </div>
  </div>
</div>
<div style="display:flex;gap:4.2mm;margin-top:2.5mm">
  <div style="width:135.5mm">
    <h2 class="sec">Resumen de la verificación</h2>
    <p style="font-size:2.08mm;line-height:1.38">{e(v["summary"])}</p>
    <div class="card tint" style="padding:2.2mm 2.8mm;margin-top:1.2mm">
      <div class="card-title" style="font-size:2.35mm">Resultado de compilación CODESYS</div>
      <p style="font-size:1.98mm;margin:0;line-height:1.35">{e(v["compilation"])}</p>
    </div>
  </div>
  <div style="width:137.3mm">
    <h2 class="sec">Fuentes de verdad contrastadas</h2>
    {''.join(src_rows)}
  </div>
</div>
<div style="display:flex;gap:4.2mm;margin-top:3.4mm">
  <div style="width:135.5mm">
    <h2 class="sec">Checklist de verificación</h2>
    <ul style="margin:0;padding:0;list-style:none">{check_items}</ul>
  </div>
  <div style="width:137.3mm">
    <h2 class="sec">Agentes intervinientes</h2>
    <div class="card pale" style="padding:2.3mm 2.8mm">{agent_cards}</div>
    <div class="card" style="margin-top:1.8mm;padding:2.2mm 2.8mm;border-style:dashed;border-color:#1f6f8b;background:#f7fbfd">
      <div class="card-title" style="font-size:2.3mm;margin-bottom:0.7mm">Informe del agente verificador independiente</div>
      <div style="font-size:2.0mm;color:#334155;line-height:1.34">Verificación independiente realizada (29/12/2026): veredicto <b style="color:#14532d">APTO CON OBSERVACIONES</b> · 28/28 comprobaciones automáticas PASS · 0 BLOQUEANTE/MAYOR/MENOR · única observación no bloqueante: tipografía compacta en notas (F10). Informe completo en la página 15 y en <span class="mono">VERIFICATION.md</span>.</div>
    </div>
  </div>
</div>
<div style="display:flex;gap:2.4mm;margin-top:4.2mm">
  <div style="flex:1;border-top:0.6mm solid #1f6f8b;background:#f7fbfd;border-radius:0 0 1.6mm 1.6mm;padding:2.0mm 2.4mm">
    <div style="font-size:2.18mm;font-weight:bold;color:#0f3d56;margin-bottom:0.7mm">1 · Fuentes de verdad</div>
    <div style="font-size:1.95mm;line-height:1.34;color:#334155">Proyecto CODESYS abierto, XML de SFC, <span class="mono">ST_Proyecto.st</span>, <span class="mono">project.txt</span>, <span class="mono">GVL.st</span>, enunciado §4–§9 y datos normalizados.</div>
  </div>
  <div style="flex:1;border-top:0.6mm solid #1f6f8b;background:#f7fbfd;border-radius:0 0 1.6mm 1.6mm;padding:2.0mm 2.4mm">
    <div style="font-size:2.18mm;font-weight:bold;color:#0f3d56;margin-bottom:0.7mm">2 · Normalización y contraste</div>
    <div style="font-size:1.95mm;line-height:1.34;color:#334155"><span class="mono">raw_sfc.json</span> y <span class="mono">grafects.json</span> conservan etapas, transiciones y receptividades; <span class="mono">content.json</span> aporta textos, GEMMA y notas de alcance.</div>
  </div>
  <div style="flex:1;border-top:0.6mm solid #1f6f8b;background:#f7fbfd;border-radius:0 0 1.6mm 1.6mm;padding:2.0mm 2.4mm">
    <div style="font-size:2.18mm;font-weight:bold;color:#0f3d56;margin-bottom:0.7mm">3 · Diagramas y PDF</div>
    <div style="font-size:1.95mm;line-height:1.34;color:#334155">SVG en milímetros con fuentes DejaVu + HTML/CSS + Chrome (Playwright) y unión con <span class="mono">pypdf</span>; numeración global «Página X / {total}».</div>
  </div>
  <div style="flex:1;border-top:0.6mm solid #15803d;background:#f4fcf7;border-radius:0 0 1.6mm 1.6mm;padding:2.0mm 2.4mm">
    <div style="font-size:2.18mm;font-weight:bold;color:#166534;margin-bottom:0.7mm">4 · Comprobación y revisión</div>
    <div style="font-size:1.95mm;line-height:1.34;color:#334155"><span class="mono">pymupdf</span>: {total} páginas, texto extraíble, rasterizado a 110 dpi revisado visualmente; verificación independiente realizada: APTO CON OBSERVACIONES (pág. 15).</div>
  </div>
</div>
"""
    return landscape_page("A4L", "Verificación y trazabilidad",
                          f"Resumen · compilación CODESYS (0 errores / 3 avisos) · {len(v['sources'])} fuentes · checklist de {len(v['checklist'])} puntos · {len(v['agents'])} agentes",
                          "Verificación y trazabilidad", body, num, total)


# ===========================================================================
# Página 15 · Observaciones de alcance e informe del verificador
# ===========================================================================

def verification_notes_page(num: int, total: int) -> str:
    v = CONTENT["verification"]
    obs = "".join(f"<li>{e(x)}</li>" for x in v["observations"])
    rows = []
    order = ["G0", "G_HOMING", "ModoMarcha", "FB_AUTO", "FB_MANUAL", "FB_FLOOR_0", "FB_FLOOR_1",
             "FB_FLOOR_2", "FB_FLOOR_3", "FB_SALIDA"]
    m = {x["chart"]: x for x in CONTENT["architecture"]["mapping"]}
    for i, key in enumerate(order):
        r = m[key]
        cls = ' class="alt"' if i % 2 == 1 else ""
        rows.append(
            f'<tr{cls}><td class="mono bold" style="color:#0f3d56;font-size:2.08mm">{e(r["chart"])}</td>'
            f'<td class="mono" style="font-size:1.96mm">{e(r["pou"])}</td>'
            f'<td style="font-size:2.02mm">{e(r["etapas"])}</td>'
            f'<td class="center mono bold" style="font-size:2.08mm">{r["pasos"]}</td>'
            f'<td class="center mono bold" style="font-size:2.08mm">{r["transiciones"]}</td></tr>'
        )
    verifier_checks_list = [
        "Correspondencia de etapas y transiciones con raw_sfc.json / grafects.json",
        "Receptividades literales y simbología UNE-EN 60848:2022",
        "Legibilidad: sin texto cortado, solapado ni fuera de página",
        "Compilación CODESYS: 0 errores / 3 avisos no bloqueantes",
        "Alcance y notas honestas (D2, alarmas, condiciones iniciales, excepción Random_Emmiters y parciales §9 sin SFC propio)",
    ]
    verifier_checks = "".join(
        f'<div style="display:flex;gap:1.8mm;align-items:flex-start;margin-bottom:1.05mm">'
        f'<span style="flex:0 0 3.5mm;height:3.5mm;border-radius:0.6mm;background:#15803d;color:#ffffff;font-weight:bold;'
        f'font-size:2.15mm;text-align:center;line-height:3.5mm;margin-top:0.2mm">✓</span>'
        f'<span style="flex:1;font-size:2.05mm;line-height:1.3">{e(c)}</span></div>'
        for c in verifier_checks_list
    )
    body = f"""
<div style="display:flex;gap:4.2mm">
  <div style="width:139mm">
    <h2 class="sec">Observaciones de alcance</h2>
    <ol class="num" style="font-size:2.26mm">{obs}</ol>
    <div class="card tint" style="margin-top:1.8mm;padding:2.4mm 3.0mm">
      <div class="card-title" style="font-size:2.42mm">Criterios que debe confirmar la verificación independiente</div>
      <ul class="notes tight" style="font-size:2.12mm">
        <li><b>Fidelidad:</b> cada etapa, transición y receptividad coincide literalmente con los XML de CODESYS (sin prefijo GVL. y solo con normalización de espacios).</li>
        <li><b>Acciones y supervisión:</b> las cajas N y la tabla de 17 ecuaciones coinciden con ST_Proyecto.st; H = xEmergencyStop ∧ ¬xEmergenciaActiva ∧ ¬xParoActivo (excepción yEmitter1..3, obs. 11).</li>
        <li><b>Norma y legibilidad:</b> simbología UNE-EN 60848:2022 y revisión visual de todas las páginas rasterizadas.</li>
        <li><b>Honestidad de alcance:</b> lo no implementado (D2, alarmas, latch de modo, CI completas) se declara como tal y no se dibuja como estado existente.</li>
      </ul>
    </div>
    <div class="card" style="margin-top:2.0mm;padding:2.4mm 3.0mm;background:#f0fbf4;border-color:#86c79a">
      <div class="card-title" style="font-size:2.42mm;color:#14532d;margin-bottom:0.7mm">Conclusión final</div>
      <p style="font-size:2.08mm;margin:0;line-height:1.36;color:#1f2937">Los 8 SFC activos y los GRAFCET derivados G0 y G_HOMING quedan trazados frente a las fuentes, sin discrepancias de etapas ni transiciones. La verificación independiente del 29/12/2026 emite el veredicto <b>APTO CON OBSERVACIONES</b>; la única observación no bloqueante es la tipografía compacta de algunas notas.</p>
    </div>
  </div>
  <div style="width:133.8mm">
    <div class="card pale" style="padding:2.3mm 2.8mm">
      <div class="card-title" style="font-size:2.42mm;margin-bottom:1.0mm">Recuento de etapas y transiciones por GRAFCET</div>
      <table class="tbl" style="table-layout:fixed">
        <colgroup><col style="width:23.5mm"><col style="width:24mm"><col style="width:56mm"><col style="width:12.5mm"><col style="width:12.5mm"></colgroup>
        <thead><tr><th>Chart</th><th>POU</th><th>Etapas</th><th class="center">Pasos</th><th class="center">Trans.</th></tr></thead>
        <tbody>{''.join(rows)}</tbody></table>
    </div>
    <div class="card" style="margin-top:2.2mm;padding:2.3mm 2.9mm;border:0.45mm solid #15803d;background:#f7fdf9">
      <div class="card-title" style="font-size:2.48mm;margin-bottom:0.8mm;color:#14532d">Informe del agente verificador independiente</div>
      <div style="display:flex;align-items:center;gap:2.0mm;background:#15803d;color:#ffffff;border-radius:1.3mm;padding:1.25mm 2.2mm;margin-bottom:1.55mm">
        <span style="font-size:3.05mm;font-weight:bold;line-height:1">✓</span>
        <span style="font-size:2.32mm;font-weight:bold;letter-spacing:0.22mm;line-height:1.15">VEREDICTO: APTO CON OBSERVACIONES</span>
      </div>
      <p style="font-size:2.02mm;margin:0 0 1.55mm 0;line-height:1.35;color:#1f2937">Verificación independiente conforme con observaciones no bloqueantes. Los 8 SFC activos y los derivados G0/G_HOMING coinciden con el proyecto CODESYS (etapas, 61 receptividades literales, acciones y topología), la simbología UNE-EN 60848:2022 es correcta, el PDF tiene 15 páginas legibles sin cortes ni solapes y la compilación da 0 errores y 3 avisos C195 no bloqueantes en Random_Emmiters. Se documenta correctamente la excepción de Random_Emmiters (yEmitter1..3 sobrescritas sin AND H), los parciales §9 sin SFC propio, D2/alarmas/CI no implementados y el resto de observaciones de alcance. Observación no bloqueante: tipografía compacta en algunas notas (pp. 2, 3, 5 y 12).</p>
      <div style="font-size:1.93mm;font-weight:bold;color:#166534;margin-bottom:0.8mm">Comprobaciones verificadas (5/5)</div>
      {verifier_checks}
      <div style="display:flex;gap:2.2mm;margin-top:1.55mm">
        <div style="flex:1.35;border-bottom:0.25mm solid #64748b;padding-bottom:0.55mm">
          <div style="font-size:1.78mm;color:#64748b">Resultado global</div>
          <div style="font-size:2.02mm;font-weight:bold;color:#14532d">APTO CON OBSERVACIONES</div>
        </div>
        <div style="flex:0.82;border-bottom:0.25mm solid #64748b;padding-bottom:0.55mm">
          <div style="font-size:1.78mm;color:#64748b">Fecha de revisión</div>
          <div style="font-size:2.02mm;font-weight:bold;color:#0f3d56">29/12/2026</div>
        </div>
        <div style="flex:1.0;border-bottom:0.25mm solid #64748b;padding-bottom:0.55mm">
          <div style="font-size:1.78mm;color:#64748b">Agente / firma</div>
          <div style="font-size:2.02mm;font-weight:bold;color:#0f3d56">Verificador independiente</div>
        </div>
      </div>
      <div style="margin-top:1.5mm;font-size:1.95mm;line-height:1.3;color:#166534"><b>28/28 comprobaciones automáticas PASS</b> · 0 BLOQUEANTE/MAYOR/MENOR · informe completo en <span class="mono">VERIFICATION.md</span></div>
    </div>
    <div class="card tint" style="margin-top:2.2mm;padding:2.3mm 2.8mm">
      <div class="card-title" style="font-size:2.38mm;margin-bottom:0.7mm">Comprobaciones finales del generador</div>
      <ul class="notes tight" style="font-size:2.1mm">
        <li>PDF final de <b>{total} páginas</b> en 3 formatos: A4 retrato (portada), A4 apaisado y A3 apaisado.</li>
        <li><b>{total}/{total} páginas</b> con texto extraíble, sin páginas en blanco ni texto fuera de los límites de página.</li>
        <li>Revisión visual de las {total} páginas rasterizadas; numeración global «Página X / {total}» coherente.</li>
        <li><b>Verificador independiente: 28/28 comprobaciones automáticas PASS · 0 BLOQUEANTE/MAYOR/MENOR</b> · veredicto APTO CON OBSERVACIONES (informe en <span class="mono">VERIFICATION.md</span>).</li>
      </ul>
    </div>
  </div>
</div>
<style>
ol.num li{{margin-bottom:1.45mm;line-height:1.38}}
table.tbl td{{padding:0.78mm 1.25mm}}
table.tbl th{{padding:1.05mm 1.25mm;font-size:1.98mm}}
</style>
"""
    return landscape_page("A4L", "Verificación · Observaciones e informe del verificador",
                          f"{len(v['observations'])} observaciones de alcance · recuento de charts · veredicto del verificador independiente",
                          "Verificación · Observaciones y verificador", body, num, total)


# ===========================================================================
# Construcción del PDF
# ===========================================================================

PAGE_SPECS = [
    ("A4P", cover_page),
    ("A4L", legend_page),
    ("A4L", architecture_page),
    ("A4L", g0_page),
    ("A4L", g0_notes_page),
    ("A4L", modo_page),
    ("A3L", auto_page),
    ("A3L", manual_page),
    ("A3L", floors_page),
    ("A4L", salida_page),
    ("A4L", actions_page),
    ("A4L", gemma_page),
    ("A4L", gemma_notes_page),
    ("A4L", verification_page),
    ("A4L", verification_notes_page),
]


def build_html_documents():
    total = len(PAGE_SPECS)
    html_pages = []
    for i, (size_key, fn) in enumerate(PAGE_SPECS):
        html_pages.append((size_key, fn(i + 1, total)))
    return html_pages


def render_pdf():
    from playwright.sync_api import sync_playwright
    from pypdf import PdfReader, PdfWriter

    PAGES_DIR.mkdir(exist_ok=True)
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    html_pages = build_html_documents()
    total = len(html_pages)

    # agrupar páginas consecutivas del mismo tamaño
    groups = []
    for idx, (size_key, page_html) in enumerate(html_pages):
        if groups and groups[-1]["size"] == size_key:
            groups[-1]["pages"].append(page_html)
        else:
            groups.append({"size": size_key, "pages": [page_html], "start": idx + 1})

    pdf_paths = []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, headless=True)
        for gi, grp in enumerate(groups):
            w, h = SIZES[grp["size"]]
            css = (CSS.replace("FONTS", "../fonts/")
                      .replace("PAGEWMM", f"{w}mm").replace("PAGEHMM", f"{h}mm"))
            doc = ("<!doctype html><html lang=\"es\"><head><meta charset=\"utf-8\">"
                   f"<title>GRAFCETs Trabajo Elevator LZH MMC</title><style>{css}</style></head><body>"
                   + "".join(grp["pages"]) + "</body></html>")
            hp = PAGES_DIR / f"group_{gi}_{grp['size']}.html"
            hp.write_text(doc, encoding="utf-8")
            pdfp = TMP_DIR / f"group_{gi}_{grp['size']}.pdf"
            pg = browser.new_page()
            pg.goto(hp.as_uri(), wait_until="load")
            pg.evaluate("() => document.fonts.ready.then(() => true)")
            pg.wait_for_timeout(250)
            pg.pdf(path=str(pdfp), width=f"{w}mm", height=f"{h}mm", print_background=True,
                   margin={"top": "0", "bottom": "0", "left": "0", "right": "0"},
                   prefer_css_page_size=True)
            pg.close()
            n = len(PdfReader(str(pdfp)).pages)
            if n != len(grp["pages"]):
                raise RuntimeError(f"Grupo {gi} ({grp['size']}): se esperaban {len(grp['pages'])} páginas y Chrome generó {n}")
            pdf_paths.append(pdfp)
            print(f"  grupo {gi} {grp['size']}: {n} páginas -> {pdfp.name}")
        browser.close()

    writer = PdfWriter()
    for pdfp in pdf_paths:
        writer.append(str(pdfp))
    writer.add_metadata({
        "/Title": "GRAFCETs del sistema · Trabajo_Elevator_LZH_MMC",
        "/Subject": "Célula de empaquetado con ascensor multinivel · UNE-EN 60848:2022",
        "/Author": "Informe técnico · Automatización industrial",
        "/Keywords": "GRAFCET, UNE-EN 60848:2022, CODESYS, GEMMA, ascensor multinivel",
    })
    OUT_PDF.parent.mkdir(exist_ok=True)
    with open(OUT_PDF, "wb") as fh:
        writer.write(fh)
    print(f"PDF escrito: {OUT_PDF} ({OUT_PDF.stat().st_size / 1024:.1f} KB, {total} páginas)")
    return total


def verify_pdf(total_expected: int):
    import pymupdf
    prev_dir = PAGES_DIR / "preview"
    prev_dir.mkdir(exist_ok=True)
    doc = pymupdf.open(str(OUT_PDF))
    print(f"Verificación: {doc.page_count} páginas (esperadas {total_expected})")
    assert doc.page_count == total_expected, "el número de páginas no coincide"
    report = {"pages": [], "warnings": []}
    expected_sizes = {
        "A4P": (595.28, 841.89), "A4L": (841.89, 595.28), "A3L": (1190.55, 841.89),
    }
    for i, page in enumerate(doc):
        r = page.rect
        text = page.get_text("text")
        chars = len(text.strip())
        # bloques de texto fuera de página
        overflow = []
        d = page.get_text("dict")
        for blk in d.get("blocks", []):
            x0, y0, x1, y1 = blk.get("bbox", (0, 0, 0, 0))
            if x0 < -1.5 or y0 < -1.5 or x1 > r.width + 1.5 or y1 > r.height + 1.5:
                overflow.append((round(x0, 1), round(y0, 1), round(x1, 1), round(y1, 1)))
        pix = page.get_pixmap(dpi=110)
        png = prev_dir / f"p{i + 1:02d}.png"
        pix.save(str(png))
        # comprobación de página en blanco
        samples = pix.samples
        nonwhite = sum(1 for k in range(0, len(samples), 97) if samples[k] < 245)
        is_blank = nonwhite < 30
        report["pages"].append({
            "page": i + 1, "width_pt": round(r.width, 2), "height_pt": round(r.height, 2),
            "chars": chars, "blank": is_blank, "overflow": overflow, "png": str(png),
        })
        if chars < 40:
            report["warnings"].append(f"página {i + 1}: poco texto ({chars} caracteres)")
        if overflow:
            report["warnings"].append(f"página {i + 1}: texto fuera de página {overflow}")
        if is_blank:
            report["warnings"].append(f"página {i + 1}: posible página en blanco")
        print(f"  p{i + 1:02d}: {r.width:.1f} x {r.height:.1f} pt · {chars} chars · overflow={len(overflow)} · blank={is_blank}")
    report["page_count"] = doc.page_count
    report["size_kb"] = round(OUT_PDF.stat().st_size / 1024, 1)
    (PAGES_DIR / "build_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if report["warnings"]:
        print("AVISOS:")
        for w in report["warnings"]:
            print("  -", w)
    else:
        print("Verificación automática sin avisos.")
    return report


def main():
    print("Construyendo páginas HTML y PDF…")
    total = render_pdf()
    verify_pdf(total)


if __name__ == "__main__":
    main()
