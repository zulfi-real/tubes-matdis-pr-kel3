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
        "supplies": raw.get("supply_scenarios", []),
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


def run_supply_sensitivity(case):
    """Ulangi K1-K8 untuk tiap suplai pada `supply_scenarios` (S->V diganti)."""
    out = {}
    for sp in case["supplies"]:
        rows = {}
        for sc in case["scenarios"]:
            ov = list(sc["overrides"]) + [{"edge": [0, 1], "capacity": sp["supply"]}]
            fe = flow_edges(case["edges"], ov)
            ek = edmonds_karp(fe, case["start"], case["goal"], case["labels"])
            rows[sc["id"]] = {"max_flow": ek.value, "queue": max(0.0, sp["supply"] - ek.value), "cut": ek.cut_edges}
        out[sp["id"]] = {"supply": sp["supply"], "source": sp["source"], "rows": rows}
    return out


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

    print(f"=== MST (jarak km, simpul fisik dari {len(labels)} total simpul) ===")
    mlog = (lambda act, n, **k: print(f"   {act}: {n}")) if args.verbose else None
    me = mst_edges(a["edges"])
    kr = kruskal(me, labels, mlog)
    pr = prim(me, me[0][0], labels, mlog)
    print("Kruskal:", ", ".join(f"{labels[u]}-{labels[v]} ({w:g})" for u, v, w in kr.edges), f"| total {kr.total:.1f} km")
    print("Prim   :", f"total {pr.total:.1f} km")

    mst_set = {frozenset((u, v)) for u, v, _ in kr.edges}
    non_mst_flow = [
        f"{labels[u]} - {labels[v]}"
        for u, v, w, c in a["edges"]
        if w > 0 and c > 0 and frozenset((u, v)) not in mst_set
    ]
    print("Sisi yang membawa aliran tetapi TIDAK masuk MST:", ", ".join(non_mst_flow))

    print(f"\n=== Model A ({len(labels)} simpul): max flow (truk/hari), suplai 4.000 ===")
    rows = run_model_a(a, args.verbose)
    print(f"{'ID':<4}{'Max flow':>10}{'Antrean':>9}{'EK':>5}{'Dinic':>7}  Min cut")
    for r in rows:
        print(f"{r['id']:<4}{fmt(r['max_flow']):>10}{fmt(r['queue']):>9}{r['ek_augmentations']:>5}{r['dinic_phases']:>7}  {cut_text(labels, r['cut'])}")

    print("\n=== Sensitivitas suplai: 4.000 (Pelindo) vs 7.000 (Pemprov DKI) ===")
    sens = run_supply_sensitivity(a)
    ids = list(sens)
    print(f"{'ID':<4}" + "".join(f"{'Flow@' + fmt(sens[i]['supply']):>11}{'Antrean@' + fmt(sens[i]['supply']):>15}" for i in ids))
    for sc in a["scenarios"]:
        print(f"{sc['id']:<4}" + "".join(f"{fmt(sens[i]['rows'][sc['id']]['max_flow']):>11}{fmt(sens[i]['rows'][sc['id']]['queue']):>15}" for i in ids))

    print(f"\n=== Model B ({len(b['labels'])} simpul): jalan darurat tol (kendaraan darurat/jam) ===")
    mb = run_model_b(b)
    for k, res in mb.items():
        print(f"{k:<22}: {fmt(res.value)} per jam | min cut: {cut_text(b['labels'], res.cut_edges)}")

    if args.json:
        out = Path(args.json)
        out.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "mst": {"kruskal_total_km": kr.total, "prim_total_km": pr.total,
                    "edges": [[labels[u], labels[v], w] for u, v, w in kr.edges],
                    "non_mst_flow_edges": non_mst_flow},
            "model_a": [{**r, "cut": [[labels[u], labels[v], c] for u, v, c in r["cut"]]} for r in rows],
            "model_b": {k: {"max_flow": v.value} for k, v in mb.items()},
            "sensitivitas_suplai": {i: {"supply": v["supply"], "source": v["source"], "rows": {k: {"max_flow": r["max_flow"], "queue": r["queue"]} for k, r in v["rows"].items()}} for i, v in sens.items()},
        }
        out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\n[OK] Ringkasan diekspor ke {out}")


if __name__ == "__main__":
    main()