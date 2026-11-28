"""Inti algoritma Maximum Flow (murni Python, tanpa dependensi).

Berisi dua algoritma:
  - edmonds_karp : Ford-Fulkerson dengan BFS (baseline, "max flow biasa")
  - dinic        : level graph + blocking flow (advance)

Kedua fungsi menerima daftar sisi berarah [(u, v, kapasitas), ...] dan
mengembalikan MaxFlowResult. Callback `log(action, narrative, **data)`
bersifat opsional; adapter template memakainya untuk semantic logging.
"""
from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Set, Tuple

Edge = Tuple[int, int, float]
LogFn = Optional[Callable[..., None]]
EPS = 1e-9


@dataclass
class MaxFlowResult:
    value: float
    flow: Dict[Tuple[int, int], float]
    source_side: Set[int]
    cut_edges: List[Tuple[int, int, float]]
    # Edmonds-Karp: satu entri = satu lintasan augmentasi.
    # Dinic: satu entri = satu fase (level graph + blocking flow).
    steps: List[dict] = field(default_factory=list)

    @property
    def cut_capacity(self) -> float:
        return sum(c for _, _, c in self.cut_edges)


def _build(edges: List[Edge]):
    cap: Dict[int, Dict[int, float]] = defaultdict(lambda: defaultdict(float))
    orig: Dict[Tuple[int, int], float] = {}
    for u, v, c in edges:
        cap[u][v] += c
        cap[v][u] += 0.0  # sisi balik (graf residual)
        orig[(u, v)] = orig.get((u, v), 0.0) + c
    return cap, orig


def _name(labels: Optional[dict], n: int) -> str:
    return str(labels.get(n, n)) if labels else str(n)


def _path_text(path: List[int], labels: Optional[dict]) -> str:
    return " -> ".join(_name(labels, n) for n in path)


def _num(x: float) -> str:
    return str(int(x)) if abs(x - round(x)) < EPS else f"{x:g}"


def _finish(cap, orig, s: int, steps: List[dict]) -> MaxFlowResult:
    # Himpunan simpul yang masih terjangkau dari source pada graf residual
    seen = {s}
    q = deque([s])
    while q:
        u = q.popleft()
        for v, c in cap[u].items():
            if c > EPS and v not in seen:
                seen.add(v)
                q.append(v)
    flow = {e: max(0.0, c - cap[e[0]][e[1]]) for e, c in orig.items()}
    value = sum(f for (u, _), f in flow.items() if u == s) - sum(
        f for (_, v), f in flow.items() if v == s
    )
    cut = [(u, v, c) for (u, v), c in orig.items() if u in seen and v not in seen and c > 0]
    return MaxFlowResult(value, flow, seen, cut, steps)


def _log_done(log: LogFn, labels, res: MaxFlowResult, unit: str):
    if not log:
        return
    cut_txt = ", ".join(
        f"{_name(labels, u)} -> {_name(labels, v)} ({_num(c)})" for u, v, c in res.cut_edges
    )
    log(
        "DONE",
        f"Tidak ada lintasan baru. Aliran maksimum = {_num(res.value)} {unit}. "
        f"Potongan minimum: {cut_txt} (total {_num(res.cut_capacity)}).",
        max_flow=res.value,
        cut_edges=res.cut_edges,
    )


# --------------------------------------------------------------------------
# Edmonds-Karp (baseline)
# --------------------------------------------------------------------------
def edmonds_karp(edges: List[Edge], s: int, t: int, labels: Optional[dict] = None,
                 log: LogFn = None, unit: str = "truk/hari") -> MaxFlowResult:
    cap, orig = _build(edges)
    flow = 0.0
    steps: List[dict] = []
    if log:
        log("INITIALIZE",
            f"Set aliran awal dari {_name(labels, s)} ke {_name(labels, t)} = 0. "
            f"Jumlah sisi = {len(orig)}.", source=s, sink=t)
    while True:
        parent = {s: None}
        q = deque([s])
        while q and t not in parent:
            u = q.popleft()
            for v, c in cap[u].items():
                if c > EPS and v not in parent:
                    parent[v] = u
                    q.append(v)
        if t not in parent:
            break
        path, v = [], t
        while v is not None:
            path.append(v)
            v = parent[v]
        path.reverse()
        b = min(cap[path[i]][path[i + 1]] for i in range(len(path) - 1))
        for i in range(len(path) - 1):
            cap[path[i]][path[i + 1]] -= b
            cap[path[i + 1]][path[i]] += b
        steps.append({"path": path, "bottleneck": b})
        if log:
            log("AUGMENT",
                f"Lintasan {_path_text(path, labels)} ditemukan. Kapasitas sisa terkecil = "
                f"{_num(b)}; total aliran naik dari {_num(flow)} jadi {_num(flow + b)} {unit}.",
                path=path, bottleneck=b, total_before=flow, total_after=flow + b)
        flow += b
    res = _finish(cap, orig, s, steps)
    _log_done(log, labels, res, unit)
    return res


# --------------------------------------------------------------------------
# Dinic (advance)
# --------------------------------------------------------------------------
def dinic(edges: List[Edge], s: int, t: int, labels: Optional[dict] = None,
          log: LogFn = None, unit: str = "truk/hari") -> MaxFlowResult:
    cap, orig = _build(edges)
    steps: List[dict] = []
    total = 0.0
    if log:
        log("INITIALIZE",
            f"Set aliran awal dari {_name(labels, s)} ke {_name(labels, t)} = 0. "
            f"Jumlah sisi = {len(orig)}.", source=s, sink=t)
    phase = 0
    while True:
        level = {s: 0}
        q = deque([s])
        while q:
            u = q.popleft()
            for v, c in cap[u].items():
                if c > EPS and v not in level:
                    level[v] = level[u] + 1
                    q.append(v)
        if t not in level:
            break
        phase += 1
        adj = {u: list(cap[u].keys()) for u in cap}
        ptr = {u: 0 for u in cap}

        def dfs(u: int, f: float) -> Tuple[float, List[int]]:
            if u == t:
                return f, [t]
            while ptr[u] < len(adj[u]):
                v = adj[u][ptr[u]]
                if cap[u][v] > EPS and level.get(v, -1) == level[u] + 1:
                    d, p = dfs(v, min(f, cap[u][v]))
                    if d > EPS:
                        cap[u][v] -= d
                        cap[v][u] += d
                        return d, [u] + p
                ptr[u] += 1
            return 0.0, []

        pushed, paths = 0.0, []
        while True:
            d, p = dfs(s, float("inf"))
            if d <= EPS:
                break
            pushed += d
            paths.append({"path": p, "bottleneck": d})
        steps.append({"phase": phase, "level": dict(level), "paths": paths, "pushed": pushed})
        if log:
            lv = ", ".join(f"{_name(labels, n)}={l}" for n, l in sorted(level.items(), key=lambda x: x[1]))
            log("LEVEL_GRAPH",
                f"Fase {phase}: level graph dibentuk dengan BFS ({lv}).", phase=phase, level=level)
            for pp in paths:
                log("BLOCKING_FLOW",
                    f"Fase {phase}: lintasan {_path_text(pp['path'], labels)} dialiri "
                    f"{_num(pp['bottleneck'])} {unit}.", **pp)
            log("PHASE_DONE",
                f"Fase {phase} selesai: aliran fase ini {_num(pushed)}, total naik dari "
                f"{_num(total)} jadi {_num(total + pushed)} {unit}.",
                phase=phase, pushed=pushed)
        total += pushed
    res = _finish(cap, orig, s, steps)
    _log_done(log, labels, res, unit)
    return res
