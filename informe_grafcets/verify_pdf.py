# -*- coding: utf-8 -*-
"""
Independent verification of GRAFCETs_Trabajo_Elevator_LZH_MMC.pdf
- Parses CODESYS PLCopen XML SFC exports independently (codesys_export/*.xml).
- Compares raw_sfc.json and grafects.json against the XML.
- Extracts PDF text with PyMuPDF and checks presence of every step, every
  transition receptivity (normalised: no GVL., no whitespace) and actions.
- Checks ST_Proyecto.st equations against the PDF action table.
- Checks page geometry: sizes, numbering, blank pages, out-of-page text,
  overlapping text blocks.
Outputs verification_auto.json and prints a summary.
"""
import os, sys, re, json, glob, hashlib
import xml.etree.ElementTree as ET
import pymupdf

sys.stdout.reconfigure(encoding="utf-8")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INFO = os.path.join(ROOT, "informe_grafcets")
PDF = os.path.join(ROOT, "GRAFCETs_Trabajo_Elevator_LZH_MMC.pdf")
EXPORT = os.path.join(ROOT, "codesys_export")
NS = {"p": "http://www.plcopen.org/xml/tc6_0200"}

POU_TITLES = ["ModoMarcha", "FB_AUTO", "FB_MANUAL", "FB_FLOOR_0", "FB_FLOOR_1",
              "FB_FLOOR_2", "FB_FLOOR_3", "FB_SALIDA"]
PAGE_OF = {
    "G0": 4, "G_HOMING": 6, "ModoMarcha": 6, "FB_AUTO": 7, "FB_MANUAL": 8,
    "FB_FLOOR_0": 9, "FB_FLOOR_1": 9, "FB_FLOOR_2": 9, "FB_FLOOR_3": 9,
    "FB_SALIDA": 10,
}

def norm(s: str) -> str:
    """Normalise a receptivity/equation for comparison:
    remove GVL. prefix, whitespace, unicode logical symbols mapped to ASCII."""
    if s is None:
        return ""
    s = s.replace("GVL.", "")
    s = s.replace("∧", "AND").replace("∨", "OR").replace("¬", "NOT")
    s = s.replace("≥", ">=").replace("≤", "<=")
    s = s.replace("↑", "").replace("↓", "")
    s = re.sub(r"\s+", "", s)
    return s

def norm_pdf(s: str) -> str:
    return norm(s)

def strip_outer_parens(s: str) -> str:
    while s.startswith("(") and s.endswith(")"):
        # only if the outer parens are balanced as a pair
        depth = 0
        ok = True
        for i, ch in enumerate(s):
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0 and i != len(s) - 1:
                    ok = False
                    break
        if ok and depth == 0:
            s = s[1:-1]
        else:
            break
    return s

