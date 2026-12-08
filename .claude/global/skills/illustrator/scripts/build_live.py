"""Lay out, check and build a live diagram page.

    python build_live.py <spec.json> <out.html> [--compare <older-spec.json>]

Spec kinds: flow (boxes and arrows; default), lifecycle, tables, waterfall. See references/live-spec.md.
The page is written only when no check fails, so a bad run never replaces the last good page.
"""
import argparse
import base64
import difflib
import json
import math
import os
import re
import sys
import unicodedata
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
NH, NW_MIN, NW_MAX = 54, 120, 240
problems = []          # (level, code, message, fix)


def flag(level, code, message, fix=""):
    problems.append((level, code, message, fix))


def units(text):
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in text or "")


def box_width(label, sub=""):
    need = max(units(label) * 7.4 + 30, units(sub) * 5.8 + 26)
    return int(min(NW_MAX, max(NW_MIN, math.ceil(need / 4) * 4)))


def label_width(text):
    return units(text) * 6.1 + 12


def near(name, names):
    hits = difflib.get_close_matches(name, list(names), n=3, cutoff=0.5)
    names = sorted(map(str, names))
    if hits:
        return "Did you mean " + ", ".join(hits) + "?"
    return "The ids are: " + ", ".join(names) + "." if len(names) <= 12 else "Use one of the ids in the spec."


# ---------------------------------------------------------------- geometry
def seg_hits(a, b, box, pad=0):
    x, y, w, h = box
    return (max(a[0], b[0]) > x - pad and min(a[0], b[0]) < x + w + pad
            and max(a[1], b[1]) > y - pad and min(a[1], b[1]) < y + h + pad)


def overlap(a, b, gap=0):
    return a[0] < b[0] + b[2] + gap and b[0] < a[0] + a[2] + gap and a[1] < b[1] + b[3] + gap and b[1] < a[1] + a[3] + gap


def segments(pts):
    return list(zip(pts, pts[1:]))


def crosses(s, t):
    (a, b), (c, d) = s, t
    if (a[0] == b[0]) == (c[0] == d[0]):
        return False
    v, h = (s, t) if a[0] == b[0] else (t, s)
    x, (y1, y2) = v[0][0], sorted((v[0][1], v[1][1]))
    y, (x1, x2) = h[0][1], sorted((h[0][0], h[1][0]))
    return x1 < x < x2 and y1 < y < y2


def shared_run(s, t):
    (a, b), (c, d) = s, t
    for ax in (0, 1):
        o = 1 - ax
        if a[o] == b[o] == c[o] == d[o]:
            return min(max(a[ax], b[ax]), max(c[ax], d[ax])) - max(min(a[ax], b[ax]), min(c[ax], d[ax])) > 6
    return False


def path_length(pts):
    return sum(abs(b[0] - a[0]) + abs(b[1] - a[1]) for a, b in segments(pts))


def tidy(pts):
    out = [pts[0]]
    for p in pts[1:]:
        if p != out[-1]:
            out.append(p)
    i = 1
    while i < len(out) - 1:                      # drop a point that sits on a straight run
        a, b, c = out[i - 1], out[i], out[i + 1]
        if (a[0] == b[0] == c[0]) or (a[1] == b[1] == c[1]):
            del out[i]
        else:
            i += 1
    return [[round(x, 1), round(y, 1)] for x, y in out]


# ---------------------------------------------------------------- routing
SLOTS = [0, 14, -14, 28, -28, 42, -42]


def port(box, side, k):
    x, y, w, h = box
    off = SLOTS[min(k, len(SLOTS) - 1)]
    return {"l": (x, y + h / 2 + off), "r": (x + w, y + h / 2 + off),
            "t": (x + w / 2 + off, y), "b": (x + w / 2 + off, y + h)}[side]


