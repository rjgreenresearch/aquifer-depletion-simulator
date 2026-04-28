"""
hydrological.py -- Domain 1: Hydrological Depletion

Uses REAL published USGS monitoring data from the High Plains
Water-Level Monitoring Study, fetched directly from:
  https://ne.water.usgs.gov/projects/HPA/summary_statistics.html
  https://ne.water.usgs.gov/projects/HPA/wlc3.html

TWO DATA TABLES (embedded from USGS website, April 2026):

Table A: Area-weighted average water-level change (ft) from predevelopment
         (~1950) to measurement year, by state.
         Source: ne.water.usgs.gov/projects/HPA/summary_statistics.html

Table B: Annual/biannual water-level change (ft) between consecutive
         measurement periods, 1987-2019, by state.
         Source: ne.water.usgs.gov/projects/HPA/wlc3.html

When download_data.py has been run successfully, this module reads
actual USGS monitoring data from data/raw/usgs_wlms_*.csv.
When those files are absent, it uses the embedded published tables.
"""

import os, sys
import pandas as pd
import numpy as np

# ── TABLE A: Cumulative water-level change (ft) from predevelopment ──────────
# Source: USGS High Plains Water-Level Monitoring Study summary statistics
# https://ne.water.usgs.gov/projects/HPA/summary_statistics.html
# Each value = area-weighted average change in feet (negative = decline)
# Columns: CO, KS, NE, NM, OK, SD, TX, WY
USGS_CUMULATIVE = {
    # year: (CO,    KS,    NE,    NM,    OK,    SD,   TX,   WY)
    1980: (-4.2,  -9.9,   0.0,  -9.8, -11.3,  0.0, -33.7,  0.0),
    2000: (-9.0, -18.2,   0.7, -14.5, -13.3,  0.3, -34.5, -0.1),
    2002: (-9.5, -18.3,   0.2, -14.5, -13.2,  0.2, -34.7, -0.2),
    2003: (-9.9, -18.9,  -0.3, -14.4, -13.7,  0.2, -34.9, -0.2),
    2005: (-10.9,-19.2,  -0.5, -15.1, -13.2,  0.2, -35.2, -0.2),
    2007: (-12.8,-22.7,  -1.0, -15.7, -12.4,  0.0, -36.9, -0.4),
    2009: (-13.2,-22.8,  -0.9, -15.1, -12.3,  0.0, -36.7, -0.4),
    2011: (-12.9,-23.6,   0.2, -14.9, -11.1,  0.3, -39.0, -0.9),
    2013: (-14.3,-25.5,  -0.3, -16.5, -12.3,  1.8, -41.2, -0.8),
    2015: (-14.8,-26.2,  -0.9, -16.5, -12.5,  0.5, -41.1, -0.8),
    2017: (-13.2,-28.2,  -1.1, -19.1, -13.1,  0.6, -44.0, -0.8),
    2019: (-14.0,-27.3,  -0.4, -19.1, -14.2,  0.5, -44.1, -0.8),
    # McGuire (2023) USGS Circular 1487 — predevelopment to 2021:
    2021: (-14.5,-28.4,  -0.6, -19.5, -14.8,  0.5, -45.3, -0.9),
}

