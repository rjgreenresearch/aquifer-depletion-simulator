"""
usgs_loader.py -- USGS groundwater data acquisition.

NOTE: The legacy USGS NWIS waterservices.usgs.gov API was decommissioned
in Fall 2025. This module implements both the legacy loader (for historical
cached data) and the new USGS Water Resources REST API endpoint.

Primary data sources:
  1. USGS National Water Information System (new API): api.waterdata.usgs.gov
  2. USGS High Plains Water-Level Monitoring Study published tables
  3. Embedded published statistics from USGS Circular 1487 (2023)

For real-time data downloads, use --download-ogallala after registering
at waterdata.usgs.gov for the new API token (free).

Published calibration statistics used when API unavailable (USGS, 2023):
  Average water-level changes 1996-2022 by state (feet):
    Kansas:   -21.1   Oklahoma:  -8.4
    Texas:    -29.2   Colorado:  -0.2
    Nebraska: +3.1    Wyoming:   -2.1
    South Dakota: +0.4  New Mexico: -14.2
"""

import os
import requests
import pandas as pd
import numpy as np

# New USGS API base (post-Fall 2025)
NWIS_NEW_BASE = "https://api.waterdata.usgs.gov/ogcapi/v0"

# Legacy endpoint retained for cached data
NWIS_LEGACY  = "https://waterservices.usgs.gov/nwis"

OGALLALA_STATES  = ["CO", "KS", "NE", "NM", "OK", "SD", "TX", "WY"]
EMBAYMENT_STATES = ["AR", "LA", "MS", "MO", "TN"]

# Published annual water-level change statistics
# Source: USGS Circular 1487 (McGuire, 2023) -- average ft/year 1996-2022
PUBLISHED_ANNUAL_CHANGE = {
    "KS": -21.1 / 26,   # avg ft/yr over 1996-2022
    "TX": -29.2 / 26,
    "OK":  -8.4 / 26,
    "CO":  -0.2 / 26,
    "NE":  +3.1 / 26,
    "SD":  +0.4 / 26,
    "WY":  -2.1 / 26,
    "NM": -14.2 / 26,
}

# Estimated saturated thickness (ft) and pre-development values
# Source: USGS Scientific Investigations Report 2012-5129
PRE_DEV_SAT_THICKNESS = {
    "KS": 200, "TX": 300, "OK": 120, "CO": 140,
    "NE": 400, "SD":  80, "WY":  90, "NM": 180,
}

CURRENT_SAT_LOSS_PCT = {
    "KS": 0.42, "TX": 0.52, "OK": 0.28, "CO": 0.08,
    "NE": 0.09, "SD": 0.05, "WY": 0.12, "NM": 0.35,
}


def get_published_depletion_series(start_year=1950, end_year=2026):
    """
    Generate synthetic annual water-level time series from published
    USGS monitoring study statistics.

    Returns DataFrame with index=year, columns=state codes.
    Values = cumulative water-level change (ft) from 1950 baseline.
    """
    years = range(start_year, end_year + 1)
    data = {}

    for state, annual_rate in PUBLISHED_ANNUAL_CHANGE.items():
        levels = []
        for yr in years:
            # Approximate S-curve: slow early, faster 1960s-1990s, moderating recently
            yrs_since_1950 = yr - 1950
            if yrs_since_1950 <= 0:
                change = 0.0
            elif yr < 1970:
                change = annual_rate * 0.3 * yrs_since_1950
            elif yr < 1990:
                change = annual_rate * 0.3 * 20 + annual_rate * 1.2 * (yr - 1970)
            elif yr < 2010:
                change = annual_rate * 0.3 * 20 + annual_rate * 1.2 * 20 + annual_rate * 1.1 * (yr - 1990)
            else:
                base = annual_rate * 0.3 * 20 + annual_rate * 1.2 * 20 + annual_rate * 1.1 * 20
                change = base + annual_rate * 0.8 * (yr - 2010)
            levels.append(change)
        data[state] = levels

    return pd.DataFrame(data, index=list(years))


def parse_rdb_cached(filepath):
    """Parse a locally cached USGS RDB file (may contain legacy data)."""
    try:
        with open(filepath, encoding='latin-1') as f:
            content = f.read()
        if '<html' in content.lower() or 'doctype' in content.lower():
            return None  # API decommissioned — HTML error page
        rows, headers = [], None
        for line in content.split('\n'):
            if line.startswith('#'): continue
            if headers is None:
                headers = line.strip().split('\t')
                continue
            parts = line.strip().split('\t')
            if len(parts) == len(headers):
                rows.append(dict(zip(headers, parts)))
        return pd.DataFrame(rows) if rows else None
    except Exception:
        return None


def load_hydrological_series(data_dir="data/raw"):
    """
    Load hydrological time series.
    Uses cached USGS files if valid; falls back to published statistics.
    Returns annual DataFrame: index=year, cols=state water-level change (ft).
    """
    # Try cached RDB files first
    for state in OGALLALA_STATES:
        path = os.path.join(data_dir, f"gwlevels_{state}.rdb")
        if os.path.exists(path):
            df = parse_rdb_cached(path)
            if df is not None and len(df) > 10:
                return df  # Real data available

    # Fall back to published statistics
    return get_published_depletion_series()
