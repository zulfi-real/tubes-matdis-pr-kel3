"""Test mandiri kasus Priok: mencocokkan hasil dengan Tabel 5.1-5.3 laporan."""
import pytest

from algorithms.maxflow.maxflow_core import dinic, edmonds_karp
from algorithms.spanning_tree.mst_core import kruskal, prim
from scripts.run_priok import (CASE_A, CASE_B, flow_edges, load_case, mst_edges,
                               run_model_a, run_model_b)

EXPECTED_A = {"K1": 2500, "K2": 2500, "K3": 3800, "K4": 4000,
              "K5": 2000, "K6": 4000, "K7": 3300, "K8": 3500}
EXPECTED_QUEUE = {"K1": 1500, "K2": 1500, "K3": 200, "K4": 0,
                  "K5": 2000, "K6": 0, "K7": 700, "K8": 500}


@pytest.fixture(scope="module")
def case_a():
    return load_case(CASE_A)


@pytest.fixture(scope="module")
def case_b():
    return load_case(CASE_B)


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
    assert [(u, v) for u, v, _ in res.cut_edges] == [(7, 8)]   # D -> T


def test_k3_langkah_edmonds_karp_sesuai_laporan(case_a):
    sc = next(s for s in case_a["scenarios"] if s["id"] == "K3")
    fe = flow_edges(case_a["edges"], sc["overrides"])
    res = edmonds_karp(fe, case_a["start"], case_a["goal"])
    assert sorted(s["bottleneck"] for s in res.steps) == [300, 700, 1000, 1800]


def test_mst_kruskal_sama_dengan_prim(case_a):
    me = mst_edges(case_a["edges"])
    kr, pr = kruskal(me), prim(me, 7)
    assert kr.total == pytest.approx(10.3)
    assert pr.total == pytest.approx(10.3)
    assert {frozenset((u, v)) for u, v, _ in kr.edges} == {
        frozenset(p) for p in [(7, 8), (5, 7), (4, 5), (6, 7), (2, 3), (3, 4)]}


def test_mst_tidak_memuat_sisi_pembawa_aliran(case_a):
    kr = kruskal(mst_edges(case_a["edges"]))
    chosen = {frozenset((u, v)) for u, v, _ in kr.edges}
    assert frozenset((4, 7)) not in chosen      # A-D membawa 1.000 truk pada K3
    assert frozenset((2, 4)) not in chosen      # J-A


def test_model_b_jalan_darurat(case_b):
    out = run_model_b(case_b)
    assert out["tanpa jalan darurat"].value == pytest.approx(7)
    assert out["dengan jalan darurat"].value == pytest.approx(17)
