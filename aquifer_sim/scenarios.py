"""
scenarios.py -- Scenario analysis for the Aquifer Depletion Simulator.

Four scenarios capturing distinct depletion and intervention pathways:

  1. baseline_continuation  -- Current withdrawal rates, no intervention
  2. managed_withdrawal     -- 2% annual pumping reduction from 2027
  3. compound_collapse      -- Accelerated depletion + climate stress
  4. compound_intervention  -- Combined MAR + crop transition + withdrawal reduction
"""

import pandas as pd
import numpy as np
from typing import Dict

SCENARIO_PARAMS = {
    "baseline_continuation": {
        "label": "Baseline: Business as Usual",
        "description": "Current withdrawal rates continue. No policy intervention.",
        "horizon_years": 25,
        "domain_shocks": {
            1: +0.30,  # Hydro: continued depletion at current rates
            2: +0.25,  # Ag: irrigated acreage declines 15% by 2050
            3: +0.20,  # Land: water-discount widens
            4: +0.25,  # Depop: rural outmigration accelerates
            5: +0.20,  # Infra: deferred maintenance compounds
            6: +0.20,  # Eco: baseflow loss continues
        },
        "ramp_years": {1: 5, 2: 8, 3: 10, 4: 10, 5: 12, 6: 8},
        "cascade_amplifiers": {
            (1, 2): 1.4, (1, 6): 1.5, (2, 3): 1.3, (2, 4): 1.2, (4, 5): 1.3,
        },
    },
    "managed_withdrawal": {
        "label": "Scenario 1: Managed Withdrawal Reduction",
        "description": "2% annual pumping reduction from 2027, with agricultural transition support.",
        "horizon_years": 25,
        "domain_shocks": {
            1: +0.08,  # Hydro: slowed but not stopped
            2: +0.15,  # Ag: near-term production loss from reduced irrigation
            3: +0.05,  # Land: modest discount from transition uncertainty
            4: +0.10,  # Depop: some outmigration during transition
            5: +0.05,  # Infra: manageable
            6: -0.10,  # Eco: BENEFIT — baseflow partially restored (negative shock)
        },
        "ramp_years": {1: 10, 2: 5, 3: 8, 4: 8, 5: 10, 6: 15},
        "cascade_amplifiers": {(1, 2): 1.1, (2, 4): 1.1},
        "interventions": [
            "2% annual pumping reduction mandate from 2027",
            "USDA Agricultural Transition Programme ($2B/yr)",
            "Crop switching incentives: corn/cotton → wheat/sorghum",
        ],
    },
    "compound_collapse": {
        "label": "Scenario 2: Compound Collapse",
        "description": "Depletion acceleration under climate stress + AI-driven rural labour displacement.",
        "horizon_years": 25,
        "domain_shocks": {
            1: +0.45,  # Hydro: climate-driven demand surge + accelerated depletion
            2: +0.35,  # Ag: crop failures from water shortage + heat stress
            3: +0.40,  # Land: value collapse in severely stressed counties
            4: +0.45,  # Depop: rapid outmigration as farming becomes unviable
            5: +0.40,  # Infra: accelerated system failures
            6: +0.45,  # Eco: ecosystem collapse in most-stressed regions
        },
        "ramp_years": {1: 5, 2: 5, 3: 7, 4: 6, 5: 8, 6: 6},
        "cascade_amplifiers": {
            (1, 2): 1.6, (1, 6): 1.7, (2, 3): 1.5, (2, 4): 1.5, (4, 5): 1.6, (6, 2): 1.3,
        },
    },
    "compound_intervention": {
        "label": "Scenario 3: Compound Intervention",
        "description": "MAR investment + crop transition + 3% annual withdrawal reduction combined.",
        "horizon_years": 25,
        "domain_shocks": {
            1: -0.05,  # Hydro: MAR partially offsets depletion (benefit)
            2: +0.08,  # Ag: near-term production cost during transition
            3: +0.02,  # Land: stable with policy certainty
            4: +0.05,  # Depop: managed transition limits outmigration
            5: -0.05,  # Infra: infrastructure investment (benefit)
            6: -0.15,  # Eco: strongest benefit from reduced baseflow loss
        },
        "ramp_years": {1: 5, 2: 5, 3: 5, 4: 8, 5: 8, 6: 10},
        "cascade_amplifiers": {(1, 2): 1.0, (1, 6): 0.8},  # reduced cascades
        "interventions": [
            "Managed Aquifer Recharge (MAR) investment: $5B Federal + $2B State",
            "3% annual withdrawal reduction mandate",
            "Crop transition incentives + carbon sequestration payments",
            "Rural community investment fund: $1B/yr for 10 years",
        ],
    },
}

