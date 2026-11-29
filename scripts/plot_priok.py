"""Generator visualisasi graf 20 simpul & grafik perbandingan kasus Priok.

Contoh penggunaan (dari dalam folder `src`):
    python -m scripts.plot_priok
    python -m scripts.plot_priok --out output/figures
"""
from __future__ import annotations

import argparse
import sys
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # render langsung ke file PNG tanpa membuka jendela GUI
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from algorithms.maxflow.maxflow_core import edmonds_karp  # noqa: E402
from algorithms.spanning_tree.mst_core import kruskal  # noqa: E402
from scripts.run_priok import (  # noqa: E402
    CASE_A,
    CASE_B,
    flow_edges,
    fmt,
    load_case,
    mst_edges,
    run_model_a,
    run_model_b,
    run_supply_sensitivity,
)

# --- Pengelompokan warna simpul per koridor ---
MODEL_A_GROUPS = {
    "Virtual / Suplai":       ("#475569", {0, 1}),
    "Koridor Tol":            ("#2563EB", {9, 2, 3, 11, 4}),
    "Koridor Yos Sudarso":    ("#0D9488", {10, 14, 15, 17, 5, 18}),
    "Koridor Timur/Cilincing":("#7C3AED", {12, 13, 6, 16, 19}),
    "Gerbang & Tujuan NPCT1": ("#D97706", {7, 8}),
}

MODEL_B_GROUPS = {
    "Asal & Tujuan":          ("#D97706", {0, 5}),
    "Koridor Yos Sudarso":    ("#2563EB", {6, 1, 7, 8, 9}),
    "Koridor Cilincing":      ("#7C3AED", {10, 2, 11, 12, 13}),
    "Koridor Tol Umum":       ("#0D9488", {14, 3, 15, 16}),
    "Jalan Darurat Tol":      ("#16A34A", {4, 17, 18, 19}),
}

# Penyesuaian posisi label simpul (dx, dy) agar tidak bertumpuk
MODEL_A_LABEL_OFFSET = {
    0: (0.0, 0.34),   1: (0.0, 0.36),   2: (0.0, 0.34),   3: (0.0, -0.34),
    4: (0.15, 0.34),  5: (0.0, 0.34),   6: (0.0, -0.36),  7: (0.0, 0.36),
    8: (0.0, 0.36),   9: (-0.1, 0.35),  10: (-0.1, 0.34), 11: (0.0, 0.35),
    12: (-0.15, -0.36), 13: (0.0, -0.35), 14: (-0.1, -0.34), 15: (0.0, -0.36),
    16: (0.0, 0.34),  17: (0.0, 0.35),  18: (0.0, -0.35), 19: (0.0, -0.35),
}

# Kelengkungan khusus untuk sisi yang melintasi area padat
MODEL_A_EDGE_CURVE = {
    (1, 7): -0.34,
    (10, 17): -0.14,
    (13, 19): 0.14,
    (1, 13): 0.14,
    (4, 7): -0.06,
}


def node_color(nid: int, groups: dict) -> str:
    for color, members in groups.values():
        if nid in members:
            return color
    return "#334155"


def bezier_midpoint(p1: tuple[float, float], p2: tuple[float, float], rad: float) -> tuple[float, float]:
    """Titik tengah kurva arc3 untuk penempatan label sisi."""
    x1, y1 = p1
    x2, y2 = p2
    mx, my = (x1 + x2) / 2.0, (y1 + y2) / 2.0
    if abs(rad) < 1e-9:
        return mx, my
    dx, dy = x2 - x1, y2 - y1
    return mx + 0.5 * rad * dy, my - 0.5 * rad * dx


def draw_nodes(ax, pos: dict, labels: dict, groups: dict, node_ids, label_offsets: dict | None = None,
               node_radius: float = 0.17, font_size: float = 7.5):
    for nid in node_ids:
        x, y = pos[nid]
        col = node_color(nid, groups)
        circle = mpatches.Circle((x, y), radius=node_radius, facecolor=col,
                                 edgecolor="white", linewidth=1.8, zorder=5)
        ax.add_patch(circle)
        ax.text(x, y, str(nid), color="white", fontsize=8.5, fontweight="bold",
                ha="center", va="center", zorder=6)

        dx, dy = (label_offsets or {}).get(nid, (0.0, 0.32))
        wrapped = textwrap.fill(labels[nid], width=17)
        ax.text(
            x + dx, y + dy, wrapped, fontsize=font_size, fontweight="semibold",
            color="#0F172A", ha="center", va="center", zorder=7,
            bbox=dict(boxstyle="round,pad=0.18", facecolor="white", edgecolor="#CBD5E1", alpha=0.92, lw=0.7),
        )


