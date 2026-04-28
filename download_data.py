#!/usr/bin/env python3
"""
download_data.py -- Empirical data acquisition for the Aquifer Depletion Simulator.

This script downloads all domain data from authoritative federal APIs.
It produces CSV files in data/raw/ that the domain modules use in preference
to their embedded fallback constants.

REQUIREMENTS (all free, no cost):
  1. USGS Water Data API  (api.waterdata.usgs.gov)
     API key recommended for higher rate limits.
     Without key: works but lower rate limits (~10 requests/window).
     With key: 1,000 requests/window — strongly recommended.
     Register free at: https://api.waterdata.usgs.gov/signup/
     Set: export USGS_API_KEY=your_key_here

     Note on legacy API: waterservices.usgs.gov is still operational
     but is scheduled for decommission in Q1 2027. This script uses
     only the new api.waterdata.usgs.gov endpoint.

  2. USDA NASS Quick Stats API  — free key required
     Register at: https://quickstats.nass.usda.gov/api
     Set: export NASS_API_KEY=your_key_here

  3. Python packages: requests, pandas
     pip install requests pandas

USAGE:
    # Set API keys first (recommended)
    export USGS_API_KEY=your_usgs_key_here
    export NASS_API_KEY=your_nass_key_here

    # Download all sources (explicit flag)
    python download_data.py --download-all

    # Download all sources (same as above — default when no flag given)
    python download_data.py

    # USGS groundwater only (no NASS key needed)
    python download_data.py --usgs-only

    # NASS/USDA only (no USGS key needed)
    python download_data.py --nass-only

    # Pass keys directly (alternative to environment variables)
    python download_data.py --usgs-key YOUR_KEY --nass-key YOUR_KEY

OUTPUT FILES:
    data/raw/usgs_wlms_cumulative.csv   -- Cumulative water-level change by state/year
    data/raw/usgs_wlms_annual_means.csv -- Annual mean well levels by state/year
    data/raw/nass_irrigated_acres.csv   -- Irrigated acres (thousands) by state/year
    data/raw/nass_land_values.csv       -- Irrigated cropland $/acre by state/year
    data/raw/ers_rural_ogallala.csv     -- Rural county codes, Ogallala states
    data/raw/epa_sdwis_violations.csv   -- Water system violation counts by state
"""

import os
import sys
import time
import argparse
import logging
import traceback
import requests
import pandas as pd
import numpy as np
from datetime import datetime

# ─── Logging setup ────────────────────────────────────────────────────────────
# Two handlers:
#   console  → INFO and above, no timestamps, same format as before
#   log file → DEBUG and above, with timestamps, full HTTP detail, tracebacks
#
# The log file is written to data/download_data.log alongside the CSVs.
# Pass --log-level DEBUG on the CLI to also see debug output on the console.

log = logging.getLogger("aquifer_download")
log.setLevel(logging.DEBUG)   # handlers filter independently

_LOG_FMT_FILE    = "%(asctime)s  %(levelname)-8s  %(message)s"
_LOG_FMT_CONSOLE = "%(message)s"
_LOG_DATE_FMT    = "%Y-%m-%d %H:%M:%S"

def _setup_logging(log_level_console: str = "INFO", log_dir: str = "."):
    """
    Configure file + console logging.  Called once from main().

    File:    <log_dir>/download_data.log  — DEBUG, timestamped, appended
    Console: stderr, configurable level (default INFO), no timestamps
    """
    log.handlers.clear()

    # File handler — always DEBUG
    log_path = os.path.join(log_dir, "download_data.log")
    fh = logging.FileHandler(log_path, encoding="utf-8")
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(logging.Formatter(_LOG_FMT_FILE, datefmt=_LOG_DATE_FMT))
    log.addHandler(fh)

    # Console handler — INFO by default, DEBUG if --log-level DEBUG
    ch = logging.StreamHandler(sys.stdout)
    ch.setLevel(getattr(logging, log_level_console.upper(), logging.INFO))
    ch.setFormatter(logging.Formatter(_LOG_FMT_CONSOLE))
    log.addHandler(ch)

    log.info(f"Log file: {log_path}")
    return log_path

DATA_RAW      = os.path.join(os.path.dirname(__file__), "data", "raw")
DATA_RAW_NASS = os.path.join(DATA_RAW, "nass")
DATA_RAW_USGS = os.path.join(DATA_RAW, "usgs")


def _clean_key(raw):
    """
    Strip accidental KEY=value prefix from API keys.
    Happens when env vars are set as: set NASS_API_KEY=NASS_API_KEY=abc
    or when copying KEY=value format from documentation.
    """
    if raw is None:
        return None
    raw = raw.strip()
    if "=" in raw:
        raw = raw.split("=", 1)[1].strip()
    return raw or None
