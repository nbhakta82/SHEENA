#!/usr/bin/env python3
"""Read TreeAge files (.trex) as text, with no TreeAge, and compare two of them. A template: copy it to the project's
reference/ folder (for example reference/treeage/read_trees.py) and run it from there.

    python reference/treeage/read_trees.py legacy/FOLDER_OR_FILE [more ...] --out reference/treeage
    python reference/treeage/read_trees.py legacy/A.trex legacy/B.trex --out reference/treeage --compare
    python reference/treeage/read_trees.py --self-test

Writes, in --out (each table has one row per item, and a `file` column):
  trees.csv          per file: size, SHA-256, nodes by type, the strategies (the decision node's branches), the kind of
                     analysis, discounting and Markov settings (the preferences that set them), termination conditions,
                     and how many tables, distributions and trackers it holds
  root-variables.csv every variable defined at the root, one column per file, and whether the files differ
  definitions.csv    every variable definition anywhere in the tree, with the path of the node it sits on (a variable
                     defined again lower down changes its value for that branch only, a frequent source of surprises)
  distributions.csv  each distribution: name, type, sampling, and its parameters
  tables.csv         each table: rows, first and last index, columns, lookup method, and a fingerprint of its values
                     (two tables with the same fingerprint hold the same numbers)
  rewards.csv        each state reward (Init, Incr, Final and the other parts, by reward set: usually 1 cost, 2 effect),
                     transition reward, probability, tracker modification and termination, with its node's path
  preferences.csv    every preference of each file
  structure-FILE.csv the states and moves of each file, in the columns of inputs/structure.csv (from_state, to_state,
                     driven_by, strategies), so that tools/draw_structure.py can draw the TreeAge model with no TreeAge:
                     python tools/draw_structure.py reference/treeage/structure-FILE.csv --out reports/treeage/FILE.md
                     Each branch of the decision node is a strategy. Under a Markov node, each state is a state and each
                     path of the event tree inside one cycle that ends in a jump to a state is a move to that state; paths
                     that end in the same state are one move, and driven_by lists them ("Major Bleed (p_Mj_Bl) then Die
                     (p_Death) OR Die (p_Death_other)"), "#" being TreeAge's "whatever is left". Before a Markov node, or
                     in a tree with none, each branch is a move from its parent. It is a first reading: a state whose
                     starting share is an expression is shown as a start, and what a move is made of is in the outline
  outline-FILE.md    the tree as TreeAge shows it, as an indented list: each node with its kind, its probability, the
                     state a terminal node jumps to, and the starting share of each Markov state. For the lead to check
                     the reading against their own screen or a printout
  differences.csv    with --compare and two files: every root variable, table, distribution, preference and reward that
                     differs between them, side by side
The parts of a Markov state reward follow TreeAge: Init is counted in the first cycle and Final in the last (half of
Incr in each when half-cycle correction is used), Incr in every cycle. Read them before assuming how a cycle is counted.
A reward may also carry parts with other names (Startup, Fixed, Rate), and which parts the software counts depends on
how the model is run (a cohort analysis or a microsimulation). This reader lists every part it finds and does not
say which were counted. Where a reward holds parts of both kinds and they differ, do not choose: work out one state's
reward for one cycle under each reading, compare with a stored result of the legacy model (the replay,
playbooks/route-legacy.md, step 5), and put the two readings and what each gives to the lead as a finding.

What this reads was learnt from the hemophilia B project's TreeAge files (TreeAge Pro 2020-2021, .trex). Other versions
may name elements differently: anything not recognised is still listed in trees.csv under "other_elements", so nothing
is skipped in silence. Every file is read whole; nothing is written next to the files read (legacy/ is never edited).
Uses only the Python standard library.
"""
import argparse
import collections
import csv
import hashlib
import re
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