def draw_edge(ax, p1, p2, label: str, color: str, lw: float = 1.6, ls: str = "-",
              directed: bool = True, rad: float = 0.0, label_color: str = "#1E293B",
              zorder: int = 2, font_size: float = 7.2):
    arrowstyle = "-|>,head_length=5.5,head_width=3.2" if directed else "-"
    patch = mpatches.FancyArrowPatch(
        p1, p2, arrowstyle=arrowstyle, shrinkA=13, shrinkB=13,
        connectionstyle=f"arc3,rad={rad}", color=color, linewidth=lw,
        linestyle=ls, zorder=zorder, alpha=0.92,
    )
    ax.add_patch(patch)
    if label:
        lx, ly = bezier_midpoint(p1, p2, rad)
        ax.text(
            lx, ly, label, fontsize=font_size, fontweight="bold" if lw >= 2.5 else "normal",
            color=label_color, ha="center", va="center", zorder=zorder + 2,
            bbox=dict(boxstyle="round,pad=0.14", facecolor="white", edgecolor="none", alpha=0.88),
        )


def plot_model_a_scenario(case: dict, scenario_id: str, out_path: Path):
    pos = {n["id"]: tuple(n["pos"]) for n in case["raw"]["nodes"]}
    labels = case["labels"]
    sc = next(s for s in case["scenarios"] if s["id"] == scenario_id)

    fe = flow_edges(case["edges"], sc["overrides"])
    res = edmonds_karp(fe, case["start"], case["goal"], labels)
    cut_set = {(u, v) for u, v, _ in res.cut_edges}
    supply = 4000.0
    queue = max(0.0, supply - res.value)

    fig, ax = plt.subplots(figsize=(16.5, 9.5), dpi=300)
    ax.set_facecolor("#F8FAFC")

    for u, v, cap in fe:
        if cap <= 0:
            continue
        is_cut = (u, v) in cut_set
        is_virtual = (u == 0 or u == 1) and (u, v) != (1, 7)
        rad = MODEL_A_EDGE_CURVE.get((u, v), 0.0)

        if is_cut:
            col, lw, ls, lcol, z = "#DC2626", 3.0, "-", "#B91C1C", 4
        elif (u, v) == (1, 7):
            col, lw, ls, lcol, z = "#059669", 2.6, "--", "#047857", 3
        elif is_virtual:
            col, lw, ls, lcol, z = "#94A3B8", 1.3, ":", "#475569", 2
        else:
            col, lw, ls, lcol, z = "#64748B", 1.6, "-", "#1E293B", 2

        edge_lbl = f"NPEA: {fmt(cap)}" if (u, v) == (1, 7) else fmt(cap)
        draw_edge(ax, pos[u], pos[v], edge_lbl, col, lw=lw, ls=ls, directed=True,
                  rad=rad, label_color=lcol, zorder=z)

    draw_nodes(ax, pos, labels, MODEL_A_GROUPS, list(labels.keys()), MODEL_A_LABEL_OFFSET)

    # Legenda
    handles = [mpatches.Patch(color=col, label=name) for name, (col, _) in MODEL_A_GROUPS.items()]
    handles.append(plt.Line2D([0], [0], color="#DC2626", lw=3.0, label="Sisi Min-Cut (Bottleneck)"))
    handles.append(plt.Line2D([0], [0], color="#64748B", lw=1.6, label="Ruas fisik (angka = kapasitas truk/hari)"))
    if any((u, v) == (1, 7) and cap > 0 for u, v, cap in fe):
        handles.append(plt.Line2D([0], [0], color="#059669", lw=2.6, ls="--", label="Jalan baru NPEA (aktif)"))
    ax.legend(handles=handles, loc="lower right", frameon=True, facecolor="white",
              edgecolor="#CBD5E1", fontsize=8.5, ncol=2)

    ax.set_title(
        f"Model A (20 Simpul) — {scenario_id}: {sc['name']}\n"
        f"Max Flow = {fmt(res.value)} truk/hari  |  Antrean = {fmt(queue)} truk/hari  |  "
        f"Kapasitas Min-Cut = {fmt(res.cut_capacity)} truk/hari",
        fontsize=13, fontweight="bold", color="#0F172A", pad=14,
    )
    ax.set_xlim(-0.7, 9.8)
    ax.set_ylim(-0.3, 6.2)
    ax.axis("off")

    fig.savefig(out_path, dpi=300, bbox_inches="tight", pad_inches=0.25)
    plt.close(fig)