os.makedirs(DATA_RAW,      exist_ok=True)
os.makedirs(DATA_RAW_NASS, exist_ok=True)
os.makedirs(DATA_RAW_USGS, exist_ok=True)

STATES    = ["CO", "KS", "NE", "NM", "OK", "SD", "TX", "WY"]
STATE_FIPS = {"CO":"08","KS":"20","NE":"31","NM":"35","OK":"40","SD":"46","TX":"48","WY":"56"}

# ─── USGS New Water Data API ──────────────────────────────────────────────────
# Migration note (April 2026):
#   The 'groundwater-levels' collection does NOT exist — it returns 404.
#   Discrete GW level measurements migrated from /gwlevels to /field-measurements.
#   Daily aggregated values (statistic 00003 = mean) are in /daily.
#   State-level filtering requires a two-step approach:
#     Step 1: GET /monitoring-locations/items?state_cd=XX → get site IDs
#     Step 2: GET /daily/items?monitoring_location_id=USGS-xxx&parameter_code=72019
#   API params use snake_case (parameter_code, not parameterCd).
#   Ref: https://api.waterdata.usgs.gov/docs/ogcapi/migration/

# USGS groundwater levels via OGC API (api.waterdata.usgs.gov)
# Correct approach per docs:  daily/items?parameter_code=72019&bbox=...
# The `daily` collection accepts parameter_code, statistic_id, and bbox
# directly — no two-step monitoring-locations lookup needed.
# Ref: https://api.waterdata.usgs.gov/docs/ogcapi/efficiency/
#
# Legacy API (waterservices.usgs.gov/nwis/gwlevels) remains as fallback;
# it is still operational until Q1 2027.
USGS_OGC_BASE   = "https://api.waterdata.usgs.gov/ogcapi/v0"
USGS_DAILY_URL  = f"{USGS_OGC_BASE}/collections/daily/items"
USGS_LEGACY_GWL = "https://waterservices.usgs.gov/nwis/gwlevels/"

# Bounding boxes (lon_min, lat_min, lon_max, lat_max) for each Ogallala state
STATE_BBOX = {
    "CO": "-109.06,36.99,-102.04,41.00",
    "KS": "-102.05,36.99,-94.59,40.01",
    "NE": "-104.06,40.00,-95.31,43.00",
    "NM": "-109.05,31.33,-103.00,37.00",
    "OK": "-103.00,33.62,-94.43,37.00",
    "SD": "-104.06,42.48,-96.43,45.94",
    "TX": "-106.65,25.84,-93.51,36.50",
    "WY": "-111.06,40.99,-104.05,45.01",
}


def _usgs_headers_params(params, api_key=None):
    """
    Attach USGS API key to both the query string and X-Api-Key header.
    Rate limits: ~10/window anonymous; 1,000/window with key.
    Register free: https://api.waterdata.usgs.gov/signup/
    """
    key = _clean_key(api_key or os.environ.get("USGS_API_KEY") or
                     os.environ.get("USGS_WATER_API_KEY"))
    headers = {}
    if key:
        headers["X-Api-Key"] = key
        params = dict(params)
        params["api_key"] = key
    return headers, params


def _mask_key(key: str) -> str:
    """Return last-4-visible masked key string for safe logging."""
    if not key or len(key) < 5:
        return "****"
    return "*" * (len(key) - 4) + key[-4:]


def _usgs_get(url, params, api_key=None, timeout=60):
    """Make one USGS OGC API request; return parsed JSON or None."""
    headers, params = _usgs_headers_params(params, api_key)

    # Log full request detail at DEBUG (masked key)
    safe_params = {k: (_mask_key(v) if k == "api_key" else v)
                   for k, v in params.items()}
    log.debug(f"USGS GET {url}")
    log.debug(f"  params: {safe_params}")

    t0 = time.monotonic()
    try:
        r = requests.get(url, params=params, headers=headers, timeout=timeout)
        elapsed = time.monotonic() - t0

        # Always log status + timing at DEBUG
        rl_rem   = r.headers.get("X-RateLimit-Remaining", "?")
        rl_limit = r.headers.get("X-RateLimit-Limit", "?")
        log.debug(f"  → HTTP {r.status_code}  {elapsed:.2f}s  "
                  f"rate-limit: {rl_rem}/{rl_limit}")

        if rl_rem != "?" and int(rl_rem) < 50:
            log.warning(f"USGS rate limit low: {rl_rem}/{rl_limit} remaining")

        if r.status_code == 429:
            log.error("USGS HTTP 429 — rate limited. "
                      "Register free key: https://api.waterdata.usgs.gov/signup/")
            return None

        if r.status_code != 200:
            # Log the full response body so we can see what went wrong
            log.error(f"USGS HTTP {r.status_code} for {r.url}")
            log.debug(f"  response body (first 500 chars): {r.text[:500]}")
            r.raise_for_status()

        data = r.json()
        n_features = len(data.get("features", []))
        log.debug(f"  features returned: {n_features}")
        return data

    except requests.exceptions.Timeout:
        log.error(f"USGS request timed out after {timeout}s: {url}")
        return None
    except requests.exceptions.ConnectionError as e:
        log.error(f"USGS connection error: {e}")
        return None
    except Exception as e:
        log.error(f"USGS request failed: {e}")
        log.debug(traceback.format_exc())
        return None