SETTINGS = re.compile(r"discount|cycle|termination|halfcycle|half_cycle|calcType|seed|horizon|wtp|willingness", re.I)
UI = re.compile(r"^TrackerShowInRanking|^layout|^font|^color|^show", re.I)
KNOWN = {"Node", "Definition", "Variable", "Distribution", "Parameter", "Table", "Row", "ColumnLabel", "MarkovData",
         "StateReward", "TransitionReward", "Init", "Incr", "Final", "Startup", "Fixed", "Rate", "Prob", "Termination",
         "Modification", "Tracker", "Preference", "PreferenceSet", "Comment", "DataProviderOptions", "children", "styles",
         "layoutConstraint", "nodeMap", "verticalGuides", "element", "XMI", "Tree", "CategoriesRoot", "Diagram"}


def tag(e):
    return e.tag.split("}")[-1]


def attrs(e):
    return {k.split("}")[-1]: v for k, v in e.attrib.items() if not k.endswith("}id") and k != "id"}


def fingerprint(rows):
    h = hashlib.sha256()
    for index, values in rows:
        h.update(f"{index}|{values}\n".encode())
    return h.hexdigest()[:16]


def files_in(paths):
    out = []
    for p in map(Path, paths):
        out += sorted(p.rglob("*.trex")) if p.is_dir() else [p]
    return out


def name_of(f, all_files):
    stems = [x.stem for x in all_files]
    return f.stem if stems.count(f.stem) == 1 else str(f)


def read(f, name):
    raw = f.read_bytes()                       # read whole, then parsed from memory
    root = ET.fromstring(raw)
    nodes = [e for e in root.iter() if tag(e) == "Node"]
    top = next((e for e in root.iter() if tag(e) == "Tree"), root)
    top = next((c for c in top if tag(c) == "Node"), nodes[0] if nodes else root)
    out = {k: [] for k in ("definitions", "distributions", "tables", "rewards", "preferences")}

    def walk(node, path):
        label = node.get("Label") or node.get("NameID") or "?"
        here = path + [label]
        p = " > ".join(here)
        for c in node:
            t = tag(c)
            if t == "Node":
                walk(c, here)
            elif t == "Definition":
                out["definitions"].append({"file": name, "node_path": p, "level": len(here) - 1, "variable": c.get("Variable"),
                                           "value": c.get("Value", "")})
            elif t == "MarkovData":
                for r in c:
                    if tag(r) == "StateReward":
                        for part in r:
                            out["rewards"].append({"file": name, "node_path": p, "kind": "state reward", "set": r.get("Set", ""),
                                                   "part": tag(part), "value": part.get("Value", "")})
                    elif tag(r) == "Modification":
                        out["rewards"].append({"file": name, "node_path": p, "kind": "tracker modification",
                                               "set": r.get("Tracker", ""), "part": "", "value": r.get("Value", "")})
                    # a transition reward held inside MarkovData (where some models charge the cost and the utility
                    # loss of an event), and any other child there: listed, never dropped
                    elif tag(r) == "TransitionReward":
                        out["rewards"].append({"file": name, "node_path": p, "kind": "transition reward",
                                               "set": r.get("Set", ""), "part": "", "value": r.get("Value", "")})
                    else:
                        out["rewards"].append({"file": name, "node_path": p, "kind": "NOT RECOGNISED in MarkovData",
                                               "set": tag(r), "part": "", "value": r.get("Value", "")})
            elif t in ("TransitionReward", "Prob", "Termination", "Modification"):
                kind = {"TransitionReward": "transition reward", "Prob": "probability", "Termination": "termination",
                        "Modification": "tracker modification"}[t]
                out["rewards"].append({"file": name, "node_path": p, "kind": kind, "set": c.get("Set") or c.get("Tracker") or "",
                                       "part": "", "value": c.get("Value", "")})
    walk(top, [])

    for d in (e for e in root.iter() if tag(e) == "Distribution"):
        params = "; ".join(f"{q.get('Name')}={q.get('Value')}" for q in d if tag(q) == "Parameter")
        out["distributions"].append({"file": name, "name": d.get("NameID") or d.get("Label") or "", "type": d.get("Type", ""),
                                     "sampling": d.get("SamplingRate", ""), "parameters": params})
    for t in (e for e in root.iter() if tag(e).endswith("Table") and (e.get("NameID") or e.get("Name"))):
        rows = [(r.get("Index"), r.get("Values") or "") for r in t.iter() if tag(r) == "Row"]
        ncol = max((len(re.split(r"[,\s]+", v.strip())) for _, v in rows if v.strip()), default=0)
        labels = [c.get("Value") or c.text or "" for c in t if tag(c) == "ColumnLabel"]
        out["tables"].append({"file": name, "table": t.get("NameID") or t.get("Name"), "rows": len(rows),
                              "first_index": rows[0][0] if rows else "", "last_index": rows[-1][0] if rows else "",
                              "columns": ncol, "column_labels": "; ".join(x for x in labels if x),
                              "lookup": t.get("LookupMethod", ""), "fingerprint": fingerprint(rows)})
    for p in (e for e in root.iter() if tag(e) == "Preference"):
        out["preferences"].append({"file": name, "name": p.get("Name") or p.get("Key") or "", "value": p.get("Value") or (p.text or "")})

    counts = collections.Counter(n.get("NodeType", "?") for n in nodes)
    terms = sorted({r["value"] for r in out["rewards"] if r["kind"] == "termination"})
    settings = [f"{p['name']}={p['value']}" for p in out["preferences"] if SETTINGS.search(p["name"]) and not UI.search(p["name"])]
    other = collections.Counter(tag(e) for e in root.iter() if tag(e) not in KNOWN)
    tree = {"file": name, "path": str(f), "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(), "nodes": len(nodes),
            "node_types": "; ".join(f"{k} {v}" for k, v in sorted(counts.items())),
            "strategies": "; ".join(c.get("Label") or c.get("NameID") or "?" for c in top if tag(c) == "Node"),
            "settings": "; ".join(settings), "terminations": " | ".join(terms),
            "tables": len(out["tables"]), "distributions": len(out["distributions"]),
            "trackers": sum(1 for e in root.iter() if tag(e) == "Tracker"),
            "other_elements": "; ".join(f"{k} {v}" for k, v in sorted(other.items()))}
    out["structure"], out["structure_notes"] = structure(top) if nodes else ([], [])
    out["outline"] = outline(top) if nodes else []
    return tree, out


