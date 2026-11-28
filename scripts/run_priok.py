"""Runner mandiri kasus Priok (tidak bergantung pada kelas template).

Contoh:
    python -m scripts.run_priok                 # tabel ringkasan K1-K8 + MST + Model B
    python -m scripts.run_priok --verbose       # cetak narasi tiap langkah algoritma
    python -m scripts.run_priok --json output/priok_trace.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from algorithms.maxflow.maxflow_core import dinic, edmonds_karp  # noqa: E402
from algorithms.spanning_tree.mst_core import kruskal, prim  # noqa: E402

CASE_A = ROOT / "cases" / "scenarios" / "case_29_macet_priok_truk.yaml"
CASE_B = ROOT / "cases" / "scenarios" / "case_30_jalan_darurat_ambulans.yaml"


def load_case(path: Path) -> dict:
    with open(path, encoding="utf-8") as f:
        raw = yaml.safe_load(f)
    labels = {n["id"]: n["label"] for n in raw["nodes"]}
    edges = [(e["from"], e["to"], float(e.get("weight", 0.0)), float(e.get("capacity", 0.0)))
             for e in raw["edges"]]
    plan = raw["execution_plan"]
    return {
        "raw": raw,
        "labels": labels,
        "edges": edges,
        "start": plan["start_node"],
        "goal": plan["goal_node"],
        "scenarios": raw.get("scenarios", []),
        "events": plan.get("events", []),
    }


def flow_edges(edges, overrides=()):
    """Daftar (u, v, kapasitas) dengan override kapasitas per sisi."""
    ov = {tuple(o["edge"]): float(o["capacity"]) for o in overrides}
    return [(u, v, ov.get((u, v), c)) for u, v, _w, c in edges]


def mst_edges(edges):
    return [(u, v, w) for u, v, w, _c in edges if w > 0]


def fmt(x: float) -> str:
    return f"{int(x):,}".replace(",", ".") if abs(x - round(x)) < 1e-9 else f"{x:g}"


def cut_text(labels, cut):
    return ", ".join(f"{labels[u]} -> {labels[v]} ({fmt(c)})" for u, v, c in cut)


def run_model_a(case, verbose=False, supply=4000.0):
    rows = []
    for sc in case["scenarios"]:
        fe = flow_edges(case["edges"], sc["overrides"])
        log = (lambda a, n, **k: print(f"   [{sc['id']}] {a}: {n}")) if verbose else None
        ek = edmonds_karp(fe, case["start"], case["goal"], case["labels"], log)
        dn = dinic(fe, case["start"], case["goal"], case["labels"], log)
        assert abs(ek.value - dn.value) < 1e-9, f"EK dan Dinic berbeda pada {sc['id']}"
        rows.append({
            "id": sc["id"], "name": sc["name"], "max_flow": ek.value,
            "queue": max(0.0, supply - ek.value), "cut": ek.cut_edges,
            "ek_augmentations": len(ek.steps), "dinic_phases": len(dn.steps),
        })
    return rows


def run_model_b(case):
    out = {}
    base = flow_edges(case["edges"])
    out["tanpa jalan darurat"] = edmonds_karp(base, case["start"], case["goal"], case["labels"], unit="per jam")
    ev = case["events"][0]
    with_em = flow_edges(case["edges"], [{"edge": ev["target_edge"], "capacity": ev["new_capacity"]}])
    out["dengan jalan darurat"] = edmonds_karp(with_em, case["start"], case["goal"], case["labels"], unit="per jam")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--json", help="ekspor ringkasan hasil ke file JSON")
    args = ap.parse_args(argv)

    a = load_case(CASE_A)
    b = load_case(CASE_B)
    labels = a["labels"]

    print("=== MST (jarak km, simpul fisik) ===")
    mlog = (lambda act, n, **k: print(f"   {act}: {n}")) if args.verbose else None
    kr = kruskal(mst_edges(a["edges"]), labels, mlog)
    pr = prim(mst_edges(a["edges"]), 7, labels, mlog)
    print("Kruskal:", ", ".join(f"{labels[u]}-{labels[v]} ({w:g})" for u, v, w in kr.edges), f"| total {kr.total:.1f} km")
    print("Prim   :", f"total {pr.total:.1f} km")
    print("Sisi yang membawa aliran tetapi TIDAK masuk MST: Akses tol pelabuhan - Gerbang NPCT1 (A-D), Tol JORR - Akses tol (J-A)")

    print("\n=== Model A: max flow (truk/hari), suplai 4.000 ===")
    rows = run_model_a(a, args.verbose)
    print(f"{'ID':<4}{'Max flow':>10}{'Antrean':>9}{'EK':>5}{'Dinic':>7}  Min cut")
    for r in rows:
        print(f"{r['id']:<4}{fmt(r['max_flow']):>10}{fmt(r['queue']):>9}{r['ek_augmentations']:>5}{r['dinic_phases']:>7}  {cut_text(labels, r['cut'])}")

    print("\n=== Model B: jalan darurat tol (kendaraan darurat/jam) ===")
    mb = run_model_b(b)
    for k, res in mb.items():
        print(f"{k:<22}: {fmt(res.value)} per jam | min cut: {cut_text(b['labels'], res.cut_edges)}")

    if args.json:
        out = Path(args.json)
        out.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "mst": {"kruskal_total_km": kr.total, "prim_total_km": pr.total,
                    "edges": [[labels[u], labels[v], w] for u, v, w in kr.edges]},
            "model_a": [{**r, "cut": [[labels[u], labels[v], c] for u, v, c in r["cut"]]} for r in rows],
            "model_b": {k: {"max_flow": v.value} for k, v in mb.items()},
        }
        out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\n[OK] Ringkasan diekspor ke {out}")


if __name__ == "__main__":
    main()
