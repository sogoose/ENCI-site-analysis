"""ENCI Program Planning -> Rhino 8 Grasshopper Python 3.

Input: BriefPath (str/item), path to exported enci-program-brief.json.
Outputs: Program, Relations, CellXY, FloorH.
Connect them directly to ENCI_Zoning_V01's corresponding inputs.
Change BriefPath or recompute after overwriting the JSON file.
No network access or Rhino geometry changes.
"""
import json
import math

def load_brief(path):
    with open(path, encoding="utf-8-sig") as f:
        data = json.load(f)
    if data.get("version") != 1:
        raise ValueError("Expected program brief version 1.")
    cell, floor = float(data["cell_size"]), float(data["floor_height"])
    if not all(math.isfinite(x) and 0.1 <= x <= 30 for x in (cell, floor)):
        raise ValueError("Invalid cell or floor height.")
    names, ids = set(), {}
    active = set()
    rows = ["name,count,area,front,quiet,entry,upper,compactness"]
    units = 0
    for p in data["programs"]:
        ident, name = p["id"], p["name"].strip()
        count, area = p["count"], float(p["target_area_m2"])
        weights = p["weights"]
        if (not name or any(c in name for c in ",\r\n") or
            name.lower() in names or ident in ids or
            type(count) is not int or count < 0 or count > 200 or
            not math.isfinite(area) or area <= 0 or
            len(weights) != 5 or any(type(w) is not int or not 0 <= w <= 4 for w in weights)):
            raise ValueError("Invalid or duplicate program: " + name)
        names.add(name.lower())
        ids[ident] = name
        if count:
            active.add(ident)
            units += count
            rows.append(",".join(map(str, [name, count, area] + weights)))
    if not 1 <= units <= 200:
        raise ValueError("V01 needs 1–200 active program units.")
    rel = ["from,to,weight"]
    seen = set()
    for r in data["relationships"]:
        a, b, weight = r["a"], r["b"], r["weight"]
        key = tuple(sorted((a, b)))
        if a == b or a not in ids or b not in ids or key in seen or type(weight) is not int or not -3 <= weight <= 3:
            raise ValueError("Invalid or duplicate relationship.")
        seen.add(key)
        if weight and a in active and b in active:
            rel.append(",".join(map(str, [ids[a], ids[b], weight])))
    return "\n".join(rows), "\n".join(rel), cell, floor

if "BriefPath" in globals():
    Program = Relations = None
    CellXY = FloorH = None
    if BriefPath:
        Program, Relations, CellXY, FloorH = load_brief(BriefPath)
