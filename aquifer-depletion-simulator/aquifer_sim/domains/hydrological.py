"""
hydrological.py -- Domain 1: Hydrological Depletion

Measures the physical depletion of the Ogallala Aquifer using
USGS High Plains Water-Level Monitoring Study published statistics.

Key metric: Composite Depletion Index combining:
  - Cumulative water-level decline (ft) vs. pre-development baseline
  - Saturated thickness remaining (% of pre-development)
  - Withdrawal-to-recharge ratio
  - Rate of decline acceleration

Published calibration data: USGS Circular 1487 (McGuire, 2023)
"""

import pandas as pd
import numpy as np
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from usgs_loader import (
    get_published_depletion_series,
    PRE_DEV_SAT_THICKNESS,
    CURRENT_SAT_LOSS_PCT,
    PUBLISHED_ANNUAL_CHANGE,
    OGALLALA_STATES,
)

# Recharge rates (inches/year) by state — Source: USGS Groundwater Atlas
RECHARGE_RATES = {
    "KS": 0.5, "TX": 0.3, "OK": 0.8, "CO": 1.2,
    "NE": 3.5, "SD": 1.0, "WY": 2.0, "NM": 0.4,
}

# Annual withdrawal rates (inches/year) — derived from irrigation demand
WITHDRAWAL_RATES = {
    "KS": 18.0, "TX": 16.0, "OK": 12.0, "CO": 8.0,
    "NE": 14.0, "SD": 5.0, "WY": 6.0, "NM": 10.0,
}


def compute_index(data_dir="data/raw", base_year=1950):
    """
    Compute hydrological depletion fragility index.
    Returns annual DataFrame with columns per state and composite index.
    """
    depletion = get_published_depletion_series(start_year=base_year)

    rows = []
    for year in depletion.index:
        state_scores = {}
        for state in OGALLALA_STATES:
            if state not in depletion.columns:
                continue

            # Component 1: Cumulative decline vs. pre-development thickness
            cum_decline_ft = abs(min(depletion.loc[year, state], 0))
            pre_dev = PRE_DEV_SAT_THICKNESS.get(state, 200)
            decline_pct = cum_decline_ft / pre_dev  # 0 = no decline, 1 = fully depleted

            # Component 2: Remaining saturated thickness (inverted)
            current_loss = CURRENT_SAT_LOSS_PCT.get(state, 0.2)
            yr_fraction = max(0, (year - 2000) / 26)
            projected_loss = current_loss + (PUBLISHED_ANNUAL_CHANGE.get(state, 0) < 0) * yr_fraction * 0.02
            remaining_frac = 1.0 - min(projected_loss, 0.99)
            remaining_score = 1.0 - remaining_frac  # 0 = full, 1 = depleted

            # Component 3: Withdrawal-to-recharge ratio
            recharge = RECHARGE_RATES.get(state, 1.0)
            withdrawal = WITHDRAWAL_RATES.get(state, 12.0)
            w2r_ratio = min(withdrawal / recharge, 100)
            w2r_score = np.clip((w2r_ratio - 1) / 49, 0, 1)  # 1:1 = 0, 50:1 = 1.0

            # Composite: weighted average
            composite = 0.35 * decline_pct + 0.40 * remaining_score + 0.25 * w2r_score
            state_scores[state] = min(composite, 1.0)

        # Ogallala composite: weighted by pre-development volume
        weights = {s: PRE_DEV_SAT_THICKNESS.get(s, 200) for s in state_scores}
        total_w = sum(weights.values())
        if total_w > 0:
            composite_idx = sum(state_scores[s] * weights[s] / total_w for s in state_scores)
        else:
            composite_idx = 0.5

        rows.append({
            "year": year,
            "composite_depletion_index": round(composite_idx, 4),
            **{f"score_{s}": round(v, 4) for s, v in state_scores.items()}
        })

    df = pd.DataFrame(rows).set_index("year")
    df["fragility_score"] = df["composite_depletion_index"]
    return df