def _usgs_ogc_single(state_code, start_year, end_year, key, headers):
    """Single OGC request. Succeeds for small states (NM, OK, SD)."""
    bbox = STATE_BBOX.get(state_code)
    params = {"parameter_code":"72019","statistic_id":"00003",
              "bbox":bbox,"datetime":f"{start_year}-01-01/{end_year}-12-31",
              "limit":50000,"f":"json"}
    if key:
        params["api_key"] = key
    try:
        r = requests.get(USGS_DAILY_URL, params=params, headers=headers, timeout=30)
        rl = r.headers.get("X-RateLimit-Remaining","?")
        log.debug(f"  OGC single: HTTP {r.status_code}  "
                  f"{len(r.content):,} bytes  rl:{rl}/1000")
        if r.status_code == 200:
            return r.json().get("features", [])
    except requests.exceptions.Timeout:
        log.debug("  OGC single: timed out — will chunk by year")
    except Exception as e:
        log.debug(f"  OGC single failed: {e}")
    return None


def download_usgs_groundwater(state_code, start_year=1980, end_year=2024,
                               api_key=None):
    """
    Download depth-to-water daily values via the USGS OGC API.

    Adaptive strategy:
      1. Single OGC request (30s timeout) — works for small states.
      2. Per-year chunked requests if single shot fails or hits 50k limit.
    """
    key     = _clean_key(api_key or os.environ.get("USGS_API_KEY") or
                         os.environ.get("USGS_WATER_API_KEY"))
    bbox    = STATE_BBOX.get(state_code)
    if not bbox:
        log.error(f"No bounding box defined for {state_code}")
        return None
    headers = {"X-Api-Key": key} if key else {}

    features = _usgs_ogc_single(state_code, start_year, end_year, key, headers)

    if features is None or len(features) == 50000:
        if features is None:
            log.info(f"  {state_code}: single OGC failed — chunking by year")
        else:
            log.warning(f"  {state_code}: hit 50k limit — chunking for completeness")
        features = []
        for year in range(start_year, end_year + 1):
            params = {"parameter_code":"72019","statistic_id":"00003",
                      "bbox":bbox,"datetime":f"{year}-01-01/{year}-12-31",
                      "limit":10000,"f":"json"}
            if key:
                params["api_key"] = key
            try:
                # Follow OGC `next` pagination links so the 10,000-record
                # page limit is not a data cap — just a page size.
                yr_feats  = []
                next_url  = USGS_DAILY_URL
                next_pars = params
                rl        = "?"
                page      = 0
                while next_url:
                    r = requests.get(next_url, params=next_pars,
                                     headers=headers, timeout=60)
                    rl = r.headers.get("X-RateLimit-Remaining", "?")
                    if r.status_code == 429:
                        log.error(f"  {state_code} {year} p{page}: "
                                  f"rate limited — waiting 10s")
                        import time as _t; _t.sleep(10); break
                    if r.status_code != 200:
                        log.warning(f"  {state_code} {year} p{page}: "
                                    f"HTTP {r.status_code}")
                        break
                    data = r.json()
                    yr_feats.extend(data.get("features", []))
                    # OGC next link is a full URL — params are embedded in it
                    next_url  = next((lk["href"] for lk in data.get("links", [])
                                      if lk.get("rel") == "next"), None)
                    next_pars = None   # params already in next_url
                    page += 1
                    if page > 50:     # safety: max 50 pages (~500k records)
                        log.warning(f"  {state_code} {year}: page ceiling (50)")
                        break
                if yr_feats:
                    suffix = f" ({page} pages)" if page > 1 else ""
                    log.debug(f"  {state_code} {year}: {len(yr_feats)} features"
                              f"{suffix}  rl:{rl}/1000")
                features.extend(yr_feats)
            except requests.exceptions.Timeout:
                log.warning(f"  {state_code} {year}: timeout — skipping")
            except Exception as e:
                log.warning(f"  {state_code} {year}: {e}")

    if not features:
        log.warning(f"  {state_code}: 0 features total")
        return None

    rows = []
    for feat in features:
        props = feat.get("properties", {})
        val   = props.get("value")
        if val and str(val) not in ("-999999",""):
            rows.append({"site_no": props.get("monitoring_location_id",""),
                         "date":    props.get("time",""),
                         "level_ft":val, "state":state_code})
    log.debug(f"  {state_code}: {len(rows)} valid rows from {len(features)} features")
    if not rows:
        return None
    df = pd.DataFrame(rows)
    df["date"]     = pd.to_datetime(df["date"], errors="coerce")
    df["level_ft"] = pd.to_numeric(df["level_ft"], errors="coerce")
    return df.dropna(subset=["date","level_ft"])


