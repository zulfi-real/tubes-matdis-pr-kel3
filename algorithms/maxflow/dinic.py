"""Max flow advance: algoritma Dinic (level graph + blocking flow)."""
from algorithms.maxflow._flow_adapter import FlowAdapter
from algorithms.maxflow.maxflow_core import dinic
from algorithms.registry import AlgorithmRegistry      # SESUAIKAN path import


class DinicMaxFlow(FlowAdapter):
    def _solve(self, edges, s, t, labels, log):
        return dinic(edges, s, t, labels, log)


AlgorithmRegistry.register("dinic", DinicMaxFlow)
AlgorithmRegistry.register_alias("maxflow_advanced", "dinic")