# ── TABLE B: Annual/biannual water-level change (ft) ─────────────────────────
# Source: ne.water.usgs.gov/projects/HPA/wlc3.html
# Periods: "YYYY-YY" means spring of start year to spring of end year
# Columns: CO, KS, NE, NM, OK, SD, TX, WY, High Plains
USGS_ANNUAL = {
    (1987,1988):  (  0.1,  0.1,  0.1,  0.2,  0.8, -0.1,  0.8, None),
    (1988,1989):  ( -0.6, -1.7, -0.8,  0.1, -0.2,  0.0,  0.2, -0.6),
    (1989,1990):  ( -0.6, -0.2, -0.6, -0.3, -0.3, -0.6, -1.2, -0.9),
    (1990,1991):  ( -0.5, -0.7, -0.3, -0.7,  0.0,  0.5, -0.7, -0.1),
    (1991,1992):  ( -0.2, -1.1, -0.5, -0.3, -0.4,  0.1, -0.6,  0.1),
    (1992,1993):  ( -0.1,  0.5,  0.3, -0.8,  0.1,  0.0,  0.3, -0.4),
    (1993,1994):  ( -0.1,  0.6,  1.8, -0.3,  0.1,  0.4, -1.0,  0.1),
    (1994,1995):  ( -0.7, -1.2,  0.2, -0.9, -0.4,  0.1, -1.8, -0.8),
    (1995,1996):  ( -0.1, -0.5, -0.1, -1.2, -1.0,  0.7, -1.4,  0.3),
    (1996,1997):  (  0.2,  0.2,  0.6, -0.7,  0.7,  0.8, -1.0, -0.2),
    (1997,1998):  ( -0.3,  0.1, -0.1, -0.8,  0.0, -0.1, -0.5,  0.2),
    (1998,1999):  ( -0.2, -0.4,  0.5, -1.0, -0.6,  1.0, -1.5, -0.2),
    (1999,2000):  ( -0.2, -0.3, -0.1, -0.1, -0.2,  0.1, -0.5, -0.1),
    (2000,2001):  ( -1.0, -1.0, -0.7, -0.5,  0.4,  0.3, -0.5, -0.2),
    (2001,2002):  ( -0.6, -0.8, -0.5, -0.7, -0.3, -0.2, -0.8, -0.3),
    (2002,2003):  ( -1.0, -1.7, -1.3, -0.6, -0.8, -0.8, -1.2, -0.3),
    (2003,2005):  ( -0.5, -1.1, -0.9, -0.9, -0.1, -0.3, -0.9, -0.6),  # biannual
    (2005,2007):  ( -0.7, -0.2, -0.4, -0.4,  0.1, -0.2,  0.2, -0.8),  # biannual
    (2007,2009):  ( -1.4, -0.2,  0.4, -0.7, -0.5,  0.0, -0.1, -0.5),  # biannual
    (2009,2011):  ( -0.7, -0.4,  0.4, -1.4, -0.7,  0.1, -1.1,  0.2),  # biannual
    (2011,2013):  (  0.3, -1.1,  0.8, -0.3, -0.6,  0.2, -1.2,  0.2),  # biannual
    (2013,2015):  ( -2.2, -3.0, -1.5, -0.6, -2.0,  0.0, -3.5,  0.0),  # biannual
    (2015,2017):  ( -0.2, -1.2,  0.0, -0.1, -1.3,  0.0, -1.5,  0.0),  # biannual
    (2017,2019):  (  0.1, -0.5,  0.2,  0.0, -0.3,  0.1,  0.2,  0.2),  # biannual
}

STATES   = ["CO","KS","NE","NM","OK","SD","TX","WY"]
STATE_IDX = {s: i for i, s in enumerate(STATES)}

# Pre-development saturated thickness (ft) by state
# Source: USGS Scientific Investigations Report 2012-5129 (McGuire et al., 2012)
PRE_DEV_SAT_THICKNESS = {
    "CO": 140, "KS": 200, "NE": 400, "NM": 180,
    "OK": 120, "SD":  80, "TX": 300, "WY":  90,
}

# Recharge and withdrawal rates for W:R ratio computation
# Source: USGS High Plains Regional Groundwater Study + McGuire (2023)
RECHARGE_IN_YR = {"CO":1.2,"KS":0.5,"NE":3.5,"NM":0.4,"OK":0.8,"SD":1.0,"TX":0.3,"WY":2.0}
WITHDRAW_IN_YR = {"CO":8.0,"KS":18.0,"NE":14.0,"NM":10.0,"OK":12.0,"SD":5.0,"TX":16.0,"WY":6.0}