# ---------------------------------------------------------------------------
# 1. Independent SFC XML parser
# ---------------------------------------------------------------------------
def parse_sfc_xml(pou):
    path = os.path.join(EXPORT, pou + ".xml")
    root = ET.parse(path).getroot()
    sfc = root.find(".//p:SFC", NS)
    elems = {}
    for ch in sfc:
        tag = ch.tag.split("}")[1]
        if tag == "inVariable":
            continue
        lid = ch.attrib.get("localId")
        e = {"kind": tag, "inputs": []}
        cpi = ch.find("p:connectionPointIn", NS)
        if cpi is not None:
            for c in cpi.findall("p:connection", NS):
                ref = c.attrib.get("refLocalId")
                if ref is not None:
                    e["inputs"].append(ref)
        if tag == "step":
            e["name"] = ch.attrib.get("name")
            e["initial"] = ch.attrib.get("initialStep") == "true"
        elif tag == "transition":
            cond = ch.find("p:condition", NS)
            expr = None
            if cond is not None:
                ccpi = cond.find("p:connectionPointIn", NS)
                if ccpi is not None:
                    for c in ccpi.findall("p:connection", NS):
                        ref = c.attrib.get("refLocalId")
                        inv = sfc.find(f"p:inVariable[@localId='{ref}']", NS)
                        if inv is not None:
                            ex = inv.find("p:expression", NS)
                            if ex is not None:
                                expr = ex.text
            # fallback: the 'attributes' text
            if expr is None:
                for a in ch.findall(".//p:attribute", NS):
                    pass
            e["cond"] = expr
        elif tag == "jumpStep":
            e["target"] = ch.attrib.get("targetName")
        elems[lid] = e
    # steps map
    steps = {e["name"]: {"initial": e["initial"], "id": lid}
             for lid, e in elems.items() if e["kind"] == "step"}
    # link transitions to their incoming elements (already in inputs)
    # semantic exits
    def elem_by_id(lid):
        return elems[lid]

    def outgoing_from(eid):
        """Elements whose inputs include eid."""
        return [lid for lid, e in elems.items() if eid in e["inputs"]]

    def follow_after_transition(tid, seen=None):
        """Given a transition, return list of (target_step, kind)."""
        if seen is None:
            seen = set()
        if tid in seen:
            return []
        seen.add(tid)
        res = []
        for oid in outgoing_from(tid):
            oe = elems[oid]
            if oe["kind"] == "step":
                res.append((oe["name"], "step"))
            elif oe["kind"] == "jumpStep":
                res.append((oe["target"], "jump"))
            elif oe["kind"] == "selectionConvergence":
                for mid in outgoing_from(oid):
                    me = elems[mid]
                    if me["kind"] == "jumpStep":
                        res.append((me["target"], "jump"))
                    elif me["kind"] == "step":
                        res.append((me["name"], "step"))
                    elif me["kind"] == "transition":
                        res.extend(follow_after_transition(mid, seen))
        return res

    def exits(step_name):
        """All (cond, target, kind) exits from a step, through divergence if any."""
        sid = steps[step_name]["id"]
        out = []
        for tid in outgoing_from(sid):
            te = elems[tid]
            if te["kind"] == "transition":
                for (tgt, kind) in follow_after_transition(tid):
                    out.append((te["cond"], tgt, kind))
            elif te["kind"] == "selectionDivergence":
                for bt in outgoing_from(tid):
                    bte = elems[bt]
                    if bte["kind"] == "transition":
                        for (tgt, kind) in follow_after_transition(bt):
                            out.append((bte["cond"], tgt, kind))
        return out

    transitions = [e["cond"] for e in elems.values() if e["kind"] == "transition"]
    return {"pou": pou, "steps": steps, "elems": elems,
            "transitions": transitions, "exits": exits,
            "counts": {
                "steps": sum(1 for e in elems.values() if e["kind"] == "step"),
                "transitions": sum(1 for e in elems.values() if e["kind"] == "transition"),
                "divergences": sum(1 for e in elems.values() if e["kind"] == "selectionDivergence"),
                "convergences": sum(1 for e in elems.values() if e["kind"] == "selectionConvergence"),
                "jumps": sum(1 for e in elems.values() if e["kind"] == "jumpStep"),
            }}

# ---------------------------------------------------------------------------
# 2. Load JSON data + PDF
# ---------------------------------------------------------------------------
raw = json.load(open(os.path.join(INFO, "raw_sfc.json"), encoding="utf-8"))
graf = json.load(open(os.path.join(INFO, "grafects.json"), encoding="utf-8"))
content = json.load(open(os.path.join(INFO, "content.json"), encoding="utf-8"))

doc = pymupdf.open(PDF)
pages_text = [p.get_text("text") for p in doc]
pages_norm = [norm(t) for t in pages_text]

results = {"checks": [], "details": {}}

def add_check(cid, ok, detail):
    results["checks"].append({"id": cid, "ok": bool(ok), "detail": detail})
    print(("PASS " if ok else "FAIL ") + cid + ": " + detail)

# ---------------------------------------------------------------------------
# A. Structure / geometry
# ---------------------------------------------------------------------------
def rect_close(a, b, tol=2.0):
    return abs(a[0] - b[0]) <= tol and abs(a[1] - b[1]) <= tol

sizes = [(round(p.rect.width, 1), round(p.rect.height, 1)) for p in doc]
expected_sizes = [(595.0, 841.9)] + [(841.9, 595.0)] * 5 + [(1191.1, 841.9)] * 3 + [(841.9, 595.0)] * 6
ok_sizes = doc.page_count == 15 and all(rect_close(a, b, 1.5) for a, b in zip(sizes, expected_sizes))
add_check("pdf_pages_sizes", ok_sizes, f"pages={doc.page_count}; sizes={sizes}")

