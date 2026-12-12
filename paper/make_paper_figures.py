"""
make_softwarex_figures.py
=========================
Figures for the GeoMERIT software paper, generated from the default
knowledge base and live runs of the engine. No value is hard-coded.

  Fig_SX1_architecture.png   software structure
  Fig_SX2_contrast.png       default physical-property-contrast values
  Fig_SX3_breakdown.png      criterion breakdown for the illustrative examples
  Fig_S1_conductivity.png    sensitivity of the ranking to ground conductivity
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

import os as _os
import sys as _sys
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), "src"))
from geomerit import GeophysicalMethodSelector

HERE = os.path.dirname(os.path.abspath(__file__))
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8.5,
                     "savefig.dpi": 300, "axes.spines.top": False,
                     "axes.spines.right": False})
INK, INK2, GRID = "#1f1f1f", "#5c5c5c", "#e4e4e4"
SERIES = {"w_physical_contrast": ("#257de0", "Physical-property contrast"),
          "w_data_quality": ("#f47230", "Data quality and resolution"),
          "w_cost": ("#00b894", "Cost"),
          "w_effort": ("#f2a600", "Time and effort")}
SEQ = LinearSegmentedColormap.from_list(
    "blue", ["#f3f8fe", "#cce3fd", "#9dc8f7", "#6aabf1", "#338ced",
             "#2370cd", "#1757ac", "#0e3d7e"])

sel = GeophysicalMethodSelector()


# --------------------------------------------------------------- Figure 1
def box(ax, x, y, w, h, text, fc, ec, bold_first=True, fs=8):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.015,rounding_size=0.06",
                                fc=fc, ec=ec, lw=1.0))
    lines = text.split("\n")
    ax.text(x + w / 2, y + h - 0.13, lines[0], ha="center", va="top", fontsize=fs + 0.5,
            fontweight="bold" if bold_first else "normal", color=INK)
    if len(lines) > 1:
        ax.text(x + w / 2, y + h - 0.40, "\n".join(lines[1:]), ha="center", va="top",
                fontsize=fs - 0.5, color=INK2, linespacing=1.35)


def arrow(ax, a, b, color="#5c5c5c", ls="-"):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=10, lw=1.1,
                                 color=color, linestyle=ls, shrinkA=1, shrinkB=1))


def fig_architecture():
    fig, ax = plt.subplots(figsize=(7.6, 4.3))
    ax.set_xlim(0, 11.6); ax.set_ylim(0, 6.2); ax.axis("off")
    KBF, KBE = "#fdf3e7", "#b5843a"
    ENF, ENE = "#eaf2fc", "#2370cd"
    OUF, OUE = "#e8f6f1", "#008a6a"
    INF, INE = "#f2f2f2", "#7a7a7a"

    box(ax, 3.3, 5.0, 5.0, 1.05,
        "Scenario and survey design\ntarget, depth, conductivity, noise, budget,\n"
        "time, resolution; optional per-method overrides", INF, INE)
    ax.text(8.45, 5.5, "via Python API\nor command line", ha="left", va="center",
            fontsize=7.2, color=INK2, style="italic")

    ax.text(1.6, 4.45, "Knowledge base\n(editable CSV files)", ha="center", va="center",
            fontsize=8.3, fontweight="bold", color=KBE)
    box(ax, 0.1, 2.9, 3.0, 1.15, "kb_methods.csv\ndepth range, resolution index,\ncost, time, noise and\nconductivity response", KBF, KBE, fs=7.6)
    box(ax, 0.1, 1.55, 3.0, 1.15, "kb_target_contrast.csv\ncontrast X(m,t), low-high\nrange, physical basis", KBF, KBE, fs=7.6)
    box(ax, 0.1, 0.4, 3.0, 0.95, "kb_weights.csv\ndefault weights; named\nprofiles in weight_profiles.csv", KBF, KBE, fs=7.6)

    ax.text(5.8, 4.4, "Decision engine\n(fixed code)", ha="center", va="center",
            fontsize=8.3, fontweight="bold", color=ENE)
    box(ax, 4.15, 3.2, 3.3, 0.85, "Validation\nknowledge base and inputs", ENF, ENE, fs=7.6)
    box(ax, 4.15, 2.05, 3.3, 0.9, "Adjustment factors\ndepth, conductivity,\nnoise, resolution", ENF, ENE, fs=7.6)
    box(ax, 4.15, 0.4, 3.3, 1.4, "Weighted sum\ncontrast, quality, cost and\ntime criteria combined\nwith the criterion weights", ENF, ENE, fs=7.6)

    ax.text(10.0, 4.45, "Outputs", ha="center", va="center", fontsize=8.3,
            fontweight="bold", color=OUE)
    box(ax, 8.55, 2.9, 2.95, 1.15, "Ranked methods\nrank, relative score,\ngap to top", OUF, OUE, fs=7.6)
    box(ax, 8.55, 1.55, 2.95, 1.15, "Score breakdown\nweighted contribution\nof each criterion", OUF, OUE, fs=7.6)
    box(ax, 8.55, 0.4, 2.95, 0.95, "Rank frequencies\nrank 1 and top 3 under\nstated perturbations", OUF, OUE, fs=7.6)

    arrow(ax, (5.8, 5.0), (5.8, 4.72))
    arrow(ax, (3.1, 3.47), (4.15, 3.62), color=KBE, ls=(0, (3, 2)))
    arrow(ax, (3.1, 2.12), (4.15, 2.5), color=KBE, ls=(0, (3, 2)))
    arrow(ax, (3.1, 0.87), (4.15, 1.1), color=KBE, ls=(0, (3, 2)))
    arrow(ax, (5.8, 3.2), (5.8, 2.95), color=ENE)
    arrow(ax, (5.8, 2.05), (5.8, 1.8), color=ENE)
    for y in (3.47, 2.12, 0.87):
        arrow(ax, (7.45, 1.1), (8.55, y), color=OUE)
    fig.savefig(os.path.join(HERE, "Fig_SX1_architecture.png"), bbox_inches="tight",
                facecolor="white")
    plt.close(fig)


# --------------------------------------------------------------- Figure 2
def fig_contrast():
    targets = sel.targets
    methods = sorted(sel.methods, key=lambda m: -max(sel.target_contrast[t][m] for t in targets))
    M = [[sel.target_contrast[t][m] for t in targets] for m in methods]
    fig, ax = plt.subplots(figsize=(4.2, 3.9))
    im = ax.imshow(M, cmap=SEQ, vmin=0, vmax=1, aspect="auto")
    for i, row in enumerate(M):
        for j, v in enumerate(row):
            ax.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=8,
                    color="white" if v >= 0.6 else INK)
    ax.set_xticks(range(len(targets)))
    ax.set_xticklabels([t.capitalize() for t in targets])
    ax.set_yticks(range(len(methods)))
    ax.set_yticklabels([sel.display_names[m] for m in methods])
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_xticks([x - 0.5 for x in range(1, len(targets))], minor=True)
    ax.set_yticks([y - 0.5 for y in range(1, len(methods))], minor=True)
    ax.grid(which="minor", color="white", linewidth=2)
    ax.tick_params(which="minor", length=0)
    cb = fig.colorbar(im, ax=ax, fraction=0.05, pad=0.03)
    cb.set_label("Default contrast value X(m,t)", color=INK2)
    cb.outline.set_visible(False)
    fig.savefig(os.path.join(HERE, "Fig_SX2_contrast.png"), bbox_inches="tight",
                facecolor="white")
    plt.close(fig)


# --------------------------------------------------------------- Figure 3
EXAMPLE_1 = dict(target="groundwater", target_depth=40, conductivity="conductive",
                 noise_level="rural", budget="moderate", time_constraint="moderate",
                 required_resolution=0.7)
EXAMPLE_2 = dict(EXAMPLE_1, target_depth=300)
LONG_ERT = {"ERT": {"depth_max_m": 400}}


def _panel(ax, rows, title, show_names=True):
    rows = rows[::-1]
    for i, r in enumerate(rows):
        left = 0.0
        for key, (col, _) in SERIES.items():
            v = r[key]
            if v > 0:
                ax.barh(i, v, left=left, color=col, height=0.66,
                        edgecolor="white", linewidth=1.2)
            left += v
        ax.text(left + 1.2, i, f"{r['score']:.0f}", va="center", fontsize=7.5, color=INK)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r["display_name"] for r in rows] if show_names else [])
    ax.set_xlim(0, 92)
    ax.xaxis.grid(True, color=GRID, lw=0.6); ax.set_axisbelow(True)
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.set_title(title, loc="left", fontsize=8.5, color=INK)


def fig_breakdown():
    fig, axes = plt.subplots(1, 3, figsize=(7.4, 3.4), sharey=False)
    _panel(axes[0], sel.score_breakdown(EXAMPLE_1), "(a) Coastal aquifer, 40 m")
    _panel(axes[1], sel.score_breakdown(EXAMPLE_2), "(b) Same site, target at 300 m")
    _panel(axes[2], sel.score_breakdown(EXAMPLE_2, overrides=LONG_ERT),
           "(c) As (b), ERT array reaching 400 m")
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c, _ in SERIES.values()]
    fig.legend(handles, [n for _, n in SERIES.values()], loc="upper center", ncol=4,
               frameon=False, fontsize=7.8, bbox_to_anchor=(0.5, 1.04))
    fig.supxlabel("Weighted contribution to composite score", fontsize=8.5, color=INK2, y=0.0)
    fig.tight_layout(w_pad=1.2)
    fig.savefig(os.path.join(HERE, "Fig_SX3_breakdown.png"), bbox_inches="tight",
                facecolor="white")
    plt.close(fig)


# --------------------------------------------------------------- Figure S1
COND_SCENARIO = dict(target="void", target_depth=5, noise_level="rural",
                     budget="moderate", time_constraint="moderate", required_resolution=0.8)


def fig_conductivity():
    """Composite score of each method against ground conductivity for a
    shallow void target; the qualitative conductivity levels are marked."""
    import numpy as np
    sig = np.logspace(0, np.log10(1000), 200)
    scores = {m: [] for m in sel.methods}
    for c in sig:
        for m, s in sel.rank_methods(dict(COND_SCENARIO, conductivity=float(c))):
            scores[m].append(s)
    top = sorted(sel.methods, key=lambda m: -max(scores[m]))[:4]
    colours = ["#257de0", "#f47230", "#00b894", "#f2a600"]
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    for m, col in zip(top, colours):
        ax.plot(sig, scores[m], color=col, lw=2, label=sel.display_names[m])
    steep = [dict(sel.rank_methods(dict(COND_SCENARIO, conductivity=float(c)),
                                   overrides={"GPR": {"cond_sensitivity": 5}}))["GPR"] for c in sig]
    ax.plot(sig, steep, color="#257de0", lw=1.6, ls="--", label="GPR, cond_sensitivity = 5")
    for c in (20, 50, 100):
        ax.axvline(c, color="#9a9a9a", lw=0.8, ls=":")
    for c, lab in ((20, "resistive"), (50, "moderate"), (100, "conductive")):
        ax.text(c * 1.05, ax.get_ylim()[0] + 1.0, lab, rotation=90, va="bottom",
                ha="left", fontsize=7, color=INK2)
    ax.set_xscale("log")
    ax.set_xlabel("Ground conductivity (mS/m)", color=INK2)
    ax.set_ylabel("Composite score", color=INK2)
    ax.grid(axis="y", color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=7.5, loc="lower left")
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "Fig_S1_conductivity.png"), bbox_inches="tight",
                facecolor="white")
    plt.close(fig)
    cross = next((round(c) for c, g, e in zip(sig, scores["GPR"], scores["ERT"]) if g < e), None)
    cross5 = next((round(c) for c, g, e in zip(sig, steep, scores["ERT"]) if g < e), None)
    return dict(ends={m: (round(scores[m][0], 1), round(scores[m][-1], 1)) for m in top},
                gpr_below_ert_default=cross, gpr_below_ert_s5=cross5)


if __name__ == "__main__":
    fig_architecture()
    fig_contrast()
    fig_breakdown()
    ends = fig_conductivity()
    print("wrote Fig_SX1_architecture.png, Fig_SX2_contrast.png, Fig_SX3_breakdown.png, "
          "Fig_S1_conductivity.png")
    print("Fig S1 scores at 1 and 1000 mS/m:", ends)