def plot_model_a_mst(case: dict, out_path: Path):
    pos = {n["id"]: tuple(n["pos"]) for n in case["raw"]["nodes"]}
    labels = case["labels"]
    me = mst_edges(case["edges"])
    kr = kruskal(me, labels)

    mst_set = {frozenset((u, v)) for u, v, _ in kr.edges}
    physical_nodes = sorted({u for u, v, _ in me} | {v for u, v, _ in me})

    fig, ax = plt.subplots(figsize=(15.5, 9.2), dpi=300)
    ax.set_facecolor("#F8FAFC")

    for u, v, w, cap in case["edges"]:
        if w <= 0:
            continue
        pair = frozenset((u, v))
        rad = MODEL_A_EDGE_CURVE.get((u, v), 0.0)
        if pair in mst_set:
            col, lw, ls, lcol, z = "#059669", 3.0, "-", "#065F46", 4
        elif cap > 0:
            col, lw, ls, lcol, z = "#EA580C", 2.0, "--", "#C2410C", 3
        else:
            col, lw, ls, lcol, z = "#CBD5E1", 1.2, ":", "#64748B", 2
        draw_edge(ax, pos[u], pos[v], f"{w:g} km", col, lw=lw, ls=ls, directed=False,
                  rad=rad, label_color=lcol, zorder=z)

    phys_groups = {k: v for k, v in MODEL_A_GROUPS.items() if k != "Virtual / Suplai"}
    draw_nodes(ax, pos, labels, phys_groups, physical_nodes, MODEL_A_LABEL_OFFSET)

    handles = [mpatches.Patch(color=col, label=name) for name, (col, _) in phys_groups.items()]
    handles.append(plt.Line2D([0], [0], color="#059669", lw=3.0, label=f"Sisi MST ({len(kr.edges)} sisi, total {kr.total:.1f} km)"))
    handles.append(plt.Line2D([0], [0], color="#EA580C", lw=2.0, ls="--", label="Sisi pembawa aliran (TIDAK masuk MST)"))
    handles.append(plt.Line2D([0], [0], color="#CBD5E1", lw=1.4, ls=":", label="Sisi penghubung non-MST (kapasitas 0)"))
    ax.legend(handles=handles, loc="lower right", frameon=True, facecolor="white",
              edgecolor="#CBD5E1", fontsize=8.5, ncol=2)

    ax.set_title(
        f"Minimum Spanning Tree (Kruskal & Prim) — 18 Simpul Fisik Akses Tanjung Priok\n"
        f"Total Panjang MST = {kr.total:.1f} km ({len(kr.edges)} sisi)  |  "
        f"5 Sisi Pembawa Aliran Tidak Masuk MST",
        fontsize=13, fontweight="bold", color="#0F172A", pad=14,
    )
    ax.set_xlim(1.1, 9.8)
    ax.set_ylim(-0.3, 6.2)
    ax.axis("off")

    fig.savefig(out_path, dpi=300, bbox_inches="tight", pad_inches=0.25)
    plt.close(fig)