def _download_usgs_legacy(state_code, start_date, end_date, api_key=None):
    """Fallback: legacy waterservices.usgs.gov/nwis/gwlevels endpoint."""
    key = _clean_key(api_key)
    params = {
        "stateCd":     state_code,
        "parameterCd": "72019",
        "siteType":    "GW",
        "startDT":     start_date,
        "endDT":       end_date,
        "format":      "json",
    }
    if key:
        params["api_key"] = key
    headers = {"X-Api-Key": key} if key else {}

    log.debug(f"USGS legacy fallback: {state_code}")
    # Legacy gwlevels returns RDB (tab-separated) by default.
    # Remove format=json which causes empty 200 responses.
    params.pop("format", None)
    t0 = time.monotonic()
    try:
        r = requests.get(USGS_LEGACY_GWL, params=params,
                         headers=headers, timeout=90)
        elapsed = time.monotonic() - t0
        log.debug(f"  → HTTP {r.status_code}  {elapsed:.2f}s  "
                  f"{len(r.content):,} bytes")
        if r.status_code != 200 or not r.text.strip():
            log.warning(f"USGS legacy: no data for {state_code}")
            return None

        # Parse NWIS RDB format: skip # comment lines, then tab-separated
        from io import StringIO
        lines = [l for l in r.text.splitlines()
                 if not l.startswith("#") and l.strip()]
        if len(lines) < 3:   # header + type-row + data
            return None

        # First non-# line is header, second is data-type codes (skip it)
        header = lines[0].split("\t")
        data_lines = lines[2:]  # skip the type-codes row

        # Key column names in RDB gwlevels
        col_map = {}
        for i, h in enumerate(header):
            h = h.strip().lower()
            if "site_no" in h:      col_map["site_no"]  = i
            if "lev_dt" in h:       col_map["date"]     = i
            if "lev_va" in h:       col_map["level_ft"] = i

        if not all(k in col_map for k in ("date", "level_ft")):
            log.warning(f"USGS legacy RDB: expected columns not found. "
                        f"Headers: {header[:8]}")
            return None

        rows = []
        for line in data_lines:
            parts = line.split("\t")
            try:
                val = parts[col_map["level_ft"]].strip()
                dt  = parts[col_map["date"]].strip()
                sno = parts[col_map.get("site_no", 0)].strip() if "site_no" in col_map else ""
                if val and val != "":
                    rows.append({"site_no": sno, "date": dt,
                                 "level_ft": val, "state": state_code})
            except IndexError:
                continue

        log.debug(f"  {state_code} legacy RDB: {len(rows)} observations parsed")
        if not rows:
            return None
        df = pd.DataFrame(rows)
        df["date"]     = pd.to_datetime(df["date"], errors="coerce")
        df["level_ft"] = pd.to_numeric(df["level_ft"], errors="coerce")
        return df.dropna(subset=["date", "level_ft"])
    except Exception as e:
        log.error(f"USGS legacy error for {state_code}: {e}")
        log.debug(traceback.format_exc())
        return None



def compute_annual_averages_from_wells(well_df, state):
    """Aggregate well-level readings to annual state means."""
    if well_df is None or well_df.empty:
        return None
    well_df = well_df.copy()
    well_df["date"]     = pd.to_datetime(well_df["date"], errors="coerce")
    well_df["level_ft"] = pd.to_numeric(well_df["level_ft"], errors="coerce")
    well_df = well_df.dropna(subset=["date", "level_ft"])
    well_df["year"] = well_df["date"].dt.year
    return well_df.groupby("year")["level_ft"].mean()