def label_of(node):
    return (node.get("Label") or node.get("NameID") or "?").strip()


def prob_of(node):
    return next((c.get("Value", "") for c in node if tag(c) == "Prob"), "").strip()


def markov_data(node):
    return next((c for c in node if tag(c) == "MarkovData"), None)


def kids(node):
    return [c for c in node if tag(c) == "Node"]


def zero(p):
    try:
        return float(p) == 0
    except ValueError:
        return False


def step_text(node):
    """One branch of an event tree in words: its label, and its probability unless it is "#" (whatever is left)."""
    p = prob_of(node)
    return label_of(node) + (f" ({p})" if p and p != "#" else "")


def structure(top):
    """The states and moves of a tree in the columns of inputs/structure.csv, and notes on what the reader had to decide."""
    rows, notes = [], []
    decision = top.get("NodeType") == "DecisionNode"
    for branch in (kids(top) if decision else [top]):
        strategy = label_of(branch) if decision else ""
        moves = collections.OrderedDict()                 # (from, to) -> the ways the move can happen

        def add(a, b, how):
            ways = moves.setdefault((a, b), [])
            if how not in ways:
                ways.append(how)

        def tree_names(node, counts):
            for c in kids(node):
                if c.get("NodeType") != "MarkovNode" and kids(c):
                    counts[label_of(c)] += 1
                if c.get("NodeType") != "MarkovNode":
                    tree_names(c, counts)
        counts = collections.Counter()
        tree_names(branch, counts)

        def markov(node, entry):
            states = kids(node)
            names = [label_of(s) for s in states]
            for s in states:
                p = prob_of(s)
                if p and not zero(p):
                    add(entry, label_of(s), "starts here" + ("" if p in ("1", "1.0", "#") else f" (share {p})"))
            for s in states:
                def paths(n, steps):
                    md = markov_data(n)
                    jump = md.get("MarkovJumpState") if md is not None else None
                    if jump:
                        jump = jump.strip()
                        if jump not in names:              # TreeAge keeps the jump as text: a state renamed later differs in capitals or spaces
                            same = [x for x in names if " ".join(x.lower().split()) == " ".join(jump.lower().split())]
                            note = (f"{strategy or label_of(top)}: a jump from {label_of(s)} names the state {jump!r}; "
                                    + (f"read as the state {same[0]!r} (spelt differently)" if same else f"{label_of(node)} has no such state"))
                            if note not in notes:
                                notes.append(note)
                            jump = same[0] if same else jump
                        add(label_of(s), jump, " then ".join(steps) or "always")
                    elif not kids(n) and n is not s:
                        notes.append(f"{strategy or label_of(top)}: under {label_of(s)}, the branch {' > '.join(steps)} ends without a jump to a state")
                    for c in kids(n):
                        paths(c, steps + [step_text(c)])
                paths(s, [])

        def tree(node, name):
            for c in kids(node):
                if c.get("NodeType") == "MarkovNode":
                    markov(c, name)
                    continue
                cn = label_of(c)
                if kids(c) and counts[cn] > 1:             # the same name on two branches: keep them apart, as in the tree
                    cn = f"{cn} (after {name})"
                p = prob_of(c)
                add(name, cn, "probability " + p if p and p != "#" else ("whatever is left" if p == "#" else "branch of the tree"))
                tree(c, cn)

        if branch.get("NodeType") == "MarkovNode":
            markov(branch, "Enters the model")
        else:
            tree(branch, label_of(branch) if not decision else f"Start: {strategy}")
        for (a, b), ways in moves.items():
            rows.append({"from_state": a, "to_state": b, "driven_by": " OR ".join(ways), "strategies": strategy})
    return rows, notes


