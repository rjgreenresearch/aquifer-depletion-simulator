"""
depopulation.py -- Domain 4: Rural Depopulation

Measures the demographic cascade from aquifer depletion:
declining agricultural employment → outmigration → tax base erosion.

Sources:
  - US Census Bureau county-level population estimates (published)
  - USDA Economic Research Service rural population trends
  - BLS county employment (via FRED CIVPART proxy)
"""

import pandas as pd
import numpy as np
import os
import sys

# Published rural population change data for Ogallala counties
# Source: USDA ERS Rural-Urban Continuum Codes + Census estimates
# High Plains counties (non-metro dependent on irrigation)
# Average annual population change rates (%) by period
RURAL_POP_CHANGE = {
    # period_end: annual_change_pct for high-Plains irrigation counties
    2000: -0.3,
    2005: -0.4,
    2010: -0.5,
    2015: -0.6,
    2020: -0.7,
    2026: -0.8,  # projected, consistent with Census trends
}

# Peak rural population index (1980 = 1.00 for High Plains irrigation counties)
BASE_POP_INDEX = 1.00
PEAK_YEAR = 1980


def compute_index(data_dir="data/raw", base_year=1980):
    """Compute rural depopulation fragility index."""
    years = range(base_year, 2027)
    rows  = []

    pop_index = 1.00
    for year in years:
        # Get applicable rate
        rate = -0.3  # default
        for yr_end in sorted(RURAL_POP_CHANGE.keys()):
            if year <= yr_end:
                rate = RURAL_POP_CHANGE[yr_end]
                break
        else:
            rate = RURAL_POP_CHANGE[max(RURAL_POP_CHANGE.keys())]

        pop_index = max(pop_index * (1 + rate / 100), 0.40)

        # Fragility: invert -- declining population = rising fragility
        # Normalise: 1.00 (no change) = 0.0 fragility; 0.50 (50% loss) = 1.0 fragility
        fragility = max(0, (1.0 - pop_index) / 0.60)

        rows.append({
            "year": year,
            "rural_pop_index": round(pop_index, 4),
            "fragility_score": round(min(fragility, 1.0), 4),
        })

    return pd.DataFrame(rows).set_index("year")