def download_all_usgs(api_key=None, verbose=True):
    """
    Download groundwater levels for all 8 Ogallala states.

    api_key: USGS API key — pass here or set USGS_API_KEY env var.
             Without a key requests still work but at lower rate limits.
             Register free: https://api.waterdata.usgs.gov/signup/
    """
    key = _clean_key(api_key or os.environ.get("USGS_API_KEY"))
    if key:
        log.info(f"USGS API key: {'*' * (len(key)-4)}{key[-4:]} (from {'argument' if api_key else 'USGS_API_KEY env var'})")
    else:
        log.info("USGS API key: not set (using anonymous access — lower rate limits)")
        log.info("  → Register free at: https://api.waterdata.usgs.gov/signup/")
        log.info("  → Then: export USGS_API_KEY=your_key_here")

    log.info("\nDownloading USGS groundwater data...")
    state_series = {}
    for state in STATES:
        try:
            df = download_usgs_groundwater(state, api_key=key, start_year=1980, end_year=2024)
            annual = compute_annual_averages_from_wells(df, state)
            if annual is not None and len(annual) > 5:
                state_series[state] = annual
                log.info(f"    {state}: OK ({len(annual)} annual observations)")
            else:
                log.info(f"    {state}: insufficient data — using published tables")
        except Exception as e:
            log.error(f"    {state}: exception — {e}")
            log.debug(traceback.format_exc())
            state_series[state] = None

    # Build combined DataFrame
    valid = {s: v for s, v in state_series.items() if v is not None}
    if valid:
        combined = pd.DataFrame(valid)
        path = os.path.join(DATA_RAW_USGS, "usgs_wlms_annual_means.csv")
        combined.to_csv(path)
        log.info(f"  Saved: {path} ({len(combined)} years, {len(valid)} states)")

        # Compute change vs. earliest available year (approximates monitoring study)
        baseline = combined.iloc[0]
        changes = combined - baseline
        path2 = os.path.join(DATA_RAW_USGS, "usgs_wlms_cumulative.csv")
        changes.to_csv(path2)
        log.info(f"  Saved: {path2} (cumulative change from {combined.index[0]})")
        return combined
    else:
        log.warning("  No USGS data successfully downloaded.")
        log.info("  The domain modules will use embedded USGS published statistics.")
        return None


# ─── USDA NASS Quick Stats API ───────────────────────────────────────────────
NASS_BASE = "https://quickstats.nass.usda.gov/api/api_GET/"

def nass_get(api_key, params_extra, csv_path, description):
    """Execute a NASS Quick Stats API request and save to CSV."""
    from io import StringIO
    params = {
        "key":    _clean_key(api_key),
        "format": "CSV",
    }
    params.update(params_extra)

    safe_params = {k: (_mask_key(v) if k == "key" else v)
                   for k, v in params.items()}
    log.debug(f"NASS GET {description}")
    log.debug(f"  params: {safe_params}")

    t0 = time.monotonic()
    try:
        r = requests.get(NASS_BASE, params=params, timeout=60)
        elapsed = time.monotonic() - t0
        log.debug(f"  → HTTP {r.status_code}  {elapsed:.2f}s  "
                  f"content-length: {len(r.content):,} bytes")

        if r.status_code != 200:
            log.error(f"NASS HTTP {r.status_code} for {description}")
            log.debug(f"  response body (first 500 chars): {r.text[:500]}")
            log.debug(f"  full URL: {r.url}")
            return None

        if '"error"' in r.text:
            log.error(f"NASS API error for {description}: {r.text[:200]}")
            return None

        df = pd.read_csv(StringIO(r.text))
        df.to_csv(csv_path, index=False)
        log.info(f"  {description}: OK ({len(df):,} rows) → "
                 f"{os.path.basename(csv_path)}")
        log.debug(f"  columns: {list(df.columns)}")
        return df

    except requests.exceptions.Timeout:
        log.error(f"NASS request timed out (60s) for {description}")
        return None
    except Exception as e:
        log.error(f"NASS request failed for {description}: {e}")
        log.debug(traceback.format_exc())
        return None


def _nass_discover_short_desc(api_key, state, source_desc, keyword):
    """
    Query NASS get_param_values to find exact short_desc values
    containing `keyword` for a given source. Returns list of matching
    short_desc strings, or empty list on failure.

    This avoids hardcoding params that differ between NASS API versions.
    """
    url = "https://quickstats.nass.usda.gov/api/get_param_values/"
    params = {
        "key":         _clean_key(api_key),
        "param":       "short_desc",
        "source_desc": source_desc,
        "agg_level_desc": "STATE",
        "state_alpha": state,
    }
    try:
        r = requests.get(url, params=params, timeout=30)
        if r.status_code != 200:
            log.debug(f"    NASS param discovery: HTTP {r.status_code}")
            return []
        data = r.json()
        values = data.get("data", [])
        matches = [v for v in values if keyword.upper() in v.upper()]
        log.debug(f"    NASS short_desc for '{keyword}' ({source_desc}): {matches}")
        return matches
    except Exception as e:
        log.debug(f"    NASS param discovery error: {e}")
        return []


