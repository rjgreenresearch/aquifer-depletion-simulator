"""
visualisation.py -- Publication figures for Paper 8 (Ecological Economics).
Three figures for journal submission.
"""

import os, warnings
warnings.filterwarnings("ignore")
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.ticker as ticker

FONT = "DejaVu Serif"
DPI  = 300
COL_DOUBLE = 7.2
COL_SINGLE = 3.5

COLORS = {
    "d1":"#1a1a1a","d2":"#4d4d4d","d3":"#808080",
    "d4":"#333333","d5":"#666666","d6":"#999999",
    "cdi":"#000000","shading":"#f0f0f0",
    "sc0":"#333333","sc1":"#555555","sc2":"#777777","sc3":"#111111",
}

DOMAIN_SHORT = {
    "d1_Hydrological": "Hydrological Depletion",
    "d2_Agricultural": "Agricultural Output",
    "d3_Land Value C": "Land Value Capitalisation",
    "d4_Rural Depopu": "Rural Depopulation",
    "d5_Infrastructu": "Infrastructure Degradation",
    "d6_Ecological C": "Ecological Collapse",
}

SCENARIO_LABELS = {
    "scenario_baseline_continuation": "Baseline: Business as Usual",
    "scenario_managed_withdrawal":    "Scenario 1: Managed Withdrawal",
    "scenario_compound_collapse":     "Scenario 2: Compound Collapse",
    "scenario_compound_intervention": "Scenario 3: Compound Intervention",
}

SCENARIO_LS = {
    "scenario_baseline_continuation": "--",
    "scenario_managed_withdrawal":    "-.",
    "scenario_compound_collapse":     ":",
    "scenario_compound_intervention": "-",
}

SCENARIO_COLORS = {
    "scenario_baseline_continuation": "#555555",
    "scenario_managed_withdrawal":    "#777777",
    "scenario_compound_collapse":     "#000000",
    "scenario_compound_intervention": "#333333",
}


def _style():
    plt.rcParams.update({
        "font.family":"serif","font.serif":[FONT,"Times New Roman"],
        "font.size":8,"axes.titlesize":8,"axes.labelsize":8,
        "xtick.labelsize":7,"ytick.labelsize":7,"legend.fontsize":7,
        "figure.dpi":DPI,"axes.spines.top":False,"axes.spines.right":False,
        "lines.linewidth":1.0,"grid.linewidth":0.4,"grid.alpha":0.4,
        "savefig.bbox":"tight","savefig.pad_inches":0.05,
    })


def _dcols(df):
    return [c for c in df.columns if c.startswith("d") and "CDI" not in c]


def figure_1_domain_timeseries(cdi_df, output_dir):
    _style()
    domain_cols = _dcols(cdi_df)
    n = len(domain_cols)
    n_cols, n_rows = 2, (n+1)//2
    dk_colors = [COLORS[f"d{i+1}"] for i in range(n)]
    dk_ls = ["-","-","-","--","--",":"]

    fig, axes = plt.subplots(n_rows, n_cols, figsize=(COL_DOUBLE, COL_DOUBLE*0.75), sharex=True)
    axes = axes.flatten()

    for i, col in enumerate(domain_cols):
        ax = axes[i]
        label = DOMAIN_SHORT.get(col, col)
        ax.plot(cdi_df.index, cdi_df[col], color=dk_colors[i], linestyle=dk_ls[i], lw=1.0)
        ax.axhline(0.5, color="#aaaaaa", linestyle=":", lw=0.6)
        latest = cdi_df[col].iloc[-1]
        ax.annotate(f"{latest:.2f}", xy=(cdi_df.index[-1], latest),
                    xytext=(5,0), textcoords="offset points",
                    fontsize=6, color=dk_colors[i], va="center")
        ax.set_title(label, fontsize=7, pad=3)
        ax.set_ylim(0, 1.05); ax.set_yticks([0,0.25,0.5,0.75,1.0])
        ax.grid(True, axis="y")
        if i >= n - n_cols:
            ax.xaxis.set_major_locator(ticker.MultipleLocator(10))

    if n % 2 != 0:
        axes[-1].set_visible(False)

    fig.text(0.01, 0.5, "Fragility Score (0=resilient, 1=threshold)",
             va="center", rotation="vertical", fontsize=7)
    fig.suptitle("Figure 1. Domain Fragility Scores, 2000–2026\n"
                 r"$\it{Note}$: Dashed line = 0.5 reference threshold. "
                 "Source: Authors' calculations from published USGS/USDA data.",
                 fontsize=7, y=1.01)
    plt.tight_layout(rect=[0.04,0.02,1,1])
    for ext in ["pdf","png"]:
        fig.savefig(os.path.join(output_dir, f"figure_1_domain_timeseries.{ext}"), dpi=DPI)
    plt.close(fig)
    print(f"  Figure 1 saved")


