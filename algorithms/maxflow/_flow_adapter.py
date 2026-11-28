"""Adapter max flow untuk kerangka template (BaseGraphAlgorithm).

PENTING: bagian bertanda `SESUAIKAN` ditulis berdasarkan dokumentasi TUTORIAL.md
dan BELUM diuji terhadap kode asli template (folder core/ tidak bisa dibaca saat
kode ini dibuat). Cocokkan dengan core/base_algorithm.py milikmu. Logika algoritma
ada di maxflow_core.py dan sudah diuji terpisah (lihat tests/test_priok.py).
"""
from __future__ import annotations

from core.base_algorithm import BaseGraphAlgorithm  # SESUAIKAN path import


class FlowAdapter(BaseGraphAlgorithm):
    SUPPORTED_EVENT_TYPES = frozenset({"DYNAMIC_EDGE_CAPACITY"})

    def __init__(self, graph_model):
        super().__init__(graph_model)
        self._g = graph_model.nx_graph          # SESUAIKAN: graf NetworkX milik template
        self._start = None
        self._goal = None
        self.last_result = None

    # ---- bantuan --------------------------------------------------------
    def _labels(self) -> dict:
        return {n: d.get("label", str(n)) for n, d in self._g.nodes(data=True)}

    def _edges(self):
        return [(u, v, float(d.get("capacity", 0.0))) for u, v, d in self._g.edges(data=True)]

    def _log(self, action: str, narrative: str, **data) -> None:
        fn = getattr(self, "log_step", None)
        if not callable(fn):
            return
        try:
            fn(action=action, action_narrative=narrative, **data)   # SESUAIKAN nama argumen log_step
        except TypeError:
            fn(narrative)

    def _solve(self, edges, s, t, labels, log):
        raise NotImplementedError

    # ---- API template ---------------------------------------------------
    def run(self, start_node, goal_node):
        self._start, self._goal = start_node, goal_node
        self.last_result = self._solve(self._edges(), start_node, goal_node, self._labels(), self._log)
        return self.last_result.value, self.last_result.flow      # SESUAIKAN tipe return jika perlu

    def handle_dynamic_event(self, event_data):
        edge = event_data.get("target_edge") or event_data.get("edge")   # SESUAIKAN nama kunci event
        new_cap = float(event_data["new_capacity"])
        u, v = edge
        labels = self._labels()
        old = self._g[u][v].get("capacity", 0.0) if self._g.has_edge(u, v) else 0.0
        if self._g.has_edge(u, v):
            self._g[u][v]["capacity"] = new_cap
        else:
            self._g.add_edge(u, v, capacity=new_cap, weight=0.0)
        self._log("EVENT",
                  f"Kapasitas {labels.get(u, u)} -> {labels.get(v, v)} berubah dari "
                  f"{old:g} jadi {new_cap:g}. Aliran dihitung ulang.",
                  target_edge=(u, v), old_capacity=old, new_capacity=new_cap)
        start = event_data.get("start_node", event_data.get("start", self._start))
        goal = event_data.get("goal_node", event_data.get("goal", self._goal))
        return self.run(start, goal)