def download_irrigated_acres(api_key):
    """
    Download irrigated acres by state, Census years 2002-2022.

    Uses NASS get_param_values to discover the exact short_desc for
    irrigated acreage before querying, avoiding hardcoded param mismatches.
    Falls back to known candidate short_desc values if discovery fails.
    """
    CANDIDATES = [
        "AG LAND, IRRIGATED - ACRES",
        "AG LAND, (CROPLAND), IRRIGATED - ACRES",
        "AG LAND, CROPLAND, IRRIGATED - ACRES",
    ]

    all_dfs = []
    log.info("  NASS irrigated acres (Census, per state)...")

    for state in STATES:
        # Try discovery first to get exact short_desc
        discovered = _nass_discover_short_desc(api_key, state, "CENSUS", "IRRIGATED")
        area_descs = [d for d in discovered if "ACRES" in d and "IRRIGATED" in d]
        if not area_descs:
            area_descs = CANDIDATES

        sdf = None
        for sd in area_descs:
            params = {
                "source_desc":    "CENSUS",
                "short_desc":     sd,
                "agg_level_desc": "STATE",
                "year__GE":       "2002",
                "state_alpha":    state,
            }
            state_path = os.path.join(DATA_RAW_NASS, f"nass_irrigated_{state}.csv")
            sdf = nass_get(api_key, params, state_path, f"    {state} ({sd[:30]})")
            if sdf is not None and not sdf.empty:
                break
            log.debug(f"    {state}: short_desc '{sd}' returned no data")

        if sdf is not None and not sdf.empty:
            all_dfs.append(sdf)

    df = pd.concat(all_dfs, ignore_index=True) if all_dfs else None
    if df is None:
        return None

    path = os.path.join(DATA_RAW_NASS, "nass_irrigated_acres_raw.csv")
    df.to_csv(path, index=False)

    value_col  = next((c for c in ["Value","value"] if c in df.columns), df.columns[-1])
    state_col  = next((c for c in ["state_alpha","State Abbr","STATE_ALPHA"]
                       if c in df.columns), None)
    year_col   = next((c for c in ["year","Year","YEAR"] if c in df.columns), None)
    domain_col = next((c for c in ["domain_desc","DOMAIN_DESC"] if c in df.columns), None)

    if state_col and year_col:
        if domain_col and "TOTAL" in df[domain_col].values:
            df_agg = df[df[domain_col] == "TOTAL"].copy()
            log.debug(f"    Pivot: domain==TOTAL → {len(df_agg)} of {len(df)} rows")
        else:
            df_agg = df.copy()
            log.debug(f"    Pivot: no TOTAL domain — using all {len(df_agg)} rows")
        df_agg[value_col] = pd.to_numeric(
            df_agg[value_col].astype(str).str.replace(",", ""), errors="coerce")
        df_agg = df_agg.dropna(subset=[value_col])
        pivot = df_agg.pivot_table(index=year_col, columns=state_col,
                                   values=value_col, aggfunc="mean")
        pivot.index = pivot.index.astype(int)
        pivot = pivot / 1000
        path2 = os.path.join(DATA_RAW_NASS, "nass_irrigated_acres.csv")
        pivot.to_csv(path2)
        log.info(f"    → Pivoted: {pivot.shape[0]} years × {pivot.shape[1]} states → {path2}")
        return pivot
    return df




def download_land_values(api_key):
    """
    Download irrigated cropland value per acre by state, 2002-2024.
    NASS Quick Stats Land Values annual survey.
    Uses short_desc discovery to find exact field name.
    """
    CANDIDATES = [
        "AG LAND - $ / ACRE, IRRIGATED",           # NASS Survey format: attribute after the slash
        "AG LAND, CROPLAND, IRRIGATED - $ / ACRE", # alternate format
        "AG LAND - DOLLARS / ACRE, IRRIGATED",     # dollar-word variant
    ]

    all_dfs = []
    log.info("  NASS land values ($/acre, per state)...")

    for state in STATES:
        discovered = _nass_discover_short_desc(api_key, state, "SURVEY", "IRRIGATED")
        value_descs = [d for d in discovered
                       if ("ACRE" in d.upper()) and ("IRRIGATED" in d)]
        if not value_descs:
            value_descs = CANDIDATES

        sdf = None
        for sd in value_descs:
            params = {
                "source_desc":    "SURVEY",
                "short_desc":     sd,
                "agg_level_desc": "STATE",
                "year__GE":       "2002",
                "state_alpha":    state,
            }
            state_path = os.path.join(DATA_RAW_NASS, f"nass_landval_{state}.csv")
            sdf = nass_get(api_key, params, state_path, f"    {state} ({sd[:30]})")
            if sdf is not None and not sdf.empty:
                break
            log.debug(f"    {state}: short_desc '{sd}' returned no data")

        if sdf is not None and not sdf.empty:
            all_dfs.append(sdf)

    if not all_dfs:
        return None
    df = pd.concat(all_dfs, ignore_index=True)
    path = os.path.join(DATA_RAW_NASS, "nass_land_values.csv")
    df.to_csv(path, index=False)
    log.info(f"    → Combined: {path}")
    return df



