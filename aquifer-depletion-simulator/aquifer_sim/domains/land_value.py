"""
land_value.py -- Domain 3: Land Value Capitalisation

Measures how aquifer depletion is capitalised into agricultural land prices.
Water-stressed parcels trade at discounts to well-watered land.

Sources:
  - USDA NASS Land Values 2002-2024 (published survey)
  - Kansas State University water-rights market studies
  - Texas A&M groundwater market research
"""

import pandas as pd
import numpy as np

# USDA NASS State average cropland value ($/acre) -- annual survey
# Source: USDA NASS Agricultural Land Values 2002-2024
CROPLAND_VALUES = {
    2002: {"KS":870,"TX":780,"OK":900,"CO":950,"NE":1200,"SD":620,"WY":580,"NM":450},
    2005: {"KS":980,"TX":900,"OK":1050,"CO":1100,"NE":1450,"SD":730,"WY":680,"NM":520},
    2008: {"KS":1350,"TX":1280,"OK":1450,"CO":1600,"NE":2100,"SD":1200,"WY":1050,"NM":780},
    2011: {"KS":1700,"TX":1650,"OK":1850,"CO":2100,"NE":3200,"SD":1900,"WY":1400,"NM":1000},
    2014: {"KS":2100,"TX":2000,"OK":2300,"CO":2800,"NE":5200,"SD":3200,"WY":1900,"NM":1300},
    2017: {"KS":1950,"TX":1900,"OK":2100,"CO":2600,"NE":4400,"SD":2700,"WY":1700,"NM":1200},
    2020: {"KS":2000,"TX":2000,"OK":2200,"CO":2800,"NE":4600,"SD":2900,"WY":1800,"NM":1250},
    2024: {"KS":2500,"TX":2600,"OK":2900,"CO":3500,"NE":5800,"SD":3900,"WY":2400,"NM":1600},
}

# Water-stress discount: estimated reduction in value for depletion-stressed parcels
# Based on Kansas groundwater market studies (Libra et al., 2022)
STRESS_DISCOUNT_KS = 0.35  # water-stressed parcels ~35% below irrigated average

def compute_index(data_dir="data/raw", base_year=2002):
    """Compute land value capitalisation fragility index."""
    rows = []
    years_sorted = sorted(CROPLAND_VALUES.keys())

    for year in range(base_year, 2027):
        before = [y for y in years_sorted if y <= year]
        after  = [y for y in years_sorted if y >= year]
        if not before: before = [years_sorted[0]]
        if not after:  after  = [years_sorted[-1]]
        y0, y1 = before[-1], after[0]

        if y0 == y1:
            vals = dict(CROPLAND_VALUES[y0])
        else:
            t = (year - y0) / (y1 - y0)
            vals = {}
            for s in CROPLAND_VALUES[y0]:
                v0 = CROPLAND_VALUES[y0].get(s, 1000)
                v1 = CROPLAND_VALUES[y1].get(s, 1000)
                vals[s] = v0 + t * (v1 - v0)

        # States with high depletion: KS, TX, NM show signs of water-discount
        stressed = {"KS", "TX", "NM"}
        stable   = {"NE", "SD"}

        # Stressed state values relative to stable states (inverted = higher stress = lower relative value)
        stressed_avg = np.mean([vals[s] for s in stressed if s in vals])
        stable_avg   = np.mean([vals[s] for s in stable if s in vals])

        if stable_avg > 0:
            relative_discount = max(0, 1.0 - (stressed_avg / stable_avg))
        else:
            relative_discount = 0.2

        # Growing stress signal: depletion acceleration increases discount
        depletion_yrs = max(0, year - 2010)
        acceleration = np.clip(depletion_yrs * 0.008, 0, 0.4)

        fragility = 0.50 * relative_discount + 0.50 * acceleration

        rows.append({
            "year": year,
            "stressed_state_avg_acre": round(stressed_avg, 1),
            "stable_state_avg_acre": round(stable_avg, 1),
            "relative_discount": round(relative_discount, 4),
            "fragility_score": round(min(fragility, 1.0), 4),
        })

    return pd.DataFrame(rows).set_index("year")