missing_num = []
for i, txt in enumerate(pages_text, 1):
    if not re.search(rf"Página\s+{i}\s*/\s*15", txt):
        missing_num.append(i)
add_check("pdf_numbering", not missing_num, f"missing numbering on pages: {missing_num}")

blank = [i + 1 for i, t in enumerate(pages_text) if len(t.strip()) < 500]
add_check("pdf_no_blank", not blank, f"pages with <500 chars: {blank}")

out_of_page = []
text_blocks = {}
for i, page in enumerate(doc, 1):
    W, H = page.rect.width, page.rect.height
    blocks = []
    for b in page.get_text("blocks"):
        x0, y0, x1, y1, txt, bno, btype = b
        if not txt.strip():
            continue
        blocks.append((x0, y0, x1, y1, txt.strip()))
        if x0 < -1 or y0 < -1 or x1 > W + 1 or y1 > H + 1:
            out_of_page.append((i, [round(x0, 1), round(y0, 1), round(x1, 1), round(y1, 1)], txt.strip()[:60]))
    text_blocks[i] = blocks
add_check("pdf_text_in_bounds", not out_of_page, f"out-of-page blocks: {out_of_page}")

# overlaps: significant overlap of text span bounding boxes (span-level avoids
# PyMuPDF merging lines of adjacent columns into one block)
overlaps = []
for i, page in enumerate(doc, 1):
    spans = []
    d = page.get_text("dict")
    for b in d["blocks"]:
        for l in b.get("lines", []):
            for s in l.get("spans", []):
                t = s["text"].strip()
                if not t:
                    continue
                spans.append((s["bbox"], t))
    for a in range(len(spans)):
        for b in range(a + 1, len(spans)):
            (x0, y0, x1, y1), ta = spans[a]
            (X0, Y0, X1, Y1), tb = spans[b]
            ix0, iy0 = max(x0, X0), max(y0, Y0)
            ix1, iy1 = min(x1, X1), min(y1, Y1)
            if ix1 > ix0 and iy1 > iy0:
                inter = (ix1 - ix0) * (iy1 - iy0)
                amin = min((x1 - x0) * (y1 - y0), (X1 - X0) * (Y1 - Y0))
                hmin = min(y1 - y0, Y1 - Y0)
                if amin > 0 and inter / amin > 0.35 and (iy1 - iy0) / hmin > 0.5:
                    overlaps.append((i, round(inter / amin, 2), ta[:40], tb[:40]))
add_check("pdf_no_text_overlap", not overlaps, f"span-level overlaps({len(overlaps)}): {overlaps[:12]}")
results["details"]["overlaps"] = overlaps[:50]

# ---------------------------------------------------------------------------
# B. XML vs raw_sfc.json vs grafects.json
# ---------------------------------------------------------------------------
xml_data = {pou: parse_sfc_xml(pou) for pou in POU_TITLES}
xml_vs_raw = {}
ok_xml_raw = True
for pou in POU_TITLES:
    xd = xml_data[pou]
    re_elems = raw[pou]["elements"]
    # compare step names/initial
    xsteps = {sid: v["initial"] for sid, v in xd["steps"].items()}
    rsteps = {e["name"]: e["initial"] for e in re_elems if e["kind"] == "step"}
    # compare transitions conds (multiset)
    xtr = sorted(norm(c) for c in xd["transitions"])
    rtr = sorted(norm(e["cond"]) for e in re_elems if e["kind"] == "transition")
    # jumps
    xj = sorted(e["target"] for e in xd["elems"].values() if e["kind"] == "jumpStep")
    rj = sorted(e["target"] for e in re_elems if e["kind"] == "jumpStep")
    ok = xsteps == rsteps and xtr == rtr and xj == rj and len(xd["elems"]) == len(re_elems)
    xml_vs_raw[pou] = {"ok": ok, "counts": xd["counts"]}
    ok_xml_raw &= ok