# ─── USDA ERS Rural Population ───────────────────────────────────────────────

def download_ers_rural_population():
    """
    Download USDA ERS Rural-Urban Continuum Code data and population estimates.
    ERS URL: https://www.ers.usda.gov/data-products/rural-urban-continuum-codes/
    """
    # URL confirmed April 2026 — source: ers.usda.gov/data-products/rural-urban-continuum-codes
    url = "https://www.ers.usda.gov/media/5767/2023-rural-urban-continuum-codes.xlsx?v=56650"
    log.debug(f"ERS GET {url}")
    t0 = time.monotonic()
    try:
        r = requests.get(url, timeout=30)
        elapsed = time.monotonic() - t0
        log.debug(f"  → HTTP {r.status_code}  {elapsed:.2f}s  "
                  f"{len(r.content):,} bytes")
        r.raise_for_status()
        path = os.path.join(DATA_RAW, "ers_rural_codes.xlsx")
        with open(path, "wb") as f:
            f.write(r.content)
        df = pd.read_excel(path, sheet_name=0)
        ogallala_fips = list(STATE_FIPS.values())
        df["state_fips"] = df["FIPS"].astype(str).str[:2].str.zfill(2)
        df_og = df[df["state_fips"].isin(ogallala_fips)]
        csv_path = os.path.join(DATA_RAW, "ers_rural_ogallala.csv")
        df_og.to_csv(csv_path, index=False)
        log.info(f"  USDA ERS Rural-Urban Codes: OK ({len(df_og):,} counties)")
        log.debug(f"  columns: {list(df.columns)}")
        return df_og
    except requests.exceptions.HTTPError as e:
        log.error(f"ERS HTTP error: {e}  URL: {url}")
        log.debug(traceback.format_exc())
        return None
    except Exception as e:
        log.error(f"ERS download failed: {e}")
        log.debug(traceback.format_exc())
        return None


# ─── EPA SDWIS ────────────────────────────────────────────────────────────────

def download_epa_sdwis():
    """
    Download EPA SDWIS public water system violation counts by state, 2002-2024.

    Two-query approach:
      Query 1: p_violation_status=Y → systems currently in violation
               Extract violation begin dates → bin to years 2002-2024
      Query 2: all CWS → count systems with SNCFlag=Y (significant non-compliance)
               Extract violation begin dates for additional historical coverage

    The ECHO API returns current snapshots; violation begin dates are the best
    available proxy for historical annual counts without a subscription endpoint.
    If all years return 0, the infrastructure domain falls back to published
    USGS/AWWA statistics (~22% of rural water systems with violations).
    """
    url_sys = "https://echodata.epa.gov/echo/sdw_rest_services.get_systems"
    log.info("  EPA SDWIS water system violations (2002-2024)...")
    rows = []

    for state in STATES:
        log.debug(f"    EPA SDWIS: querying {state}")
        year_counts = {}
        try:
            # Query 1: currently in violation — get violation begin dates
            r = requests.get(url_sys, params={
                "p_st": state, "p_sys_type": "CWS",
                "p_violation_status": "Y",
                "responseset": 1000, "output": "JSON",
            }, timeout=60)
            log.debug(f"    {state} violation_status=Y: HTTP {r.status_code}  "
                      f"{len(r.content):,} bytes")
            if r.status_code == 200:
                for sys in r.json().get("Results", {}).get("Systems", []):
                    vb = (sys.get("ViolationBeginDate") or
                          sys.get("violBeginDate") or "")
                    if vb:
                        try:
                            yr = int(str(vb)[:4])
                            if 2002 <= yr <= 2024:
                                year_counts[yr] = year_counts.get(yr, 0) + 1
                        except (ValueError, TypeError):
                            pass

            # Query 2: all CWS — SNC (Significant Non-Compliance) flags
            r2 = requests.get(url_sys, params={
                "p_st": state, "p_sys_type": "CWS",
                "responseset": 1000, "output": "JSON",
            }, timeout=60)
            log.debug(f"    {state} all CWS: HTTP {r2.status_code}  "
                      f"{len(r2.content):,} bytes")
            if r2.status_code == 200:
                for sys in r2.json().get("Results", {}).get("Systems", []):
                    if sys.get("SNCFlag") == "Y":
                        vb = sys.get("ViolationBeginDate", "")
                        if vb:
                            try:
                                yr = int(str(vb)[:4])
                                if 2002 <= yr <= 2024:
                                    year_counts[yr] = max(
                                        year_counts.get(yr, 0), 1)
                            except (ValueError, TypeError):
                                year_counts[2024] = year_counts.get(2024, 0) + 1

        except Exception as e:
            log.error(f"    EPA {state}: {e}")
            log.debug(traceback.format_exc())

        n_yrs = sum(1 for v in year_counts.values() if v > 0)
        log.debug(f"    {state}: {n_yrs} years with violations detected")
        for year in range(2002, 2025):
            rows.append({"state": state, "year": year,
                         "systems_with_violations": year_counts.get(year, 0)})

    if rows:
        df = pd.DataFrame(rows)
        out = os.path.join(DATA_RAW, "epa_sdwis_violations.csv")
        df.to_csv(out, index=False)
        n_nz = (df["systems_with_violations"] > 0).sum()
        log.info(f"    EPA SDWIS: OK — {len(df)} state-years, {n_nz} non-zero")
        if n_nz == 0:
            log.warning("    EPA: All zeros — violation begin dates unavailable. "
                        "Infrastructure domain will use published fallback (22%).")
        return df
    else:
        log.error("EPA SDWIS: no data returned")
        return None


