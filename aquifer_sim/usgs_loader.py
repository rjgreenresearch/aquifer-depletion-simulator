"""
usgs_loader.py -- USGS groundwater data acquisition.

USGS Water Data APIs — Migration Status (April 2026):
  - Legacy API (waterservices.usgs.gov): STILL OPERATIONAL
    Scheduled for decommission Q1 2027. Intentional degradation begins
    no earlier than August 2026. Migrate before Q1 2027.
    Source: https://www.usgs.gov/tools/usgs-water-data-apis

  - New OGC API (api.waterdata.usgs.gov): ACTIVE AND PREFERRED
    Full documentation: https://api.waterdata.usgs.gov/docs/ogcapi/
    Registration (free): https://api.waterdata.usgs.gov/signup/

API KEY:
  The new API works without a key but rate limits are lower.
  With a key you get significantly higher rate limits (1,000 vs ~10
  requests per rolling window). Register free at:
    https://api.waterdata.usgs.gov/signup/

  Pass your key in either of two ways — the loader uses both:
    1. Query parameter:  ?api_key=YOUR_KEY
    2. Request header:   X-Api-Key: YOUR_KEY

  Set via environment variable (recommended):
    export USGS_API_KEY=your_key_here          # macOS/Linux
    set USGS_API_KEY=your_key_here             # Windows cmd
    $env:USGS_API_KEY = "your_key_here"        # Windows PowerShell

  Or pass directly to download functions:
    download_all_usgs(api_key="your_key_here")

GROUNDWATER PARAMETER CODES:
  72019  Depth to water level below land surface (ft)  ← primary
  72150  Water level above NGVD 1929 (ft)
  72020  Depth to water level below measuring point (ft)
"""

import os
import requests
import pandas as pd
import numpy as np

# ── API endpoints ──────────────────────────────────────────────────────────────
USGS_OGC_BASE   = "https://api.waterdata.usgs.gov/ogcapi/v0"    # new (preferred)
USGS_LEGACY_BASE = "https://waterservices.usgs.gov/nwis"         # deprecated Q1 2027

# Ogallala / High Plains states
OGALLALA_STATES = ["CO", "KS", "NE", "NM", "OK", "SD", "TX", "WY"]

# Primary groundwater parameter code: depth to water below land surface (ft)
PARAM_DEPTH_TO_WATER = "72019"

# ── Published calibration data (USGS Circular 1487, McGuire 2023) ─────────────
# Used as fallback when API data unavailable.
# Average water-level change (ft/yr) 1996-2022, area-weighted by state.
PUBLISHED_ANNUAL_CHANGE = {
    "KS": -21.1 / 26,
    "TX": -29.2 / 26,
    "OK":  -8.4 / 26,
    "CO":  -0.2 / 26,
    "NE":  +3.1 / 26,
    "SD":  +0.4 / 26,
    "WY":  -2.1 / 26,
    "NM": -14.2 / 26,
}

# Pre-development saturated thickness (ft) by state
# Source: USGS SIR 2012-5129 (McGuire et al., 2012)
PRE_DEV_SAT_THICKNESS = {
    "CO": 140, "KS": 200, "NE": 400, "NM": 180,
    "OK": 120, "SD":  80, "TX": 300, "WY":  90,
}

CURRENT_SAT_LOSS_PCT = {
    "CO": 0.08, "KS": 0.42, "NE": 0.09, "NM": 0.35,
    "OK": 0.28, "SD": 0.05, "TX": 0.52, "WY": 0.12,
}

# Recharge and withdrawal (in/yr) for irreversibility factor
RECHARGE_IN_YR  = {"CO":1.2,"KS":0.5,"NE":3.5,"NM":0.4,"OK":0.8,"SD":1.0,"TX":0.3,"WY":2.0}
WITHDRAW_IN_YR  = {"CO":8.0,"KS":18.0,"NE":14.0,"NM":10.0,"OK":12.0,"SD":5.0,"TX":16.0,"WY":6.0}


# ── API key resolution ─────────────────────────────────────────────────────────

def _clean_key(raw):
    """
    Sanitise an API key that may have been set with the variable name
    included — e.g. USGS_API_KEY=abc123 instead of just abc123.

    This happens when users copy KEY=value from documentation or
    set the env var as:  set USGS_API_KEY=USGS_API_KEY=abc123
    The fix strips everything up to and including the first '='.
    """
    if raw is None:
        return None
    raw = raw.strip()
    if "=" in raw:
        raw = raw.split("=", 1)[1].strip()
    return raw or None


def _resolve_api_key(api_key=None):
    """
    Resolve USGS API key from argument or environment.
    Automatically strips accidental KEY=value prefix.
    Returns None if not set (API still works, lower rate limits).
    """
    raw = api_key or           os.environ.get("USGS_API_KEY") or           os.environ.get("USGS_WATER_API_KEY")
    return _clean_key(raw)


def _build_request(url, params, api_key=None):
    """
    Build a requests.get() call with API key attached in both
    the query string and the X-Api-Key header.
    Header is preferred; query param is included as fallback.
    """
    key = _resolve_api_key(api_key)
    headers = {}
    if key:
        headers["X-Api-Key"] = key
        params = dict(params)          # copy before mutating
        params["api_key"] = key
    return headers, params