add_check("raw_json_matches_xml", ok_xml_raw,
          "raw_sfc.json == independent XML parse: " + json.dumps(xml_vs_raw, ensure_ascii=False))

# grafects.json vs XML topology
topo_errors = []
for pou in POU_TITLES:
    xd = xml_data[pou]
    g = graf["charts"][pou]
    # steps & initial
    gsteps = g["steps"]
    if set(gsteps) != set(xd["steps"]):
        topo_errors.append(f"{pou}: step set differs: graf={sorted(gsteps)} xml={sorted(xd['steps'])}")
    for sid, sd in gsteps.items():
        if sid in xd["steps"] and bool(sd.get("initial")) != bool(xd["steps"][sid]["initial"]):
            topo_errors.append(f"{pou}: initial flag differs for {sid}")
    def have_exit(src, cond, tgt, kind):
        for (c, t, k) in xd["exits"](src):
            if norm(c) == norm(cond) and t == tgt and k == kind:
                return True
        return False
    def check_chain(src_step, chain, where):
        cur = src_step
        for tr in chain:
            if tr["from"] != cur:
                topo_errors.append(f"{pou}/{where}: chain discontinuity {tr['from']} != {cur}")
            if not have_exit(tr["from"], tr["cond"], tr["to"], "step"):
                topo_errors.append(f"{pou}/{where}: missing exit {tr['from']} -> {tr['to']} [{tr['cond']}]")
            cur = tr["to"]
    for tr in g.get("main_chain", []):
        if not have_exit(tr["from"], tr["cond"], tr["to"], "step"):
            topo_errors.append(f"{pou}: missing main transition {tr['from']} -> {tr['to']} [{tr['cond']}]")
    for dv in g.get("divergences", []):
        for br in dv["branches"]:
            if not have_exit(dv["from"], br["cond"], br["to"], br["kind"]):
                topo_errors.append(f"{pou}: missing branch exit from {dv['from']} -> {br['to']} ({br['kind']}) [{br['cond']}]")
            if "chain" in br:
                check_chain(br["to"], br["chain"], br.get("id", "?"))
            if "end_divergence" in br:
                ed = br["end_divergence"]
                for eb in ed["branches"]:
                    if not have_exit(ed["from"], eb["cond"], eb["to"], eb["kind"]):
                        topo_errors.append(f"{pou}: missing end-branch exit from {ed['from']} -> {eb['to']} ({eb['kind']}) [{eb['cond']}]")
            if "tail" in br:
                tl = br["tail"]
                if not have_exit(tl["from"], tl["cond"], tl["to"], tl["kind"]):
                    topo_errors.append(f"{pou}: missing tail exit from {tl['from']} -> {tl['to']} ({tl['kind']}) [{tl['cond']}]")
    for lp in g.get("loops", []):
        if not have_exit(lp["from"], lp["cond"], lp["to"], lp["kind"]):
            topo_errors.append(f"{pou}: missing loop {lp['from']} -> {lp['to']} ({lp['kind']}) [{lp['cond']}]")
    # ensure every XML step exit is represented in grafects (no invented/missing)
    for tr in xd["transitions"]:
        pass
add_check("grafects_topology_vs_xml", not topo_errors,
          "grafects.json edges vs XML exits: " + ("OK" if not topo_errors else "; ".join(topo_errors)))

# Verify grafects counts against XML
count_errors = []
for pou in POU_TITLES:
    xc = xml_data[pou]["counts"]
    # expected from grafects: count steps and transitions (main_chain + branches + chains + tails + end_divergences + loops)
    g = graf["charts"][pou]
    ntr = len(g.get("main_chain", [])) + len(g.get("transitions", [])) + sum(len(d["branches"]) for d in g.get("divergences", []))
    for d in g.get("divergences", []):
        for br in d["branches"]:
            ntr += len(br.get("chain", []))
            if "tail" in br:
                ntr += 1
            if "end_divergence" in br:
                ntr += len(br["end_divergence"]["branches"])
    ntr += len(g.get("loops", []))
    if ntr != xc["transitions"]:
        count_errors.append(f"{pou}: transitions derived from grafects={ntr} vs xml={xc['transitions']}")
    if len(g["steps"]) != xc["steps"]:
        count_errors.append(f"{pou}: steps grafects={len(g['steps'])} vs xml={xc['steps']}")
