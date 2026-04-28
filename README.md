# Aquifer Depletion Simulator

**Compound Resource Depletion Analysis of the Ogallala (High Plains) Aquifer System**

[![License: Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](https://www.apache.org/licenses/LICENSE-2.0)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-green.svg)](https://www.python.org/downloads/)
[![Domains: 6](https://img.shields.io/badge/domains-6-orange.svg)]()
[![Scenarios: 4](https://img.shields.io/badge/scenarios-4-brightgreen.svg)]()

The Aquifer Depletion Simulator applies the Mutual Threshold Saturation (MTS) framework to the Ogallala (High Plains) Aquifer, measuring compound vulnerability across six interacting domains — hydrological, agricultural, economic, demographic, infrastructural, and ecological — and computing a Compound Depletion Index (CDI) calibrated to the physical permanence of the loss.

**Author:** Robert J. Green · [robert@rjgreenresearch.org](mailto:robert@rjgreenresearch.org) · [ORCID: 0009-0002-9097-1021](https://orcid.org/0009-0002-9097-1021) · [www.rjgreenresearch.org](https://www.rjgreenresearch.org)

---

## Quick Start

```bash
git clone https://github.com/rjgreenresearch/aquifer-depletion-simulator.git
cd aquifer-depletion-simulator
pip install -r requirements.txt

# Run with embedded published statistics (no API keys needed)
python -m aquifer_sim

# Download real USGS + USDA data first (recommended — see API Setup below)
python download_data.py --download-all
python -m aquifer_sim   # now uses downloaded data
```

---

## API Setup

The simulator runs out of the box using embedded published statistics from USGS Circular 1487 (McGuire, 2023) and USDA Census of Agriculture tables. To download real-time empirical data, two API keys are required. Both are free.

---

### 1. USGS Water Data API

**What it provides:** Well-level groundwater measurements from ~9,000 monitoring stations across the eight Ogallala states, updated continuously. This is the primary data source for the Hydrological Depletion domain.

**API endpoint:** `https://api.waterdata.usgs.gov`

**Key required?** Optional, but strongly recommended. Without a key, requests are rate-limited to a low per-window quota. With a key, the limit is 1,000 requests per window — sufficient for all eight states.

#### Step 1 — Register

Go to: **https://api.waterdata.usgs.gov/signup/**

Fill in your name, email, and intended use. You will receive your API key by email within minutes.

#### Step 2 — Set the environment variable

```bash
# macOS / Linux
export USGS_API_KEY=your_key_here

# Windows Command Prompt
set USGS_API_KEY=your_key_here

# Windows PowerShell
$env:USGS_API_KEY = "your_key_here"
```

To persist across sessions, add to your shell profile (`~/.bashrc`, `~/.zshrc`) or Windows user environment variables.

#### Step 3 — Verify

```bash
python -c "import os; print('Key set:', bool(os.environ.get('USGS_API_KEY')))"
```

#### How the key is used

The simulator passes the key in both of the two supported methods simultaneously:

| Method | Detail |
|--------|--------|
| Query parameter | `?api_key=YOUR_KEY` appended to every request URL |
| Request header | `X-Api-Key: YOUR_KEY` sent as an HTTP header |

Using both ensures compatibility with any future API changes. The USGS documentation confirms either method gives you the same rate limit uplift.

#### Rate limit monitoring

Every API response includes headers showing your current rate limit status:

```
X-RateLimit-Limit:     1000
X-RateLimit-Remaining: 987
```

The simulator prints these values during download so you can monitor usage.

#### Migration note

The legacy USGS WaterServices API at `waterservices.usgs.gov` is **still operational** as of April 2026 but is scheduled for decommission in Q1 2027. Intentional service degradation may begin no earlier than August 2026. The simulator uses only the new `api.waterdata.usgs.gov` endpoint. If you have existing code using `readNWIS()` (R) or the `nwis` module (Python dataretrieval), you will need to migrate before Q1 2027. See [USGS Water Data APIs](https://www.usgs.gov/tools/usgs-water-data-apis) for the full migration guide.

---

### 2. USDA NASS Quick Stats API

**What it provides:** Irrigated acreage and cropland land values from the USDA Census of Agriculture (quinquennial) and annual land value surveys. Used in the Agricultural Output and Land Value Capitalisation domains.

**API endpoint:** `https://quickstats.nass.usda.gov/api/api_GET/`

**Key required?** Yes — mandatory for all requests.

#### Step 1 — Register

Go to: **https://quickstats.nass.usda.gov/api**

Click "Register" and provide your contact information. Keys are issued immediately.

#### Step 2 — Set the environment variable

```bash
# macOS / Linux
export NASS_API_KEY=your_key_here

# Windows Command Prompt
set NASS_API_KEY=your_key_here

# Windows PowerShell
$env:NASS_API_KEY = "your_key_here"
```

#### Step 3 — Verify

```bash
python -c "import os; print('Key set:', bool(os.environ.get('NASS_API_KEY')))"
```

---

### Downloading All Data

With both keys set, run the full download:

```bash
# Explicit full download (recommended — intent is clear)
python download_data.py --download-all

# Equivalent shorthand (same behaviour, no flag needed)
python download_data.py
```

Or pass keys directly without environment variables:

```bash
python download_data.py --download-all \
  --usgs-key YOUR_USGS_KEY \
  --nass-key YOUR_NASS_KEY
```

Download individual sources:

```bash
# USGS groundwater levels only (no NASS key needed)
python download_data.py --usgs-only

# NASS/USDA agricultural data only (no USGS key needed)
python download_data.py --nass-only
```

Expected output on success:

```
USGS API key: ****abcd (from USGS_API_KEY env var)

Downloading USGS groundwater data...
  CO...  Rate limit: 992/1000 remaining  OK (247 annual observations)
  KS...  Rate limit: 984/1000 remaining  OK (312 annual observations)
  NE...  Rate limit: 976/1000 remaining  OK (298 annual observations)
  ...

Downloading USDA NASS data...
  NASS irrigated acres...  OK (40 rows) → nass_irrigated_acres_raw.csv
    → Pivoted to: nass_irrigated_acres.csv
  NASS irrigated land values ($/acre)...  OK (320 rows) → nass_land_values.csv

Downloading USDA ERS rural population data...
  USDA ERS Rural-Urban Codes...  OK (1,234 counties)
  
Downloading EPA SDWIS violation data...
  EPA SDWIS water system violations...  OK → epa_sdwis_violations.csv
```

After a successful download, re-run the simulator. Domain modules automatically detect the downloaded CSVs and use them in preference to the embedded statistics:

```bash
python -m aquifer_sim
```

The `data_source` column in each output CSV confirms which data path was used:
- `USGS_NWIS_API` — downloaded from api.waterdata.usgs.gov ✓
- `NASS_API` — downloaded from quickstats.nass.usda.gov ✓
- `USGS_monitoring_reports` — embedded USGS Circular 1487 tables (fallback)

---

## Why This Tool Exists

The Ogallala Aquifer is being depleted at rates 15 to 53 times faster than natural recharge in its most water-stressed states. In western Kansas and the Texas Panhandle, saturated thickness has declined by more than 40-52 per cent since pre-development. Standard economic analysis discounts this loss to near-zero present value using market discount rates calibrated to reversible financial assets — a category error when the resource is physically irreplaceable.

This simulator does two things that standard analysis does not. First, it measures depletion as a compound phenomenon across six interacting domains. Second, it implements an intergenerational irreversibility cost framework: the effective discount rate for aquifer depletion is modified by φ = 1 − (recharge/withdrawal), reducing a 7% market rate to 0.13–1.75% depending on state. Under these rates, all proposed conservation investments pass cost-benefit analysis by a wide margin.

---

## How This Tool Supports the Research

The simulator is the primary computational instrument for Paper 8 of the MTS research programme: *"Below the Threshold: Aquifer Depletion, Compound Agricultural Cascades, and the Econometrics of Irreversible Resource Loss"* (target: *Ecological Economics*).

---

## Key Findings (2026 calibration)

| Metric | Value |
|--------|-------|
| CDI (2026) | 0.068 — early-stage compound cascade fragility |
| CDI (2002) | 0.016 — baseline |
| Increase 2002–2026 | +321% |
| Ecological Collapse domain | 0.667 — 55% stream baseflow loss |
| Infrastructure domain | 0.481 — 22% of rural water systems with violations |
| Baseline continuation peak (2038) | 0.229 |
| Compound collapse peak | 0.458 |
| Compound intervention | 0.068 (stable) |
| Kansas effective discount rate | 0.19% (W:R = 36:1, φ = 0.972) |
| Texas effective discount rate | 0.13% (W:R = 53:1, φ = 0.981) |

---

## Data Sources

| Domain | Source | URL | API Key |
|--------|--------|-----|---------|
| Hydrological | USGS High Plains Monitoring Study | api.waterdata.usgs.gov | Free — see API Setup above |
| Agricultural | USDA Census of Agriculture 2022 | quickstats.nass.usda.gov | Free — see API Setup above |
| Land Value | USDA NASS Land Values Survey | quickstats.nass.usda.gov | Free — see API Setup above |
| Depopulation | USDA ERS Rural Atlas | ers.usda.gov | None required |
| Infrastructure | EPA SDWIS | echodata.epa.gov | None required |
| Ecological | USGS StreamStats + USFWS | usgs.gov | None required |

**Calibration references (used when API data unavailable):**
- USGS Circular 1487 (McGuire, 2023) — High Plains water-level monitoring statistics
- USDA Census of Agriculture 2002–2022 tables — irrigated acreage
- USDA NASS Land Values 2024 summary — cropland $/acre

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│               Aquifer Depletion Simulator Pipeline              │
│                                                                 │
│  ┌──────────────────┐   ┌─────────────────────────────────┐   │
│  │  download_data.py│   │         Domain Modules           │   │
│  │                  │   │                                  │   │
│  │  USGS API ───────┼──▶│  D1: Hydrological                │   │
│  │  (api_key req'd) │   │  D2: Agricultural                │   │
│  │                  │   │  D3: Land Value                  │   │
│  │  NASS API ───────┼──▶│  D4: Depopulation                │   │
│  │  (api_key req'd) │   │  D5: Infrastructure              │   │
│  │                  │   │  D6: Ecological                  │   │
│  │  EPA/ERS ────────┼──▶│  (no key required)               │   │
│  └──────────────────┘   └──────────────┬────────────────────┘  │
│                                        │                        │
│                          ┌─────────────▼──────────────────┐   │
│                          │    Compound Depletion Index     │   │
│                          │    CDI = ∏(1 + Dₖ × wₖ)        │   │
│                          │    φ = 1 − (recharge/withdraw)  │   │
│                          └──────┬──────────────┬───────────┘   │
│                                 │              │                │
│                     ┌───────────▼──┐  ┌────────▼────────────┐ │
│                     │  Interactions│  │  Scenario Engine    │ │
│                     │  Granger 30  │  │  4 × 25-yr paths    │ │
│                     │  domain pairs│  │  + visualisation    │ │
│                     └──────────────┘  └─────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
```

### Module Reference

| Module | Lines | Purpose |
|--------|-------|---------|
| **Data Acquisition** | | |
| `download_data.py` | 451 | Fetches all domain data from USGS, NASS, EPA, ERS APIs |
| `aquifer_sim/usgs_loader.py` | 267 | USGS OGC API client with key support; published statistics fallback |
| **Domain Modules** | | |
| `aquifer_sim/domains/hydrological.py` | 211 | Saturated thickness, W:R ratio, cumulative decline |
| `aquifer_sim/domains/agricultural.py` | 85 | Irrigated acreage, pumping cost escalation |
| `aquifer_sim/domains/land_value.py` | 82 | Water-stress discount in land markets |
| `aquifer_sim/domains/depopulation.py` | 65 | Rural population loss trajectory |
| `aquifer_sim/domains/infrastructure.py` | 59 | EPA water system violation rates |
| `aquifer_sim/domains/ecological.py` | 71 | Baseflow loss, indicator species at risk |
| **Index & Analysis** | | |
| `aquifer_sim/compound_index.py` | 104 | CDI computation, normalisation, summary |
| `aquifer_sim/scenarios.py` | 174 | Four 25-year parameterised scenarios |
| `aquifer_sim/interactions.py` | 88 | Unit root tests, simulation-based Granger causality |
| `aquifer_sim/visualisation.py` | 206 | Three publication-ready figures (PDF + PNG, 300 dpi) |
| `aquifer_sim/__main__.py` | 62 | CLI entry point |

---

## Irreversibility Factor by State

| State | Recharge (in/yr) | Withdrawal (in/yr) | W:R Ratio | φ | r_eff at 7% |
|-------|-----------------|-------------------|-----------|---|-------------|
| Kansas | 0.5 | 18.0 | 36.0 | 0.972 | 0.19% |
| Texas | 0.3 | 16.0 | 53.3 | 0.981 | 0.13% |
| New Mexico | 0.4 | 10.0 | 25.0 | 0.960 | 0.28% |
| Oklahoma | 0.8 | 12.0 | 15.0 | 0.933 | 0.47% |
| Colorado | 1.2 | 8.0 | 6.7 | 0.850 | 1.05% |
| South Dakota | 1.0 | 5.0 | 5.0 | 0.800 | 1.40% |
| Wyoming | 2.0 | 6.0 | 3.0 | 0.667 | 2.33% |
| Nebraska | 3.5 | 14.0 | 4.0 | 0.750 | 1.75% |

φ = 1 − (recharge/withdrawal). r_eff = r_market × (1 − φ).

---

## Known Limitations

| Limitation | Detail | Mitigation |
|-----------|--------|-----------|
| USGS API rate limits without key | Low per-window request quota | Register free key at api.waterdata.usgs.gov/signup/ |
| Legacy WaterServices deprecation | waterservices.usgs.gov decommissions Q1 2027 | Simulator uses only new api.waterdata.usgs.gov endpoint |
| NASS Census is quinquennial | Agricultural data at 5-year intervals only | Annual NASS survey data available via API for land values |
| Short domain time series (n=25) | Limits Granger test power | Conservative Bonferroni correction applied throughout |
| Aggregate CDI masks spatial variation | Southern-state CDI ≈ 2× aggregate | State-level scores in companion paper; spatial model planned |

---

## Citation

```bibtex
@software{green_aquifer_2026,
  author  = {Green, Robert J.},
  title   = {{Aquifer Depletion Simulator}: MTS Pillar 5 — Compound Resource Depletion Analysis},
  version = {0.1.0},
  year    = {2026},
  url     = {https://github.com/rjgreenresearch/aquifer-depletion-simulator},
  license = {Apache-2.0}
}
```

---

## License

Apache 2.0. See [LICENSE](LICENSE) for full terms.