def plot_model_a_comparison(case: dict, out_path: Path):
    rows = run_model_a(case)
    sens = run_supply_sensitivity(case)

    ids = [r["id"] for r in rows]
    flows = [r["max_flow"] for r in rows]
    queues_4k = [r["queue"] for r in rows]
    queues_7k = [sens["S7"]["rows"][sid]["queue"] for sid in ids]

    x = list(range(len(ids)))
    w = 0.36

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.5, 5.8), dpi=300)
    fig.patch.set_facecolor("white")

    # Panel 1: Max Flow vs Antrean (suplai 4.000)
    b1 = ax1.bar([i - w / 2 for i in x], flows, width=w, color="#2563EB", label="Max Flow Terlayani")
    b2 = ax1.bar([i + w / 2 for i in x], queues_4k, width=w, color="#DC2626", label="Antrean Truk")
    ax1.axhline(4000, color="#475569", ls="--", lw=1.2, label="Suplai Pelindo (4.000/hari)")
    ax1.set_xticks(x)
    ax1.set_xticklabels(ids, fontweight="bold")
    ax1.set_ylabel("Jumlah Truk per Hari", fontweight="semibold")
    ax1.set_title("Perbandingan Skenario K1–K8 (Suplai 4.000 truk/hari)", fontweight="bold", pad=10)
    ax1.set_ylim(0, 4700)
    ax1.grid(axis="y", linestyle=":", alpha=0.6)
    ax1.legend(frameon=True, fontsize=8.5)
    for bar in list(b1) + list(b2):
        h = bar.get_height()
        if h > 0:
            ax1.text(bar.get_x() + bar.get_width() / 2, h + 70, fmt(h),
                     ha="center", va="bottom", fontsize=7.5, fontweight="bold")

    # Panel 2: Sensitivitas Antrean (4.000 vs 7.000)
    b3 = ax2.bar([i - w / 2 for i in x], queues_4k, width=w, color="#F59E0B", label="Antrean @ Suplai 4.000 (Pelindo)")
    b4 = ax2.bar([i + w / 2 for i in x], queues_7k, width=w, color="#B91C1C", label="Antrean @ Suplai 7.000 (Pemprov DKI)")
    ax2.set_xticks(x)
    ax2.set_xticklabels(ids, fontweight="bold")
    ax2.set_ylabel("Antrean Truk per Hari", fontweight="semibold")
    ax2.set_title("Sensitivitas Antrean: Suplai 4.000 vs 7.000 truk/hari", fontweight="bold", pad=10)
    ax2.set_ylim(0, 5900)
    ax2.grid(axis="y", linestyle=":", alpha=0.6)
    ax2.legend(frameon=True, fontsize=8.5)
    for bar in list(b3) + list(b4):
        h = bar.get_height()
        ax2.text(bar.get_x() + bar.get_width() / 2, h + 80, fmt(h),
                 ha="center", va="bottom", fontsize=7.5, fontweight="bold")

    fig.suptitle("Evaluasi Kapasitas & Sensitivitas Suplai — Model A (20 Simpul)",
                 fontsize=13.5, fontweight="bold", y=1.02)
    fig.tight_layout()
    fig.savefig(out_path, dpi=300, bbox_inches="tight", pad_inches=0.25)
    plt.close(fig)


