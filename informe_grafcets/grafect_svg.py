# -*- coding: utf-8 -*-
"""Motor de dibujo SVG (coordenadas en mm) para los GRAFCETs del informe.

Todas las funciones devuelven cadenas SVG. Las medidas de texto se obtienen con
PIL sobre las mismas fuentes DejaVu incrustadas en el HTML.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from xml.sax.saxutils import escape as _xml_escape

from PIL import ImageFont

BASE_DIR = Path(__file__).resolve().parent
FONT_DIR = BASE_DIR / "fonts"

# Paleta
INK = "#111827"
DARK = "#1f2937"
MUTED = "#475569"
SOFT = "#64748b"
PETROL = "#0f3d56"
TEAL = "#1f6f8b"
LIGHT = "#e8f1f5"
PALE = "#f4f9fb"
BORDER = "#cbd5e1"
RED = "#9f1239"
RED_LIGHT = "#fdf2f4"
JUMP_FILL = "#e3eef4"
JUMP_STROKE = "#0f3d56"
GREEN = "#166534"
AMBER = "#92400e"

FONT_FILES = {
    "regular": "DejaVuSans.ttf",
    "bold": "DejaVuSans-Bold.ttf",
    "oblique": "DejaVuSans-Oblique.ttf",
    "mono": "DejaVuSansMono.ttf",
    "monobold": "DejaVuSansMono-Bold.ttf",
}

FONT_FAMILY_SANS = "'DejaVu Sans', sans-serif"
FONT_FAMILY_MONO = "'DejaVu Sans Mono', monospace"


def esc(text) -> str:
    return _xml_escape(str(text), {'"': "&quot;"})


def fmt(v: float) -> str:
    s = f"{v:.3f}".rstrip("0").rstrip(".")
    return s if s not in ("-0", "") else "0"


@lru_cache(maxsize=None)
def _font(kind: str = "regular"):
    return ImageFont.truetype(str(FONT_DIR / FONT_FILES[kind]), 1000)


def _font_for(weight="normal", style="normal", mono=False):
    if mono:
        return _font("monobold" if weight == "bold" else "mono")
    if weight == "bold":
        return _font("bold")
    if style == "italic" or style == "oblique":
        return _font("oblique")
    return _font("regular")


def text_width(text: str, size: float, weight: str = "normal", style: str = "normal",
               mono: bool = False) -> float:
    """Ancho en mm de una cadena a un tamaño de fuente (em) en mm."""
    f = _font_for(weight, style, mono)
    return f.getlength(text) / 1000.0 * size * 1.012


def wrap(text: str, maxw: float, size: float, weight: str = "normal", style: str = "normal",
         mono: bool = False, max_lines: int | None = None) -> list[str]:
    """Ajuste de línea greedy medido con las métricas DejaVu."""
    if text is None:
        return []
    text = str(text)
    lines: list[str] = []
    for para in text.split("\n"):
        words = para.split(" ")
        cur = ""
        for w in words:
            cand = w if not cur else cur + " " + w
            if text_width(cand, size, weight, style, mono) <= maxw:
                cur = cand
            else:
                if cur:
                    lines.append(cur)
                    cur = ""
                if text_width(w, size, weight, style, mono) <= maxw:
                    cur = w
                else:
                    # token más largo que la línea: trocear por caracteres
                    piece = ""
                    for ch in w:
                        if text_width(piece + ch, size, weight, style, mono) <= maxw or not piece:
                            piece += ch
                        else:
                            lines.append(piece)
                            piece = ch
                    cur = piece
        lines.append(cur)

    # evitar dejar operadores sueltos al final de línea
    dangling = {"∧", "∨", "AND", "OR", "→", "·"}
    i = 0
    while i < len(lines) - 1:
        toks = lines[i].split(" ")
        if len(toks) > 1 and toks[-1] in dangling:
            moved = toks.pop()
            lines[i] = " ".join(toks)
            lines[i + 1] = moved + " " + lines[i + 1]
        i += 1
    lines = [ln for ln in lines if ln != ""] or [""]
    if max_lines is not None and len(lines) > max_lines:
        lines = lines[:max_lines]
    return lines


def block_h(n: int, size: float, lead: float) -> float:
    if n <= 0:
        return 0.0
    return (n - 1) * lead + size * 1.02


def svg_text(x, y, s, size=2.6, fill=INK, weight="normal", anchor="start",
             mono=False, style="normal", opacity=None, extra="") -> str:
    fam = FONT_FAMILY_MONO if mono else FONT_FAMILY_SANS
    attrs = [
        f'x="{fmt(x)}" y="{fmt(y)}"',
        f'font-family="{fam}"',
        f'font-size="{fmt(size)}"',
        f'fill="{fill}"',
    ]
    if weight == "bold":
        attrs.append('font-weight="bold"')
    if style in ("italic", "oblique"):
        attrs.append('font-style="italic"')
    if anchor != "start":
        attrs.append(f'text-anchor="{anchor}"')
    if opacity is not None:
        attrs.append(f'opacity="{opacity}"')
    if extra:
        attrs.append(extra)
    return f'<text {" ".join(attrs)}>{esc(s)}</text>'


def text_lines(x, top, lines, size=2.6, lead=None, fill=INK, weight="normal",
               anchor="start", mono=False, style="normal", opacity=None, extra="") -> str:
    if lead is None:
        lead = size * 1.22
    out = []
    for i, ln in enumerate(lines):
        y = top + size * 0.82 + i * lead
        out.append(svg_text(x, y, ln, size, fill, weight, anchor, mono, style, opacity, extra))
    return "".join(out)


def wrapped_text(x, top, text, maxw, size=2.6, lead=None, fill=INK, weight="normal",
                 anchor="start", mono=False, style="normal", opacity=None,
                 color=None) -> tuple[str, float]:
    if color is not None:
        fill = color
    if lead is None:
        lead = size * 1.22
    lines = wrap(text, maxw, size, weight, style, mono)
    h = block_h(len(lines), size, lead)
    return text_lines(x, top, lines, size, lead, fill, weight, anchor, mono, style, opacity), h


def line(x1, y1, x2, y2, color=INK, w=0.4, dash=None, cap="butt", opacity=None) -> str:
    extra = f' stroke-dasharray="{dash}"' if dash else ""
    if cap != "butt":
        extra += f' stroke-linecap="{cap}"'
    if opacity is not None:
        extra += f' opacity="{opacity}"'
    return (f'<line x1="{fmt(x1)}" y1="{fmt(y1)}" x2="{fmt(x2)}" y2="{fmt(y2)}" '
            f'stroke="{color}" stroke-width="{fmt(w)}"{extra}/>')


def rect(x, y, w, h, fill="none", stroke=INK, sw=0.4, rx=0, dash=None, opacity=None) -> str:
    extra = f' rx="{fmt(rx)}"' if rx else ""
    if dash:
        extra += f' stroke-dasharray="{dash}"'
    if opacity is not None:
        extra += f' opacity="{opacity}"'
    return (f'<rect x="{fmt(x)}" y="{fmt(y)}" width="{fmt(w)}" height="{fmt(h)}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{fmt(sw)}"{extra}/>')


def circle(cx, cy, r, fill="none", stroke=INK, sw=0.4) -> str:
    return (f'<circle cx="{fmt(cx)}" cy="{fmt(cy)}" r="{fmt(r)}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="{fmt(sw)}"/>')


def poly(points, fill="none", stroke=INK, sw=0.4, closed=True, dash=None) -> str:
    pts = " ".join(f"{fmt(x)},{fmt(y)}" for x, y in points)
    tag = "polygon" if closed else "polyline"
    extra = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<{tag} points="{pts}" fill="{fill}" stroke="{stroke}" '
            f'stroke-width="{fmt(sw)}"{extra} stroke-linejoin="round"/>')


def clipped_box(x, y, w, h, fill="white", stroke=BORDER, sw=0.35, rx=1.6) -> str:
    return rect(x, y, w, h, fill=fill, stroke=stroke, sw=sw, rx=rx)


# ---------------------------------------------------------------------------
# Flechas y enlaces
# ---------------------------------------------------------------------------

def _arrow_head(tip_x, tip_y, direction="down", size=1.9, color=INK) -> str:
    s = size
    if direction == "down":
        pts = [(tip_x, tip_y), (tip_x - s * 0.56, tip_y - s), (tip_x + s * 0.56, tip_y - s)]
    elif direction == "up":
        pts = [(tip_x, tip_y), (tip_x - s * 0.56, tip_y + s), (tip_x + s * 0.56, tip_y + s)]
    elif direction == "right":
        pts = [(tip_x, tip_y), (tip_x - s, tip_y - s * 0.56), (tip_x - s, tip_y + s * 0.56)]
    else:  # left
        pts = [(tip_x, tip_y), (tip_x + s, tip_y - s * 0.56), (tip_x + s, tip_y + s * 0.56)]
    return poly(pts, fill=color, stroke=color, sw=0.1)


def vlink(x, y1, y2, color=INK, w=0.4, arrow=True) -> str:
    """Enlace vertical con flecha hacia abajo (y2 > y1) o hacia arriba (y2 < y1)."""
    if not arrow:
        return line(x, y1, x, y2, color, w)
    direction = "down" if y2 > y1 else "up"
    s = 1.9
    if direction == "down":
        return line(x, y1, x, y2 - s * 0.85, color, w) + _arrow_head(x, y2, "down", s, color)
    return line(x, y1, x, y2 + s * 0.85, color, w) + _arrow_head(x, y2, "up", s, color)


def hlink(x1, x2, y, color=INK, w=0.4, arrow=True) -> str:
    if not arrow:
        return line(x1, y, x2, y, color, w)
    direction = "right" if x2 > x1 else "left"
    s = 1.9
    if direction == "right":
        return line(x1, y, x2 - s * 0.85, y, color, w) + _arrow_head(x2, y, "right", s, color)
    return line(x1, y, x2 + s * 0.85, y, color, w) + _arrow_head(x2, y, "left", s, color)


def path(points, color=INK, w=0.4, arrow=True, dash=None) -> str:
    """Polilínea ortogonal con flecha en el último tramo."""
    if len(points) < 2:
        return ""
    pts = list(points)
    out = []
    if arrow:
        (xa, ya), (xb, yb) = pts[-2], pts[-1]
        s = 1.9
        if abs(xb - xa) < 0.01:  # vertical
            direction = "down" if yb > ya else "up"
            delta = -s * 0.85 if direction == "down" else s * 0.85
            pts[-1] = (xb, yb + delta)
        else:
            direction = "right" if xb > xa else "left"
            delta = -s * 0.85 if direction == "right" else s * 0.85
            pts[-1] = (xb + delta, yb)
        out.append(poly(pts, fill="none", stroke=color, sw=w, closed=False, dash=dash))
        out.append(_arrow_head(xb, yb, direction, s, color))
    else:
        out.append(poly(pts, fill="none", stroke=color, sw=w, closed=False, dash=dash))
    return "".join(out)


# ---------------------------------------------------------------------------
# Etapas, transiciones, acciones, saltos
# ---------------------------------------------------------------------------

def step(cx, cy, label, size=10.0, initial=False, fill="#ffffff", stroke=INK,
         sw=0.55, label_size=None) -> str:
    out = []
    x, y = cx - size / 2, cy - size / 2
    out.append(rect(x, y, size, size, fill=fill, stroke=stroke, sw=sw))
    if initial:
        inset = max(1.65, size * 0.19)
        out.append(rect(x + inset, y + inset, size - 2 * inset, size - 2 * inset,
                        fill="none", stroke=stroke, sw=sw * 0.72))
    if label_size is None:
        label_size = size * 0.40
    out.append(svg_text(cx, cy + label_size * 0.355, label, label_size, INK,
                        weight="bold", anchor="middle"))
    return "".join(out)


def hbar(cx, cy, w=12.0, t=1.0, color=INK) -> str:
    """Barra de transición horizontal (perpendicular a un enlace vertical)."""
    return line(cx - w / 2, cy, cx + w / 2, cy, color, t, cap="butt")


def vbar(cx, cy, h=12.0, t=1.0, color=INK) -> str:
    """Barra de transición vertical (perpendicular a un enlace horizontal)."""
    return line(cx, cy - h / 2, cx, cy + h / 2, color, t, cap="butt")


def or_bar(x1, x2, y, t=1.0, color=INK) -> str:
    """Barra horizontal de divergencia/convergencia OR."""
    return line(min(x1, x2), y, max(x1, x2), y, color, t, cap="butt")


def and_bar(x1, x2, y, t=0.8, gap=1.3, color=INK) -> str:
    """Doble barra horizontal de divergencia/convergencia AND."""
    return (line(min(x1, x2), y - gap / 2, max(x1, x2), y - gap / 2, color, t) +
            line(min(x1, x2), y + gap / 2, max(x1, x2), y + gap / 2, color, t))


def cond_block(x, cy, cond, maxw, anchor="start", size=2.55, label=None,
               label_size=None, color=INK, label_color=SOFT, weight="normal") -> str:
    """Condición (receptividad) con ajuste de línea, centrada verticalmente en cy.

    Si label no es None se añade debajo en cursiva gris (aclaración).
    """
    if not cond and not label:
        return ""
    lines = wrap(cond, maxw, size, weight=weight) if cond else []
    lead = size * 1.24
    out = []
    h_total = 0.0
    lab_lines = []
    lab_lead = 0.0
    if label:
        if label_size is None:
            label_size = max(2.05, size * 0.84)
        lab_lead = label_size * 1.2
        lab_lines = wrap(label, maxw, label_size, style="italic")
    h_cond = block_h(len(lines), size, lead)
    h_lab = block_h(len(lab_lines), label_size, lab_lead) if lab_lines else 0.0
    gap = 0.55 if lines and lab_lines else 0.0
    h_total = h_cond + gap + h_lab
    top = cy - h_total / 2
    if lines:
        out.append(text_lines(x, top, lines, size, lead, color, weight, anchor))
    if lab_lines:
        out.append(text_lines(x, top + h_cond + gap, lab_lines, label_size, lab_lead,
                              label_color, anchor=anchor, style="italic"))
    return "".join(out)


ACTION_QW = 4.2


def _action_height(text, w, size=2.55, minh=5.7) -> tuple[float, int]:
    text_w = w - ACTION_QW - 3.0
    n = len(wrap(text, text_w, size))
    h = max(minh, block_h(n, size, size * 1.22) + 2.0)
    return h, n

def action_box(x, y, w, text, size=2.55, qual="N", fill="#ffffff", stroke=DARK,
               sw=0.3, minh=5.7, text_fill=INK, qual_fill=PETROL, bold=False) -> tuple[str, float]:
    """Caja de acción con casilla de cualificador. (x,y) es la esquina superior izq."""
    pad_x = 1.5
    text_w = w - ACTION_QW - 2 * pad_x
    weight = "bold" if bold else "normal"
    lines = wrap(text, text_w, size, weight=weight)
    lead = size * 1.22
    h = max(minh, block_h(len(lines), size, lead) + 2.0)
    out = [rect(x, y, w, h, fill=fill, stroke=stroke, sw=sw)]
    out.append(line(x + ACTION_QW, y, x + ACTION_QW, y + h, color=stroke, w=sw * 0.9))
    out.append(svg_text(x + ACTION_QW / 2, y + h / 2 + size * 0.34, qual, size * 0.92,
                        qual_fill, weight="bold", anchor="middle"))
    top = y + (h - block_h(len(lines), size, lead)) / 2
    out.append(text_lines(x + ACTION_QW + pad_x, top, lines, size, lead, text_fill,
                          weight=weight))
    return "".join(out), h


def measure_actions(actions, w, size=2.55, gap=1.4, minh=5.7) -> float:
    total = 0.0
    for a in actions:
        h, _ = _action_height(a, w, size, minh)
        total += h
    if len(actions) > 1:
        total += gap * (len(actions) - 1)
    return total


def action_stack(step_cx, step_cy, step_size, bx, w, actions, size=2.55, gap=1.4,
                 minh=5.7, bus_x=None, connector=True, align="center", fill="#ffffff") -> tuple[str, float]:
    """Columna de cajas de acción a la derecha de una etapa, unidas por bus."""
    if not actions:
        return "", 0.0
    total = measure_actions(actions, w, size, gap, minh)
    if align == "center":
        top = step_cy - total / 2
    elif align == "top":
        top = step_cy - step_size / 2
    else:
        top = step_cy - step_size / 2
    out = []
    y = top
    box_centers = []
    for a in actions:
        svg, h = action_box(bx, y, w, a, size=size, minh=minh, fill=fill)
        out.append(svg)
        box_centers.append(y + h / 2)
        y += h + gap
    if connector:
        right = step_cx + step_size / 2
        if bx - right > 0.5:
            if bus_x is None:
                bus_x = bx - 2.1
            if len(box_centers) == 1 and abs(box_centers[0] - step_cy) < 0.6:
                out.append(line(right, step_cy, bx, step_cy, INK, 0.35))
            else:
                bxm = min(bus_x, bx - 0.8)
                out.append(line(right, step_cy, bxm, step_cy, INK, 0.35))
                out.append(line(bxm, min(box_centers + [step_cy]), bxm, max(box_centers + [step_cy]), INK, 0.35))
                for bc in box_centers:
                    out.append(line(bxm, bc, bx, bc, INK, 0.35))
    return "".join(out), total


def action_box_below(step_cx, step_cy, step_size, bx_center, top, w, actions, size=2.5,
                     gap=1.3, connector_x=None, align="left") -> tuple[str, float]:
    """Columna de cajas de acción debajo de una etapa (conexión vertical simple)."""
    if not actions:
        return "", 0.0
    out = []
    y = top
    if align == "center":
        x = bx_center - w / 2
    else:
        x = bx_center
    if connector_x is None:
        connector_x = step_cx
    out.append(line(connector_x, step_cy + step_size / 2, connector_x, top, INK, 0.35))
    first = True
    total = 0.0
    for i, a in enumerate(actions):
        svg, h = action_box(x, y, w, a, size=size)
        out.append(svg)
        # conectar cada caja a la vertical si no están alineadas
        if connector_x < x - 0.05 or connector_x > x + w + 0.05:
            pass
        else:
            out.append(line(connector_x, y, connector_x, y, INK, 0.35))
        y += h + gap
        total += h + (gap if i < len(actions) - 1 else 0)
    return "".join(out), total


def jump_symbol(cx, cy, target, w=11.0, h=7.6, direction="down", size=None,
                fill=JUMP_FILL, stroke=JUMP_STROKE, label_color=PETROL) -> str:
    """Símbolo de salto (pentágono) apuntando en `direction` con la etapa destino."""
    hw, hh = w / 2, h / 2
    if direction == "down":
        pts = [(cx - hw, cy - hh), (cx + hw, cy - hh), (cx + hw, cy + hh - h * 0.48),
               (cx, cy + hh), (cx - hw, cy + hh - h * 0.48)]
        ty = cy - h * 0.06
        tx = cx
    elif direction == "up":
        pts = [(cx - hw, cy + hh), (cx + hw, cy + hh), (cx + hw, cy - hh + h * 0.48),
               (cx, cy - hh), (cx - hw, cy - hh + h * 0.48)]
        ty = cy + h * 0.14
        tx = cx
    elif direction == "right":
        pts = [(cx - hh, cy - hw), (cx + hh - h * 0.48, cy - hw), (cx + hh, cy),
               (cx + hh - h * 0.48, cy + hw), (cx - hh, cy + hw)]
        ty = cy + (size or 2.7) * 0.35
        tx = cx
    else:  # left
        pts = [(cx + hh, cy - hw), (cx - hh + h * 0.48, cy - hw), (cx - hh, cy),
               (cx - hh + h * 0.48, cy + hw), (cx + hh, cy + hw)]
        ty = cy + (size or 2.7) * 0.35
        tx = cx
    if size is None:
        size = min(2.9, w * 0.27)
    out = [poly(pts, fill=fill, stroke=stroke, sw=0.48)]
    out.append(svg_text(tx, ty, target, size, label_color, weight="bold", anchor="middle"))
    return "".join(out)


def badge(x, y, text, size=2.25, fill=PETROL, color="#ffffff", pad_x=1.9, pad_y=0.75,
          rx=1.1, weight="bold", anchor="start", mono=False) -> tuple[str, float, float]:
    """Etiqueta redondeada. Devuelve (svg, ancho, alto)."""
    tw = text_width(text, size, weight=weight, mono=mono)
    w = tw + 2 * pad_x
    h = size * 1.02 + 2 * pad_y
    bx = x if anchor == "start" else (x - w if anchor == "end" else x - w / 2)
    svg = rect(bx, y, w, h, fill=fill, stroke="none", sw=0, rx=rx)
    svg += svg_text(bx + w / 2, y + h / 2 + size * 0.35, text, size, color, weight=weight,
                    anchor="middle", mono=mono)
    return svg, w, h


def bullet_notes(x, y, w, items, size=2.45, lead=None, gap=1.2, color=INK, bullet_color=TEAL,
                 bold_first=False) -> tuple[str, float]:
    """Lista de notas con viñeta cuadrada. Devuelve (svg, altura)."""
    if lead is None:
        lead = size * 1.26
    out = []
    cy = y
    for it in items:
        lines = wrap(it, w - 3.2, size)
        h = block_h(len(lines), size, lead)
        out.append(rect(x, cy + size * 0.28, 1.15, 1.15, fill=bullet_color, stroke="none", sw=0, rx=0.2))
        out.append(text_lines(x + 3.1, cy, lines, size, lead, color))
        cy += h + gap
    if items:
        cy -= gap
    return "".join(out), cy - y


def svg_doc(w, h, body, extra_style="") -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {fmt(w)} {fmt(h)}" '
            f'width="{fmt(w)}mm" height="{fmt(h)}mm" style="display:block;{extra_style}">'
            f'{body}</svg>')


# ===========================================================================
# G0 · Supervisión y seguridad
# ===========================================================================

def chart_g0(chart: dict) -> tuple[str, float, float]:
    W, H = 277.0, 134.0
    b: list[str] = []
    X = 86.0        # cadena principal S0/S1/S3
    X2 = 28.0       # S2 (bucle lateral izquierdo)
    AX = 100.0      # cajas de acción de la cadena principal
    AW = 80.0
    sz = 2.4

    # --- Bucle S1 -> S2 -> S1 (lado izquierdo) ---------------------------
    # S2 -> S1: retorno por la izquierda (receptividad xStart ∧ xStop)
    b.append(path([(X2 - 5.25, 108), (12, 108), (12, 72), (X - 5.25, 72)], arrow=True))
    b.append(vbar(18, 72, 11))
    tr_21 = next(t for t in chart["transitions"] if t["from"] == "S2" and t["to"] == "S1")
    b.append(cond_block(23, 67.2, tr_21["cond"], 55, size=2.35,
                        label=tr_21.get("label"), label_size=2.0))

    # --- S2 (paro Stop): acciones a la derecha de la etapa ---------------
    b.append(step(X2, 108, "S2", 10.5))
    svg, _ = action_stack(X2, 108, 10.5, 35.5, 43, chart["steps"]["S2"]["actions"],
                          size=2.3, gap=1.25, bus_x=34.4, align="top")
    b.append(svg)

    # --- S0 -> S1 ---------------------------------------------------------
    b.append(vlink(X, 36 + 5.75, 58))
    b.append(hbar(X, 58, 12))
    b.append(cond_block(X + 7.5, 58, chart["transitions"][0]["cond"], 58,
                        size=2.4, label=chart["transitions"][0]["label"], label_size=2.05))
    b.append(vlink(X, 58, 72 - 5.25))

    # --- Retornos a S0: convergencia OR encima de S0 ----------------------
    # S5 viene por x=196 / y=3 hasta x=100
    b.append(path([(214 - 5.25, 100), (196, 100), (196, 3), (100, 3), (100, 13)], arrow=False))
    b.append(hbar(100, 13, 12))
    b.append(vlink(100, 13, 27, arrow=False))
    b.append(cond_block(106.5, 12.2, "TRUE (scan siguiente)", 44, size=2.3,
                        label="xEmergenciaActiva := FALSE", label_size=2.0))
    # S3 viene por la derecha: x=190 / y=8 hasta x=72
    b.append(path([(X, 108 + 5.25), (X, 130), (190, 130), (190, 8), (72, 8), (72, 17)], arrow=False))
    b.append(hbar(72, 17, 12))
    b.append(vlink(72, 17, 27, arrow=False))
    b.append(cond_block(66.5, 17, "ModoMarcha.E0.x", 46, anchor="end", size=2.3,
                        label="fin de caja/lote (vuelve a E0)", label_size=2.0))
    b.append(or_bar(64, 106, 27))
    b.append(vlink(86, 27, 36 - 5.75))

    # --- S0 ---------------------------------------------------------------
    b.append(step(X, 36, "S0", 11.5, initial=True))
    svg, _ = action_stack(X, 36, 11.5, AX, AW, chart["steps"]["S0"]["actions"], size=sz)
    b.append(svg)

    # --- S1 ---------------------------------------------------------------
    b.append(step(X, 72, "S1", 10.5))
    svg, _ = action_stack(X, 72, 10.5, AX, AW, chart["steps"]["S1"]["actions"], size=sz)
    b.append(svg)

    # --- Divergencia OR tras S1 hacia S2 / S3 ----------------------------
    b.append(vlink(X, 72 + 5.25, 84, arrow=False))
    b.append(or_bar(X2, X, 84))
    # rama S2
    b.append(vlink(X2, 84, 108 - 5.25))
    b.append(hbar(X2, 96, 11))
    tr_12 = next(t for t in chart["transitions"] if t["from"] == "S1" and t["to"] == "S2")
    b.append(cond_block(X2 + 7.2, 96, tr_12["cond"], 42, size=2.35, label=tr_12["label"], label_size=2.0))
    # rama S3
    b.append(vlink(X, 84, 108 - 5.25))
    b.append(hbar(X, 95, 11))
    tr_13 = next(t for t in chart["transitions"] if t["from"] == "S1" and t["to"] == "S3")
    b.append(cond_block(X + 7.2, 95, tr_13["cond"], 58, size=2.35, label=tr_13["label"], label_size=2.0))

    # --- S3 ---------------------------------------------------------------
    b.append(step(X, 108, "S3", 10.5))
    svg, _ = action_stack(X, 108, 10.5, AX, AW, chart["steps"]["S3"]["actions"], size=sz)
    b.append(svg)

    # --- S4 / S5 (emergencia y rearme) -----------------------------------
    XE = 214.0
    AXE = 226.0
    AWE = 51.0
    # banda de emergencia
    b.append(rect(198, 15, 79, 14, fill=RED_LIGHT, stroke=RED, sw=0.45, rx=2.0))
    b.append(svg_text(203.5, 21.3, "EMERGENCIA · prioridad máxima", 2.45, RED, weight="bold"))
    b.append(svg_text(203.5, 25.6, "¬xEmergencyStop desde cualquier estado (S0..S5) → S4", 2.02, RED))
    b.append(vlink(XE, 29, 35))
    b.append(hbar(XE, 35, 12))
    b.append(cond_block(XE + 7.2, 35, chart["any_to_emergency"]["cond"], 44, size=2.35))
    b.append(vlink(XE, 35, 55 - 5.25))
    b.append(step(XE, 55, "S4", 10.5, fill=RED_LIGHT, stroke=RED))
    svg, _ = action_stack(XE, 55, 10.5, AXE, AWE, chart["steps"]["S4"]["actions"], size=2.35,
                          gap=1.25)
    b.append(svg)
    # S4 -> S5
    b.append(vlink(XE, 55 + 5.25, 78))
    b.append(hbar(XE, 78, 12))
    tr_45 = next(t for t in chart["transitions"] if t["from"] == "S4" and t["to"] == "S5")
    b.append(cond_block(XE + 7.2, 78, tr_45["cond"], 53, size=2.3, label=tr_45["label"], label_size=2.0))
    b.append(vlink(XE, 78, 100 - 5.25))
    b.append(step(XE, 100, "S5", 10.5))
    svg, _ = action_stack(XE, 100, 10.5, AXE, AWE, chart["steps"]["S5"]["actions"], size=2.35,
                          gap=1.25)
    b.append(svg)
    return svg_doc(W, H, "".join(b)), W, H


# ===========================================================================
# G_MODO + G_HOMING (página A4 apaisado)
# ===========================================================================

def chart_modo_homing(modo: dict, homing: dict) -> tuple[str, float, float]:
    W, H = 277.0, 160.0
    b: list[str] = []
    # ------------------------- G_MODO (izquierda) -------------------------
    b.append(svg_text(0, 7.6, "G_MODO · Modo de marcha", 3.4, PETROL, weight="bold"))
    b.append(svg_text(0, 12.0, "PROGRAM ModoMarcha · SFC · MainTask t#20 ms", 2.05, MUTED, mono=True))
    b.append(line(0, 14.6, 168, 14.6, BORDER, 0.3))

    X = 58.0
    Y0, Y1, Y2, YT = 28.5, 58.5, 95.0, 114.0
    # E0 -> E1
    b.append(vlink(X, Y0 + 5.5, 45))
    b.append(hbar(X, 45, 12, t=1.0))
    b.append(cond_block(X + 7.5, 45, modo["transitions"][0]["cond"], 58, size=2.45))
    b.append(vlink(X, 45, Y1 - 5.5))
    b.append(step(X, Y0, "E0", 11.0, initial=True))
    svg, _ = action_stack(X, Y0, 11.0, 70, 95, modo["steps"]["E0"]["actions"], size=2.4)
    b.append(svg)
    # E1
    b.append(step(X, Y1, "E1", 11.0))
    b.append(vlink(X, Y1 + 5.5, 72, arrow=False))
    # divergencia OR E1 -> E2 (x=36) / E3 (x=108)
    X2, X3 = 36.0, 108.0
    b.append(or_bar(X2, X3, 72))
    b.append(vlink(X2, 72, Y2 - 5.5))
    b.append(hbar(X2, 82, 11))
    b.append(cond_block(X2 + 7.0, 82, "xAuto", 40, size=2.4))
    b.append(vlink(X3, 72, Y2 - 5.5))
    b.append(hbar(X3, 82, 11))
    b.append(cond_block(X3 + 7.0, 82, "xManual", 40, size=2.4))
    # E2
    b.append(step(X2, Y2, "E2", 10.5))
    svg, _ = action_stack(X2, Y2, 10.5, 49, 44, modo["steps"]["E2"]["actions"], size=2.32)
    b.append(svg)
    # E3
    b.append(step(X3, Y2, "E3", 10.5))
    svg, _ = action_stack(X3, Y2, 10.5, 120, 46, modo["steps"]["E3"]["actions"], size=2.32)
    b.append(svg)
    # saltos a E0
    for (x, key, ww) in ((X2, "fbAuto.E30.x AND xAutoIniciado", 48), (X3, "fbManual.E40.x AND xManualIniciado", 50)):
        b.append(vlink(x, Y2 + 5.25, YT, arrow=False))
        b.append(hbar(x, YT, 11))
        b.append(cond_block(x + 7.0, YT, key, ww, size=2.28))
        b.append(vlink(x, YT, 130.0 - 3.8))
        b.append(jump_symbol(x, 130.0, "E0", w=10.5, h=7.4))
    # notas G_MODO
    b.append(svg_text(0, 140.6, "Notas de G_MODO", 2.6, PETROL, weight="bold"))
    nt, nh = bullet_notes(0, 143.4, 166, modo["notes"], size=2.12, gap=0.7)
    b.append(nt)

    # ------------------------- G_HOMING (derecha) -------------------------
    RX = 177.0
    b.append(line(172, 2, 172, 158, BORDER, 0.3))
    b.append(svg_text(RX, 7.6, "G_HOMING · Búsqueda de planta baja", 3.1, PETROL, weight="bold"))
    b.append(svg_text(RX, 12.0, "Parcial derivado de yDown (no es SFC independiente)", 2.05, MUTED, style="italic"))
    b.append(line(RX, 14.6, 277, 14.6, BORDER, 0.3))

    HX = 213.0
    HY0, HY1 = 30.0, 62.0
    # retorno H1 -> H0 por la izquierda
    b.append(path([(HX - 5.25, HY1), (178, HY1), (178, HY0), (HX - 5.25, HY0)], arrow=True))
    b.append(vbar(187, HY0, 11))
    b.append(cond_block(193.0, HY0 - 3.9, "¬xAt0_Low", 14, size=2.25, anchor="middle"))
    lt, lh = wrapped_text(180.5, HY0 + 6.9, "pérdida de señal low", 24.5, size=1.85, color=SOFT,
                          style="italic", lead=2.35)
    b.append(lt)
    # H0
    b.append(step(HX, HY0, "H0", 10.5, initial=True))
    svg, _ = action_stack(HX, HY0, 10.5, 222, 55, homing["steps"]["H0"]["actions"], size=2.3,
                          gap=1.25)
    b.append(svg)
    # H0 -> H1
    b.append(vlink(HX, HY0 + 5.25, 47))
    b.append(hbar(HX, 47, 11))
    b.append(cond_block(HX + 6.8, 47, homing["transitions"][0]["cond"], 52, size=2.35,
                        label=homing["transitions"][0]["label"], label_size=2.0))
    b.append(vlink(HX, 47, HY1 - 5.25))
    # H1
    b.append(step(HX, HY1, "H1", 10.5))
    svg, _ = action_stack(HX, HY1, 10.5, 222, 55, homing["steps"]["H1"]["actions"], size=2.3,
                          gap=1.25)
    b.append(svg)
    # notas homing
    b.append(svg_text(RX, 78.5, "Notas de G_HOMING", 2.6, PETROL, weight="bold"))
    nt, nh = bullet_notes(RX, 81.3, 100, homing["notes"], size=2.12, gap=0.65)
    b.append(nt)
    # tarjeta de trazabilidad (ecuación literal)
    cy = 93.0
    b.append(rect(RX, cy, 100, 38.5, fill=PALE, stroke=BORDER, sw=0.3, rx=2.0))
    b.append(svg_text(RX + 3.5, cy + 5.4, "Trazabilidad · término de yDown en ST_Proyecto", 2.3, PETROL, weight="bold"))
    eq = ("yDown := H AND (fbAuto.E39.x OR fbManual.E80.x OR "
          "(ModoMarcha.E0.x AND fbAuto.E30.x AND NOT xAt0_Low) OR "
          "(ModoMarcha.E0.x AND fbManual.E40.x AND NOT xAt0_Low))")
    t, th = wrapped_text(RX + 3.5, cy + 8.2, eq, 93, size=2.0, mono=True, color=DARK, lead=2.62)
    b.append(t)
    y2 = cy + 8.2 + th + 1.5
    b.append(line(RX + 3.5, y2, RX + 96.5, y2, BORDER, 0.25))
    expl = ("G_HOMING no es un SFC: es la lectura de la componente de homing de yDown. "
            "El descenso yDown solo se activa si H = 1 y el ascensor no está en At 0 (low).")
    t, th2 = wrapped_text(RX + 3.5, y2 + 1.5, expl, 93, size=2.0, color=DARK, lead=2.6)
    b.append(t)
    b.append(svg_text(RX + 3.5, cy + 36.8, "H = xEmergencyStop ∧ ¬xEmergenciaActiva ∧ ¬xParoActivo",
                      1.95, MUTED, mono=True))
    # tarjeta de relación con G_AUTO / G_MANUAL
    cy2 = 135.5
    b.append(rect(RX, cy2, 100, 25.5, fill="#ffffff", stroke=BORDER, sw=0.3, rx=2.0))
    b.append(svg_text(RX + 3.5, cy2 + 5.2, "Relación con G_AUTO y G_MANUAL", 2.3, PETROL, weight="bold"))
    rel = [
        "En G_AUTO, E30 es la etapa inicial; en G_MANUAL lo es E40.",
        "La acción condicional yDown se añade en ambas: E0 ∧ (E30 ∨ E40) ∧ ¬xAt0_Low.",
        "Al llegar a H1 (xAt0_Low = 1), yDown = 0: el ascensor queda en planta baja.",
    ]
    nt, _ = bullet_notes(RX + 3.5, cy2 + 8.0, 93, rel, size=2.0, gap=0.7)
    b.append(nt)
    return svg_doc(W, H, "".join(b)), W, H


# ===========================================================================
# G_AUTO · Funcionamiento automático (A3 apaisado)
# ===========================================================================

def chart_auto(chart: dict) -> tuple[str, float, float]:
    W, H = 400.0, 246.0
    b: list[str] = []
    X = 84.0
    S = 8.6
    Y0 = 13.5
    D = 18.3
    steps = list(chart["steps"].keys())  # E30..E41 en orden
    ys = {sid: Y0 + i * D for i, sid in enumerate(steps)}

    # cajas de acción
    for sid, y in ys.items():
        b.append(step(X, y, sid, S, initial=bool(chart["steps"][sid]["initial"])))
        acts = chart["steps"][sid]["actions"]
        if acts:
            svg, _ = action_stack(X, y, S, 96, 122, acts, size=2.85, gap=1.5)
            b.append(svg)

    # cadena principal
    for tr in chart["main_chain"]:
        y1 = ys[tr["from"]] + S / 2
        y2 = ys[tr["to"]] - S / 2
        yt = (ys[tr["from"]] + ys[tr["to"]]) / 2
        b.append(vlink(X, y1, y2))
        b.append(hbar(X, yt, 11.5))
        cond = tr["cond"].strip()
        b.append(cond_block(X - 7.2, yt, cond, 46, anchor="end", size=2.55))

    # divergencia OR tras E41
    y41 = ys["E41"]
    div = chart["divergences"][0]
    ybar = y41 + 7.6
    ytr = ybar + 7.4
    yj = ytr + 11.2
    b.append(vlink(X, y41 + S / 2, ybar, arrow=False))
    xl, xr = X - 30, X + 30
    b.append(or_bar(xl, xr, ybar))
    for x, br in ((xl, div["branches"][0]), (xr, div["branches"][1])):
        b.append(vlink(x, ybar, yj - 3.8))
        b.append(hbar(x, ytr, 11))
        b.append(cond_block(x + 6.8, ytr, br["cond"], 44, size=2.45))
        b.append(jump_symbol(x, yj, br["to"], size=2.75))
    # etiqueta de la divergencia
    b.append(svg_text(X + 6.5, ybar - 1.5, "OR · decisión de fin de ciclo", 2.15, PETROL,
                      weight="bold", anchor="start"))

    # ------------------------- panel derecho ------------------------------
    PX, PW = 228.0, 172.0
    # tarjeta POU
    b.append(rect(PX, 2, PW, 30, fill=PALE, stroke=BORDER, sw=0.3, rx=2.0))
    b.append(svg_text(PX + 4, 8.2, "FUNCTION_BLOCK FB_AUTO", 2.75, PETROL, weight="bold", mono=True))
    info = [
        ("Instancia", "GVL.fbAuto"),
        ("Invocado desde", "ST_Proyecto · ModoMarcha.E2.x ∧ ¬xParoActivo"),
        ("Tarea", "MainTask (t#20 ms, prioridad 1)"),
        ("Reinicio", "SFCReset desde ST_Proyecto (emergencia / salida de Modo Auto)"),
    ]
    yy = 13.3
    for k, v in info:
        b.append(svg_text(PX + 4, yy, k, 2.05, SOFT, weight="bold"))
        b.append(svg_text(PX + 28, yy, v, 2.12, DARK))
        yy += 4.2
    # notas
    b.append(rect(PX, 35, PW, 60, fill="#ffffff", stroke=BORDER, sw=0.3, rx=2.0))
    b.append(svg_text(PX + 4, 42.0, "Notas de diseño", 2.7, PETROL, weight="bold"))
    notes_auto = list(chart["notes"]) + [
        "Excepción de alcance: Random_Emmiters (PROGRAM en LD, activo tras ST_Proyecto) "
        "sobrescribe yEmitter1..3 sin AND H (ver observación 11)."
    ]
    nt, nh = bullet_notes(PX + 4, 45.4, PW - 8, notes_auto, size=2.42, gap=1.25)
    b.append(nt)
    # fases del ciclo
    cy = 98.0
    b.append(rect(PX, cy, PW, 61, fill=PALE, stroke=BORDER, sw=0.3, rx=2.0))
    b.append(svg_text(PX + 4, cy + 6.8, "Fases del ciclo automático", 2.7, PETROL, weight="bold"))
    phases = [
        ("1", "Preparación", "E30 homing (yDown si E0 ∧ ¬xAt0_Low) → E31 yConveyor0 · xAtEntry → E32 yLoad → E33 yUp."),
        ("2", "Servicio por piso", "E34/E36/E38: yConveyori y ↓Visioni → xCajaNok:=1; espera xAti ∧ E.t ≥ T#2S. E35/E37: yUp."),
        ("3", "Cierre y decisión", "E39 yDown → E40 yLoad + ySalidaGood → E41 sin acción; salta a E30 (fin/reset) o E31 (nueva caja)."),
    ]
    yy = cy + 11.0
    for num, title, desc in phases:
        b.append(rect(PX + 4, yy, PW - 8, 14.2, fill="#ffffff", stroke=BORDER, sw=0.25, rx=1.4))
        b.append(circle(PX + 8.8, yy + 4.3, 2.0, fill=PETROL, stroke=PETROL, sw=0.2))
        b.append(svg_text(PX + 8.8, yy + 5.15, num, 2.3, "#ffffff", weight="bold", anchor="middle"))
        b.append(svg_text(PX + 12.6, yy + 5.2, title, 2.35, PETROL, weight="bold"))
        t, th = wrapped_text(PX + 12.6, yy + 6.6, desc, PW - 21, size=2.1, color=DARK, lead=2.6)
        b.append(t)
        yy += 15.8
    # decisión E41
    cy2 = 163.0
    b.append(rect(PX, cy2, PW, 70, fill="#ffffff", stroke=BORDER, sw=0.3, rx=2.0))
    b.append(svg_text(PX + 4, cy2 + 6.8, "Decisión en E41 (divergencia OR)", 2.7, PETROL, weight="bold"))
    rows = [
        ("Rama A", "NOT xAuto OR xResetPendiente", "E30", PETROL, "fin de lote / reset"),
        ("Rama B", "xAuto AND NOT xResetPendiente", "E31", TEAL, "nueva caja en Auto continuo"),
    ]
    yy = cy2 + 12.0
    for tag, cond, target, col, desc in rows:
        b.append(rect(PX + 5, yy, 18, 7.4, fill=col, stroke="none", sw=0, rx=1.2))
        b.append(svg_text(PX + 14, yy + 5.0, tag, 2.2, "#ffffff", weight="bold", anchor="middle"))
        b.append(svg_text(PX + 26.5, yy + 4.6, cond, 2.35, DARK, weight="bold"))
        b.append(svg_text(PX + 26.5, yy + 8.7, desc, 2.0, SOFT, style="italic"))
        cyj = yy + 3.7
        b.append(hlink(PX + 26.5 + text_width(cond, 2.35, weight="bold") + 3.0, PX + 156 - 4.3, cyj))
        b.append(jump_symbol(PX + 156, cyj, target, w=12.0, h=9.0, direction="right", size=2.55))
        yy += 22.0
    d3 = ("E41 no tiene acción: tras FlancoR_AtExit.Q decide el salto. "
          "Las condiciones se muestran sin el prefijo GVL.; E.t es el temporizador de la etapa.")
    t3, _ = wrapped_text(PX + 5, cy2 + 53.5, d3, PW - 10, size=2.08, color=MUTED, lead=2.6, style="italic")
    b.append(t3)
    return svg_doc(W, H, "".join(b)), W, H


def action_stack_above(step_cx, step_cy, step_size, w, actions, size=2.4, gap=1.2,
                       clearance=1.3, minh=5.6) -> tuple[str, float]:
    """Cajas de acción encima de una etapa, con conector vertical."""
    if not actions:
        return "", 0.0
    total = measure_actions(actions, w, size, gap, minh)
    step_top = step_cy - step_size / 2
    bottom = step_top - clearance
    top = bottom - total
    out = []
    y = top
    for i, a in enumerate(actions):
        svg, h = action_box(step_cx - w / 2, y, w, a, size=size, minh=minh)
        out.append(svg)
        if i < len(actions) - 1:
            out.append(line(step_cx, y + h, step_cx, y + h + gap, INK, 0.35))
        y += h + gap
    out.append(line(step_cx, bottom, step_cx, step_top, INK, 0.35))
    return "".join(out), total


# ===========================================================================
# G_MANUAL · Funcionamiento manual (A3 apaisado)
# ===========================================================================

def chart_manual(chart: dict) -> tuple[str, float, float]:
    W, H = 400.0, 246.0
    b: list[str] = []
    S = 9.5

    # ------------------------- cabecera vertical: E40 -> E41 -> E42 -> E43
    # Cadena vertical a la izquierda; cajas de acción a la derecha de cada etapa.
    XCH = 18.0
    chain_y = {"E40": 12.0, "E41": 36.0, "E42": 60.0, "E43": 84.0}
    for sid, y in chain_y.items():
        b.append(step(XCH, y, sid, S, initial=bool(chart["steps"][sid]["initial"])))
        acts = chart["steps"][sid]["actions"]
        if acts:
            svg, _ = action_stack(XCH, y, S, 25.5, 44, acts, size=2.3, gap=1.2)
            b.append(svg)
    for tr in chart["main_chain"]:
        y1 = chain_y[tr["from"]] + S / 2
        y2 = chain_y[tr["to"]] - S / 2
        yt = (y1 + y2) / 2
        b.append(vlink(XCH, y1, y2))
        b.append(hbar(XCH, yt, 11))
        b.append(cond_block(XCH + 6.8, yt, tr["cond"], 42, size=2.3))

    # ------------------------- divergencia OR de E43 ----------------------
    CX = [100.0, 177.0, 256.0, 345.0]
    YBAR = 98.0
    y_first, y_second, y_third = 116.0, 142.0, 168.0
    b.append(vlink(XCH, chain_y["E43"] + S / 2, YBAR, arrow=False))
    b.append(or_bar(XCH, CX[-1], YBAR))
    div = chart["divergences"][0]
    branches = div["branches"]
    ytr_top = (YBAR + (y_first - S / 2)) / 2
    for i, (cx, br) in enumerate(zip(CX, branches)):
        title = f'{br.get("id", "")} · {br.get("title", "")}'.strip(" ·")
        b.append(svg_text(cx, 93.2, title, 2.55, PETROL, weight="bold", anchor="middle"))
        b.append(vlink(cx, YBAR, y_first - S / 2))
        b.append(hbar(cx, ytr_top, 11))
        wrapw = 62 if i < 3 else 46
        b.append(cond_block(cx + 6.8, ytr_top, br["cond"], wrapw, size=2.28))

    # ------------------------- ramas P1, P2, P3 ---------------------------
    for i in range(3):
        cx = CX[i]
        br = branches[i]
        sid0, sid1, sid2 = br["to"], br["chain"][0]["to"], br["chain"][1]["to"]
        # pasos
        b.append(step(cx, y_first, sid0, S))
        b.append(step(cx, y_second, sid1, S))
        b.append(step(cx, y_third, sid2, S))
        # acciones a la derecha de cada etapa
        for sid, yy in ((sid0, y_first), (sid1, y_second), (sid2, y_third)):
            acts = chart["steps"][sid]["actions"]
            if acts:
                svg, _ = action_stack(cx, yy, S, cx + 7.0, 50, acts, size=2.35, gap=1.25)
                b.append(svg)
        # transiciones internas
        for tr in br["chain"]:
            y_from = y_first if tr["from"] == sid0 else y_second
            y_to = y_second if tr["to"] == sid1 else y_third
            yt = (y_from + y_to) / 2
            b.append(vlink(cx, y_from + S / 2, y_to - S / 2))
            b.append(hbar(cx, yt, 11))
            b.append(cond_block(cx + 6.8, yt, tr["cond"], 56, size=2.32))
        # divergencia OR final
        y_from = y_third + S / 2
        ybar2 = y_third + 13.0
        ytr = ybar2 + 10.0
        yj = ytr + 15.0
        b.append(vlink(cx, y_from, ybar2, arrow=False))
        xl, xr = cx - 22.0, cx + 26.0
        b.append(or_bar(xl, xr, ybar2))
        for x, er in ((xl, br["end_divergence"]["branches"][0]),
                      (xr, br["end_divergence"]["branches"][1])):
            b.append(vlink(x, ybar2, yj - 3.8))
            b.append(hbar(x, ytr, 9.5))
            b.append(cond_block(x + 6.8, ytr, er["cond"], 26.0, size=2.05))
            b.append(jump_symbol(x, yj, er["to"], size=2.65))

    # ------------------------- rama FIN -----------------------------------
    cx = CX[3]
    fin = branches[3]
    y_fin2 = 142.0
    b.append(step(cx, y_first, fin["to"], S))
    b.append(step(cx, y_fin2, fin["chain"][0]["to"], S))
    for sid, yy in ((fin["to"], y_first), (fin["chain"][0]["to"], y_fin2)):
        acts = chart["steps"][sid]["actions"]
        if acts:
            svg, _ = action_stack(cx, yy, S, cx + 7.0, 43, acts, size=2.35, gap=1.25)
            b.append(svg)
    b.append(vlink(cx, y_first + S / 2, y_fin2 - S / 2))
    b.append(hbar(cx, 129.0, 11))
    b.append(cond_block(cx + 6.8, 129.0, fin["chain"][0]["cond"], 46, size=2.32))
    tail = fin["tail"]
    yt = 160.0
    b.append(vlink(cx, y_fin2 + S / 2, yt))
    b.append(hbar(cx, yt, 11))
    b.append(cond_block(cx + 6.8, yt, tail["cond"], 46, size=2.32))
    b.append(vlink(cx, yt, 176.0 - 3.8))
    b.append(jump_symbol(cx, 176.0, tail["to"], size=2.75))

    # ------------------------- notas --------------------------------------
    b.append(line(0, 213.5, 398, 213.5, BORDER, 0.3))
    b.append(svg_text(0, 220.9, "Notas de G_MANUAL", 2.85, PETROL, weight="bold"))
    notes = chart["notes"]
    left = notes[:3]
    right = notes[3:]
    nt, _ = bullet_notes(0, 224.9, 192, left, size=2.5, gap=1.55)
    b.append(nt)
    nt, _ = bullet_notes(206, 224.9, 192, right, size=2.5, gap=1.55)
    b.append(nt)
    return svg_doc(W, H, "".join(b)), W, H


# ===========================================================================
# G_FLOOR_0..3 (A3 apaisado, 2x2)
# ===========================================================================

FLOOR_ORDER = ["FB_FLOOR_0", "FB_FLOOR_1", "FB_FLOOR_2", "FB_FLOOR_3"]
FLOOR_INSTANCES = {"FB_FLOOR_0": "GVL.fbFloor0", "FB_FLOOR_1": "GVL.fbFloor1",
                   "FB_FLOOR_2": "GVL.fbFloor2", "FB_FLOOR_3": "GVL.fbFloor3"}
FLOOR_COLORS = {"FB_FLOOR_0": "#1f6f8b", "FB_FLOOR_1": "#2563eb",
                "FB_FLOOR_2": "#475569", "FB_FLOOR_3": "#15803d"}


def floor_cell(chart: dict, x0: float, y0: float, w: float, h: float) -> str:
    b: list[str] = []
    accent = FLOOR_COLORS.get(chart["pou"], TEAL)
    b.append(rect(x0, y0, w, h, fill="#fbfdfe", stroke=BORDER, sw=0.35, rx=2.4))
    b.append(rect(x0, y0, 2.2, h, fill=accent, stroke="none", sw=0, rx=1.0))
    title = chart["title"].split(" · ", 1)[1] if " · " in chart["title"] else chart["title"]
    gid = chart["title"].split(" · ", 1)[0]
    b.append(svg_text(x0 + 6, y0 + 7.0, f"{gid} · {title}", 2.85, PETROL, weight="bold"))
    b.append(svg_text(x0 + 6, y0 + 11.2, f'{chart["pou"]} · instancia {FLOOR_INSTANCES.get(chart["pou"], "")}',
                      2.02, MUTED, mono=True))
    b.append(svg_text(x0 + w - 6, y0 + 11.2, "MainTask · t#20 ms", 2.0, SOFT, anchor="end"))
    b.append(line(x0 + 6, y0 + 14.0, x0 + w - 6, y0 + 14.0, BORDER, 0.25))

    CX = x0 + 64.0
    S = 9.0
    steps = chart["steps"]
    ids = list(steps.keys())  # inicial, servicio, final
    y_init, y_serv, y_final = y0 + 25.0, y0 + 48.0, y0 + 74.0
    ys = {ids[0]: y_init, ids[1]: y_serv, ids[2]: y_final}
    # cadena principal
    yt1 = (y_init + y_serv) / 2
    yt2 = (y_serv + y_final) / 2
    b.append(vlink(CX, y_init + S / 2, y_serv - S / 2))
    b.append(hbar(CX, yt1, 11))
    b.append(cond_block(CX + 6.8, yt1, chart["main_chain"][0]["cond"], 46, size=2.3))
    b.append(vlink(CX, y_serv + S / 2, y_final - S / 2))
    b.append(hbar(CX, yt2, 11))
    b.append(cond_block(CX + 6.8, yt2, chart["main_chain"][1]["cond"], 46, size=2.3))
    for sid, yy in ys.items():
        b.append(step(CX, yy, sid, S, initial=bool(steps[sid]["initial"])))
        acts = steps[sid]["actions"]
        if acts:
            svg, _ = action_stack(CX, yy, S, CX + 8.0, 50, acts, size=2.35, gap=1.2)
            b.append(svg)
    # divergencia OR final
    ybar = y_final + 9.0
    ytr = ybar + 9.0
    yj = ytr + 13.0
    b.append(vlink(CX, y_final + S / 2, ybar, arrow=False))
    xl, xr = CX - 26.0, CX + 26.0
    b.append(or_bar(xl, xr, ybar))
    for x, br in ((xl, chart["divergences"][0]["branches"][0]), (xr, chart["divergences"][0]["branches"][1])):
        b.append(vlink(x, ybar, yj - 3.8))
        b.append(hbar(x, ytr, 11))
        b.append(cond_block(x + 6.8, ytr, br["cond"], 44, size=2.22))
        b.append(jump_symbol(x, yj, br["to"], size=2.5))
    # nota breve
    b.append(svg_text(x0 + 6, y0 + h - 4.6,
                      "Sin etapa de salida: la divergencia OR tras la etapa final decide salto a la inicial o reintento.",
                      2.02, SOFT, style="italic"))
    return "".join(b)


def chart_floors(charts: dict) -> tuple[str, float, float]:
    W, H = 400.0, 246.0
    b: list[str] = []
    cw, ch = 196.0, 117.0
    positions = [(0, 0), (202, 0), (0, 123), (202, 123)]
    for key, (px, py) in zip(FLOOR_ORDER, positions):
        b.append(floor_cell(charts[key], px, py, cw, ch))
    # nota general bajo la rejilla (hueco inferior de 240..246)
    note = ("Nota (obs. 11): las acciones yEmitter/yConveyor están AND con H en ST_Proyecto; "
            "yEmitter1..3 son sobrescritas después por Random_Emmiters (LD, sin AND H) y pueden "
            "permanecer activas hasta 2 s tras Stop/emergencia.")
    b.append(svg_text(2.0, 244.6, note, 1.95, DARK))
    return svg_doc(W, H, "".join(b)), W, H


# ===========================================================================
# G_SALIDA · Clasificación y salida GOOD / Defectuoso (A4 apaisado)
# ===========================================================================

def chart_salida(chart: dict) -> tuple[str, float, float]:
    W, H = 277.0, 150.0
    b: list[str] = []
    S = 10.0
    X = 86.0
    y22, y23 = 9.0, 40.0
    b.append(step(X, y22, "E22", S, initial=True))
    svg, _ = action_stack(X, y22, S, X + 11, 40, chart["steps"]["E22"]["actions"], size=2.45)
    b.append(svg)
    yt = (y22 + y23) / 2
    b.append(vlink(X, y22 + S / 2, y23 - S / 2))
    b.append(hbar(X, yt, 12))
    b.append(cond_block(X + 7.5, yt, chart["main_chain"][0]["cond"], 62, size=2.45,
                        label="flanco de bajada de AtExit", label_size=2.05))
    b.append(step(X, y23, "E23", S))
    svg, _ = action_stack(X, y23, S, X + 11, 60, chart["steps"]["E23"]["actions"], size=2.45)
    b.append(svg)

    # divergencia OR: NOK (x=44) / OK (x=144)
    ybar = 52.0
    XN, XO = 44.0, 144.0
    b.append(vlink(X, y23 + S / 2, ybar, arrow=False))
    b.append(or_bar(XN, XO, ybar))
    div = chart["divergences"][0]
    br_nok, br_ok = div["branches"][0], div["branches"][1]
    b.append(svg_text(XN, 49.2, "NOK · Caja NOK (tapa de metal)", 2.25, RED, weight="bold", anchor="middle"))
    b.append(svg_text(XO, 49.2, "OK · Caja OK", 2.25, GREEN, weight="bold", anchor="middle"))
    ytr = 63.0
    for x, br, wrapw in ((XN, br_nok, 44), (XO, br_ok, 32)):
        b.append(vlink(x, ybar, 76.0 - S / 2))
        b.append(hbar(x, ytr, 11))
        b.append(cond_block(x + 6.8, ytr, br["cond"], wrapw, size=2.4))

    # rama NOK: E24 -> E25 -> salto E22
    y24, y25 = 76.0, 108.0
    b.append(step(XN, y24, "E24", S))
    svg, _ = action_stack(XN, y24, S, XN + 10, 54, chart["steps"]["E24"]["actions"], size=2.4)
    b.append(svg)
    yt = (y24 + y25) / 2
    b.append(vlink(XN, y24 + S / 2, y25 - S / 2))
    b.append(hbar(XN, yt, 11))
    b.append(cond_block(XN + 6.8, yt, br_nok["chain"][0]["cond"], 52, size=2.35))
    b.append(step(XN, y25, "E25", S))
    svg, _ = action_stack(XN, y25, S, XN + 10, 80, chart["steps"]["E25"]["actions"], size=2.4,
                          gap=1.25)
    b.append(svg)
    yt_tail = 133.0
    b.append(vlink(XN, y25 + S / 2, yt_tail))
    b.append(hbar(XN, yt_tail, 11))
    b.append(cond_block(XN + 6.8, yt_tail, br_nok["tail"]["cond"], 60, size=2.35))
    b.append(vlink(XN, yt_tail, 145.0 - 3.8))
    b.append(jump_symbol(XN, 145.0, br_nok["tail"]["to"], size=2.7))

    # rama OK: E26 -> salto E22
    y26 = 76.0
    b.append(step(XO, y26, "E26", S))
    svg, _ = action_stack(XO, y26, S, XO + 10, 42, chart["steps"]["E26"]["actions"], size=2.38)
    b.append(svg)
    yt_ok = 101.0
    b.append(vlink(XO, y26 + S / 2, yt_ok))
    b.append(hbar(XO, yt_ok, 11))
    b.append(cond_block(XO + 6.8, yt_ok, br_ok["tail"]["cond"], 34, size=2.35))
    b.append(vlink(XO, yt_ok, 116.0 - 3.8))
    b.append(jump_symbol(XO, 116.0, br_ok["tail"]["to"], size=2.7))

    # panel de notas a la derecha
    PX, PW = 200.0, 77.0
    b.append(rect(PX, 2, PW, 146, fill=PALE, stroke=BORDER, sw=0.3, rx=2.0))
    b.append(svg_text(PX + 4, 9.2, "Notas de G_SALIDA", 2.6, PETROL, weight="bold"))
    nt, nh = bullet_notes(PX + 4, 13.0, PW - 8, chart["notes"], size=2.02, gap=0.95)
    b.append(nt)
    ysep = 13.0 + nh + 4.2
    b.append(line(PX + 4, ysep, PX + PW - 4, ysep, BORDER, 0.25))
    b.append(svg_text(PX + 4, ysep + 5.6, "Decisión y temporización", 2.35, PETROL, weight="bold"))
    rows = [
        (RED, "#fbe9ee", "NOK", "xCajaNOKLote = 1", "Pusher: Front Limit ∧ E25.t ≥ T#3S"),
        (GREEN, "#e7f5ec", "OK", "NOT xCajaNOKLote", "E26.t ≥ T#10S (sin sensor de salida)"),
    ]
    yy = ysep + 8.8
    for col, bg, tag, cond, desc in rows:
        b.append(rect(PX + 4, yy, PW - 8, 19.0, fill="#ffffff", stroke=BORDER, sw=0.25, rx=1.4))
        b.append(rect(PX + 4, yy, 1.8, 19.0, fill=col, stroke="none", sw=0, rx=0.7))
        b.append(svg_text(PX + 9, yy + 5.4, tag, 2.5, col, weight="bold"))
        b.append(svg_text(PX + 20, yy + 5.4, cond, 2.15, DARK, weight="bold"))
        t, _ = wrapped_text(PX + 9, yy + 7.4, desc, PW - 17, size=2.05, color=DARK, lead=2.55)
        b.append(t)
        yy += 21.2
    # llamada desde ST_Proyecto
    b.append(rect(PX + 4, yy + 0.5, PW - 8, 25.0, fill="#ffffff", stroke=BORDER, sw=0.25, rx=1.4))
    b.append(svg_text(PX + 9, yy + 6.0, "Invocación", 2.3, PETROL, weight="bold"))
    t, _ = wrapped_text(PX + 9, yy + 8.2,
                        "ST_Proyecto llama a fbSalida() si ¬xEmergenciaActiva ∧ ¬xParoActivo; "
                        "las salidas de FB_SALIDA llevan AND H en ST_Proyecto.", PW - 17, size=2.05, color=DARK, lead=2.55)
    b.append(t)
    return svg_doc(W, H, "".join(b)), W, H


# ===========================================================================
# Leyenda de simbología UNE-EN 60848:2022
# ===========================================================================

def _legend_symbol(key: str, cx: float, y: float) -> str:
    """Dibuja un símbolo de leyenda dentro de una banda de 21 mm de alto."""
    dy = y + 10.6
    out: list[str] = []
    if key == "initial_step":
        out.append(step(cx, dy, "E0", 7.8, initial=True))
        out.append(vlink(cx, dy + 3.9, dy + 9.4))
        out.append(hbar(cx, dy + 9.4, 8.5))
        out.append(cond_block(cx + 5.4, dy + 9.4, "CI", 16, size=1.95))
    elif key == "step":
        out.append(step(cx, dy, "E30", 8.4))
        out.append(svg_text(cx + 7.2, dy - 1.0, ".x", 2.1, SOFT, mono=True))
        out.append(svg_text(cx + 7.2, dy + 2.4, "activa", 1.75, SOFT, style="italic"))
    elif key == "transition":
        out.append(line(cx - 17, dy - 8.2, cx - 17, dy + 8.2, INK, 0.4))
        out.append(hbar(cx - 17, dy, 10))
        out.append(cond_block(cx - 10.4, dy, "xStart ∧ xAuto", 27, size=2.0))
    elif key in ("or_divergence", "and_divergence"):
        xl, xr = cx - 11.0, cx + 5.0
        xm = (xl + xr) / 2
        out.append(line(xm, dy - 8.6, xm, dy - 3.2, INK, 0.4))
        if key == "or_divergence":
            out.append(or_bar(xl, xr, dy - 3.2))
        else:
            out.append(and_bar(xl, xr, dy - 3.2, t=0.7, gap=1.15))
        for x, lab, anchor, tx in ((xl, "c1", "end", xl - 3.2), (xr, "c2", "start", xr + 3.6)):
            out.append(vlink(x, dy - 3.2, dy + 8.0))
            out.append(hbar(x, dy + 0.4, 7.0))
            out.append(cond_block(tx, dy + 0.4, lab, 12, anchor=anchor, size=1.95))
    elif key in ("or_convergence", "and_convergence"):
        xl, xr = cx - 11.0, cx + 5.0
        xm = (xl + xr) / 2
        for x in (xl, xr):
            out.append(line(x, dy - 8.6, x, dy - 1.3, INK, 0.4))
            out.append(line(x, dy - 1.3, x, dy + 0.2 if key == "or_convergence" else dy + 0.85, INK, 0.4))
        if key == "or_convergence":
            out.append(or_bar(xl, xr, dy + 0.2))
        else:
            out.append(and_bar(xl, xr, dy + 0.2, t=0.7, gap=1.15))
        out.append(vlink(xm, dy + 0.9, dy + 9.2))
    elif key == "action":
        svg, _ = action_stack(cx - 14.0, dy, 7.8, cx - 7.7, 24.5, ["yLoad"], size=1.95, minh=5.2)
        out.append(step(cx - 14.0, dy, "E32", 7.8))
        out.append(svg)
    elif key == "action_cond":
        svg, _ = action_stack(cx - 15.0, dy, 7.8, cx - 8.7, 30, ["yConveyor1 · ¬xAt1"], size=1.88,
                              minh=5.2)
        out.append(step(cx - 15.0, dy, "E51", 7.8))
        out.append(svg)
    elif key == "jump":
        out.append(line(cx - 8, dy - 8.6, cx - 8, dy + 0.6, INK, 0.4))
        out.append(line(cx - 8, dy - 8.6, cx - 8, dy + 0.6, INK, 0.4))
        out.append(hbar(cx - 8, dy - 4.2, 8.0))
        out.append(cond_block(cx - 2.8, dy - 4.2, "c", 10, size=1.9))
        out.append(vlink(cx - 8, dy - 4.2, dy + 1.6))
        out.append(jump_symbol(cx - 8, dy + 5.4, "E31", w=11.0, h=7.0, size=2.35))
    elif key == "return":
        out.append(jump_symbol(cx - 15.0, dy + 1.0, "E0", w=9.6, h=6.8, size=2.15))
        out.append(hlink(cx - 9.7, cx + 0.8, dy + 1.0))
        out.append(step(cx + 6.2, dy + 1.0, "E0", 7.8, initial=True))
    else:  # lectura
        out.append(step(cx, y + 4.3, "E", 5.4, label_size=2.25))
        out.append(vlink(cx, y + 7.0, y + 9.3))
        out.append(hbar(cx, y + 9.3, 8.0))
        out.append(cond_block(cx + 5.0, y + 9.3, "si cond", 16, size=1.85))
        out.append(vlink(cx, y + 9.3, y + 14.9))
        out.append(step(cx, y + 17.8, "E+1", 5.4, label_size=2.05))
    return "".join(out)


def legend_svg(content_legend: dict) -> tuple[str, float, float]:
    symbols = content_legend["symbols"]
    extra = {
        "key": "reading", "name": "Lectura de la secuencia",
        "desc": "La etapa inferior se activa y la superior se desactiva cuando, estando activa la primera, se cumple la receptividad de la transición.",
    }
    items = list(symbols) + [extra]
    cw, ch, gx, gy = 45.2, 38.6, 1.16, 1.2
    W = 6 * cw + 5 * gx
    H = 2 * ch + gy
    out: list[str] = []
    for i, it in enumerate(items[:12]):
        r, c = divmod(i, 6)
        x = c * (cw + gx)
        y = r * (ch + gy)
        cx = x + cw / 2
        out.append(rect(x, y, cw, ch, fill="#fbfdfe", stroke="#d7e2e8", sw=0.3, rx=1.8))
        # número de celda
        out.append(circle(x + 4.0, y + 4.0, 1.65, fill=LIGHT, stroke="none", sw=0))
        out.append(svg_text(x + 4.0, y + 4.72, str(i + 1), 1.9, PETROL, weight="bold", anchor="middle"))
        key = it.get("key", "reading")
        if key in ("and_divergence", "and_convergence"):
            b, bw, bh = badge(x + cw - 2.5, y + 2.5, "no usada en SFC activos", size=1.72,
                              fill="#fef3c7", color=AMBER, pad_x=1.4, pad_y=0.55, anchor="end")
            out.append(b)
        out.append(_legend_symbol(key, cx, y + 1.0))
        out.append(svg_text(x + 2.8, y + 23.6, it["name"], 2.20, PETROL, weight="bold"))
        t, _ = wrapped_text(x + 2.8, y + 25.4, it["desc"], cw - 5.6, size=1.78, lead=2.05, color=MUTED)
        out.append(t)
    return svg_doc(W, H, "".join(out)), W, H


# ===========================================================================
# Arquitectura jerárquica y trazabilidad
# ===========================================================================

def arch_diagram_svg() -> tuple[str, float, float]:
    W, H = 277.0, 69.0
    b: list[str] = []
    # Marco exterior G0
    b.append(rect(0, 0, W, H, fill="#ffffff", stroke=PETROL, sw=0.5, rx=2.6))
    b.append(rect(0.25, 0.25, W - 0.5, 8.6, fill=PETROL, stroke="none", sw=0, rx=2.4))
    b.append(rect(0.25, 5.0, W - 0.5, 3.85, fill=PETROL, stroke="none", sw=0))
    b.append(svg_text(4.5, 5.85, "G0 · Supervisión y seguridad", 2.85, "#ffffff", weight="bold"))
    b.append(svg_text(66.0, 5.8, "ST_Proyecto · PROGRAM (ST) · MainTask t#20 ms · GRAFCET derivado de la lógica de supervisión",
                      2.05, "#dbeafe"))
    b.append(svg_text(W - 4.0, 5.8, "Prioridad máxima de emergencia · H = habilitación de salidas", 2.05, "#dbeafe",
                      anchor="end"))

    # G_MODO
    b.append(rect(4.5, 11.6, 186.0, 53.2, fill="#f4f9fb", stroke=TEAL, sw=0.4, rx=2.2))
    b.append(svg_text(8.8, 17.2, "G_MODO · Modo de marcha", 2.65, PETROL, weight="bold"))
    b.append(svg_text(192.0 - 3.0, 17.1, "ModoMarcha · PROGRAM (SFC) · MainTask · E0..E3", 2.0, MUTED, anchor="end"))
    # G_AUTO / G_MANUAL
    for (x, title, pou, l1, l2, cond) in (
        (9.0, "G_AUTO · Funcionamiento automático", "FB_AUTO · instancia GVL.fbAuto",
         "E30..E41 · cadena fija de 12 etapas: PB → P1 → P2 → P3 → PB", "Decide en E41: salto a E30 (fin/reset) o E31 (nueva caja)",
         "ST_Proyecto lo invoca si ModoMarcha.E2.x ∧ ¬xParoActivo"),
        (98.0, "G_MANUAL · Funcionamiento manual (receta HMI)", "FB_MANUAL · instancia GVL.fbManual",
         "E40..E81 · 15 etapas · 4 ramas OR desde E43 (P1, P2, P3, cierre)", "Repite pieza mientras HMI_i > 0 y Num_Lotes < 5",
         "ST_Proyecto lo invoca si ModoMarcha.E3.x ∧ ¬xParoActivo"),
    ):
        b.append(rect(x, 20.4, 82.5, 20.0, fill="#ffffff", stroke=TEAL, sw=0.35, rx=1.8))
        b.append(svg_text(x + 3.2, 25.2, title, 2.25, PETROL, weight="bold"))
        b.append(svg_text(x + 3.2, 29.0, pou, 1.95, TEAL, weight="bold", mono=True))
        b.append(svg_text(x + 3.2, 32.6, l1, 1.85, DARK))
        b.append(svg_text(x + 3.2, 35.9, l2, 1.85, DARK))
        b.append(svg_text(x + 3.2, 39.3, cond, 1.78, SOFT, style="italic"))
    # flechas de interacción hacia parciales
    b.append(line(50.2, 40.4, 50.2, 44.2, TEAL, 0.4))
    b.append(_arrow_head(50.2, 44.4, "down", 1.5, TEAL))
    b.append(line(139.2, 40.4, 139.2, 44.2, TEAL, 0.4))
    b.append(_arrow_head(139.2, 44.4, "down", 1.5, TEAL))
    b.append(text_lines(98.0, 40.9, ["", ""], 1.8))
    b.append(svg_text(94.8, 43.2, "consultan etapas .x de los parciales · los parciales se invocan desde ST_Proyecto",
                      1.78, SOFT, anchor="middle", style="italic"))

    # Parciales
    b.append(svg_text(8.8, 48.9, "GRAFCETs parciales · invocados por ST_Proyecto en cada scan si ¬xEmergenciaActiva ∧ ¬xParoActivo",
                      1.95, PETROL, weight="bold"))
    partials = [
        ("G_FLOOR_0", "FB_FLOOR_0 · GVL.fbFloor0", "E10 → E11 → E18"),
        ("G_FLOOR_1", "FB_FLOOR_1 · GVL.fbFloor1", "E12 → E13 → E19"),
        ("G_FLOOR_2", "FB_FLOOR_2 · GVL.fbFloor2", "E14 → E15 → E20"),
        ("G_FLOOR_3", "FB_FLOOR_3 · GVL.fbFloor3", "E16 → E17 → E21"),
        ("G_SALIDA", "FB_SALIDA · GVL.fbSalida", "E22..E26 · GOOD / NOK"),
    ]
    px, pw, pg = 9.0, 32.4, 2.25
    for i, (gid, pou, et) in enumerate(partials):
        x = px + i * (pw + pg)
        b.append(rect(x, 51.2, pw, 11.2, fill="#ffffff", stroke="#94a3b8", sw=0.3, rx=1.3))
        b.append(svg_text(x + pw / 2, 55.3, gid, 2.1, PETROL, weight="bold", anchor="middle"))
        b.append(svg_text(x + pw / 2, 58.4, pou, 1.62, MUTED, anchor="middle"))
        b.append(svg_text(x + pw / 2, 61.2, et, 1.68, DARK, anchor="middle"))

    # Columna derecha: G_HOMING y alcance
    b.append(rect(194.0, 11.6, 78.5, 25.5, fill="#fffaf3", stroke="#b45309", sw=0.4, rx=2.0, dash="1.4 0.9"))
    b.append(svg_text(197.5, 17.2, "G_HOMING · Búsqueda de planta baja", 2.45, "#92400e", weight="bold"))
    b.append(svg_text(197.5, 21.0, "Derivado de la ecuación de yDown", 2.0, "#92400e", weight="bold"))
    b.append(svg_text(197.5, 24.5, "ST_Proyecto · sin SFC propio · H0 / H1", 1.9, MUTED, mono=True))
    t, _ = wrapped_text(197.5, 27.6,
                        "Activo con ModoMarcha.E0 y fbAuto.E30 o fbManual.E40: yDown si ¬xAt0_Low (inhibido si H = 0).",
                        71.5, size=1.85, color=DARK, lead=2.3)
    b.append(t)
    b.append(rect(194.0, 40.0, 78.5, 24.8, fill=PALE, stroke=BORDER, sw=0.3, rx=2.0))
    b.append(svg_text(197.5, 45.2, "Alcance de la trazabilidad", 2.3, PETROL, weight="bold"))
    scope = [
        "8 SFC activos dibujados: ModoMarcha, FB_AUTO, FB_MANUAL, FB_FLOOR_0..3 y FB_SALIDA.",
        "Derivados de ST_Proyecto: G0 y G_HOMING (yDown). Parciales §9 sin SFC propio: G_Elevador/G_Caja/G_Rechazo (yUp/yDown/yLoad en FB_AUTO/FB_MANUAL; pusher en FB_SALIDA E24-E25).",
        "Copias legacy no invocadas (no se dibujan): PLC_AUTO, PLC_MANUAL, FLOOR_0..3, SALIDA.",
    ]
    nt, _ = bullet_notes(197.5, 47.8, 71.5, scope, size=1.68, gap=0.45)
    b.append(nt)
    return svg_doc(W, H, "".join(b)), W, H


# ===========================================================================
# GEMMA de referencia (Enunciado §8)
# ===========================================================================

def _gemma_box(cx, cy, gid, label, kind="A", w=28.0, h=12.0) -> str:
    if kind == "F":
        fill, stroke, col = LIGHT, TEAL, PETROL
    elif kind == "D":
        fill, stroke, col = RED_LIGHT, RED, RED
    else:
        fill, stroke, col = "#f8fafc", "#475569", PETROL
    if gid == "F1":
        fill, stroke, sw = "#d9eef2", PETROL, 0.65
    else:
        sw = 0.42
    out = [rect(cx - w / 2, cy - h / 2, w, h, fill=fill, stroke=stroke, sw=sw, rx=1.8)]
    out.append(svg_text(cx, cy - 1.3, gid, 2.85, col, weight="bold", anchor="middle"))
    lines = wrap(label, w - 3.2, 1.72)
    if len(lines) > 2:
        lines = lines[:2]
    top = cy + 0.4
    for i, ln in enumerate(lines):
        out.append(svg_text(cx, top + 1.95 + i * 2.15, ln, 1.72, DARK, anchor="middle"))
    return "".join(out)


def gemma_diagram_svg() -> tuple[str, float, float]:
    W, H = 277.0, 108.0
    b: list[str] = []
    # --- autobús de emergencia (izquierda) ---
    b.append(line(8.5, 14, 8.5, 92, RED, 0.5))
    b.append(hlink(8.5, 18.0, 92, color=RED, w=0.5))
    b.append(svg_text(5.6, 54, "xEmergency = 1 · desde cualquier estado (prioridad máxima)", 1.85, RED,
                      weight="bold", anchor="middle",
                      extra='transform="rotate(-90 5.6 54)"'))
    # --- cajas ---
    b.append(_gemma_box(32, 24, "A6", "Puesta en marcha (homing)", "A"))
    b.append(_gemma_box(98, 24, "A1", "Reposo inicial (CI)", "A"))
    b.append(_gemma_box(190, 24, "F1", "Producción normal", "F", w=34))
    b.append(_gemma_box(250, 24, "A3", "Stop en estado determinado", "A"))
    b.append(_gemma_box(32, 60, "A5", "Preparación tras fallo", "A"))
    b.append(_gemma_box(116, 60, "A2", "Reset en fin de ciclo", "A"))
    b.append(_gemma_box(165, 60, "F3", "Maniobras de cierre", "F"))
    b.append(_gemma_box(250, 60, "A4", "Parada obtenida", "A"))
    b.append(_gemma_box(32, 92, "D1", "Emergencia (seta)", "D"))
    b.append(_gemma_box(86, 92, "D2", "Diagnóstico / fallo", "D"))

    # --- enlaces con sus transiciones ---
    # A6 -> A1
    b.append(hlink(46, 84, 24))
    b.append(vbar(65, 24, 9.2))
    b.append(svg_text(65, 16.9, "CI alcanzadas", 1.95, INK, anchor="middle"))
    # A1 -> F1
    b.append(hlink(112, 173, 24))
    b.append(vbar(142.5, 24, 9.2))
    b.append(svg_text(142.5, 16.9, "↑Start ∧ CI ∧ receta válida", 1.95, INK, anchor="middle"))
    # F1 -> A3
    b.append(hlink(207, 236, 24))
    b.append(vbar(221.5, 24, 9.2))
    b.append(svg_text(221.5, 16.9, "↑xStop", 1.95, INK, anchor="middle"))
    # A3 -> A4
    b.append(vlink(250, 30, 54))
    b.append(hbar(250, 42, 9.2))
    b.append(svg_text(243.4, 42.8, "punto seguro", 1.92, INK, anchor="end"))
    # F1 -> A2 (sale del borde inferior de F1 y entra por la parte superior de A2)
    b.append(path([(200, 30), (200, 44), (122, 44), (122, 54)], arrow=True))
    b.append(vbar(164, 44, 9.2))
    b.append(svg_text(164, 36.6, "↑Reset", 1.95, INK, anchor="middle"))
    # A2 -> F3
    b.append(hlink(130, 151, 60))
    b.append(vbar(140.5, 60, 9.2))
    b.append(svg_text(140.5, 52.9, "fin lote/caja", 1.95, INK, anchor="middle"))
    # F3 -> A4
    b.append(hlink(179, 236, 60))
    b.append(vbar(209, 60, 9.2))
    b.append(svg_text(209, 52.9, "fin maniobras cierre", 1.95, INK, anchor="middle"))
    # A4 -> F1 (lane y=11, x=266.5)
    b.append(path([(264, 57.5), (266.5, 57.5), (266.5, 11), (190, 11), (190, 17.8)], arrow=True,
                  color=TEAL, w=0.45))
    b.append(svg_text(222, 9.3, "↑Start · misma caja", 1.95, TEAL, weight="bold", anchor="middle"))
    # A4 -> A1 (lane y=5, x=271.5)
    b.append(path([(264, 63.0), (271.5, 63.0), (271.5, 5), (104, 5), (104, 17.8)], arrow=True,
                  color=PETROL, w=0.45))
    b.append(svg_text(172, 3.4, "A4 → A1 · condiciones iniciales (rama Reset)", 1.95, PETROL,
                      weight="bold", anchor="middle"))
    # A5 -> A6
    b.append(vlink(32, 54, 30))
    b.append(hbar(32, 42, 9.2))
    b.append(cond_block(37.4, 42, "xEmergency=0 ∧ no CI", 44, size=1.95))
    # D1 -> A5
    b.append(vlink(32, 86, 66))
    b.append(hbar(32, 76, 9.2))
    b.append(cond_block(37.2, 76, "xEmergency=0 ∧ sin fallo", 19.5, size=1.88))
    # D1 -> D2
    b.append(hlink(46, 72, 92))
    b.append(vbar(59, 92, 9.2))
    b.append(cond_block(59, 83.0, "fallo persiste tras rearme", 27, size=1.85, anchor="middle"))
    # D2 -> A5 (transición en la subida x=58)
    b.append(path([(80, 86), (80, 74), (58, 74), (58, 60), (46, 60)], arrow=True))
    b.append(hbar(58, 67, 9.2))
    b.append(cond_block(63.8, 67, "fallo resuelto ∧ xEmergency=0", 29, size=1.85))
    # F1 -> D2 (tramo horizontal por y=33; transición en la bajada x=96)
    b.append(path([(188, 30), (188, 33), (96, 33), (96, 86)], arrow=True))
    b.append(hbar(96, 50, 9.2))
    b.append(cond_block(89.4, 50, "fallo de proceso (A03/A07/A10)", 29, anchor="end", size=1.85))
    # --- banda inferior ---
    b.append(rect(58, 100.6, 219, 6.2, fill=RED_LIGHT, stroke=RED, sw=0.3, rx=1.4))
    b.append(svg_text(62, 104.7,
                      "D1 se activa desde cualquier estado si xEmergency = 1 · D1 → A5 al liberar la seta sin fallo · D1 → D2 si el fallo persiste · F1 → D2 por fallo de proceso",
                      1.78, RED))
    # --- leyenda de colores ---
    b.append(rect(14, 1.2, 13.0, 4.2, fill="#f8fafc", stroke="#475569", sw=0.3, rx=1.0))
    b.append(svg_text(20.5, 4.1, "A1..A6", 1.65, PETROL, weight="bold", anchor="middle"))
    b.append(rect(28.2, 1.2, 13.0, 4.2, fill=LIGHT, stroke=TEAL, sw=0.3, rx=1.0))
    b.append(svg_text(34.7, 4.1, "F1, F3", 1.65, PETROL, weight="bold", anchor="middle"))
    b.append(rect(42.4, 1.2, 13.0, 4.2, fill=RED_LIGHT, stroke=RED, sw=0.3, rx=1.0))
    b.append(svg_text(48.9, 4.1, "D1, D2", 1.65, RED, weight="bold", anchor="middle"))
    b.append(svg_text(58.5, 4.2, "Modelo de referencia del enunciado §8; la implementación real se resume en la tabla inferior",
                      1.75, SOFT, style="italic"))
    return svg_doc(W, H, "".join(b)), W, H


# ===========================================================================
# G0 · Secuencia de rearme (página de detalle)
# ===========================================================================

def g0_rearm_flow_svg() -> tuple[str, float, float]:
    W, H = 277.0, 48.0
    b: list[str] = []
    # pasos
    b.append(step(34, 15.5, "S4", 10.5, fill=RED_LIGHT, stroke=RED))
    b.append(step(128, 15.5, "S5", 10.5))
    b.append(step(232, 15.5, "S0", 10.5, initial=True))
    # enlaces
    b.append(hlink(39.25, 122.75, 15.5))
    b.append(vbar(82, 15.5, 9.0))
    b.append(cond_block(82, 5.0, "xEmergencyStop ∧ ¬xResetEmergenciaPendiente", 80, size=1.95,
                        anchor="middle", label="seta liberada", label_size=1.8))
    b.append(hlink(133.25, 226.75, 15.5))
    b.append(vbar(181, 15.5, 9.0))
    b.append(cond_block(181, 5.0, "TRUE (scan siguiente)", 80, size=1.95, anchor="middle",
                        label="xEmergenciaActiva := FALSE", label_size=1.8))
    # cajas explicativas
    cards = [
        (8, 70, "Seta pulsada · prioridad máxima", RED, RED_LIGHT,
         "xEmergenciaActiva := TRUE; xResetEmergenciaPendiente := FALSE; H = 0 → 16 salidas de ST_Proyecto a cero (yEmitter1..3 pueden seguir hasta 2 s, obs. 11). No se ejecutan modos, producción ni parciales."),
        (86, 92, "Rearme en un scan (S5)", PETROL, PALE,
         "xResetEmergenciaPendiente := TRUE; pulso SFCReset en fbAuto, fbManual, fbFloor0..3, fbSalida y ModoMarcha; reset de las variables de estado."),
        (188, 89, "Reposo / condiciones iniciales (S0)", PETROL, LIGHT,
         "xEmergenciaActiva := FALSE en el scan siguiente; los SFC quedan en E0/E30/E40/E10/E12/E14/E16/E22. Sin rearranque automático: hace falta Start."),
    ]
    for x, w, title, col, bg, text in cards:
        b.append(rect(x, 25.5, w, 22.0, fill=bg, stroke=BORDER, sw=0.3, rx=1.8))
        b.append(rect(x, 25.5, 1.8, 22.0, fill=col, stroke="none", sw=0, rx=0.7))
        b.append(svg_text(x + 5.0, 30.6, title, 2.15, col, weight="bold"))
        t, _ = wrapped_text(x + 5.0, 32.4, text, w - 8.5, size=1.92, color=DARK, lead=2.35)
        b.append(t)
    return svg_doc(W, H, "".join(b)), W, H


# ===========================================================================
# Motivo GRAFCET de la portada
# ===========================================================================

def cover_motif_svg() -> tuple[str, float, float]:
    W, H = 174.0, 100.0
    b: list[str] = []
    b.append(rect(0, 0, W, H, fill="#f4f9fb", stroke="#d7e2e8", sw=0.35, rx=3.0))
    b.append(svg_text(6, 7.0, "Síntesis del ciclo automático · G_AUTO (FB_AUTO)", 2.55, PETROL, weight="bold"))
    b.append(svg_text(W - 6, 7.0, "E30 → E35 · continúa en E36..E41", 1.95, MUTED, anchor="end", mono=True))

    X = 58.0
    S = 7.6
    chain = [
        ("E30", 14.5, ["Inicial (CI)", "Homing: yDown si (E0 ∧ ¬xAt0_Low)"], None),
        ("E31", 28.5, ["yConveyor0 · xAtEntry"], "(xAuto)"),
        ("E32", 42.5, ["yLoad"], "FlancoF_AtEntry.Q"),
        ("E33", 56.5, ["yUp"], "FlancoR_AtElevator.Q"),
        ("E34", 70.5, ["yConveyor1", "↓Vision1 → xCajaNok:=1"], "xAt1_Low"),
        ("E35", 84.5, ["yUp"], "xAt1 AND E34.t >= T#2S"),
    ]
    ys = {sid: y for sid, y, _, _ in chain}
    for i, (sid, y, acts, prev_cond) in enumerate(chain):
        b.append(step(X, y, sid, S, initial=(sid == "E30")))
        if prev_cond is not None:
            yp = chain[i - 1][1]
            yt = (yp + y) / 2
            b.append(vlink(X, yp + S / 2, y - S / 2))
            b.append(hbar(X, yt, 10.5))
            b.append(cond_block(X - 6.6, yt, prev_cond, 36, anchor="end", size=2.05))
        svg, _ = action_stack(X, y, S, X + 8.0, 58, acts, size=2.15, gap=1.1, minh=5.2)
        b.append(svg)
    # vector de sección derecha
    rx = 134.0
    b.append(line(rx - 5, 12, rx - 5, 92, BORDER, 0.3))
    facts = [
        ("G0", "Supervisión y seguridad", "ST_Proyecto · derivado"),
        ("G_MODO", "Modo de marcha", "ModoMarcha · E0..E3"),
        ("G_AUTO", "Funcionamiento automático", "FB_AUTO · E30..E41"),
        ("G_MANUAL", "Funcionamiento manual", "FB_MANUAL · E40..E81"),
        ("Parciales", "G_FLOOR_0..3 · G_SALIDA", "G_HOMING derivado de yDown"),
    ]
    yy = 15.0
    for tag, name, pou in facts:
        b.append(svg_text(rx, yy, tag, 2.25, PETROL, weight="bold", mono=True))
        b.append(svg_text(rx, yy + 3.3, name, 1.95, DARK))
        b.append(svg_text(rx, yy + 6.3, pou, 1.72, MUTED, mono=True))
        yy += 14.2
    return svg_doc(W, H, "".join(b)), W, H