def shapes(A, B, sa, sb, ka, kb, level):
    """Candidate point lists from side sa of box A to side sb of box B, or nothing if that pairing makes no sense."""
    p, q = port(A, sa, ka), port(B, sb, kb)
    horiz = {"l": -1, "r": 1}
    vert = {"t": -1, "b": 1}
    if sa in horiz and sb in horiz and sa != sb:
        if (q[0] - p[0]) * horiz[sa] <= 8:
            return
        if B[1] + 8 <= p[1] <= B[1] + B[3] - 8:
            yield [p, (q[0], p[1])]
        elif A[1] + 8 <= q[1] <= A[1] + A[3] - 8:
            yield [(p[0], q[1]), q]
        else:
            mx = (p[0] + q[0]) / 2
            yield [p, (mx, p[1]), (mx, q[1]), q]
    elif sa in vert and sb in vert and sa != sb:
        if (q[1] - p[1]) * vert[sa] <= 8:
            return
        if B[0] + 8 <= p[0] <= B[0] + B[2] - 8:
            yield [p, (p[0], q[1])]
        elif A[0] + 8 <= q[0] <= A[0] + A[2] - 8:
            yield [(q[0], p[1]), q]
        else:
            my = (p[1] + q[1]) / 2
            yield [p, (p[0], my), (q[0], my), q]
    elif sa in horiz and sb in vert:
        if (q[0] - p[0]) * horiz[sa] > 8 and (p[1] - q[1]) * vert[sb] > 8:
            yield [p, (q[0], p[1]), q]
    elif sa in vert and sb in horiz:
        if (q[1] - p[1]) * vert[sa] > 8 and (p[0] - q[0]) * horiz[sb] > 8:
            yield [p, (p[0], q[1]), q]
    elif sa == sb:                               # around the outside: a loop back or a skip
        gap = 26 + 16 * level
        if sa in vert:
            y = (min(A[1], B[1]) - gap) if sa == "t" else (max(A[1] + A[3], B[1] + B[3]) + gap)
            yield [p, (p[0], y), (q[0], y), q]
        else:
            x = (min(A[0], B[0]) - gap) if sa == "l" else (max(A[0] + A[2], B[0] + B[2]) + gap)
            yield [p, (x, p[1]), (x, q[1]), q]


def route(edges, boxes):
    used = defaultdict(int)
    done = []
    centre = lambda b: (b[0] + b[2] / 2, b[1] + b[3] / 2)
    todo = [e for e in edges if "pts" not in e]
    todo.sort(key=lambda e: math.dist(centre(boxes[e["from"]]), centre(boxes[e["to"]])))
    for e in edges:
        if "pts" in e:
            e["pts"] = tidy(e["pts"])
            done.append(e["pts"])
    for e in todo:
        A, B = boxes[e["from"]], boxes[e["to"]]
        others = [b for k, b in boxes.items() if k not in (e["from"], e["to"])]
        if "exit" in e or "entry" in e:          # the author fixed the ports: one bend at most
            ex, en = e.get("exit", [1, .5]), e.get("entry", [0, .5])
            a = (A[0] + A[2] * ex[0], A[1] + A[3] * ex[1])
            b = (B[0] + B[2] * en[0], B[1] + B[3] * en[1])
            pts = [a, b] if a[0] == b[0] or a[1] == b[1] else [a, (a[0], b[1]) if ex[1] in (0, 1) else (b[0], a[1]), b]
            e["pts"] = tidy(pts)
            done.append(e["pts"])
            continue
        best = None
        for sa in "rblt":
            for sb in "ltrb":
                for level in (0, 1, 2):
                    for pts in shapes(A, B, sa, sb, used[e["from"], sa], used[e["to"], sb], level):
                        segs = segments(pts)
                        hits = sum(seg_hits(a, b, o, 6) for a, b in segs for o in others)
                        hits += sum(seg_hits(a, b, (o[0] + 1, o[1] + 1, o[2] - 2, o[3] - 2)) for a, b in segs for o in (A, B))
                        cross = sum(crosses(s, t) for s in segs for d in done for t in segments(d))
                        runs = sum(shared_run(s, t) for s in segs for d in done for t in segments(d))
                        cost = (hits * 1e5 + runs * 600 + cross * 160 + path_length(pts) + 44 * (len(pts) - 2)
                                + 30 * (sa == sb) + 5 * (abs(SLOTS[min(used[e["from"], sa], 6)]) + abs(SLOTS[min(used[e["to"], sb], 6)])))
                        if best is None or cost < best[0]:
                            best = (cost, pts, sa, sb, hits)
                    if sa != sb:
                        break
        if best is None:
            flag("error", "route/none", f"No route found for {e['id']} ({e['from']} to {e['to']}).", "Move one of the two boxes apart.")
            e["pts"] = tidy([port(A, "r", 0), port(B, "l", 0)])
            continue
        _, pts, sa, sb, hits = best
        used[e["from"], sa] += 1
        used[e["to"], sb] += 1
        e["pts"] = tidy(pts)
        e["_sides"] = (sa, sb)
        done.append(e["pts"])
    for (node, side), k in used.items():         # a side can only carry so many lines
        length = boxes[node][3] if side in "lr" else boxes[node][2]
        if length < 32 + 14 * (k - 1):
            flag("warn", "port/crowded", f"{k} lines share one side of {node}, which has room for fewer.",
                 "Give the box a second row of neighbours, or enlarge it.")