DEFAULT_WEIGHTS = {1: 1.3, 2: 1.2, 3: 1.1, 4: 1.1, 5: 1.0, 6: 1.3}


def _ramp(shock, year, ramp_years, horizon=25):
    """
    Two-phase ramp: accelerates during ramp_years, then continues at
    constant rate until horizon. At year=horizon, cumulative delta = shock.

    Phase 1 (0 → ramp_years): quadratic acceleration, contributing
    (ramp_years / horizon) fraction of total shock.
    Phase 2 (ramp_years → horizon): linear continuation at full rate,
    contributing remaining (horizon - ramp_years) / horizon fraction.

    Result: smooth, continuous growth across the full scenario horizon
    rather than a step that plateaus at ramp_years.
    """
    if year == 0 or horizon == 0:
        return 0.0
    ramp_frac = min(ramp_years, horizon) / horizon
    if year <= ramp_years:
        # Quadratic acceleration: 0 → ramp_frac of shock
        frac = ramp_frac * (year / max(ramp_years, 1)) ** 2
    else:
        # Linear continuation: ramp_frac + proportional post-ramp
        post = (year - ramp_years) / horizon
        frac = ramp_frac + post
    frac = min(abs(frac), 1.0)
    return shock * frac


def run_scenario(scenario_name, baseline_scores, baseline_cdi):
    params   = SCENARIO_PARAMS[scenario_name]
    horizon  = params["horizon_years"]
    shocks   = params["domain_shocks"]
    ramp_yrs = params.get("ramp_years", {k: horizon for k in shocks})
    amplifiers = params.get("cascade_amplifiers", {})

    rows = []
    for yr in range(0, horizon + 1):
        scores = dict(baseline_scores)
        for domain, shock in shocks.items():
            delta = _ramp(shock, yr, ramp_yrs.get(domain, horizon), horizon)
            scores[domain] = max(0.0, min(scores[domain] + delta, 1.0))

        for (src, dst), amp in amplifiers.items():
            if src in scores and dst in scores:
                excess = max(scores[src] - baseline_scores.get(src, 0), 0)
                scores[dst] = min(scores[dst] + excess * (amp - 1.0) * 0.12, 1.0)

        cdi_raw = 1.0
        for domain, score in scores.items():
            w = DEFAULT_WEIGHTS.get(domain, 1.0)
            cdi_raw *= (1 + score * w)

        max_cdi = 1.0
        for w in DEFAULT_WEIGHTS.values():
            max_cdi *= (1 + w)
        cdi_norm = max((cdi_raw - 1.0) / (max_cdi - 1.0), 0.0)

        row = {"year": yr, "CDI_normalised": round(cdi_norm, 4),
               "delta_vs_baseline": round(cdi_norm - baseline_cdi, 4)}
        for k, v in scores.items():
            row[f"d{k}"] = round(v, 4)

        if cdi_norm > 0.70:
            row["assessment"] = "CRITICAL — irreversibility threshold likely crossed"
        elif cdi_norm > 0.55:
            row["assessment"] = "SEVERE — compound cascades accelerating"
        elif cdi_norm > 0.40:
            row["assessment"] = "ELEVATED — multiple domains under sustained stress"
        else:
            row["assessment"] = "MODERATE — manageable with intervention"

        rows.append(row)

    return pd.DataFrame(rows).set_index("year")


def run_all_scenarios(baseline_scores, baseline_cdi, output_dir="data/scenarios"):
    import os
    os.makedirs(output_dir, exist_ok=True)
    results = {}
    for name in SCENARIO_PARAMS:
        df = run_scenario(name, baseline_scores, baseline_cdi)
        results[name] = df
        df.to_csv(os.path.join(output_dir, f"scenario_{name}.csv"))
    return results


def print_scenario_summary(results, baseline_cdi):
    print("\n" + "=" * 72)
    print("  SCENARIO COMPOUND DEPLETION INDEX PROJECTIONS")
    print(f"  Baseline CDI (2026): {baseline_cdi:.3f}")
    print("=" * 72)
    print(f"  {'Scenario':<38} {'Yr10':>7} {'Yr20':>7} {'Peak':>7}  Assessment")
    print(f"  {'-'*37} {'-'*7} {'-'*7} {'-'*7}  {'-'*25}")
    for name, df in results.items():
        label = SCENARIO_PARAMS[name]["label"][:37]
        y10 = df.loc[min(10, len(df)-1), "CDI_normalised"]
        y20 = df.loc[min(20, len(df)-1), "CDI_normalised"]
        peak = df["CDI_normalised"].max()
        peak_assess = df.loc[df["CDI_normalised"].idxmax(), "assessment"]
        print(f"  {label:<38} {y10:>7.3f} {y20:>7.3f} {peak:>7.3f}  {peak_assess[:25]}")
    print("=" * 72)