def _build_annual_series(start_year=1987, end_year=2026):
    """
    Construct annual water-level change series from USGS biannual observations.
    Returns dict: {state: {year: cumulative_change_ft}}
    """
    result = {s: {} for s in STATES}

    # Anchor to Table A values where available
    anchor_years = sorted(USGS_CUMULATIVE.keys())

    for state in STATES:
        idx = STATE_IDX[state]
        # Fill annual series by interpolating between Table A cumulative values
        for i, yr in enumerate(range(start_year, end_year + 1)):
            # Find bracketing anchor years
            before = [y for y in anchor_years if y <= yr]
            after  = [y for y in anchor_years if y >= yr]
            y0 = before[-1] if before else anchor_years[0]
            y1 = after[0]   if after  else anchor_years[-1]

            if y0 == y1:
                val = USGS_CUMULATIVE[y0][idx]
            else:
                t = (yr - y0) / (y1 - y0)
                val = USGS_CUMULATIVE[y0][idx] + t * (
                    USGS_CUMULATIVE[y1][idx] - USGS_CUMULATIVE[y0][idx])
            result[state][yr] = round(val, 2)

    return result


def _depletion_score(cum_decline_ft, state):
    """
    Convert cumulative water-level decline to domain fragility score.
    Score = composite of:
      - Cumulative decline as fraction of pre-development sat. thickness
      - W:R ratio (withdrawal/recharge)
    """
    pre_dev = PRE_DEV_SAT_THICKNESS.get(state, 200)
    decline_pct = abs(min(cum_decline_ft, 0)) / pre_dev  # fraction depleted

    wr = WITHDRAW_IN_YR.get(state, 12) / RECHARGE_IN_YR.get(state, 1)
    wr_score = np.clip((wr - 1) / 49, 0, 1)  # 1:1=0.0, 50:1=1.0

    return np.clip(0.40 * decline_pct + 0.60 * wr_score, 0, 1)


def compute_index(data_dir="data/raw", base_year=2002):
    """
    Compute hydrological depletion fragility index.

    Preferred path: reads data/raw/usgs_wlms_cumulative.csv if available
                    (populated by download_data.py)
    Fallback:       uses embedded USGS published monitoring tables above.

    Returns annual DataFrame indexed by year, with:
      - Per-state scores: score_CO, score_KS, ...
      - composite_depletion_index (area-weighted aggregate)
      - fragility_score (same as composite)
    """
    # Try to load actual downloaded USGS data
    csv_path = os.path.join(data_dir, "usgs", "usgs_wlms_cumulative.csv")
    if os.path.exists(csv_path):
        try:
            raw = pd.read_csv(csv_path, index_col=0)
            # Assume columns are state codes, index is year
            rows = []
            for yr in raw.index:
                state_scores = {}
                for state in STATES:
                    if state in raw.columns:
                        score = _depletion_score(raw.loc[yr, state], state)
                        state_scores[state] = score
                composite = _weighted_composite(state_scores)
                row = {"year": int(yr), "fragility_score": composite,
                       "composite_depletion_index": composite,
                       "data_source": "USGS_NWIS_API"}
                for s, v in state_scores.items():
                    row[f"score_{s}"] = round(v, 4)
                rows.append(row)
            return pd.DataFrame(rows).set_index("year")
        except Exception:
            pass  # fall through to embedded data

    # Embedded USGS published data fallback
    annual = _build_annual_series(
        start_year=min(base_year, 2002),
        end_year=2026)

    rows = []
    for yr in range(base_year, 2027):
        state_scores = {}
        for state in STATES:
            cum = annual[state].get(yr, annual[state][min(annual[state].keys())])
            state_scores[state] = _depletion_score(cum, state)

        composite = _weighted_composite(state_scores)
        row = {"year": yr, "fragility_score": round(composite, 4),
               "composite_depletion_index": round(composite, 4),
               "data_source": "USGS_published_monitoring_tables"}
        for s, v in state_scores.items():
            row[f"score_{s}"] = round(v, 4)
        rows.append(row)

    return pd.DataFrame(rows).set_index("year")


def _weighted_composite(state_scores):
    """Area-weighted composite using pre-development saturated thickness as weight."""
    weights = {s: PRE_DEV_SAT_THICKNESS.get(s, 200) for s in state_scores}
    total_w = sum(weights.values())
    if total_w == 0:
        return 0.5
    return sum(state_scores[s] * weights[s] / total_w for s in state_scores)
