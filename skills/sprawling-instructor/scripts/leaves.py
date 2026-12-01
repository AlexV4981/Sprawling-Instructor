#!/usr/bin/env python3
"""Read-only Graphify extension: observed incidents and selective issue-leaf recall."""
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3
import sys
from datetime import datetime, timezone

def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def normalized(value):
    return " ".join(value.casefold().split())

def now():
    return datetime.now(timezone.utc).isoformat()

def graph(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    nodes = data.get("nodes")
    if not isinstance(nodes, list) or not nodes:
        raise ValueError("Build a nonempty Graphify graph first")
    out = {}
    for n in nodes:
        if not isinstance(n, dict) or not isinstance(n.get("id"), str) or not n["id"]:
            raise ValueError("Unsupported Graphify node ID/schema")
        if n["id"] in out:
            raise ValueError("Duplicate graph node ID")
        out[n["id"]] = n
    return out

def project_file(root, value):
    path = (root / value).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        raise ValueError("Missing or outside-project file: " + str(value))
    return path

def evidence(root, value):
    path = project_file(root, value)
    return {"path": path.relative_to(root).as_posix(), "sha256": digest(path)}

def descriptor(node):
    return {key: node.get(key) for key in ("id", "label", "source_file", "source_location", "file_type")}

def fingerprints(root, nodes, ids, deps):
    refs = set(deps)
    for i in ids:
        src = nodes[i].get("source_file")
        if not isinstance(src, str) or not src:
            raise ValueError("Node has no source_file; cannot verify reusable solution")
        refs.add(src)
    return {"nodes": [descriptor(nodes[i]) for i in sorted(ids)],
            "files": sorted([evidence(root, p) for p in refs], key=lambda v: v["path"])}

def connect(db, project, create=False):
    if not create and not db.is_file():
        raise ValueError("Initialize the issue store after graphing the project")
    c = sqlite3.connect(str(db), timeout=10)
    c.execute("PRAGMA foreign_keys=ON")
    try:
        with c:
            c.execute("CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
            c.execute("CREATE TABLE IF NOT EXISTS issues (id TEXT PRIMARY KEY, payload TEXT NOT NULL)")
            c.execute("CREATE TABLE IF NOT EXISTS attachments (node TEXT NOT NULL, issue TEXT NOT NULL REFERENCES issues(id), PRIMARY KEY(node,issue))")
            row = c.execute("SELECT value FROM meta WHERE key='project'").fetchone()
            if row is None:
                if not create:
                    raise ValueError("Uninitialized store")
                c.execute("INSERT INTO meta VALUES('project',?)", (project,))
            elif row[0] != project:
                raise ValueError("Store belongs to a different project")
        return c
    except Exception:
        c.close()
        raise

def get(c, issue):
    row = c.execute("SELECT payload FROM issues WHERE id=?", (issue,)).fetchone()
    if row is None:
        raise ValueError("Unknown issue: " + issue)
    return json.loads(row[0])

def store(c, item):
    c.execute("UPDATE issues SET payload=? WHERE id=?", (json.dumps(item), item["id"]))

def observe(c, nodes, root, issue, ids, symptom, observed):
    ids = sorted(set(ids))
    if not issue.strip() or not symptom.strip() or not ids or any(i not in nodes for i in ids):
        raise ValueError("Require stable issue ID, observed symptom and existing graph node IDs")
    item = {"id": issue, "nodes": ids, "symptom": symptom, "status": "open",
            "observed": evidence(root, observed), "created": now(), "attempts": []}
    with c:
        c.execute("INSERT INTO issues VALUES(?,?)", (issue, json.dumps(item)))
        c.executemany("INSERT INTO attachments VALUES(?,?)", [(n, issue) for n in ids])
    return {"id": issue, "status": "open", "nodes": ids}

def add_attempt(c, root, issue, outcome, hypothesis, result):
    with c:
        c.execute("BEGIN IMMEDIATE")
        item = get(c, issue)
        if item["status"] != "open":
            raise ValueError("Only open incidents accept attempts")
        h, r = evidence(root, hypothesis), evidence(root, result)
        if h["sha256"] == r["sha256"] or any(h["sha256"] == a["hypothesis"]["sha256"] for a in item["attempts"]):
            raise ValueError("Distinct hypothesis and result evidence required")
        item["attempts"].append({"outcome": outcome, "hypothesis": h, "result": r})
        store(c, item)
    return {"id": issue, "attempts": len(item["attempts"])}

def resolve(c, nodes, root, issue, cause, solution, verification, deps):
    with c:
        c.execute("BEGIN IMMEDIATE")
        item = get(c, issue)
        if item["status"] != "open":
            raise ValueError("Only open incidents may be resolved")
        if not cause.strip() or not solution.strip() or not deps or any(i not in nodes for i in item["nodes"]):
            raise ValueError("Require cause, solution, present nodes and explicit dependency files")
        proof = evidence(root, verification)
        if proof["sha256"] == item["observed"]["sha256"]:
            raise ValueError("Verification must be distinct from observation")
        item.update(status="resolved", cause=cause, solution=solution, verification=proof,
                    fingerprint=fingerprints(root, nodes, item["nodes"], deps), resolved=now())
        store(c, item)
    return {"id": issue, "status": "resolved"}

def valid(item, nodes, root):
    try:
        if item["status"] != "resolved":
            return False
        old = item["fingerprint"]
        fresh = fingerprints(root, nodes, item["nodes"], [f["path"] for f in old["files"]])
        return fresh == old and evidence(root, item["verification"]["path"]) == item["verification"]
    except (ValueError, KeyError, OSError):
        return False

def matches(c, nodes, root, active, limit=5):
    current = get(c, active)
    if current["status"] != "open":
        raise ValueError("Recall requires a currently open observed incident")
    if any(n not in nodes for n in current["nodes"]):
        raise ValueError("Active incident has orphaned graph nodes; reconcile before recall")
    if evidence(root, current["observed"]["path"]) != current["observed"]:
        raise ValueError("Observation evidence changed; reconcile before recall")
    found = {}
    for n in current["nodes"]:
        for row in c.execute("SELECT i.payload FROM attachments a JOIN issues i ON i.id=a.issue WHERE a.node=? ORDER BY i.id", (n,)):
            other = json.loads(row[0])
            if other["id"] != active and normalized(other["symptom"]) == normalized(current["symptom"]):
                found[other["id"]] = {"id": other["id"], "status": other["status"],
                    "reuse_candidate": valid(other, nodes, root),
                    "shared_nodes": sorted(set(other["nodes"]) & set(current["nodes"]))}
    return {"active": active, "matches": list(found.values())[:limit], "total": len(found)}

def matched_item(c, nodes, root, active, candidate):
    current = get(c, active)
    matches(c, nodes, root, active, limit=0)
    item = get(c, candidate)
    if candidate == active or normalized(item["symptom"]) != normalized(current["symptom"]) or not set(item["nodes"]) & set(current["nodes"]):
        raise ValueError("Candidate does not match this observed incident")
    return item

def history(c, nodes, root, active, candidate):
    item = matched_item(c, nodes, root, active, candidate)
    # References only, not raw evidence. Stale history can inform a new investigation.
    return {"id": candidate, "status": item["status"],
            "attempts": item["attempts"][-5:], "total_attempts": len(item["attempts"]),
            "warning": "Historical attempts, not current proof; inspect relevant evidence only"}

def overlay(c, nodes):
    # Metadata-only logical overlay. No symptoms, solution text, or raw evidence.
    leaves, edges = [], []
    for (payload,) in c.execute("SELECT payload FROM issues ORDER BY id"):
        item = json.loads(payload)
        leaf = "instructor:issue:" + item["id"]
        if leaf in nodes:
            raise ValueError("Issue leaf ID collides with Graphify node ID")
        leaves.append({"id": leaf, "kind": "instructor_issue", "issue": item["id"],
                       "status": item["status"], "orphaned": any(n not in nodes for n in item["nodes"])})
        edges.extend({"source": n, "target": leaf, "relation": "observed_issue"}
                     for n in item["nodes"] if n in nodes)
    return {"nodes": leaves, "links": edges}

def recall(c, nodes, root, active, candidate):
    item = matched_item(c, nodes, root, active, candidate)
    if not valid(item, nodes, root):
        return {"id": candidate, "reuse_candidate": False, "reason": "Unresolved, stale, orphaned or missing evidence; investigate anew"}
    return {"id": candidate, "reuse_candidate": True, "cause": item["cause"],
            "solution": item["solution"], "verification": item["verification"],
            "warning": "Historical candidate only; run fresh acceptance tests before reuse"}

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--graph", type=Path, required=True)
    p.add_argument("--db", type=Path, required=True)
    p.add_argument("--project", required=True)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init")
    q = sub.add_parser("observe")
    q.add_argument("--id", required=True); q.add_argument("--node", action="append", required=True)
    q.add_argument("--symptom", required=True); q.add_argument("--evidence", required=True)
    q = sub.add_parser("attempt")
    q.add_argument("--id", required=True); q.add_argument("--outcome", choices=("improved","rejected","inconclusive","harness-failure","environment-failure","diagnosis"), required=True)
    q.add_argument("--hypothesis", required=True); q.add_argument("--result", required=True)
    q = sub.add_parser("resolve")
    q.add_argument("--id", required=True); q.add_argument("--cause", required=True)
    q.add_argument("--solution", required=True); q.add_argument("--verification", required=True)
    q.add_argument("--dependency", action="append", required=True)
    q = sub.add_parser("match"); q.add_argument("--active", required=True)
    for name in ("recall", "history"):
        q = sub.add_parser(name); q.add_argument("--active", required=True); q.add_argument("--candidate", required=True)
    sub.add_parser("overlay")
    a = p.parse_args(argv)
    try:
        root = a.root.resolve()
        if not root.is_dir() or not a.project.strip():
            raise ValueError("Require existing project root and nonempty project identity")
        nodes = graph(a.graph)
        if a.db.resolve() == a.graph.resolve():
            raise ValueError("Issue store must be separate from the Graphify graph")
        c = connect(a.db, a.project, create=a.cmd=="init")
        try:
            if a.cmd == "init":
                result = {"project": a.project, "graph_nodes": len(nodes), "status": "ready"}
            elif a.cmd == "observe":
                result = observe(c,nodes,root,a.id,a.node,a.symptom,a.evidence)
            elif a.cmd == "attempt":
                result = add_attempt(c,root,a.id,a.outcome,a.hypothesis,a.result)
            elif a.cmd == "resolve":
                result = resolve(c,nodes,root,a.id,a.cause,a.solution,a.verification,a.dependency)
            elif a.cmd == "match":
                result = matches(c,nodes,root,a.active)
            elif a.cmd == "history":
                result = history(c,nodes,root,a.active,a.candidate)
            elif a.cmd == "overlay":
                result = overlay(c,nodes)
            else:
                result = recall(c,nodes,root,a.active,a.candidate)
        finally:
            c.close()
        print(json.dumps(result, indent=2))
        return 0
    except (ValueError, KeyError, TypeError, OSError, sqlite3.Error) as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