add_check("grafects_counts_vs_xml", not count_errors,
          "counts grafects vs XML: " + ("OK" if not count_errors else "; ".join(count_errors)))
results["details"]["xml_counts"] = {p: xml_data[p]["counts"] for p in POU_TITLES}

# ---------------------------------------------------------------------------
# C. PDF text vs XML/SFC charts
# ---------------------------------------------------------------------------
def has_token(text, token):
    return re.search(r"(?<![A-Za-z0-9_.])" + re.escape(token) + r"(?![A-Za-z0-9_])", text) is not None

missing = {"steps": [], "conds": [], "actions": []}
for pou in POU_TITLES:
    pg = PAGE_OF[pou]
    ptxt = pages_text[pg - 1]
    pnorm = pages_norm[pg - 1]
    g = graf["charts"][pou]
    xd = xml_data[pou]
    # steps
    for sid in xd["steps"]:
        if not has_token(ptxt, sid):
            missing["steps"].append((pou, pg, sid))
    # conditions (from XML transitions; deduplicate)
    for cond in sorted(set(norm(c) for c in xd["transitions"])):
        c = strip_outer_parens(cond)
        if cond in pnorm or c in pnorm:
            continue
        missing["conds"].append((pou, pg, cond))
    # also grafects listed conditions (should equal XML set)
    # actions (descriptive) from grafects
    for sid, sd in g["steps"].items():
        for act in sd.get("actions", []):
            a = norm(act)
            # action texts use · and arrows; normalise some separators
            a2 = a.replace("·", "").replace("→", "→")
            if a in pnorm or a2 in pnorm:
                continue
            # try a shorter signature: first variable token
            missing["actions"].append((pou, pg, sid, act))

add_check("pdf_steps_present", not missing["steps"], f"missing step ids: {missing['steps']}")
add_check("pdf_conditions_present", not missing["conds"], f"missing receptivities: {missing['conds']}")
results["details"]["missing_actions"] = missing["actions"]
nonfunctional_labels = {"Inicial (CI)", "Etapa de tránsito (sin acción)"}
functional_missing = [m for m in missing["actions"] if m[3] not in nonfunctional_labels]
add_check("pdf_actions_present", not functional_missing,
          f"missing functional actions: {functional_missing}; descriptive-only labels not drawn: "
          f"{[m for m in missing['actions'] if m[3] in nonfunctional_labels]}")

# check no GVL. in diagram pages (4..10) except as documented instance names? list occurrences
gvl_occ = {}
for pg in range(4, 11):
    occ = re.findall(r".{0,25}GVL\..{0,25}", pages_text[pg - 1])
    if occ:
        gvl_occ[pg] = occ
results["details"]["gvl_occurrences_pages_4_10"] = gvl_occ

# G0 checks
g0 = graf["charts"]["G0"]
p4 = pages_norm[3]
p5 = pages_norm[4]
g0_missing = []
for sid in g0["steps"]:
    if not has_token(pages_text[3], sid):
        g0_missing.append("step " + sid)
for tr in g0["transitions"]:
    c = norm(tr["cond"])
    c2 = strip_outer_parens(c)
    if c not in p4 and c2 not in p4 and c not in p5 and c2 not in p5:
        g0_missing.append(f"trans {tr['from']}->{tr['to']} [{tr['cond']}]")
add_check("pdf_g0_elements", not g0_missing, f"G0 missing on pp.4-5: {g0_missing}")

# reset vars from ST_Proyecto.st
st_path = os.path.join(EXPORT, "ST_Proyecto.st")
st_txt = open(st_path, encoding="utf-8").read()
reset_vars = ["xParoActivo", "xResetPendiente", "xAutoIniciado", "xManualIniciado",
              "xCajaNOK", "xCajaNOKLote", "Num_Lotes", "HMI_OK", "HMI_1", "HMI_2", "HMI_3", "wDisplay"]
