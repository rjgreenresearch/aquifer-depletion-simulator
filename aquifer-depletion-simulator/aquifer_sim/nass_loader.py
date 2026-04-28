"""USDA NASS Quick Stats data acquisition."""
import os, argparse, requests

NASS_BASE = "https://quickstats.nass.usda.gov/api/api_GET/"
OGALLALA_STATES = ["CO","KS","NE","NM","OK","SD","TX","WY"]

def download_irrigation(api_key, states, output_dir="data/raw/nass"):
    os.makedirs(output_dir, exist_ok=True)
    for state in states:
        outpath = os.path.join(output_dir, f"irrigation_{state}.csv")
        if os.path.exists(outpath):
            print(f"  [cached] {state}")
            continue
        params = {"key":api_key,"format":"CSV","source_desc":"CENSUS","sector_desc":"CROPS",
                  "commodity_desc":"AG LAND","statisticcat_desc":"AREA","agg_level_desc":"COUNTY",
                  "state_alpha":state,"year__GE":"1997"}
        print(f"  [downloading] {state}...", end=" ")
        r = requests.get(NASS_BASE, params=params, timeout=60)
        with open(outpath, "w") as f:
            f.write(r.text)
        print(f"{r.text.count(chr(10))} rows")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--download-irrigation", action="store_true")
    parser.add_argument("--api-key", required=True)
    args = parser.parse_args()
    if args.download_irrigation:
        download_irrigation(args.api_key, OGALLALA_STATES)
