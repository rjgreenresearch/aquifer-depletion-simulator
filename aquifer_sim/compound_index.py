"""
compound_index.py -- Compound Depletion Index (CDI) computation.

CDI = product of (1 + D_k * w_k) for k = 1..6

Interaction weights reflect the cascade logic:
  - Hydrological depletion (w=1.3): the physical constraint;
    irreversible, drives all other domains
  - Agricultural output (w=1.2): primary economic cascade
  - Land value (w=1.1): wealth destruction, locks in depopulation
  - Depopulation (w=1.1): tax base erosion, infrastructure cascade
  - Infrastructure (w=1.0): service withdrawal
  - Ecological (w=1.3): irreversible; ecological collapse = highest weight
    because ecosystem services cannot be purchased once lost
"""

import os, sys
import pandas as pd
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from domains import hydrological, agricultural, land_value, depopulation, infrastructure, ecological

DOMAIN_NAMES = {
    1: "Hydrological Depletion",
    2: "Agricultural Output",
    3: "Land Value Capitalisation",
    4: "Rural Depopulation",
    5: "Infrastructure Degradation",
    6: "Ecological Collapse",
}

DEFAULT_WEIGHTS = {1: 1.3, 2: 1.2, 3: 1.1, 4: 1.1, 5: 1.0, 6: 1.3}

DOMAIN_MODULES = {
    1: hydrological, 2: agricultural, 3: land_value,
    4: depopulation, 5: infrastructure, 6: ecological,
}


def compute_all_domains(data_dir="data/raw"):
    results = {}
    for num, module in DOMAIN_MODULES.items():
        try:
            df = module.compute_index(data_dir)
            results[num] = df
            latest = df["fragility_score"].iloc[-1]
            print(f"  Domain {num} ({DOMAIN_NAMES[num]}): {latest:.3f}")
        except Exception as e:
            print(f"  Domain {num} ({DOMAIN_NAMES[num]}): ERROR — {e}")
    return results


def compute_cdi(domain_results, weights=None, start_year=2000):
    if weights is None:
        weights = DEFAULT_WEIGHTS

    scores = {}
    for num, df in domain_results.items():
        s = df["fragility_score"].copy()
        s.index = s.index.astype(int)
        scores[f"d{num}_{DOMAIN_NAMES[num][:12]}"] = s

    combined = pd.DataFrame(scores)
    combined = combined.loc[start_year:].ffill().dropna()

    cdi = pd.Series(1.0, index=combined.index)
    for num in domain_results:
        col = f"d{num}_{DOMAIN_NAMES[num][:12]}"
        if col in combined.columns:
            w = weights.get(num, 1.0)
            cdi = cdi * (1 + combined[col] * w)

    combined["CDI"] = cdi
    max_cdi = 1.0
    for w in weights.values():
        max_cdi *= (1 + w)
    combined["CDI_normalised"] = ((combined["CDI"] - 1.0) / (max_cdi - 1.0)).clip(0, 1)
    return combined


def print_summary(combined):
    latest = combined.iloc[-1]
    print("\n" + "=" * 65)
    print("  COMPOUND DEPLETION INDEX — LATEST VALUES")
    print("=" * 65)
    print(f"  Year: {combined.index[-1]}")
    print(f"  CDI (normalised): {latest['CDI_normalised']:.3f}")
    print()
    for col in combined.columns:
        if col.startswith("d") and "CDI" not in col:
            label = col.split("_", 1)[1] if "_" in col else col
            val = latest[col]
            bar = "#" * int(val * 40)
            print(f"  {label:<28} {val:.3f} |{bar}")
    cdi_n = latest["CDI_normalised"]
    assessment = (
        "CRITICAL — compound cascade near threshold" if cdi_n > 0.65 else
        "ELEVATED — multiple domains under sustained stress" if cdi_n > 0.45 else
        "MODERATE — depletion ongoing, cascades beginning" if cdi_n > 0.25 else
        "EARLY STAGE — structural depletion, limited cascades"
    )
    print(f"\n  Assessment: {assessment}")
    print("=" * 65)