def plot_model_b(case: dict, out_path: Path):
    pos = {n["id"]: tuple(n["pos"]) for n in case["raw"]["nodes"]}
    labels = case["labels"]
    results = run_model_b(case)
    ev = case["events"][0]

    configs = [
        (
            "A. Tanpa Jalan Darurat Tol (Kondisi Macet)",
            flow_edges(case["edges"]),
            results["tanpa jalan darurat"],
        ),
        (
            "B. Dengan Jalan Darurat Tol Dibuka (+10/jam)",
            flow_edges(case["edges"], [{"edge": ev["target_edge"], "capacity": ev["new_capacity"]}]),
            results["dengan jalan darurat"],
        ),
    ]

    label_offsets = {nid: (0.0, 0.30) for nid in labels}
    label_offsets[0] = (-0.15, 0.35)
    label_offsets[5] = (0.15, 0.35)
    for nid in (4, 17, 18, 19):
        label_offsets[nid] = (0.0, -0.32)

    fig, axes = plt.subplots(2, 1, figsize=(16.0, 12.2), dpi=300)

    for ax, (subtitle, fe, res) in zip(axes, configs):
        ax.set_facecolor("#F8FAFC")
        cut_set = {(u, v) for u, v, _ in res.cut_edges}

        for u, v, cap in fe:
            is_cut = (u, v) in cut_set
            is_emergency = (u in {0, 4, 17, 18, 19}) and (v in {4, 17, 18, 19, 5})
            if cap <= 0:
                col, lw, ls, lcol, z = "#94A3B8", 1.6, "--", "#64748B", 2
                lbl = "0 (tutup)"
            elif is_cut:
                col, lw, ls, lcol, z = "#DC2626", 3.0, "-", "#B91C1C", 4
                lbl = f"{fmt(cap)}/jam"
            elif is_emergency:
                col, lw, ls, lcol, z = "#16A34A", 2.5, "-", "#15803D", 3
                lbl = f"{fmt(cap)}/jam"
            else:
                col, lw, ls, lcol, z = "#64748B", 1.6, "-", "#1E293B", 2
                lbl = f"{fmt(cap)}/jam"

            draw_edge(ax, pos[u], pos[v], lbl, col, lw=lw, ls=ls, directed=True,
                      rad=0.0, label_color=lcol, zorder=z, font_size=7.0)

        draw_nodes(ax, pos, labels, MODEL_B_GROUPS, list(labels.keys()),
                   label_offsets, node_radius=0.15, font_size=7.2)

        ax.set_title(
            f"{subtitle}  —  Max Flow = {fmt(res.value)} kendaraan darurat/jam",
            fontsize=11.5, fontweight="bold", color="#0F172A", pad=10,
        )
        ax.set_xlim(-0.7, 8.8)
        ax.set_ylim(-0.15, 4.65)
        ax.axis("off")

    handles = [mpatches.Patch(color=col, label=name) for name, (col, _) in MODEL_B_GROUPS.items()]
    handles.append(plt.Line2D([0], [0], color="#DC2626", lw=3.0, label="Sisi Min-Cut (Bottleneck)"))
    handles.append(plt.Line2D([0], [0], color="#94A3B8", lw=1.6, ls="--", label="Jalur belum dibuka (0/jam)"))
    fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.5, -0.01),
               frameon=True, facecolor="white", edgecolor="#CBD5E1", fontsize=8.8, ncol=4)

    fig.suptitle("Model B (20 Simpul): Jalur Ambulans Menuju RSUD Koja",
                 fontsize=14, fontweight="bold", color="#0F172A", y=0.995)
    fig.tight_layout(rect=[0, 0.04, 1, 0.97])
    fig.savefig(out_path, dpi=300, bbox_inches="tight", pad_inches=0.25)
    plt.close(fig)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Generate gambar graf 20 simpul kasus Priok.")
    ap.add_argument("--out", default="output/figures", help="Folder tujuan file PNG")
    args = ap.parse_args(argv)

    out_dir = Path(args.out)
    if not out_dir.is_absolute():
        out_dir = ROOT / out_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    case_a = load_case(CASE_A)
    case_b = load_case(CASE_B)

    outputs = [
        ("Model A — K1 (Kondisi Kemacetan)",      out_dir / "01_model_a_k1_kemacetan.png"),
        ("Model A — K3 (Gerbang NPCT1 4.000)",    out_dir / "02_model_a_k3_gerbang_4000.png"),
        ("Model A — K4 (Gerbang 4.000 + NPEA)",   out_dir / "03_model_a_k4_gerbang_npea.png"),
        ("Model A — MST 18 Simpul Fisik",         out_dir / "04_model_a_mst.png"),
        ("Model A — Grafik Batang K1–K8 & Suplai",out_dir / "05_model_a_perbandingan_skenario.png"),
        ("Model B — Jalur Ambulans RSUD Koja",    out_dir / "06_model_b_ambulans.png"),
    ]

    plot_model_a_scenario(case_a, "K1", outputs[0][1])
    plot_model_a_scenario(case_a, "K3", outputs[1][1])
    plot_model_a_scenario(case_a, "K4", outputs[2][1])
    plot_model_a_mst(case_a, outputs[3][1])
    plot_model_a_comparison(case_a, outputs[4][1])
    plot_model_b(case_b, outputs[5][1])

    print("Berhasil membuat 6 gambar graf:")
    for title, path in outputs:
        print(f"  [OK] {title:<40} -> {path}")


if __name__ == "__main__":
    main()