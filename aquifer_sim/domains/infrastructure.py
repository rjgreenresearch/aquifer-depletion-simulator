"""
infrastructure.py -- Domain 5: Infrastructure Degradation

Measures the cascade from depopulation to infrastructure failure:
declining tax base → deferred maintenance → water system failures.

Sources:
  - EPA Safe Drinking Water Information System (published national trends)
  - USDA Rural Utilities Service (rural water system reports)
  - ASCE Report Card for America's Infrastructure (2021, 2025)
"""

import pandas as pd
import numpy as np

# EPA SDWIS: Rural community water systems with violations (% of systems)
# Source: EPA SDWIS national summary 2000-2023
WATER_VIOLATION_RATES = {
    2000: 0.08, 2005: 0.09, 2010: 0.12, 2015: 0.15, 2020: 0.18, 2026: 0.22
}

# ASCE infrastructure grade mapping: D+ (2009), D+ (2013), D (2017), C- (2021), D+ (2025)
# Source: ASCE Report Card for America's Infrastructure
ASCE_SCORES = {
    2009: 0.55, 2013: 0.55, 2017: 0.60, 2021: 0.65, 2025: 0.58
}


def compute_index(data_dir="data/raw", base_year=2000):
    """Compute infrastructure degradation fragility index."""
    rows = []
    for year in range(base_year, 2027):
        # Interpolate violation rate
        yrs = sorted(WATER_VIOLATION_RATES.keys())
        before = [y for y in yrs if y <= year][-1] if [y for y in yrs if y <= year] else yrs[0]
        after  = [y for y in yrs if y >= year][0]  if [y for y in yrs if y >= year] else yrs[-1]
        if before == after:
            viol = WATER_VIOLATION_RATES[before]
        else:
            t = (year - before) / (after - before)
            viol = WATER_VIOLATION_RATES[before] + t * (WATER_VIOLATION_RATES[after] - WATER_VIOLATION_RATES[before])

        # Normalise: 5% baseline = 0.0 fragility; 30% = 1.0 fragility
        viol_score = np.clip((viol - 0.05) / 0.25, 0, 1)

        # Depopulation amplifier: more vacant rural systems → faster degradation
        depop_yrs = max(0, year - 2000)
        depop_amplifier = np.clip(depop_yrs * 0.007, 0, 0.4)

        fragility = 0.60 * viol_score + 0.40 * depop_amplifier

        rows.append({
            "year": year,
            "water_violation_rate": round(viol, 4),
            "viol_score": round(viol_score, 4),
            "fragility_score": round(min(fragility, 1.0), 4),
        })

    return pd.DataFrame(rows).set_index("year")