def outline(top):
    """The tree as an indented list, as TreeAge shows it from left to right."""
    kind = {"DecisionNode": "decision", "ChanceNode": "chance", "MarkovNode": "Markov model", "TerminalNode": "end of branch",
            "LogicNode": "logic", "LabelNode": "label", "SummationNode": "sum"}
    lines = []

    def walk(node, depth, in_markov, state):
        md = markov_data(node)
        jump = md.get("MarkovJumpState") if md is not None else None
        p = prob_of(node)
        t = kind.get(node.get("NodeType", ""), node.get("NodeType", "?"))
        if in_markov and state:
            t = "state" + (", absorbing" if not kids(node) else "")
            extra = f"starting share {p}" if p else ""
        else:
            extra = ("probability " + ("whatever is left" if p == "#" else p)) if p else ""
        if jump:
            t, extra = "", (extra + "; " if extra else "") + f"goes to state: {jump}"
        lines.append("  " * depth + f"- **{label_of(node)}**" + (f" ({t})" if t else "") + (f": {extra}" if extra else ""))
        for c in kids(node):
            walk(c, depth + 1, in_markov or node.get("NodeType") == "MarkovNode", node.get("NodeType") == "MarkovNode")
    walk(top, 0, False, False)
    return lines


def slug(name):
    return re.sub(r"[^A-Za-z0-9]+", "-", name).strip("-") or "tree"


def write(path, rows, fields=None):
    fields = fields or (list(rows[0]) if rows else ["file"])
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def compare(a, b, A, B):
    """Every item that differs between two files, keyed so that the same item is matched in both."""
    diffs = []
    keyed = {
        "root variable": lambda o: {d["variable"]: d["value"] for d in o["definitions"] if d["level"] == 0},
        "definition below the root": lambda o: {f"{d['node_path']} : {d['variable']}": d["value"] for d in o["definitions"] if d["level"] > 0},
        "table": lambda o: {t["table"]: f"{t['rows']} rows, {t['columns']} columns, values {t['fingerprint']}" for t in o["tables"]},
        "distribution": lambda o: {d["name"]: f"{d['type']}: {d['parameters']}" for d in o["distributions"]},
        "preference": lambda o: {p["name"]: p["value"] for p in o["preferences"] if not UI.search(p["name"])},
        "reward or rule": lambda o: {f"{r['node_path']} : {r['kind']} {r['set']} {r['part']}".strip(): r["value"] for r in o["rewards"]},
    }
    for kind, f in keyed.items():
        x, y = f(A), f(B)
        for k in sorted(set(x) | set(y)):
            if x.get(k) != y.get(k):
                diffs.append({"kind": kind, "item": k, a: x.get(k, "(not in this file)"), b: y.get(k, "(not in this file)")})
    return diffs