def place_labels(edges, boxes, size):
    placed = []
    all_segs = [(e["id"], s) for e in edges for s in segments(e["pts"])]
    for e in edges:
        if not e.get("label"):
            continue
        w, h = label_width(e["label"]), 14
        segs = sorted(segments(e["pts"]), key=lambda s: -path_length(s))
        choice = None
        for a, b in segs:
            if path_length((a, b)) < 16:
                continue
            for f in (.5, .3, .7, .2, .8):
                cx, cy = a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f
                rect = (cx - w / 2, cy - h / 2, w, h)
                if any(overlap(rect, o, 2) for o in boxes.values()):
                    continue
                if any(overlap(rect, p, 2) for p in placed):
                    continue
                if any(i != e["id"] and seg_hits(s[0], s[1], rect, 3) for i, s in all_segs):
                    continue
                if rect[0] < 2 or rect[1] < 2 or rect[0] + w > size[0] - 2 or rect[1] + h > size[1] - 2:
                    continue
                choice = (cx, cy, rect)
                break
            if choice:
                break
        if not choice:
            a, b = segs[0]
            cx, cy = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            choice = (cx, cy, (cx - w / 2, cy - h / 2, w, h))
            flag("warn", "label/collision", f"The label \"{e['label']}\" on {e['id']} has no clear spot.",
                 "Move the boxes apart, shorten the label, or drop it only if both ends already say it.")
        e["labelAt"] = [round(choice[0], 1), round(choice[1], 1)]
        placed.append(choice[2])


# ---------------------------------------------------------------- kinds
LEGEND = {"external": "People and outside systems", "compute": "Servers and compute", "database": "Databases",
          "storage": "Storage", "management": "Management", "app": "Apps and services", "active": "In progress",
          "waiting": "Waiting", "decision": "Decision", "success": "Finished well", "failure": "Ended badly", "table": "Tables"}


def check_ids(spec, nodes, edges):
    ids = [n["id"] for n in nodes]
    for i in {i for i in ids if ids.count(i) > 1}:
        flag("error", "id/duplicate", f"The id {i} is used more than once.", "Give each box its own id.")
    eids = [e.setdefault("id", f"e{k + 1}") for k, e in enumerate(edges)]
    for i in {i for i in eids if eids.count(i) > 1}:
        flag("error", "id/duplicate", f"The link id {i} is used more than once.", "Give each link its own id.")
    good = []
    for e in edges:
        bad = [end for end in ("from", "to") if e.get(end) not in ids]
        for end in bad:
            flag("error", "edge/unknown-end", f"Link {e['id']} names a box that does not exist: {e.get(end)}.", near(str(e.get(end)), ids))
        if not bad and e["from"] == e["to"]:
            flag("error", "edge/self", f"Link {e['id']} starts and ends on {e['from']}.", "Describe it in the box's text.")
            bad = [1]
        if not bad:
            good.append(e)
    return good


def flow(spec):
    nodes, lanes, stages = spec.get("nodes", []), spec.get("lanes"), spec.get("stages")
    edges = check_ids(spec, nodes, spec.get("edges", []))
    groups, decor = [], []
    auto = [n for n in nodes if "pos" not in n]
    for n in nodes:
        n.setdefault("type", "app")
        if "pos" in n:
            w, h = n.get("size", [150, NH])
            n["box"] = [n["pos"][0], n["pos"][1], w, h]
    if auto:
        for n in auto:
            n["col"] = n.get("col", n.get("stage"))
            if n["col"] is None:
                flag("error", "layout/no-place", f"{n['id']} has no pos and no col (or stage).", "Give it a col number, counting from 0.")
                n["col"] = 0
        cols = sorted({n["col"] for n in auto})
        lane_ids = [l["id"] for l in lanes] if lanes else [None]
        for n in auto:
            if lanes and n.get("lane") not in lane_ids:
                flag("error", "layout/unknown-lane", f"{n['id']} names a lane that does not exist: {n.get('lane')}.", near(str(n.get("lane")), lane_ids))
                n["lane"] = lane_ids[0]
        width = {c: max(box_width(n["label"], n.get("sub", "")) for n in auto if n["col"] == c) for c in cols}
        gap = {}
        for a, b in zip(cols, cols[1:]):
            between = [label_width(e.get("label", "")) for e in edges
                       if {next((n["col"] for n in auto if n["id"] == e[k]), None) for k in ("from", "to")} == {a, b}]
            gap[b] = max([84] + [w + 40 for w in between])
        x, xs = 40 + (110 if lanes else 0), {}
        for c in cols:
            x += gap.get(c, 0)
            xs[c] = x
            x += width[c]
        right = x + 40
        y = 40 + (30 if stages else 0)
        for lane in lane_ids:
            mine = [n for n in auto if (n.get("lane") if lanes else None) == lane]
            rows = max([n.get("row", 0) for n in mine] + [0]) + 1
            top = y + (14 if lanes else 0)
            for n in mine:
                n["box"] = [xs[n["col"]], top + n.get("row", 0) * (NH + 44), width[n["col"]], NH]
            height = rows * NH + (rows - 1) * 44 + (28 if lanes else 0)
            if lanes:
                label = next(l.get("label", l["id"]) for l in lanes if l["id"] == lane)
                groups.append({"label": label, "kind": "lane", "box": [30, y, right - 60, height]})
            y += height + (22 if lanes else 44)
        for i, name in enumerate(stages or []):
            if i < len(cols):
                decor.append({"t": "text", "x": xs[cols[i]] + width[cols[i]] / 2, "y": 44, "text": name, "cls": "hdr", "anchor": "middle"})
    boxes = {n["id"]: n["box"] for n in nodes}
    for g in spec.get("groups", []):
        if "box" in g:
            groups.append({"label": g["label"], "kind": g.get("kind", "plain"), "box": g["box"]})
            continue
        members = [boxes[m] for m in g.get("members", []) if m in boxes]
        for m in g.get("members", []):
            if m not in boxes:
                flag("error", "group/unknown-member", f"Group \"{g['label']}\" names a box that does not exist: {m}.", near(m, boxes))
        if not members:
            continue
        pad = g.get("pad", 16)
        x1, y1 = min(b[0] for b in members) - pad, min(b[1] for b in members) - pad - 16
        x2, y2 = max(b[0] + b[2] for b in members) + pad, max(b[1] + b[3] for b in members) + pad
        frame = [x1, y1, x2 - x1, y2 - y1]
        for k, b in boxes.items():
            if k not in g["members"] and overlap(frame, b):
                flag("error", "group/outsider-inside", f"{k} is not in the group \"{g['label']}\" but sits inside its frame.",
                     "Move it out, or keep the group's members in one compact block.")
        groups.append({"label": g["label"], "kind": g.get("kind", "plain"), "box": frame})
    return nodes, edges, groups, decor


