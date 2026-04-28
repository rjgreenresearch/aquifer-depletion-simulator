"""
agricultural.py -- Domain 2: Agricultural Output Decline

Measures the impact of aquifer depletion on irrigated agricultural
production capacity.

Published data: USDA Census of Agriculture 2002-2022 (quinquennial)
Calibration: Irrigated acreage decline and crop value trajectories
"""

import pandas as pd
import numpy as np

# Irrigated acres by state (thousands) -- USDA Census of Agriculture
# Source: USDA NASS, Census of Agriculture 2002, 2007, 2012, 2017, 2022
IRRIGATED_ACRES = {
    # year: {state: thousand acres}
    2002: {"KS":3200,"TX":5300,"OK":900,"CO":2800,"NE":8100,"SD":380,"WY":1200,"NM":680},
    2007: {"KS":2900,"TX":4800,"OK":850,"CO":2600,"NE":8300,"SD":400,"WY":1180,"NM":640},
    2012: {"KS":2700,"TX":4400,"OK":820,"CO":2500,"NE":8400,"SD":420,"WY":1160,"NM":600},
    2017: {"KS":2600,"TX":4100,"OK":780,"CO":2450,"NE":8350,"SD":410,"WY":1140,"NM":570},
    2022: {"KS":2500,"TX":3800,"OK":740,"CO":2400,"NE":8400,"SD":400,"WY":1100,"NM":540},
}

def compute_index(data_dir="data/raw", base_year=2002):
    """Compute agricultural output fragility index."""
    rows = []
    years_data = sorted(IRRIGATED_ACRES.keys())

    for year in range(base_year, 2027):
        # Interpolate irrigated acres
        before = [y for y in years_data if y <= year]
        after  = [y for y in years_data if y >= year]
        if not before: before = [years_data[0]]
        if not after: after = [years_data[-1]]

        y0, y1 = before[-1], after[0]
        if y0 == y1:
            acres = {s: IRRIGATED_ACRES[y0][s] for s in IRRIGATED_ACRES[y0]}
        else:
            t = (year - y0) / (y1 - y0)
            acres = {}
            for s in IRRIGATED_ACRES[y0]:
                a0 = IRRIGATED_ACRES[y0].get(s, 0)
                a1 = IRRIGATED_ACRES[y1].get(s, 0)
                acres[s] = a0 + t * (a1 - a0)

        # Total Ogallala irrigated acres
        total_acres = sum(acres.values())
        base_total  = sum(IRRIGATED_ACRES[base_year].values())
        acre_decline_pct = max(0, (base_total - total_acres) / base_total)

        # Pumping cost escalation proxy: years of depletion × 0.5% per year
        yrs = max(0, year - base_year)
        pump_cost_score = np.clip(yrs * 0.006, 0, 1)

        # Composite fragility
        fragility = 0.60 * acre_decline_pct + 0.40 * pump_cost_score

        rows.append({
            "year": year,
            "total_irrigated_acres_k": round(total_acres, 1),
            "acre_decline_pct": round(acre_decline_pct, 4),
            "pump_cost_score": round(pump_cost_score, 4),
            "fragility_score": round(min(fragility, 1.0), 4),
        })

    return pd.DataFrame(rows).set_index("year")