def in_project(path):
    """The folders of a path from the project folder down (the nearest folder above it that holds AGENTS.md); the whole
    path if it is in no project. A project kept under a folder called "legacy" is then not taken for the originals."""
    path = Path(path).resolve()
    for top in [path] + list(path.parents):
        if (top / "AGENTS.md").exists():
            return path.relative_to(top).parts
    return path.parts


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="+", help="TreeAge files, or folders searched for .trex files")
    ap.add_argument("--out", required=True, help="the folder for the tables (in reference/, never in legacy/)")
    ap.add_argument("--compare", action="store_true", help="with exactly two files: write differences.csv")
    a = ap.parse_args(argv)
    files = files_in(a.paths)
    if not files:
        print("No .trex files found in " + ", ".join(a.paths)); return 1
    out = Path(a.out)
    if "legacy" in in_project(out):                     # the project's own legacy/ folder, not a folder of that name somewhere above the project
        print("Not written: --out is inside legacy/, which is never edited. Use reference/."); return 1
    out.mkdir(parents=True, exist_ok=True)
    trees, parts = [], {}
    for f in files:
        name = name_of(f, files)
        t, o = read(f, name)
        trees.append(t); parts[name] = o
    write(out / "trees.csv", trees)
    for k in ("definitions", "distributions", "tables", "rewards", "preferences"):
        write(out / f"{k}.csv", [r for o in parts.values() for r in o[k]])
    for n, o in parts.items():
        write(out / f"structure-{slug(n)}.csv", o["structure"], ["from_state", "to_state", "driven_by", "strategies"])
        (out / f"outline-{slug(n)}.md").write_text(
            f"# {n}: the tree as TreeAge shows it\n\nRead from the file as text by `{Path(__file__).name}`; no TreeAge was used. "
            "Indentation is the tree from left to right.\n\n" + "\n".join(o["outline"]) + "\n"
            + ("\n## To check in the reading\n\n" + "\n".join("- " + x for x in o["structure_notes"]) + "\n" if o["structure_notes"] else ""),
            encoding="utf-8")
    names = list(parts)
    root_vals = collections.defaultdict(dict)
    for n, o in parts.items():
        for d in o["definitions"]:
            if d["level"] == 0:
                root_vals[d["variable"]][n] = d["value"]
    write(out / "root-variables.csv", [dict(variable=v, differs=len({vals.get(n, "") for n in names}) > 1, **{n: vals.get(n, "") for n in names})
                                       for v, vals in sorted(root_vals.items())], ["variable", "differs"] + names)
    for t in trees:
        print(f"{t['file']}: {t['nodes']} nodes ({t['node_types']}); strategies: {t['strategies']}; {t['tables']} tables, "
              f"{t['distributions']} distributions" + (f"; NOT RECOGNISED: {t['other_elements']}" if t["other_elements"] else ""))
        o = parts[t["file"]]
        print(f"   structure-{slug(t['file'])}.csv: {len(o['structure'])} moves"
              + (f"; {len(o['structure_notes'])} to check in the reading (the end of outline-{slug(t['file'])}.md)" if o["structure_notes"] else "")
              + f". Draw it: python tools/draw_structure.py {out / ('structure-' + slug(t['file']) + '.csv')} --out reports/treeage/{slug(t['file'])}.md")
    if a.compare:
        if len(names) != 2:
            print("--compare needs exactly two files."); return 1
        d = compare(names[0], names[1], parts[names[0]], parts[names[1]])
        write(out / "differences.csv", d, ["kind", "item"] + names)
        print(f"{len(d)} differences between {names[0]} and {names[1]} (differences.csv)")
    print(f"Tables written to {out}.")
    return 0


