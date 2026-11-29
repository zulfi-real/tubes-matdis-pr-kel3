"""Test mandiri kasus Priok (versi 20 simpul): mencocokkan hasil dengan laporan."""
import pytest

from algorithms.maxflow.maxflow_core import dinic, edmonds_karp
from algorithms.spanning_tree.mst_core import kruskal, prim
from scripts.run_priok import (CASE_A, CASE_B, flow_edges, load_case, mst_edges,
                               run_model_a, run_model_b, run_supply_sensitivity)

EXPECTED_A = {"K1": 2500, "K2": 2500, "K3": 3800, "K4": 4000,
              "K5": 2000, "K6": 4000, "K7": 3300, "K8": 3500}
EXPECTED_QUEUE = {"K1": 1500, "K2": 1500, "K3": 200, "K4": 0,
                  "K5": 2000, "K6": 0, "K7": 700, "K8": 500}
EXPECTED_MST_EDGES = [
    (7, 8), (18, 7), (19, 7), (5, 18), (17, 5), (16, 19), (6, 16), (4, 17),
    (14, 15), (15, 5), (11, 4), (2, 3), (10, 17), (13, 19), (2, 11), (12, 13), (9, 2),
]


@pytest.fixture(scope="module")
def case_a():
    return load_case(CASE_A)


@pytest.fixture(scope="module")
def case_b():
    return load_case(CASE_B)


def test_jumlah_simpul_20(case_a, case_b):
    assert len(case_a["labels"]) == 20
    assert len(case_b["labels"]) == 20


@pytest.mark.parametrize("sid", EXPECTED_A)
def test_max_flow_semua_skenario(case_a, sid):
    sc = next(s for s in case_a["scenarios"] if s["id"] == sid)
    fe = flow_edges(case_a["edges"], sc["overrides"])
    ek = edmonds_karp(fe, case_a["start"], case_a["goal"])
    dn = dinic(fe, case_a["start"], case_a["goal"])
    assert ek.value == pytest.approx(EXPECTED_A[sid])
    assert dn.value == pytest.approx(EXPECTED_A[sid])          # kedua algoritma harus sama
    assert ek.cut_capacity == pytest.approx(ek.value)          # teorema max-flow min-cut


def test_antrean(case_a):
    rows = {r["id"]: r for r in run_model_a(case_a)}
    for sid, q in EXPECTED_QUEUE.items():
        assert rows[sid]["queue"] == pytest.approx(q)


def test_k1_bottleneck_di_gerbang_npct1(case_a):
    fe = flow_edges(case_a["edges"], [])
    res = edmonds_karp(fe, case_a["start"], case_a["goal"])
    assert [(u, v) for u, v, _ in res.cut_edges] == [(7, 8)]   # Gerbang NPCT1 -> Truk terlayani


def test_k3_langkah_edmonds_karp_valid(case_a):
    sc = next(s for s in case_a["scenarios"] if s["id"] == "K3")
    fe = flow_edges(case_a["edges"], sc["overrides"])
    res = edmonds_karp(fe, case_a["start"], case_a["goal"])
    bottlenecks = [s["bottleneck"] for s in res.steps]
    assert len(bottlenecks) >= 4
    assert all(b > 0 for b in bottlenecks)
    assert sum(bottlenecks) == pytest.approx(3800)


def test_mst_kruskal_sama_dengan_prim(case_a):
    me = mst_edges(case_a["edges"])
    kr, pr = kruskal(me), prim(me, me[0][0])
    assert kr.total == pytest.approx(30.1)
    assert pr.total == pytest.approx(30.1)
    assert len(kr.edges) == 17                                 # 18 simpul fisik - 1
    assert {frozenset((u, v)) for u, v, _ in kr.edges} == {
        frozenset(p) for p in EXPECTED_MST_EDGES}


def test_mst_tidak_memuat_sisi_pembawa_aliran(case_a):
    kr = kruskal(mst_edges(case_a["edges"]))
    chosen = {frozenset((u, v)) for u, v, _ in kr.edges}
    assert frozenset((4, 7)) not in chosen      # Akses tol -> Gerbang NPCT1 (membawa 1.000 truk di K3)
    assert frozenset((3, 4)) not in chosen      # Tol Layang MBZ -> Akses tol
    assert frozenset((12, 6)) not in chosen     # Tol JTCC -> Jl. Cilincing


def test_model_b_jalan_darurat(case_b):
    out = run_model_b(case_b)
    assert out["tanpa jalan darurat"].value == pytest.approx(7)
    assert out["dengan jalan darurat"].value == pytest.approx(17)


def test_sensitivitas_suplai_max_flow_tetap(case_a):
    """Menaikkan suplai 4.000 -> 7.000 tidak mengubah aliran maksimum: bottleneck ada di gerbang/akses."""
    sens = run_supply_sensitivity(case_a)
    for sid, exp in EXPECTED_A.items():
        assert sens["S4"]["rows"][sid]["max_flow"] == pytest.approx(exp)
        assert sens["S7"]["rows"][sid]["max_flow"] == pytest.approx(exp)


def test_sensitivitas_suplai_antrean(case_a):
    sens = run_supply_sensitivity(case_a)
    for sid, exp in EXPECTED_A.items():
        assert sens["S7"]["rows"][sid]["queue"] == pytest.approx(7000 - exp)
    assert [(u, v) for u, v, _ in sens["S7"]["rows"]["K1"]["cut"]] == [(7, 8)]   # bottleneck K1 tetap 7 -> 8