# ─── Main ─────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Download empirical data for the Aquifer Depletion Simulator")
    parser.add_argument("--download-all", action="store_true",
                        help="Download all data sources (USGS + NASS + ERS + EPA). "
                             "This is the default when no source flags are given.")
    parser.add_argument("--usgs-only", action="store_true",
                        help="Download only USGS groundwater data")
    parser.add_argument("--nass-only", action="store_true",
                        help="Download only NASS/USDA data (requires NASS_API_KEY)")
    parser.add_argument("--domain", choices=["hydrological","agricultural","land_value",
                                              "depopulation","infrastructure","all"],
                        default="all")
    parser.add_argument("--usgs-key",
                        default=os.environ.get("USGS_API_KEY") or
                                os.environ.get("USGS_WATER_API_KEY"),
                        help="USGS API key (or set USGS_API_KEY env var). "
                             "Register free at: https://api.waterdata.usgs.gov/signup/")
    parser.add_argument("--nass-key", default=os.environ.get("NASS_API_KEY"),
                        help="NASS API key (or set NASS_API_KEY env var)")
    parser.add_argument("--log-level", default="INFO",
                        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
                        help="Console log level (default INFO; "
                             "use DEBUG for full HTTP detail)")
    args = parser.parse_args()

    # --download-all is the explicit default; --usgs-only and --nass-only
    # are subsets. Mutually exclusive with each other.
    if args.usgs_only and args.nass_only:
        parser.error("--usgs-only and --nass-only are mutually exclusive. "
                     "Use --download-all (or no flags) to download everything.")

    # With no source flag, default to downloading everything
    download_usgs = args.download_all or args.usgs_only or \
                    (not args.usgs_only and not args.nass_only)
    download_nass = args.download_all or args.nass_only or \
                    (not args.usgs_only and not args.nass_only)

    log_path = _setup_logging(args.log_level, DATA_RAW)

    log.info("=" * 65)
    log.info("  Aquifer Depletion Simulator — Data Download")
    log.info(f"  Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    log.info(f"  Output:  {DATA_RAW}")
    log.info(f"  Log:     {log_path}")
    log.info("=" * 65)

    results = {}

    if download_usgs:
        results["usgs"] = download_all_usgs(api_key=args.usgs_key)

    if download_nass:
        if not args.nass_key:
            log.warning("\nNASS API key not found.")
            log.info("  Get a free key at: https://quickstats.nass.usda.gov/api")
            log.info("  Then set:  export NASS_API_KEY=your_key_here")
            log.info("  Or pass:   python download_data.py --nass-key your_key_here")
        else:
            log.info("\nDownloading USDA NASS data...")
            results["irrigated_acres"] = download_irrigated_acres(args.nass_key)
            results["land_values"]     = download_land_values(args.nass_key)

        log.info("\nDownloading USDA ERS rural population data...")
        results["rural_pop"] = download_ers_rural_population()

        log.info("\nDownloading EPA SDWIS violation data...")
        results["epa_sdwis"] = download_epa_sdwis()

    # Summary
    log.info("\n" + "=" * 65)
    log.info("  DOWNLOAD SUMMARY")
    log.info("=" * 65)
    any_failed = False
    for name, result in results.items():
        try:
            n = len(result) if result is not None else 0
            status = f"OK ({n:,} rows)" if n > 0 else "FAILED or empty"
            if n == 0:
                any_failed = True
        except Exception:
            status = "FAILED or empty"
            any_failed = True
        log.info(f"  {name:<25}: {status}")

    log.info(f"  Completed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    log.info("\nDomain modules will now use downloaded data files.")
    log.info("Run:  python -m aquifer_sim  to recompute with real data.")
    if any_failed:
        log.info(f"\nFor full debug detail: {os.path.join(DATA_RAW, 'download_data.log')}")
        log.info("Or re-run with: python download_data.py --log-level DEBUG")
    log.info("=" * 65)


if __name__ == "__main__":
    main()