def figure_2_cdi_history(cdi_df, output_dir):
    _style()
    fig, ax = plt.subplots(figsize=(COL_DOUBLE, 2.8))

    ax.plot(cdi_df.index, cdi_df["CDI_normalised"],
            color=COLORS["cdi"], lw=1.3, label="CDI (normalised)")
    ax.axhline(0.068, color="#aaaaaa", ls="--", lw=0.7, label="Current (2026): 0.068")

    latest = cdi_df["CDI_normalised"].iloc[-1]
    ax.annotate(f"2026: {latest:.3f}",
                xy=(cdi_df.index[-1], latest), xytext=(-50,8),
                textcoords="offset points", fontsize=7,
                arrowprops=dict(arrowstyle="->", lw=0.5))

    ax.set_ylim(0, 0.12); ax.set_xlim(2000, 2027)
    ax.set_ylabel("CDI (normalised, 0–1)", fontsize=8)
    ax.set_xlabel("Year", fontsize=8)
    ax.grid(True, axis="y")
    ax.legend(loc="upper left", frameon=False, fontsize=7)
    ax.set_title("Figure 2. Compound Depletion Index, 2000–2026\n"
                 r"$\it{Note}$: CDI = $\prod(1+D_k \cdot w_k)$, normalised. "
                 "Source: Authors' calculations.",
                 fontsize=7, pad=6)
    plt.tight_layout()
    for ext in ["pdf","png"]:
        fig.savefig(os.path.join(output_dir, f"figure_2_cdi_history.{ext}"), dpi=DPI)
    plt.close(fig)
    print(f"  Figure 2 saved")


def figure_3_scenarios(scenarios_dir, baseline_cdi, output_dir):
    _style()
    scenario_data = {}
    for fname in sorted(os.listdir(scenarios_dir)):
        if fname.startswith("scenario_") and fname.endswith(".csv"):
            key = fname.replace(".csv","")
            scenario_data[key] = pd.read_csv(
                os.path.join(scenarios_dir, fname), index_col=0)

    if not scenario_data:
        print(f"  [!] No scenario CSVs in {scenarios_dir}")
        return

    fig, ax = plt.subplots(figsize=(COL_DOUBLE, 3.2))

    ax.axhline(baseline_cdi, color="#cccccc", lw=0.8, linestyle="-",
               label=f"2026 Baseline: {baseline_cdi:.3f}")

    for key, df in scenario_data.items():
        label = SCENARIO_LABELS.get(key, key)
        ls    = SCENARIO_LS.get(key, "-")
        color = SCENARIO_COLORS.get(key, "#333333")
        ax.plot(df.index.astype(float), df["CDI_normalised"],
                color=color, ls=ls, lw=1.3, label=label, zorder=3)

        peak_yr = df["CDI_normalised"].idxmax()
        peak_v  = df["CDI_normalised"].max()
        ax.annotate(f"{peak_v:.3f}",
                    xy=(float(peak_yr), peak_v),
                    xytext=(2,3), textcoords="offset points",
                    fontsize=6, color=color)

    ax.set_xlabel("Years from 2026 baseline", fontsize=8)
    ax.set_ylabel("CDI (normalised, 0–1)", fontsize=8)
    ax.set_ylim(0, 0.55)
    ax.grid(True, axis="y")
    ax.legend(loc="upper left", frameon=False, fontsize=7, ncol=1)
    ax.set_title("Figure 3. Scenario CDI Projections from 2026 Baseline (25-year horizon)\n"
                 r"$\it{Note}$: Q0 = 2026. " +
                 "Scenarios parameterised from published USGS/USDA/EPA data. "
                 "Source: Authors' calculations.",
                 fontsize=7, pad=6)
    plt.tight_layout()
    for ext in ["pdf","png"]:
        fig.savefig(os.path.join(output_dir, f"figure_3_scenarios.{ext}"), dpi=DPI)
    plt.close(fig)
    print(f"  Figure 3 saved")


def generate_all_figures(cdi_path="data/processed/compound_depletion_index.csv",
                          scenarios_dir="data/scenarios/",
                          output_dir="figures/"):
    os.makedirs(output_dir, exist_ok=True)
    print(f"\nGenerating figures → {output_dir}")
    cdi_df = pd.read_csv(cdi_path, index_col=0)
    cdi_df.index = cdi_df.index.astype(int)
    baseline_cdi = float(cdi_df["CDI_normalised"].iloc[-1])
    figure_1_domain_timeseries(cdi_df, output_dir)
    figure_2_cdi_history(cdi_df, output_dir)
    figure_3_scenarios(scenarios_dir, baseline_cdi, output_dir)
    print("  All figures saved (PDF + PNG)")
