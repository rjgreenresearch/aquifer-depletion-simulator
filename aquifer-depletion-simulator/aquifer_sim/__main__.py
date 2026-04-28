"""
Main entry point: python -m aquifer_sim
"""
import os, sys, argparse
from .compound_index import compute_all_domains, compute_cdi, print_summary, DOMAIN_MODULES, DOMAIN_NAMES
from .scenarios import run_all_scenarios, print_scenario_summary, SCENARIO_PARAMS

def main():
    parser = argparse.ArgumentParser(description="Aquifer Depletion Simulator")
    parser.add_argument("--data-dir",    default="data/raw")
    parser.add_argument("--output",      default="data/processed")
    parser.add_argument("--scenarios-dir", default="data/scenarios")
    parser.add_argument("--figures-dir", default="figures")
    parser.add_argument("--start",       default=2000, type=int)
    parser.add_argument("--no-scenarios",action="store_true")
    parser.add_argument("--no-figures",  action="store_true")
    args = parser.parse_args()

    os.makedirs(args.output, exist_ok=True)
    os.makedirs(args.scenarios_dir, exist_ok=True)

    print("=" * 65)
    print("  AQUIFER DEPLETION SIMULATOR — MTS Pillar 5")
    print("=" * 65)
    print("\nComputing domain fragility indices...")
    domain_results = compute_all_domains(args.data_dir)

    for num, df in domain_results.items():
        name = DOMAIN_NAMES[num].lower().replace(" ", "_")
        df.to_csv(os.path.join(args.output, f"domain_{num}_{name}.csv"))

    print("\nComputing Compound Depletion Index...")
    combined = compute_cdi(domain_results, start_year=args.start)
    cdi_path = os.path.join(args.output, "compound_depletion_index.csv")
    combined.to_csv(cdi_path)

    print_summary(combined)

    baseline_scores = {}
    latest = combined.iloc[-1]
    for num in range(1, 7):
        col = next((c for c in combined.columns if c.startswith(f"d{num}_")), None)
        if col:
            baseline_scores[num] = float(latest[col])
    baseline_cdi = float(latest["CDI_normalised"])

    if not args.no_scenarios:
        print("\nRunning scenarios...")
        results = run_all_scenarios(baseline_scores, baseline_cdi, args.scenarios_dir)
        print_scenario_summary(results, baseline_cdi)

    if not args.no_figures:
        try:
            from .visualisation import generate_all_figures
            generate_all_figures(cdi_path=cdi_path,
                                 scenarios_dir=args.scenarios_dir,
                                 output_dir=args.figures_dir)
        except Exception as e:
            print(f"  [!] Figures: {e}")

if __name__ == "__main__":
    main()
