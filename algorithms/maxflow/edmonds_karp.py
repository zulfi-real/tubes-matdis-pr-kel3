"""Max flow biasa (baseline): Edmonds-Karp = Ford-Fulkerson dengan BFS."""
from algorithms.maxflow._flow_adapter import FlowAdapter
from algorithms.maxflow.maxflow_core import edmonds_karp
from algorithms.registry import AlgorithmRegistry      # SESUAIKAN path import


class EdmondsKarpMaxFlow(FlowAdapter):
    def _solve(self, edges, s, t, labels, log):
        return edmonds_karp(edges, s, t, labels, log)


# SESUAIKAN: cara registrasi mengikuti TUTORIAL.md (register / register_alias)
AlgorithmRegistry.register("edmonds_karp", EdmondsKarpMaxFlow)
AlgorithmRegistry.register_alias("maxflow", "edmonds_karp")