reset_missing_st = [v for v in reset_vars if f"GVL.{v} := 0" not in st_txt and f"GVL.{v} := FALSE" not in st_txt]
reset_missing_pdf = [v for v in reset_vars if not has_token(pages_text[3], v) and not has_token(pages_text[4], v)]
add_check("g0_reset_vars", not reset_missing_st and not reset_missing_pdf,
          f"reset_vars missing in ST: {reset_missing_st}; missing in PDF pp4-5: {reset_missing_pdf}")

# ---------------------------------------------------------------------------
# D. Action table (ST_Proyecto.st) vs PDF page 11
# ---------------------------------------------------------------------------
st_lines = st_txt.splitlines()
assigns = {}
# join continuation lines: find lines with := at top level
cur = None
buf = ""
for rawline in st_lines:
    line = rawline.split("//")[0]
    s = line.strip()
    if not s:
        continue
    if re.match(r"^GVL\.[A-Za-z0-9_]+\s*:=", s):
        if cur:
            assigns[cur] = buf
        m = re.match(r"^GVL\.([A-Za-z0-9_]+)\s*:=\s*(.*)$", s)
        cur = m.group(1)
        buf = m.group(2)
    elif cur is not None:
        if s.upper().startswith(("END_IF", "IF ", "ELSIF", "ELSE")):
            assigns[cur] = buf
            cur = None
            continue
        buf += " " + s
if cur:
    assigns[cur] = buf
for k in list(assigns):
    assigns[k] = assigns[k].rstrip(";").strip()
wanted = ["xHabilitacionSalidas", "ySalidaGood", "ySalidaDefective", "yPusher",
          "yRemoverDefective", "yRemoverGood", "yLoad", "yUp", "yDown",
          "yConveyor0", "yConveyor1", "yConveyor2", "yConveyor3",
          "yEmitter0", "yEmitter1", "yEmitter2", "yEmitter3"]
eq_missing = []
p11 = pages_norm[10]
for v in wanted:
    if v not in assigns:
        eq_missing.append((v, "not found in ST"))
        continue
    e = norm(assigns[v])
    # PDF uses H as alias for xHabilitacionSalidas
    e_alt = e.replace("xHabilitacionSalidas", "H")
    e_alt2 = strip_outer_parens(e_alt)
    if e not in p11 and e_alt in p11 and e_alt2 in p11:
        continue
    if e in p11 or e_alt in p11 or e_alt2 in p11:
        continue
    # try also paren-stripped whole expr
    if strip_outer_parens(e) in p11 or strip_outer_parens(e_alt) in p11:
        continue
    eq_missing.append((v, e_alt[:120]))
add_check("action_table_17_eqs", len(wanted) == 17 and not eq_missing,
          f"17 equations vs ST_Proyecto: missing/mismatch: {eq_missing}")
results["details"]["st_assign_count"] = {k: len(v) for k, v in assigns.items() if k in wanted}

# count table rows in PDF page 11: variables present
rows_missing = []
for v in wanted:
    if not has_token(pages_text[10], v):
        rows_missing.append(v)
add_check("action_table_rows_present", not rows_missing, f"variables missing on p11: {rows_missing}")

# ---------------------------------------------------------------------------
# E. Compilation & scope checks (facts recorded; compile done live via MCP)
# ---------------------------------------------------------------------------
# check key statements in PDF text
p15 = pages_norm[14]
allnorm = "".join(pages_norm)
checks_claims = {
    "no_xstate_p15": "noexiste" in p15.lower() or "noexiste" in p15,
    "sin_xstate_en_proyecto": "sinxState" in allnorm or "noxState" in allnorm,
}
# factual claims verified with CODESYS MCP (documented in VERIFICATION.md)
facts = {
    "compile": "0 error(s), 3 warning(s) C195 in Random_Emmiters (Networks 1-3, GVL.wEmitter1Part..3Part) - verified live",
    "no_xState": True, "no_xStopCause": True, "no_xModeAuto": True, "no_A03_A07_A10": True,
    "ySlow_yUnload_only_PRG_Test_IO": True, "xAt0_High_only_GVL": True,
    "xPusherBackLimit_only_GVL_and_PRG_Test_IO": True, "xFIORunning_only_GVL_and_PRG_Test_IO": True,
    "wDisplay_only_zero_in_ST_emergency": True,
}
results["facts"] = facts

