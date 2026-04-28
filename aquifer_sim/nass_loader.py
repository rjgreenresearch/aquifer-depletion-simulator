"""USDA NASS Quick Stats data acquisition."""
import os, argparse, requests

NASS_BASE = "https://quickstats.nass.usda.gov/api/api_GET/"
CENSUS_YEARS = ["1997","2002","2007","2012","2017","2022"]
OGALLALA_STATES = ["CO","KS","NE","NM","OK","SD","TX","WY"]

def download_irrigation(api_key, states, output_dir="data/raw/nass"):
    os.makedirs(output_dir, exist_ok=True)
    for state in states:
        outpath = os.path.join(output_dir, f"irrigation_{state}.csv")
        if os.path.exists(outpath):
            print(f"  [cached] {state}")
            continue
        base_params = {"key":api_key,"format":"CSV","source_desc":"CENSUS","sector_desc":"ECONOMICS",
                       "commodity_desc":"AG LAND","statisticcat_desc":"AREA",
                       "agg_level_desc":"COUNTY","state_alpha":state}
        print(f"  [downloading] {state}...", end=" ")
        header, rows = None, []
        for year in CENSUS_YEARS:
            r = requests.get(NASS_BASE, params={**base_params, "year":year}, timeout=60)
            lines = r.text.rstrip("\n").split("\n")
            if len(lines) <= 1:
                continue
            if header is None:
                header = lines[0]
            rows.extend(lines[1:])
        with open(outpath, "w") as f:
            if header:
                f.write(header + "\n" + "\n".join(rows) + "\n")
        print(f"{len(rows)} rows")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--download-irrigation", action="store_true")
    parser.add_argument("--api-key", required=True)
    args = parser.parse_args()
    if args.download_irrigation:
        download_irrigation(args.api_key, OGALLALA_STATES)