SAMPLE = """<?xml version="1.0" encoding="UTF-8"?>
<xmi:XMI xmlns:xmi="http://www.omg.org/XMI" xmlns:tree="http://www.treeage.com/modeldefs/tree"
 xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
<tree:Tree><Node NameID="Node1" Label="Decide" NodeType="DecisionNode">
  <Definition Variable="c_drug" Value="{cost}"/><Definition Variable="CyclesPerYear" Value="52"/>
  <Node NameID="Node2" Label="Standard" NodeType="MarkovNode"><Termination Value="_stage>=100"/>
    <Node NameID="Node3" Label="Well" NodeType="ChanceNode"><Prob Value="#"/>
      <MarkovData xsi:type="tree:MarkovNonAbsorbingStateData"><StateReward Set="1"><Init Value="0.5*c_drug"/><Incr Value="c_drug"/>
      <Final Value="0.5*c_drug"/></StateReward></MarkovData>
      <Definition Variable="c_drug" Value="0"/>
      <Node NameID="Node5" Label="Event" NodeType="ChanceNode"><Prob Value="p_event"/>
        <Node NameID="Node6" Label="Dies of it" NodeType="TerminalNode"><Prob Value="p_die"/>
          <MarkovData xsi:type="tree:MarkovJumpTransitionData" MarkovJumpState="Dead"/></Node>
        <Node NameID="Node7" Label="Survives it" NodeType="TerminalNode"><Prob Value="#"/>
          <MarkovData xsi:type="tree:MarkovJumpTransitionData" MarkovJumpState="well"><TransitionReward Set="1" Value="c_event_in_markov"/></MarkovData></Node></Node>
      <Node NameID="Node8" Label="No event" NodeType="TerminalNode"><Prob Value="#"/>
        <MarkovData xsi:type="tree:MarkovJumpTransitionData" MarkovJumpState="Well"/></Node>
      <Node NameID="Node9" Label="Other death" NodeType="TerminalNode"><Prob Value="p_other"/>
        <MarkovData xsi:type="tree:MarkovJumpTransitionData" MarkovJumpState="Dead"/></Node></Node>
    <Node NameID="Node10" Label="Dead" NodeType="TerminalNode"><Prob Value="0"/><MarkovData xsi:type="tree:MarkovStateData"/></Node></Node>
  <Node NameID="Node4" Label="New" NodeType="ChanceNode"><TransitionReward Set="2" Value="u_dec"/>
    <Node NameID="Node11" Label="Responds" NodeType="TerminalNode"><Prob Value="p_resp"/></Node>
    <Node NameID="Node12" Label="No response" NodeType="TerminalNode"><Prob Value="#"/></Node></Node>
</Node></tree:Tree>
<Distribution NameID="Dist_start" Type="Uniform" SamplingRate="Sample1stOrderTrials"><Parameter Name="low" Value="0"/>
  <Parameter Name="high" Value="{high}"/></Distribution>
<Table NameID="Utilities" LookupMethod="RowColInterpolate"><Row Index="0.0" Values="0.9, 0.8"/><Row Index="1.0" Values="{u}, 0.8"/></Table>
<Preference Name="globalDiscountingDiscountRate1" Value="3%"/><Preference Name="TrackerShowInRankingst_x" Value="false"/>
</xmi:XMI>
"""


