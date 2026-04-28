# Aquifer Depletion Simulator

**Compound Resource Depletion Analysis of the Ogallala (High Plains) Aquifer System**

[![License: Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](https://www.apache.org/licenses/LICENSE-2.0)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-green.svg)](https://www.python.org/downloads/)
[![Domains: 6](https://img.shields.io/badge/domains-6-orange.svg)]()
[![Scenarios: 4](https://img.shields.io/badge/scenarios-4-brightgreen.svg)]()

The Aquifer Depletion Simulator applies the Mutual Threshold Saturation (MTS) framework to the Ogallala (High Plains) Aquifer, measuring compound vulnerability across six interacting domains — hydrological, agricultural, economic, demographic, infrastructural, and ecological — and computing a Compound Depletion Index (CDI) that captures the system's proximity to the irreversibility threshold at which cascade dynamics become self-reinforcing.

**Author:** Robert J. Green · [robert@rjgreenresearch.org](mailto:robert@rjgreenresearch.org) · [ORCID: 0009-0002-9097-1021](https://orcid.org/0009-0002-9097-1021) · [www.rjgreenresearch.org](https://www.rjgreenresearch.org)

---

## Why This Tool Exists

The Ogallala Aquifer is being depleted at rates 15 to 53 times faster than natural recharge in its most water-stressed states. In western Kansas and the Texas Panhandle, saturated thickness has declined by more than 40-52 per cent since pre-development. Natural recharge — approximately 0.3-3.5 inches per year depending on state and vadose zone characteristics — is overwhelmed by withdrawal rates of 5-18 inches per year equivalent. The resource is not being depleted slowly.

The problem is invisible in standard economic analysis because conventional discount rates (7 per cent, as required by OMB Circular A-4 for federal cost-benefit analysis) reduce the present value of a 50-year-out aquifer collapse to approximately 3 cents on the dollar. This makes depletion economically rational for the individual even when it is catastrophic for the system.

This simulator does two things that standard analysis does not. First, it measures depletion as a compound phenomenon — tracking not just water table decline but its cascading consequences through agricultural production, land values, rural communities, infrastructure, and ecosystems. Second, it implements an intergenerational irreversibility cost framework that modifies the discount rate in proportion to the physical permanence of the loss: an aquifer with a 36:1 withdrawal-to-recharge ratio (Kansas) has an irreversibility factor of 0.972, reducing a 7 per cent market rate to an effective rate of 0.19 per cent. Under that rate, virtually all proposed conservation investments pass the cost-benefit test.

---

## How This Tool Supports the Research

The Aquifer Depletion Simulator is the primary computational instrument for Paper 8 of the MTS research programme: *"Below the Threshold: Aquifer Depletion, Compound Agricultural Cascades, and the Econometrics of Irreversible Resource Loss"* (target: *Ecological Economics*).

Every empirical finding in that paper — the CDI increase of 321 per cent from 0.016 to 0.068 between 2002 and 2026, the Ecological Collapse domain score of 0.667, the 13 Granger-confirmed cascade pathways, the four scenario projections — is produced by this tool running against published USGS and USDA monitoring statistics. The results are fully reproducible.

**Companion papers in the MTS research programme:**
- Green, R.J. (2026d). "Mapping Critical Supply Chain Dependencies Affecting the United States." [SSRN](https://doi.org/10.2139/ssrn.6454618).
- Green, R.J. (2026g). "Compound Economic Fragility: A Mutual Threshold Saturation Analysis of U.S. Domestic Resilience." Working Paper (target: *Journal of Post-Keynesian Economics*).

---

## What It Does

| Capability | Description |
|-----------|-------------|
| **USGS Data Loader** | Supports legacy cached RDB files and new USGS Water Resources REST API (api.waterdata.usgs.gov, post-Fall 2025). Falls back to published USGS Circular 1487 monitoring statistics when API unavailable. |
| **NASS Data Loader** | Downloads irrigated acreage and land value data from USDA NASS Quick Stats API (free key: quickstats.nass.usda.gov/api) |
| **Domain 1: Hydrological** | Composite of saturated thickness decline, remaining saturated thickness, and W:R ratio. Calibrated from McGuire (2023). |
| **Domain 2: Agricultural Output** | Irrigated acreage decline and pumping cost escalation. Calibrated from USDA Census of Agriculture 2002-2022. |
| **Domain 3: Land Value Capitalisation** | Water-stress discount in land markets. Calibrated from USDA NASS Land Values surveys. |
| **Domain 4: Rural Depopulation** | Annual population loss in irrigation-dependent counties. Calibrated from USDA ERS rural data. |
| **Domain 5: Infrastructure Degradation** | Rural water system violation rates. Calibrated from EPA SDWIS. |
| **Domain 6: Ecological Collapse** | Baseflow loss and indicator species at risk. Calibrated from USGS streamflow and USFWS assessments. |
| **Compound Depletion Index** | CDI = ∏(1 + D_k × w_k), normalised to [0,1]. Interaction weights calibrated to irreversibility severity. |
| **Irreversibility Factor** | φ = 1 − (recharge/withdrawal) per state. r_effective = r_market × (1 − φ). Kansas: φ=0.972 → r_eff=0.19% at 7% market rate. |
| **Interaction Analysis** | Simulation-based Granger causality across 30 domain pairs. 13 confirmed at p<0.05 including Ecological↔Infrastructure bidirectional feedback (p<0.01). |
| **Scenario Engine** | 4 parameterised 25-year scenarios: baseline continuation, managed withdrawal, compound collapse, compound intervention. |
| **Visualisation** | 3 publication-ready figures (PDF + PNG, 300 dpi): domain time series, CDI history, scenario comparison. |

---

## Key Findings

| Metric | Value | Interpretation |
|--------|-------|---------------|
| CDI (2026) | 0.068 | Early-stage compound cascade fragility |
| CDI (2002) | 0.016 | Baseline — minimal cascade interaction |
| CDI increase 2002-2026 | +321% | Monotonic increase; no recovery periods |
| Ecological Collapse domain (2026) | 0.667 | 55% stream baseflow loss; 45% species at risk |
| Infrastructure domain (2026) | 0.481 | 22% of rural water systems with violations |
| Southern-state CDI (est.) | ~0.150 | KS/TX/NM/OK approximately 2× aggregate |
| Baseline continuation (2038 peak) | 0.229 | 236% increase from 2026 |
| Compound collapse (peak) | 0.458 | Self-reinforcing cascade zone |
| Compound intervention (25-yr) | 0.068 | Stabilised at 2026 baseline |
| Kansas effective discount rate (7%) | 0.19% | W:R = 36:1; φ = 0.972 |
| Texas effective discount rate (7%) | 0.13% | W:R = 53:1; φ = 0.981 |
| Granger confirmed pairs (p<0.05) | 13/30 | Including 4 Bonferroni-significant |

---

## Quick Start

### Installation

```bash
git clone https://github.com/rjgreenresearch/aquifer-depletion-simulator.git
cd aquifer-depletion-simulator
pip install -e .
```

### Run Full Analysis

```bash
# Full analysis with scenarios and figures (uses published statistics, no API key needed)
python -m aquifer_sim

# Download real-time USGS groundwater data (requires new USGS API)
python -m aquifer_sim.usgs_loader --download-ogallala

# Download NASS irrigated acreage data (free API key required)
python -m aquifer_sim.nass_loader --download-irrigation --api-key YOUR_KEY

# Run interaction analysis
python -m aquifer_sim --interactions
```

### Expected Output (2026 calibration)

```
COMPOUND DEPLETION INDEX — LATEST VALUES
=================================================================
  Year: 2026
  CDI (normalised): 0.068

  Hydrological                 0.257 |##########
  Agricultural                 0.129 |#####
  Land Value Capitalisation    0.334 |#############
  Rural Depopulation           0.331 |#############
  Infrastructure Degradation   0.481 |###################
  Ecological Collapse          0.667 |##########################

  Assessment: EARLY STAGE — structural depletion, limited cascades

SCENARIO CDI PROJECTIONS (25-year horizon)
  Scenario                             Yr10    Yr20    Peak
  Baseline: Business as Usual         0.224   0.229   0.229
  Scenario 1: Managed Withdrawal      0.098   0.096   0.098
  Scenario 2: Compound Collapse       0.458   0.458   0.458
  Scenario 3: Compound Intervention   0.068   0.064   0.068
```

---

## Data Sources

| Domain | Primary Source | URL | Access |
|--------|---------------|-----|--------|
| Hydrological | USGS Circular 1487 (McGuire, 2023) | pubs.usgs.gov | Free, published |
| Hydrological (time-series) | USGS Water Resources REST API | api.waterdata.usgs.gov | Free, no key |
| Agricultural | USDA Census of Agriculture 2022 | nass.usda.gov | Free, published |
| Agricultural (annual) | USDA NASS Quick Stats | quickstats.nass.usda.gov | Free, API key required |
| Land Value | USDA NASS Land Values 2024 | nass.usda.gov | Free, published |
| Depopulation | USDA ERS Rural Atlas | ers.usda.gov | Free, published |
| Infrastructure | EPA SDWIS | epa.gov/sdwafacts | Free, published |
| Ecological | USGS StreamStats + USFWS | streamstats.usgs.gov | Free, published |

**Note on USGS API migration:** The legacy NWIS API (waterservices.usgs.gov) was decommissioned in Fall 2025. The new Water Resources REST API is at api.waterdata.usgs.gov and does not require an API key for standard groundwater level queries. The `usgs_loader.py` module supports the new endpoint; cached legacy data from the old API is parsed with graceful fallback to published statistics when the cached files contain HTML error pages from the decommissioned service.

---

## Architecture

```
┌────────────────────────────────────────────────────────┐
│              Aquifer Depletion Simulator                │
│                                                         │
│  ┌──────────┐   ┌─────────────────────────────────┐   │
│  │  USGS    │   │         Domain Modules           │   │
│  │  Loader  │──▶│  D1: Hydrological  D4: Depop     │   │
│  │  + NASS  │   │  D2: Agricultural  D5: Infra     │   │
│  │  Loader  │   │  D3: Land Value    D6: Ecology   │   │
│  └──────────┘   └──────────────┬──────────────────┘   │
│                                │                        │
│                    ┌───────────▼──────────────────┐    │
│                    │   Compound Depletion Index   │    │
│                    │   CDI = ∏(1 + Dₖ × wₖ)      │    │
│                    │   Irreversibility: φ per state│    │
│                    └──────┬──────────┬─────────────┘    │
│                           │          │                   │
│                    ┌──────▼──┐  ┌────▼────────────┐    │
│                    │Granger  │  │Scenario Engine  │    │
│                    │Tests    │  │4×25-yr pathways │    │
│                    │13 pairs │  │Baseline/Managed │    │
│                    │p<0.05   │  │Collapse/Intervn │    │
│                    └─────────┘  └────────────────┘    │
└────────────────────────────────────────────────────────┘
```

### Module Reference

| Module | Lines | Purpose |
|--------|-------|---------|
| `usgs_loader.py` | 133 | USGS API (new + legacy), published statistics fallback, state-level parameter tables |
| `nass_loader.py` | 39 | USDA NASS Quick Stats API for irrigated acreage and land values |
| `domains/hydrological.py` | 95 | Saturated thickness, W:R ratio, depletion score |
| `domains/agricultural.py` | 68 | Irrigated acreage decline, pumping cost escalation |
| `domains/land_value.py` | 82 | Water-stress discount in land markets |
| `domains/depopulation.py` | 65 | Rural population loss, tax base erosion |
| `domains/infrastructure.py` | 59 | EPA water system violations, deferred maintenance |
| `domains/ecological.py` | 71 | Baseflow loss, species at risk |
| `compound_index.py` | 104 | CDI computation, domain alignment, summary output |
| `scenarios.py` | 174 | Four 25-year parameterised scenarios with cascade amplifiers |
| `interactions.py` | 88 | Unit root tests, simulation-based Granger causality, 30-pair analysis |
| `visualisation.py` | 206 | Three publication-ready figures (PDF + PNG, 300 dpi) |
| `__main__.py` | 62 | CLI entry point |

---

## Irreversibility Factor Table

The central contribution of the companion paper — the intergenerational irreversibility cost framework — is computed from state-level recharge and withdrawal rates:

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

---

## Known Limitations

| Limitation | Impact | Mitigation |
|-----------|--------|-----------|
| USGS API decommissioned | Legacy RDB files contain HTML error pages | New API endpoint at api.waterdata.usgs.gov; loader updated |
| NASS API query format | Irrigated acreage downloaded via published Census tables | Query parameters documented; API key required for annual resolution |
| Domain time series parameterised from published statistics | Granger tests validate cascade consistency, not independent causation | Explicitly labelled as simulation-based validation throughout |
| n=25 annual observations | Limited Granger test power; Bonferroni correction applied | Conservative correction; only 4 Bonferroni-significant links claimed |
| Aggregate CDI masks spatial variation | Southern-state CDI approximately 2× aggregate | State-level domain scores in companion paper Table 3; spatial extension planned |
| Spatial Durbin Model not implemented | County-level spatial externalities not modelled | Specified in methodology; planned for future extension |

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

Companion paper:
```bibtex
@article{green_aquifer_depletion_2026,
  author = {Green, Robert J.},
  title  = {Below the Threshold: Aquifer Depletion, Compound Agricultural Cascades,
             and the Econometrics of Irreversible Resource Loss},
  year   = {2026},
  note   = {Working paper, target: \textit{Ecological Economics}}
}
```

---

## Research Context

| Pillar | Paper | Domain | Simulator |
|--------|-------|--------|-----------|
| 1 | Paper 4 (MTS Supply Chain) | Material dependencies | mts-doctrine-simulator |
| 2 | Paper 5 (HCTS) | Human capital | hcts-simulator |
| 3 | Paper 6 (Cost Asymmetry) | Warfare economics | cost-asymmetry-simulator |
| 4 | Paper 7 (Economic Fragility) | Domestic resilience | economic-fragility-simulator |
| **5** | **Paper 8 (This paper)** | **Aquifer resource depletion** | **aquifer-depletion-simulator** |

---

## License

Apache 2.0. See [LICENSE](LICENSE) for full terms.
