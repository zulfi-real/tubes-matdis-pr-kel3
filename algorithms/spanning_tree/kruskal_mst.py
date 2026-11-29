"""MST dengan Kruskal dan Prim untuk kerangka template.

Sisi berbobot (weight) <= 0 dianggap sisi virtual dan tidak dihitung.
SESUAIKAN: bagian bertanda SESUAIKAN belum diuji terhadap core/ template asli.
"""
from core.base_algorithm import BaseGraphAlgorithm      # SESUAIKAN path import
from algorithms.registry import AlgorithmRegistry       # SESUAIKAN path import
from algorithms.spanning_tree.mst_core import kruskal, prim


class _MSTAdapter(BaseGraphAlgorithm):
    SUPPORTED_EVENT_TYPES = frozenset({"DYNAMIC_EDGE_WEIGHT"})

    def __init__(self, graph_model):
        super().__init__(graph_model)
        self._g = graph_model.nx_graph
        self._start = None
        self.last_result = None

    def _labels(self):
        return {n: d.get("label", str(n)) for n, d in self._g.nodes(data=True)}

    def _edges(self):
        return [(u, v, float(d.get("weight", 0.0))) for u, v, d in self._g.edges(data=True)]

    def _log(self, action, narrative, **data):
        fn = getattr(self, "log_step", None)
        if not callable(fn):
            return
        try:
            fn(action=action, action_narrative=narrative, **data)   # SESUAIKAN
        except TypeError:
            fn(narrative)

    def _solve(self, start):
        raise NotImplementedError

    def run(self, start_node, goal_node=None):
        self._start = start_node
        self.last_result = self._solve(start_node)
        return self.last_result.total, self.last_result.edges      # SESUAIKAN tipe return

    def handle_dynamic_event(self, event_data):
        u, v = event_data.get("target_edge") or event_data.get("edge")   # SESUAIKAN
        new_w = float(event_data["new_weight"])
        self._g[u][v]["weight"] = new_w
        labels = self._labels()
        self._log("EVENT", f"Jarak {labels.get(u, u)} - {labels.get(v, v)} berubah jadi {new_w:g} km. MST dihitung ulang.")
        return self.run(self._start)


class KruskalMST(_MSTAdapter):
    def _solve(self, start):
        return kruskal(self._edges(), self._labels(), self._log)


class PrimMST(_MSTAdapter):
    def _solve(self, start):
        return prim(self._edges(), start, self._labels(), self._log)


AlgorithmRegistry.register("kruskal_mst", KruskalMST)
AlgorithmRegistry.register("prim_mst", PrimMST)
AlgorithmRegistry.register_alias("spanning_tree", "kruskal_mst")