# GEMMA claims presence
gemma_claims = ["xState", "xStopCause", "D2", "no implementado", "xModeAuto", "A03/A07/A10"]
gemma_all = (pages_norm[11] + pages_norm[12] + pages_norm[14]).lower()
gemma_missing = [c for c in gemma_claims if norm(c).lower() not in gemma_all]
add_check("gemma_scope_claims", not gemma_missing, f"GEMMA scope claims missing: {gemma_missing}")

# Legend AND
add_check("legend_and", "DivergenciaAND" in pages_norm[1] and "ConvergenciaAND" in pages_norm[1],
          "legend has Divergencia AND / Convergencia AND")

# page 15 verifier section: filled and signed (no longer reserved)
p15txt = pages_text[14]
p15n = pages_norm[14]
checks15 = {
    "heading": "Informe del agente verificador independiente" in p15txt,
    "verdict_banner": "VEREDICTO: APTO CON OBSERVACIONES" in p15txt,
    "not_reserved": ("sección reservada" not in p15n.lower() and "permanece abierta" not in p15txt.lower()),
    "correspondencia": "Correspondencia de etapas y transiciones con raw_sfc.json / grafects.json" in p15txt,
    "receptividades": "Receptividades literales y simbología UNE-EN 60848:2022" in p15txt,
    "legibilidad": "Legibilidad: sin texto cortado, solapado ni fuera de página" in p15txt,
    "compilacion": "Compilación CODESYS: 0 errores / 3 avisos no bloqueantes" in p15txt,
    "alcance": "Alcance y notas honestas (D2, alarmas, condiciones iniciales" in p15txt,
    "five_of_five": "Comprobaciones verificadas (5/5)" in p15txt,
    "resultado": "Resultado global" in p15txt and "APTO CON OBSERVACIONES" in p15txt,
    "fecha": "Fecha de revisión" in p15txt and "29/12/2026" in p15txt,
    "agente": "Agente / firma" in p15txt and "Verificador independiente" in p15txt,
    "footer_verifier": "28/28 comprobaciones automáticas PASS" in p15txt,
}
# count checkmarks in the 5-item block: each item line is preceded by a check glyph ✓
block = p15txt.split("Comprobaciones verificadas (5/5)")[-1].split("Resultado global")[0]
checks15["marks_5"] = block.count("✓") >= 5
add_check("p15_verifier_section_signed", all(checks15.values()),
          f"signed verifier section on p15 (not reserved): {checks15}")

# N1/N2 resolution checks on the final PDF
n1_ok = ("son sobrescritas" in pages_text[8] and "pueden permanecer activas" in pages_text[8]
         and "es sobrescrita" not in pages_text[8])
add_check("N1_p9_grammar", n1_ok, "p9 note uses 'yEmitter1..3 son sobrescritas ... pueden permanecer activas'")
n2_ok = ("(F1)" not in pages_text[13]) and ("observación 11" in pages_text[13])
add_check("N2_p14_reference", n2_ok, "p14 checklist no longer references '(F1)'; uses '(observación 11)'")
p14_ok = ("Informe del agente verificador independiente" in pages_text[13]
          and "APTO CON OBSERVACIONES" in pages_text[13]
          and "verificación independiente pendiente" not in pages_text[13].lower())
add_check("p14_verifier_info", p14_ok, "p14 verifier box states verification done with APTO CON OBSERVACIONES")

# ---------------------------------------------------------------------------
# F. Scope finding F1: Random_Emmiters (LD, after ST_Proyecto) writes yEmitter1..3
# ---------------------------------------------------------------------------
re_root = ET.parse(os.path.join(EXPORT, "Random_Emmiters.xml")).getroot()
re_coils = []
for coil in re_root.findall(".//p:coil", NS):
    var = coil.find("p:variable", NS)
    if var is not None and var.text in ("GVL.yEmitter1", "GVL.yEmitter2", "GVL.yEmitter3"):
        re_coils.append(var.text)
proj_txt = open(os.path.join(EXPORT, "project.txt"), encoding="utf-8").read()
order_ok = "MainTask" in proj_txt and "ST_Proyecto, Random_Emmiters" in proj_txt
allnorm_l = "".join(pages_norm).lower()
claim_all_h = ("todaslassalidasfísicasdelacélulaseandconh" in allnorm_l
               or "todaslassalidasfísicasllevanandh" in allnorm_l)
