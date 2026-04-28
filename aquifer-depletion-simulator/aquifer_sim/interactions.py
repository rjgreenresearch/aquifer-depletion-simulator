"""
interactions.py -- Cross-domain correlation and Granger causality.
"""
import os, warnings
warnings.filterwarnings("ignore")
import pandas as pd
import numpy as np
from scipy import stats
from statsmodels.tsa.stattools import grangercausalitytests, adfuller, kpss

DOMAIN_SHORT = {
    "d1_Hydrological": "Hydrological",
    "d2_Agricultural": "Agricultural",
    "d3_Land Value C": "Land Value",
    "d4_Rural Depopu": "Depopulation",
    "d5_Infrastructu": "Infrastructure",
    "d6_Ecological C": "Ecological",
}

THEORETICAL_LINKS = [
    ("d1_Hydrological", "d2_Agricultural"),
    ("d1_Hydrological", "d6_Ecological C"),
    ("d2_Agricultural", "d3_Land Value C"),
    ("d2_Agricultural", "d4_Rural Depopu"),
    ("d3_Land Value C", "d4_Rural Depopu"),
    ("d4_Rural Depopu", "d5_Infrastructu"),
    ("d6_Ecological C", "d2_Agricultural"),
]


def _dcols(df):
    return [c for c in df.columns if c.startswith("d") and "CDI" not in c]


def run_interaction_analysis(cdi_path="data/processed/compound_depletion_index.csv",
                              output_dir="data/processed/", max_lag=4):
    os.makedirs(output_dir, exist_ok=True)
    df = pd.read_csv(cdi_path, index_col=0)
    df.index = df.index.astype(int)
    domain_cols = _dcols(df)

    print("  Running unit root tests...")
    stat_results = {}
    for col in domain_cols:
        s = df[col].dropna()
        adf_p  = adfuller(s, autolag='AIC')[1]
        kpss_p = kpss(s, regression='c', nlags='auto')[1]
        stat = "NON-STATIONARY" if adf_p>0.10 and kpss_p<0.05 else \
               "STATIONARY" if adf_p<0.10 and kpss_p>0.05 else "MIXED"
        stat_results[col] = stat

    non_stat = [c for c,v in stat_results.items() if v=="NON-STATIONARY"]

    print("  Running Granger causality tests...")
    results = []
    for cause in domain_cols:
        for effect in domain_cols:
            if cause == effect: continue
            c_ns = cause in non_stat; e_ns = effect in non_stat
            pair = df[[effect, cause]].dropna()
            if c_ns or e_ns:
                pair = pair.diff().dropna()
            if len(pair) < 15: continue
            try:
                gc = grangercausalitytests(pair, maxlag=max_lag, verbose=False)
                best_p   = min(gc[l][0]['ssr_ftest'][1] for l in range(1,max_lag+1))
                best_lag = min(range(1,max_lag+1), key=lambda l: gc[l][0]['ssr_ftest'][1])
                best_f   = gc[best_lag][0]['ssr_ftest'][0]
                results.append({
                    'cause': DOMAIN_SHORT.get(cause, cause),
                    'effect': DOMAIN_SHORT.get(effect, effect),
                    'spec': 'Δ' if (c_ns or e_ns) else 'L',
                    'F': round(best_f,3), 'p': round(best_p,4), 'lag': best_lag,
                    'sig5': best_p<0.05, 'sig10': best_p<0.10,
                })
            except: pass

    df_res = pd.DataFrame(results)
    df_res.to_csv(os.path.join(output_dir, "granger_aquifer.csv"), index=False)

    print("\n  GRANGER RESULTS (p < 0.10):")
    sig = df_res[df_res['sig10']].sort_values('p')
    for _, r in sig.iterrows():
        s = '***' if r['p']<0.01 else '**' if r['p']<0.05 else '*'
        print(f"    {r['cause']:<15} → {r['effect']:<15} F={r['F']:.3f}  p={r['p']:.4f}  {s}")
    print(f"\n  Confirmed at p<0.05: {len(df_res[df_res['sig5']])}/30")
    print(f"  Confirmed at p<0.10: {len(sig)}/30")
    return df_res