# ── New OGC API: field-measurements and daily collections ────────────────────
#
# Migration note (April 2026):
#   The 'groundwater-levels' collection returns 404 — it does not exist.
#   Discrete GW level readings (old /gwlevels) → /field-measurements
#   Daily aggregated values (parameter 72019, statistic 00003) → /daily
#   State filtering requires a two-step: monitoring-locations → daily
#   Ref: https://api.waterdata.usgs.gov/docs/ogcapi/migration/

USGS_SITES_URL = f"{USGS_OGC_BASE}/collections/monitoring-locations/items"
USGS_DAILY_URL = f"{USGS_OGC_BASE}/collections/daily/items"


def _usgs_get(url, params, api_key=None, timeout=60):
    """Single USGS OGC API request; returns parsed JSON or None."""
    headers, params = _build_request(url, params, api_key)
    try:
        r = requests.get(url, params=params, headers=headers, timeout=timeout)
        if r.status_code == 429:
            print("    HTTP 429 — rate limited. "
                  "Register key: https://api.waterdata.usgs.gov/signup/")
            return None
        r.raise_for_status()
        return r.json()
    except Exception as e:
        print(f"    Request error: {e}")
        return None


def download_groundwater_levels_ogc(state_code, start_date="1980-01-01",
                                     end_date="2024-12-31", api_key=None,
                                     sites_per_state=40):
    """
    Download groundwater depth-to-water daily values via the USGS OGC API.

    Two-step approach (required — no direct state filter on daily/field-measurements):
      Step 1: GET /monitoring-locations?state_cd=XX&site_type=GW → site IDs
      Step 2: GET /daily?monitoring_location_id=...&parameter_code=72019

    Parameter 72019 = depth to water below land surface (ft).
    Statistic 00003 = daily mean.

    Returns DataFrame: site_no, date, level_ft, state — or None.
    """
    # Step 1: get GW site IDs for state
    site_params = {
        "state_cd":  state_code,
        "site_type": "GW",
        "limit":     sites_per_state,
        "f":         "json",
    }
    data = _usgs_get(USGS_SITES_URL, site_params, api_key)
    if not data:
        return None

    site_ids = [f.get("properties", {}).get("monitoring_location_id", "")
                for f in data.get("features", [])
                if f.get("properties", {}).get("monitoring_location_id")]
    if not site_ids:
        return None

    # Step 2: get daily values per site
    rows = []
    datetime_range = f"{start_date}/{end_date}"
    for site_id in site_ids:
        daily_params = {
            "monitoring_location_id": site_id,
            "parameter_code":         "72019",
            "statistic_id":           "00003",
            "datetime":               datetime_range,
            "limit":                  10000,
            "f":                      "json",
        }
        d = _usgs_get(USGS_DAILY_URL, daily_params, api_key)
        if not d:
            continue
        for feat in d.get("features", []):
            props = feat.get("properties", {})
            val = props.get("value")
            if val is not None:
                rows.append({
                    "site_no":  props.get("monitoring_location_id", site_id),
                    "date":     props.get("time", ""),
                    "level_ft": val,
                    "state":    state_code,
                })

    if not rows:
        return None
    df = pd.DataFrame(rows)
    df["date"]     = pd.to_datetime(df["date"], errors="coerce")
    df["level_ft"] = pd.to_numeric(df["level_ft"], errors="coerce")
    return df.dropna(subset=["date", "level_ft"])


def compute_annual_means(well_df):
    """
    Aggregate well-level readings to annual state averages.
    Returns a Series indexed by year.
    """
    if well_df is None or well_df.empty:
        return None
    well_df = well_df.copy()
    well_df["year"] = well_df["date"].dt.year
    return well_df.groupby("year")["level_ft"].mean()


# ── Published statistics fallback ──────────────────────────────────────────────

def get_published_depletion_series(start_year=1950, end_year=2026):
    """
    Generate synthetic annual water-level change series from USGS
    published monitoring statistics (USGS Circular 1487, McGuire 2023).

    Returns DataFrame: index=year, columns=state codes.
    Values = cumulative water-level change (ft) from 1950 baseline.
    """
    years = range(start_year, end_year + 1)
    data  = {}

    for state, annual_rate in PUBLISHED_ANNUAL_CHANGE.items():
        levels = []
        for yr in years:
            yrs = yr - 1950
            if yrs <= 0:
                change = 0.0
            elif yr < 1970:
                change = annual_rate * 0.3 * yrs
            elif yr < 1990:
                change = annual_rate * 0.3 * 20 + annual_rate * 1.2 * (yr - 1970)
            elif yr < 2010:
                change = (annual_rate * 0.3 * 20
                          + annual_rate * 1.2 * 20
                          + annual_rate * 1.1 * (yr - 1990))
            else:
                base = (annual_rate * 0.3 * 20
                        + annual_rate * 1.2 * 20
                        + annual_rate * 1.1 * 20)
                change = base + annual_rate * 0.8 * (yr - 2010)
            levels.append(change)
        data[state] = levels

    return pd.DataFrame(data, index=list(years))


def load_hydrological_series(data_dir="data/raw", api_key=None):
    """
    Load hydrological time series — preferred path is downloaded USGS data,
    fallback is embedded published statistics.

    Returns annual DataFrame: index=year, cols=state water-level change (ft).
    """
    csv_path = os.path.join(data_dir, "usgs", "usgs_wlms_cumulative.csv")
    if os.path.exists(csv_path):
        try:
            df = pd.read_csv(csv_path, index_col=0)
            if not df.empty and len(df) > 5:
                return df
        except Exception:
            pass

    return get_published_depletion_series()
