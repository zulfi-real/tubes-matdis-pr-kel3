"""Inti algoritma Minimum Spanning Tree (Kruskal dan Prim), murni Python.

Sisi MST dianggap tak berarah. Sisi berbobot <= 0 dilewati (dipakai untuk sisi
virtual seperti 'Sumber' dan 'Volume truk' pada model max flow).
"""
from __future__ import annotations

import heapq
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Tuple

Edge = Tuple[int, int, float]
LogFn = Optional[Callable[..., None]]


@dataclass
class MSTResult:
    edges: List[Edge]
    total: float
    rejected: List[Edge] = field(default_factory=list)


def _name(labels, n):
    return str(labels.get(n, n)) if labels else str(n)


def _num(x: float) -> str:
    return str(int(x)) if abs(x - round(x)) < 1e-9 else f"{x:g}"


def _undirected(edges: List[Edge]) -> List[Edge]:
    best: Dict[frozenset, Edge] = {}
    for u, v, w in edges:
        if w is None or w <= 0 or u == v:
            continue
        k = frozenset((u, v))
        if k not in best or w < best[k][2]:
            best[k] = (u, v, w)
    return list(best.values())


def kruskal(edges: List[Edge], labels: Optional[dict] = None, log: LogFn = None) -> MSTResult:
    es = sorted(_undirected(edges), key=lambda e: e[2])
    parent: Dict[int, int] = {}

    def find(x: int) -> int:
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    chosen, rejected, total = [], [], 0.0
    if log:
        log("INITIALIZE", f"Kruskal: {len(es)} sisi diurutkan dari jarak terpendek.")
    for u, v, w in es:
        ru, rv = find(u), find(v)
        if ru != rv:
            parent[ru] = rv
            chosen.append((u, v, w))
            if log:
                log("ACCEPT", f"Sisi {_name(labels, u)} - {_name(labels, v)} ({_num(w)} km) diterima; "
                              f"total jarak naik dari {_num(total)} jadi {_num(total + w)}.")
            total += w
        else:
            rejected.append((u, v, w))
            if log:
                log("REJECT", f"Sisi {_name(labels, u)} - {_name(labels, v)} ({_num(w)} km) ditolak "
                              f"karena membentuk siklus.")
    if log:
        log("DONE", f"MST selesai: {len(chosen)} sisi, total jarak {_num(total)} km.")
    return MSTResult(chosen, total, rejected)


def prim(edges: List[Edge], start: int, labels: Optional[dict] = None, log: LogFn = None) -> MSTResult:
    es = _undirected(edges)
    adj: Dict[int, List[Tuple[float, int, int]]] = {}
    for u, v, w in es:
        adj.setdefault(u, []).append((w, u, v))
        adj.setdefault(v, []).append((w, v, u))
    visited = {start}
    heap, counter = [], 0
    for w, a, b in adj.get(start, []):
        heapq.heappush(heap, (w, counter, a, b))
        counter += 1
    chosen, total = [], 0.0
    if log:
        log("INITIALIZE", f"Prim dimulai dari {_name(labels, start)}.")
    while heap:
        w, _, a, b = heapq.heappop(heap)
        if b in visited:
            continue
        visited.add(b)
        chosen.append((a, b, w))
        if log:
            log("ACCEPT", f"Sisi {_name(labels, a)} - {_name(labels, b)} ({_num(w)} km) ditambahkan; "
                          f"total jarak naik dari {_num(total)} jadi {_num(total + w)}.")
        total += w
        for w2, a2, b2 in adj.get(b, []):
            if b2 not in visited:
                heapq.heappush(heap, (w2, counter, a2, b2))
                counter += 1
    if log:
        log("DONE", f"MST selesai: {len(chosen)} sisi, total jarak {_num(total)} km.")
    return MSTResult(chosen, total)