def lifecycle(spec):
    states = spec.get("states", [])
    ids = [s["id"] for s in states]
    main = spec.get("mainPath", [])
    for m in main:
        if m not in ids:
            flag("error", "lifecycle/unknown-state", f"mainPath names a state that does not exist: {m}.", near(m, ids))
    main = [m for m in main if m in ids]
    trans = check_ids(spec, states, spec.get("transitions", []))
    by = {s["id"]: s for s in states}
    for a, b in zip(main, main[1:]):
        if not any(t["from"] == a and t["to"] == b for t in trans):
            flag("error", "lifecycle/broken-path", f"mainPath goes from {a} to {b} but no transition does.", "Add the transition or fix mainPath.")
    for s in states:
        s.setdefault("type", "active")
        s["_w"] = box_width(s["label"], s.get("sub", ""))
        s["final"] = not any(t["from"] == s["id"] for t in trans)
    index = {m: i for i, m in enumerate(main)}
    arcs = [t for t in trans if t["from"] in index and t["to"] in index and index[t["to"]] != index[t["from"]] + 1]
    arcs.sort(key=lambda t: abs(index[t["to"]] - index[t["from"]]))
    levels = []
    for t in arcs:
        lo, hi = sorted((index[t["from"]], index[t["to"]]))
        lvl = next((i for i, taken in enumerate(levels) if all(hi <= a or lo >= b for a, b in taken)), len(levels))
        if lvl == len(levels):
            levels.append([])
        levels[lvl].append((lo, hi))
        t["_lvl"] = lvl
    base = 46 + (34 + 26 * len(levels) if levels else 0)
    x = 40
    for i, m in enumerate(main):
        if i:
            lab = next((t.get("label", "") for t in trans if t["from"] == main[i - 1] and t["to"] == m), "")
            x += max(96, label_width(lab) + 80)
        by[m]["box"] = [x, base, by[m]["_w"], NH]
        x += by[m]["_w"]
    top_used = defaultdict(int)
    for t in arcs:
        A, B = by[t["from"]]["box"], by[t["to"]]["box"]
        ya = base - 30 - 26 * t["_lvl"]
        ka, kb = top_used[t["from"]], top_used[t["to"]]
        top_used[t["from"]] += 1
        top_used[t["to"]] += 1
        p, q = port(A, "t", ka + 1), port(B, "t", kb + 1)
        t["pts"] = [p, (p[0], ya), (q[0], ya), q]
        t.setdefault("kind", "async")
    taken = []
    for s in states:
        if s["id"] in index:
            continue
        link = next((t for t in trans if s["id"] in (t["from"], t["to"]) and (t["to"] if t["from"] == s["id"] else t["from"]) in index), None)
        anchor = by[(link["to"] if link["from"] == s["id"] else link["from"])]["box"] if link else [40, base, 0, 0]
        row = 0
        while True:
            box = [anchor[0] + (anchor[2] - s["_w"]) / 2, base + NH + 64 + row * (NH + 44), s["_w"], NH]
            if not any(overlap(box, t, 24) for t in taken):
                break
            row += 1
        s["box"] = box
        taken.append(box)
    for s in states:
        s.pop("_w", None)
    if not spec.get("steps"):
        spec["steps"] = [{"title": f"{by[a]['label']} to {by[b]['label']}",
                          "text": next((t.get("note") or t.get("label", "") for t in trans if t["from"] == a and t["to"] == b), ""),
                          "edges": [t["id"] for t in trans if t["from"] == a and t["to"] == b][:1]} for a, b in zip(main, main[1:])]
    return states, trans, [], []