def self_test():
    tmp = Path(tempfile.mkdtemp(prefix="sheena-treeage-test-"))
    leg, ref = tmp / "legacy", tmp / "reference"
    leg.mkdir()
    (leg / "A.trex").write_text(SAMPLE.format(cost=100, high=4, u=0.85))
    (leg / "B.trex").write_text(SAMPLE.format(cost=120, high=4, u=0.86))
    import contextlib, io
    with contextlib.redirect_stdout(io.StringIO()):
        code = main([str(leg), "--out", str(ref), "--compare"])
        refused = main([str(leg), "--out", str(leg / "out")])
        proj = tmp / "legacy models" / "legacy" / "Project"          # a project kept under a folder that is itself called legacy
        (proj / "legacy").mkdir(parents=True)
        (proj / "AGENTS.md").write_text("x")
        (proj / "legacy" / "A.trex").write_text((leg / "A.trex").read_text())
        under = main([str(proj / "legacy"), "--out", str(proj / "reference" / "treeage")])
    rd = lambda n: list(csv.DictReader(open(ref / n, encoding="utf-8")))
    tests = []
    trees = rd("trees.csv") if code == 0 else []
    tests.append(("both files are read: strategies, nodes, the discount preference, the termination",
                  len(trees) == 2 and trees[0]["strategies"] == "Standard; New" and "DiscountRate1=3%" in trees[0]["settings"]
                  and "_stage>=100" in trees[0]["terminations"] and not trees[0]["other_elements"]))
    rv = {r["variable"]: r for r in rd("root-variables.csv")} if code == 0 else {}
    tests.append(("root variables side by side, with what differs", rv.get("c_drug", {}).get("differs") == "True"
                  and rv.get("CyclesPerYear", {}).get("differs") == "False"))
    defs = rd("definitions.csv") if code == 0 else []
    tests.append(("a variable defined again lower in the tree is listed with its node's path",
                  any(d["variable"] == "c_drug" and d["level"] == "2" and d["node_path"].endswith("Well") for d in defs)))
    rw = rd("rewards.csv") if code == 0 else []
    tests.append(("state reward parts (Init, Incr, Final) and transition rewards are read",
                  {r["part"] for r in rw if r["kind"] == "state reward"} == {"Init", "Incr", "Final"}
                  and any(r["kind"] == "transition reward" and r["value"] == "u_dec" for r in rw)
                  and any(r["kind"] == "transition reward" and r["value"] == "c_event_in_markov" for r in rw)))
    df = rd("differences.csv") if code == 0 else []
    items = {(d["kind"], d["item"]) for d in df}
    tests.append(("compare finds the changed cost and the changed table, not the unchanged distribution or display settings",
                  ("root variable", "c_drug") in items and ("table", "Utilities") in items
                  and not any(k == "distribution" for k, _ in items) and not any("TrackerShow" in i for _, i in items)))
    st = {(r["strategies"], r["from_state"], r["to_state"]): r["driven_by"] for r in rd("structure-A.csv")} if code == 0 else {}
    tests.append(("the structure table: a strategy per branch of the decision, a state's start, and each jump as a move",
                  st.get(("Standard", "Enters the model", "Well")) == "starts here"
                  and st.get(("Standard", "Well", "Dead")) == "Event (p_event) then Dies of it (p_die) OR Other death (p_other)"
                  and st.get(("Standard", "Well", "Well")) == "Event (p_event) then Survives it OR No event"
                  and not any(k[1] == "Dead" for k in st)))
    tests.append(("a branch that is a plain tree gives a move for each branch, with its probability",
                  st.get(("New", "Start: New", "Responds")) == "probability p_resp" and st.get(("New", "Start: New", "No response")) == "whatever is left"))
    ol = (ref / "outline-A.md").read_text(encoding="utf-8") if code == 0 else ""
    tests.append(("the outline names each state, its starting share and where each branch jumps",
                  "**Well** (state): starting share #" in ol and "**Dies of it**: probability p_die; goes to state: Dead" in ol
                  and "**Dead** (state, absorbing)" in ol))
    tests.append(("a jump that names a state in other capitals is read as that state, and said so",
                  ("Standard", "Well", "well") not in st and "names the state 'well'; read as the state 'Well'" in ol))
    tests.append(("nothing is written inside legacy/", refused == 1 and not (leg / "out").exists()))
    tests.append(("a project kept under a folder called legacy is not refused: only its own legacy/ folder counts",
                  under == 0 and any((proj / "reference" / "treeage").iterdir())))
    for n, ok in tests:
        print(("ok       " if ok else "PROBLEM  ") + n)
    bad = sum(not ok for _, ok in tests)
    print(f"{len(tests) - bad} of {len(tests)} cases pass.")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(self_test() if "--self-test" in sys.argv[1:] else main())
