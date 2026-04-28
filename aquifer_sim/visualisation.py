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
    """
    Figure 2a — CDI normalised trajectory 2000–2026.
    Previously combined with domain contribution bar in a squished 7.2×2.8
    side-by-side layout. Now a standalone square-ish chart for legibility.
    """
    _style()
    fig, ax = plt.subplots(figsize=(COL_SINGLE * 1.6, COL_SINGLE * 1.4))

    ax.plot(cdi_df.index, cdi_df["CDI_normalised"],
            color=COLORS["cdi"], lw=1.5, label="CDI (normalised)", zorder=3)

    # Shade the growth area under the curve
    ax.fill_between(cdi_df.index, cdi_df["CDI_normalised"],
                    alpha=0.08, color=COLORS["cdi"])

    latest = cdi_df["CDI_normalised"].iloc[-1]
    ax.axhline(latest, color="#aaaaaa", ls="--", lw=0.7,
               label=f"2026 level: {latest:.3f}")
    ax.annotate(f"2026: {latest:.3f}",
                xy=(cdi_df.index[-1], latest), xytext=(-52, 8),
                textcoords="offset points", fontsize=7,
                arrowprops=dict(arrowstyle="->", lw=0.5))

    # Mark 2002 start
    ax.annotate(f"2002: {cdi_df['CDI_normalised'].iloc[0]:.3f}",
                xy=(cdi_df.index[0], cdi_df["CDI_normalised"].iloc[0]),
                xytext=(8, -14), textcoords="offset points", fontsize=7,
                arrowprops=dict(arrowstyle="->", lw=0.5))

    ax.set_ylim(0, 0.10)
    ax.set_xlim(cdi_df.index[0] - 0.5, cdi_df.index[-1] + 0.5)
    ax.set_ylabel("CDI (normalised, 0–1)", fontsize=8)
    ax.set_xlabel("Year", fontsize=8)
    ax.grid(True, axis="y", alpha=0.4)
    ax.legend(loc="upper left", frameon=False, fontsize=7)
    ax.set_title(
        "Figure 2a. Compound Depletion Index, 2002–2026\n"
        r"$\it{Note}$: CDI = $\prod(1+D_k \cdot w_k)$, normalised to [0,1]. "
        "Source: Authors' calculations.",
        fontsize=7, pad=6)
    plt.tight_layout()
    for ext in ["pdf", "png"]:
        fig.savefig(os.path.join(output_dir,
                                 f"figure_2_cdi_history.{ext}"), dpi=DPI)
    plt.close(fig)
    print("  Figure 2 saved")