def tables(spec):
    tabs = spec.get("tables", [])
    names = {t["id"]: {c["name"] for c in t.get("columns", [])} for t in tabs}
    rels = spec.get("relationships")
    derived = []
    for t in tabs:
        t["type"] = "table"
        t["rows"] = t.pop("columns", [])
        seen = set()
        for c in t["rows"]:
            if c["name"] in seen:
                flag("error", "table/duplicate-column", f"{t['id']} lists the column {c['name']} twice.", "Remove one.")
            seen.add(c["name"])
            keys = [c["key"]] if isinstance(c.get("key"), str) else c.get("key", [])
            if "fk" in keys:
                ref = c.get("references", "")
                tab, _, col = ref.partition(".")
                if not ref:
                    flag("error", "table/fk-without-target", f"{t['id']}.{c['name']} is a foreign key with no references.", "Add references: \"table.column\".")
                elif tab not in names:
                    flag("error", "table/unknown-reference", f"{t['id']}.{c['name']} references a table that is not drawn: {tab}.", near(tab, names))
                elif col not in names[tab]:
                    flag("error", "table/unknown-reference", f"{t['id']}.{c['name']} references {ref}, but {tab} has no such column.", near(col, names[tab]))
                else:
                    derived.append({"from": t["id"], "to": tab, "label": c["name"], "fromCard": "many", "toCard": "one"})
        w = max([170, units(t["label"]) * 7.4 + 30] + [units(c["name"]) * 6.4 + units(c.get("type", "")) * 5.6 + 70 for c in t["rows"]])
        t["_size"] = [int(math.ceil(w / 4) * 4), 28 + 20 * len(t["rows"]) + 6]
    edges = check_ids(spec, tabs, rels if rels is not None else derived)
    for e in edges:
        for end in ("fromCard", "toCard"):
            if e.get(end) not in ("one", "many"):
                flag("error", "table/cardinality", f"Relationship {e['id']} does not say one or many at its {end[:-4]} end.", "State both ends; never guess.")
        e["startMark"], e["endMark"] = e.get("fromCard", "none"), e.get("toCard", "none")
    cols, rows = sorted({t.get("col", 0) for t in tabs}), sorted({t.get("row", 0) for t in tabs})
    cw = {c: max(t["_size"][0] for t in tabs if t.get("col", 0) == c) for c in cols}
    rh = {r: max(t["_size"][1] for t in tabs if t.get("row", 0) == r) for r in rows}
    xs, x = {}, 50
    for c in cols:
        xs[c] = x
        x += cw[c] + 130
    ys, y = {}, 60
    for r in rows:
        ys[r] = y
        y += rh[r] + 80
    cells = set()
    for t in tabs:
        cell = (t.get("row", 0), t.get("col", 0))
        if cell in cells:
            flag("error", "table/same-cell", f"Two tables share row {cell[0]}, col {cell[1]}.", "Give each table its own row and col.")
        cells.add(cell)
        w, h = t.pop("_size")
        t["box"] = [xs[cell[1]] + (cw[cell[1]] - w) / 2, ys[cell[0]], w, h]
    groups = []
    for tag in sorted({t["tag"] for t in tabs if t.get("tag")}):
        mine = [t for t in tabs if t.get("tag") == tag]
        b = [m["box"] for m in mine]
        frame = [min(v[0] for v in b) - 18, min(v[1] for v in b) - 34, 0, 0]
        frame[2] = max(v[0] + v[2] for v in b) + 18 - frame[0]
        frame[3] = max(v[1] + v[3] for v in b) + 18 - frame[1]
        if any(t.get("tag") != tag and overlap(frame, t["box"]) for t in tabs):
            flag("warn", "table/domain-not-drawn", f"The tables tagged \"{tag}\" do not form one block, so no band is drawn.",
                 "Put them in neighbouring rows and cols.")
        else:
            groups.append({"label": tag, "kind": "domain", "box": frame})
    return tabs, edges, groups, []