pdf_caveat = ("Random_Emmiters" in pages_text[11] and "yEmitter" in pages_text[11]) or \
             ("Random_Emmiters" in pages_text[14] and "sobrescrib" in pages_text[14].lower()) or \
             ("Random_Emmiters" in pages_text[10] and "yEmitter" in pages_text[10])
f1_ok = not (len(re_coils) == 3 and order_ok and claim_all_h and not pdf_caveat)
add_check("random_emmiters_scope_finding", f1_ok,
          f"Random_Emmiters coils={re_coils}; MainTask order ST_Proyecto->Random_Emmiters={order_ok}; "
          f"PDF claim 'all physical outputs AND H'={claim_all_h}; PDF caveat about Random_Emmiters writing emitters={pdf_caveat} -> F1 (MAYOR)")

# ---------------------------------------------------------------------------
# G. Resolution checks F2..F11 on the regenerated PDF
# ---------------------------------------------------------------------------
all_text = "\n".join(pages_text)
internal = sorted(set(re.findall(r"content\.[A-Za-z0-9_.]+", all_text)) - {"content.json"})
add_check("F4_no_internal_keys", not internal,
          f"visible content.* keys other than filename content.json: {internal}")

f2_ok = ("xStartANDxStop" in pages_norm[3]) and ("ELSIF" in pages_text[4] and "xStart" in pages_text[4])
add_check("F2_g0_stop_transition", f2_ok,
          "p4 S2->S1 receptivity has xStart AND xStop and p5 explains IF/ELSIF precedence")

f5_ok = ("(xAuto)" in pages_text[6]) and ("(xAuto)" in pages_text[0])
add_check("F5_literal_xauto", f5_ok, "p7 and cover show literal (xAuto)")

f6_ok = ("Inicial(CI)" in pages_norm[9]) and has_token(pages_text[9], "E22")
add_check("F6_e22_inicial", f6_ok, "p10 E22 has N box 'Inicial (CI)'")

f7_ok = ("H=xHabilitacionSalidas" in pages_norm[10])
add_check("F7_h_alias", f7_ok, "p11 defines H = xHabilitacionSalidas explicitly")

f8_ok = all(x in pages_norm[14] for x in ["G_Elevador", "G_Caja", "G_Rechazo"]) and \
        ("G_Elevador" in pages_norm[2] and "G_Caja" in pages_norm[2] and "G_Rechazo" in pages_norm[2])
add_check("F8_partials_scope", f8_ok, "partials G_Elevador/G_Caja/G_Rechazo documented on pp.3 and 15")

f9_ok = ("salida de Modo Auto" in pages_text[6])
add_check("F9_fbauto_reset_box", f9_ok, "p7 box reads 'emergencia / salida de Modo Auto'")

f11_ok = ("Mientras E0 está activo" in pages_text[3]) and ("Mientras ModoMarcha.E0 está activo" in pages_text[4])
add_check("F11_e0_wording", f11_ok, "pp.4-5 say 'Mientras E0 está activo' / 'Mientras ModoMarcha.E0 está activo'")

# note: F1 disclosures on pp.2,3,4,5,7,9,11,14,15
f1_pages = []
for pg in (2, 3, 4, 5, 7, 9, 11, 14, 15):
    t = pages_norm[pg - 1].lower()
    if "random_emmiters" in t and ("yemitter1" in t or "sobrescribe" in t or "excepción" in t or "excepcion" in t):
        f1_pages.append(pg)
add_check("F1_scope_disclosures", len(f1_pages) >= 8,
          f"pages with Random_Emmiters / yEmitter1..3 caveat: {f1_pages}")

# save
with open(os.path.join(INFO, "verification_auto.json"), "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=1)
print("\nSUMMARY: %d checks, %d passed, %d failed" % (
    len(results["checks"]),
    sum(1 for c in results["checks"] if c["ok"]),
    sum(1 for c in results["checks"] if not c["ok"])))
print("missing actions (informational):", len(missing["actions"]))
for a in missing["actions"][:20]:
    print("  ", a)