def figure_2b_domain_contributions(cdi_df, output_dir,
                                    scenarios_dir=None):
    """
    Figure 2b — Domain fragility scores over time: stacked area chart.
    Historical period (2002–2026) shown in solid fills; baseline projection
    (2027–2051) shown with hatched/lighter fills, separated by a dashed
    vertical line at the 2026 boundary.

    Each domain's fill uses a distinct shade of grey so the chart reads
    clearly in greyscale journal printing.
    """
    _style()

    # ── Resolve scenarios_dir relative to output_dir if not supplied ──────────
    if scenarios_dir is None:
        # Try common relative paths from output_dir
        for candidate in [
            os.path.join(os.path.dirname(output_dir), "scenarios"),
            os.path.join(os.path.dirname(output_dir),
                         "data", "scenarios"),
            os.path.join(os.path.dirname(os.path.dirname(output_dir)),
                         "data", "scenarios"),
        ]:
            if os.path.isdir(candidate):
                scenarios_dir = candidate
                break

    # ── Domain columns and labels ─────────────────────────────────────────────
    domain_cols = _dcols(cdi_df)           # ['d1_Hydrological', ...]
    # Short labels for legend (wrap long names)
    short = [DOMAIN_SHORT.get(c, c).replace(" ", "\n", 1)
             for c in domain_cols]

    # ── Greyscale fill palette — light (top) to dark (bottom) ─────────────────
    fills_hist = ["#e8e8e8", "#d0d0d0", "#b8b8b8",
                  "#a0a0a0", "#787878", "#484848"]
    fills_proj = ["#f4f4f4", "#e4e4e4", "#d0d0d0",
                  "#c0c0c0", "#a8a8a8", "#888888"]
    edge_colors = ["#cccccc", "#aaaaaa", "#888888",
                   "#666666", "#444444", "#111111"]

    # ── Build historical stacked data ─────────────────────────────────────────
    hist_years = cdi_df.index.astype(int).tolist()
    hist_data  = {col: cdi_df[col].values.tolist() for col in domain_cols}

    # ── Build projection stacked data (baseline scenario) ────────────────────
    proj_years, proj_data = [], {col: [] for col in domain_cols}
    sc_col_map = {
        "d1_Hydrological": "d1", "d2_Agricultural": "d2",
        "d3_Land Value C": "d3", "d4_Rural Depopu": "d4",
        "d5_Infrastructu": "d5", "d6_Ecological C": "d6",
    }

    if scenarios_dir and os.path.isdir(scenarios_dir):
        sc_path = os.path.join(scenarios_dir,
                               "scenario_baseline_continuation.csv")
        if os.path.exists(sc_path):
            sc_df = pd.read_csv(sc_path)
            base_year = hist_years[-1]   # 2026
            for _, row in sc_df.iterrows():
                yr = base_year + int(row["year"])
                if yr <= base_year:
                    continue             # skip yr 0 (same as last hist point)
                proj_years.append(yr)
                for col in domain_cols:
                    sc_key = sc_col_map.get(col, col)
                    proj_data[col].append(float(row.get(sc_key, 0)))

    has_proj = len(proj_years) > 0
    join_year = hist_years[-1]

    # ── Plot ──────────────────────────────────────────────────────────────────
    fig, ax = plt.subplots(figsize=(COL_DOUBLE * 0.92, COL_SINGLE * 1.55))

    # Stack historical
    hist_arr = np.array([hist_data[c] for c in domain_cols])
    cumulative = np.zeros(len(hist_years))
    for i, (col, label) in enumerate(zip(domain_cols, short)):
        bottom = cumulative.copy()
        top    = bottom + hist_arr[i]
        ax.fill_between(hist_years, bottom, top,
                        color=fills_hist[i], edgecolor=edge_colors[i],
                        linewidth=0.3, label=label, zorder=2)
        ax.plot(hist_years, top, color=edge_colors[i],
                lw=0.5, zorder=3)
        cumulative = top

    # Stack projection (lighter hatched)
    if has_proj:
        # Join projection to last historical point
        join_vals = {col: hist_data[col][-1] for col in domain_cols}
        proj_years_full = [join_year] + proj_years
        proj_arr_full   = np.array([
            [join_vals[c]] + proj_data[c] for c in domain_cols
        ])
        cumulative_p = np.zeros(len(proj_years_full))
        for i, col in enumerate(domain_cols):
            bottom = cumulative_p.copy()
            top    = bottom + proj_arr_full[i]
            ax.fill_between(proj_years_full, bottom, top,
                            color=fills_proj[i], edgecolor=edge_colors[i],
                            linewidth=0.3, alpha=0.6,
                            hatch="///", zorder=2)
            ax.plot(proj_years_full, top, color=edge_colors[i],
                    lw=0.4, ls="--", zorder=3)
            cumulative_p = top

        # Vertical line at historical/projected boundary
        ax.axvline(join_year, color="#333333", lw=0.9,
                   ls="--", zorder=4)
        ax.text(join_year + 0.4, ax.get_ylim()[1] * 0.97,
                "← Historical | Projected →",
                fontsize=6, color="#444444", va="top")

    ax.set_xlim(hist_years[0], proj_years[-1] if has_proj else hist_years[-1])
    ax.set_ylim(0, max(cumulative.max(),
                       cumulative_p.max() if has_proj else 0) * 1.12)
    ax.set_xlabel("Year", fontsize=8)
    ax.set_ylabel("Cumulative Domain Fragility Score", fontsize=8)
    ax.grid(True, axis="y", alpha=0.3, zorder=1)

    # Legend — reverse so Ecological (top of stack) appears first
    handles, labels_leg = ax.get_legend_handles_labels()
    ax.legend(handles[::-1], labels_leg[::-1],
              loc="upper left", frameon=True, framealpha=0.85,
              fontsize=6, ncol=2, columnspacing=0.8,
              handlelength=1.2, handleheight=0.9)

    proj_note = (" Hatched area = baseline projection 2027–2051."
                 if has_proj else "")
    ax.set_title(
        "Figure 2b. Cumulative Domain Fragility: Historical and Projected\n"
        r"$\it{Note}$: Stacked domain scores."
        + proj_note + " Source: Authors' calculations.",
        fontsize=7, pad=6)
    plt.tight_layout()
    for ext in ["pdf", "png"]:
        fig.savefig(os.path.join(output_dir,
                                 f"figure_2b_domain_contributions.{ext}"),
                    dpi=DPI)
    plt.close(fig)
    print("  Figure 2b saved")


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
    figure_2b_domain_contributions(cdi_df, output_dir,
                                    scenarios_dir=scenarios_dir)
    figure_3_scenarios(scenarios_dir, baseline_cdi, output_dir)
    print("  All figures saved (PDF + PNG) — 4 figures total")