def waterfall(spec):
    spans, unit = spec.get("spans", []), spec.get("unit", "ms")
    ids = [s["id"] for s in spans]
    if spec.get("evidence") not in ("measured", "illustrative"):
        flag("error", "evidence/missing", "A timing diagram must say whether its numbers are measured or illustrative.",
             "Add \"evidence\": \"measured\" or \"illustrative\".")
    for i in {i for i in ids if ids.count(i) > 1}:
        flag("error", "id/duplicate", f"The id {i} is used more than once.", "Give each span its own id.")
    for s in spans:
        if "end" in s and "duration" in s and abs(s["start"] + s["duration"] - s["end"]) > 1e-6:
            flag("error", "span/disagree", f"{s['id']}: start + duration is not the end.", "Give end or duration, or make them agree.")
        if "end" not in s and "duration" in s:
            s["end"] = s["start"] + s["duration"]
        if "end" not in s:
            if s.get("status") != "incomplete":
                flag("error", "span/no-end", f"{s['id']} has no end and is not marked incomplete.", "Add end or duration, or status: incomplete.")
            s["end"] = s["start"]
        if s["end"] < s["start"]:
            flag("error", "span/backwards", f"{s['id']} ends before it starts.", "Check the two numbers.")
        if s.get("parent") and s["parent"] not in ids:
            flag("error", "span/unknown-parent", f"{s['id']} names a parent that does not exist: {s['parent']}.", near(s["parent"], ids))
            s["parent"] = None
    if not spans:
        return [], [], [], []
    t0, t1 = min(s["start"] for s in spans), max(s["end"] for s in spans)
    for s in spans:
        if s.get("status") == "incomplete":
            s["end"] = max(s["end"], t1)
    total = (t1 - t0) or 1
    kids = defaultdict(list)
    for s in spans:
        kids[s.get("parent")].append(s)
    ordered = []

    def walk(parent, depth):
        for s in sorted(kids[parent], key=lambda v: v["start"]):
            s["_depth"] = depth
            ordered.append(s)
            walk(s["id"], depth + 1)
    walk(None, 0)
    left, wide, top, pitch = 250, 760, 64, 30
    services = sorted({s.get("service", "") for s in spans})
    palette = ["#0b7fd1", "#7aa116", "#c98a00", "#8c4fff", "#e7157b", "#00a4a6", "#7d8998"]
    step = next(v * 10 ** math.floor(math.log10(total / 6)) for v in (1, 2, 2.5, 5, 10) if v * 10 ** math.floor(math.log10(total / 6)) >= total / 6)
    decor, t = [], 0
    bottom = top + len(ordered) * pitch
    while t <= total + 1e-9:
        x = left + t / total * wide
        decor += [{"t": "line", "x1": x, "y1": top - 8, "x2": x, "y2": bottom, "cls": "sep"},
                  {"t": "text", "x": x, "y": top - 14, "text": f"{t:g} {unit}", "cls": "tick", "anchor": "middle"}]
        t += step
    nodes = []
    for i, s in enumerate(ordered):
        length = s["end"] - s["start"]
        open_ = s.get("status") == "incomplete"
        nodes.append({
            "id": s["id"], "label": s["name"], "type": s.get("service") or "span", "shape": "bar", "depth": s["_depth"], "labelX": 40,
            "bracket": bool(kids[s["id"]]), "open": open_,
            "color": "#d13212" if s.get("status") == "error" else palette[services.index(s.get("service", "")) % len(palette)],
            "box": [round(left + (s["start"] - t0) / total * wide, 1), top + i * pitch + 5, round(length / total * wide, 1), 18],
            "dur": ("at least " if open_ else "") + f"{length:g} {unit}",
            "purpose": s.get("note") or (f"{'At least ' if open_ else ''}{length:g} {unit}, {length / total:.0%} of the total."
                                           + (" Includes the spans inside it." if kids[s['id']] else "")),
            "source": s.get("source", ""), "sub": s.get("service", "")})
    spec["_legend"] = [{"type": sv or "span", "label": sv or "Span", "count": sum(1 for s in spans if s.get("service", "") == sv),
                        "color": palette[i % len(palette)]} for i, sv in enumerate(services)]
    if not spec.get("steps"):
        leaves = sorted((s for s in ordered if not kids[s["id"]]), key=lambda s: s["start"] - s["end"])[:5]
        spec["steps"] = [{"title": f"{s['name']}: {'at least ' if s.get('status') == 'incomplete' else ''}{s['end'] - s['start']:g} {unit}",
                          "text": f"{(s['end'] - s['start']) / total:.0%} of the total time.", "nodes": [s["id"]], "edges": []} for s in leaves]
    spec["size"] = [left + wide + 110, bottom + 30]
    return nodes, [], [], decor


# ---------------------------------------------------------------- checks that apply to every kind
def lint(nodes, edges, groups, size, spec):
    boxes = {n["id"]: n["box"] for n in nodes}
    ids = list(boxes)
    bars = any(n.get("shape") == "bar" for n in nodes)
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            if not bars and overlap(boxes[a], boxes[b], 10):
                flag("error", "box/too-close", f"{a} and {b} overlap or sit less than 10 px apart.", "Move one of them.")
    for e in edges:
        segs = segments(e["pts"])
        for k, box in boxes.items():
            if k not in (e["from"], e["to"]) and any(seg_hits(a, b, box, 2) for a, b in segs):
                flag("error", "edge/through-box", f"Link {e['id']} ({e['from']} to {e['to']}) runs through {k}.",
                     "Move the box that is in the way, or give the link an exit and entry side.")
        if len(e["pts"]) > 4:
            flag("warn", "edge/bends", f"Link {e['id']} has {len(e['pts']) - 2} bends.", "Move a box so it needs fewer.")
        if any(0 < path_length(s) < 8 for s in segs):
            flag("warn", "edge/tiny-jog", f"Link {e['id']} has a jog shorter than 8 px.", "Line the two boxes up.")
        if units(e.get("label", "")) and len(e["label"].split()) > 3:
            flag("warn", "words/edge-label", f"The label \"{e['label']}\" is long for a line.", "One or two words; put the rest in a step.")
        at = e.get("labelAt")
        if at and not (4 <= at[0] <= size[0] - 4 and 4 <= at[1] <= size[1] - 4):
            flag("error", "label/off-canvas", f"The label on {e['id']} falls outside the picture.", "Widen the canvas or move the boxes.")
    cross = 0
    for i, a in enumerate(edges):
        for b in edges[i + 1:]:
            if {a["from"], a["to"]} & {b["from"], b["to"]}:
                continue
            for s in segments(a["pts"]):
                for t in segments(b["pts"]):
                    cross += crosses(s, t)
                    if shared_run(s, t):
                        flag("warn", "edge/shared-run", f"Links {a['id']} and {b['id']} run on top of each other.", "Move a box, or set exit and entry sides.")
    if cross:
        flag("warn", "edge/crossings", f"{cross} place(s) where two unrelated links cross.", "Reorder the boxes so the links do not cross.")
    for n in nodes:
        if not n.get("rows") and not n.get("shape") and len(n["label"].split()) > 5:
            flag("warn", "words/box-label", f"The box label \"{n['label']}\" is long.", "About four words; move detail to the sub line or purpose.")
        x, y, w, h = n["box"]
        if x < 0 or y < 0 or x + w > size[0] or y + h > size[1]:
            flag("error", "box/off-canvas", f"{n['id']} falls outside the picture.", "Widen the canvas or move it.")
    shown = 10 * min(1, 1040 / size[0])
    if shown < 6:
        flag("error", "text/too-small", f"At a normal window the smallest text would be {shown:.1f} px.", "Make the diagram narrower: more rows, fewer columns.")
    elif shown < 7.5:
        flag("warn", "text/small", f"At a normal window the smallest text would be {shown:.1f} px.", "Aim for a canvas no wider than about 1,400 px.")
    known = set(ids) | {e["id"] for e in edges}
    for i, s in enumerate(spec.get("steps", [])):
        for ref in list(s.get("edges", [])) + list(s.get("nodes", [])):
            if ref not in known:
                flag("error", "step/unknown-id", f"Step {i + 1} names an id that does not exist: {ref}.", near(ref, known))
        if not s.get("edges") and not s.get("nodes"):
            flag("error", "step/lights-nothing", f"Step {i + 1} (\"{s.get('title')}\") lights nothing.", "Name the links or boxes it is about.")
    for c in spec.get("chapters", []):
        for n in c.get("steps", []):
            if not 1 <= n <= len(spec.get("steps", [])):
                flag("error", "chapter/unknown-step", f"Chapter \"{c['title']}\" names step {n}, which does not exist.", "Use step numbers from 1.")
    if len((spec.get("answer") or {}).get("reasons", [])) > 4:
        flag("warn", "answer/too-many-reasons", "The answer card has more than four reasons.", "Keep the four that matter.")


def compare(scene, old):
    """Mark what changed since an older build of the same diagram; removed items come back as ghosts."""
    was = {n["id"]: n for n in old["nodes"]}
    steps = []
    for n in scene["nodes"]:
        o = was.pop(n["id"], None)
        if o is None:
            n["state"] = "added"
            steps.append({"title": f"Added: {n['label']}", "text": n.get("purpose", ""), "nodes": [n["id"]], "edges": []})
        elif any(o.get(k) != n.get(k) for k in ("label", "sub", "type", "purpose")):
            n["state"] = "changed"
            steps.append({"title": f"Changed: {n['label']}", "text": f"Was: {o['label']}" + (f", {o['sub']}" if o.get("sub") else "") + ".", "nodes": [n["id"]], "edges": []})
    for o in was.values():
        o["state"] = "removed"
        scene["nodes"].append(o)
        steps.append({"title": f"Removed: {o['label']}", "text": "No longer in the diagram; shown faded at its old place.", "nodes": [o["id"]], "edges": []})
    key = lambda e: (e["from"], e["to"], e.get("label", ""))
    name = {n["id"]: n["label"] for n in scene["nodes"]}
    old_edges = {key(e): e for e in old["edges"]}
    ids = {e["id"] for e in scene["edges"]}
    for e in scene["edges"]:
        if old_edges.pop(key(e), None) is None:
            e["state"] = "added"
            steps.append({"title": f"New link: {name[e['from']]} to {name[e['to']]}", "text": e.get("label", ""), "edges": [e["id"]], "nodes": []})
    for e in old_edges.values():
        e["state"] = "removed"
        while e["id"] in ids:
            e["id"] += "-old"
        ids.add(e["id"])
        scene["edges"].append(e)
        steps.append({"title": f"Removed link: {name[e['from']]} to {name[e['to']]}", "text": e.get("label", ""), "edges": [e["id"]], "nodes": []})
    first = len(scene["steps"]) + 1
    scene["steps"] += steps
    if steps:
        scene["chapters"].append({"title": "What changed", "steps": list(range(first, first + len(steps)))})
    return len(steps)


def build(spec):
    kind = spec.get("kind", "flow")
    maker = {"flow": flow, "lifecycle": lifecycle, "tables": tables, "waterfall": waterfall}.get(kind)
    if maker is None:
        flag("error", "spec/kind", f"Unknown kind: {kind}.", "Use flow, lifecycle, tables or waterfall.")
        return None
    nodes, edges, groups, decor = maker(spec)
    if any(p[0] == "error" for p in problems):
        return None
    boxes = {n["id"]: n["box"] for n in nodes}
    route(edges, boxes)
    if "size" not in spec:
        xs = [b[0] + b[2] for b in boxes.values()] + [g["box"][0] + g["box"][2] for g in groups] + [p[0] for e in edges for p in e["pts"]]
        ys = [b[1] + b[3] for b in boxes.values()] + [g["box"][1] + g["box"][3] for g in groups] + [p[1] for e in edges for p in e["pts"]]
        spec["size"] = [int(max(xs) + 40), int(max(ys) + 40)]
    place_labels(edges, boxes, spec["size"])
    lint(nodes, edges, groups, spec["size"], spec)
    legend = spec.get("_legend")
    if legend is None:
        kinds = [n["type"] for n in nodes]
        legend = [{"type": k, "label": LEGEND.get(k, k), "count": kinds.count(k)} for k in dict.fromkeys(kinds)]
    keep_n = ("id", "label", "sub", "type", "box", "purpose", "source", "rows", "final", "shape", "bracket", "open", "color", "dur", "depth", "labelX")
    keep_e = ("id", "from", "to", "label", "kind", "pts", "labelAt", "startMark", "endMark")
    return {"title": spec.get("title", "Diagram"), "kind": kind, "size": spec["size"], "evidence": spec.get("evidence"),
            "answer": spec.get("answer"), "groups": groups, "decor": decor,
            "nodes": [{k: n[k] for k in keep_n if k in n} for n in nodes],
            "edges": [{k: e[k] for k in keep_e if k in e} for e in edges],
            "steps": spec.get("steps", []), "chapters": spec.get("chapters", []), "legend": legend}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("spec")
    ap.add_argument("out")
    ap.add_argument("--compare", help="an older spec of the same diagram; changes are marked and listed as a chapter")
    ap.add_argument("--template", default=os.path.join(HERE, "..", "assets", "live-diagram.template.html"))
    ap.add_argument("--font", default=os.path.join(HERE, "..", "assets", "FourCueInk-Regular.ttf"))
    args = ap.parse_args()
    scene = build(json.load(open(args.spec, encoding="utf-8-sig")))
    changes = None
    if scene and args.compare:
        mark = len(problems)
        old = build(json.load(open(args.compare, encoding="utf-8-sig")))
        del problems[mark:]                       # the older build was checked when it was made
        if old:
            changes = compare(scene, old)
    errors = [p for p in problems if p[0] == "error"]
    for level, code, message, fix in problems:
        print(f"{level.upper():5} [{code}] {message}" + (f" Fix: {fix}" if fix else ""))
    if errors or scene is None:
        print(f"NOT BUILT: {len(errors)} error(s). The previous page, if any, was left as it was.")
        return 1
    html = open(args.template, encoding="utf-8").read()
    payload = json.dumps(scene, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    html, n = re.subn(r"/\*SPEC-START\*/.*?/\*SPEC-END\*/", lambda m: f"/*SPEC-START*/{payload}/*SPEC-END*/", html, flags=re.S)
    if n != 1:
        print("NOT BUILT: the template has no spec markers.")
        return 1
    html = html.replace("/*FONT_B64*/", base64.b64encode(open(args.font, "rb").read()).decode())
    staged = args.out + ".building"
    with open(staged, "w", encoding="utf-8", newline="\n") as f:
        f.write(html)
    os.replace(staged, args.out)
    warns = len(problems) - len(errors)
    print(f"BUILT {args.out}: {scene['kind']}, {len(scene['nodes'])} boxes, {len(scene['edges'])} links, {len(scene['steps'])} steps, "
          f"canvas {scene['size'][0]} x {scene['size'][1]}, {warns} warning(s)" + (f", {changes} change(s) marked" if changes is not None else "") + ".")
    return 0


if __name__ == "__main__":
    sys.exit(main())
