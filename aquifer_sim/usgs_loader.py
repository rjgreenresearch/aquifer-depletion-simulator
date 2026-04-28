"""USGS NWIS groundwater data acquisition."""
import os, argparse, requests

NWIS_BASE = "https://waterservices.usgs.gov/nwis"
OGALLALA_STATES = ["CO","KS","NE","NM","OK","SD","TX","WY"]
EMBAYMENT_STATES = ["AR","LA","MS","MO","TN"]

def download_state(state, output_dir="data/raw/usgs"):
    os.makedirs(output_dir, exist_ok=True)
    outpath = os.path.join(output_dir, f"gwlevels_{state}.rdb")
    if os.path.exists(outpath):
        print(f"  [cached] {state}")
        return outpath
    url = f"{NWIS_BASE}/gwlevels/?format=rdb&stateCd={state}&startDT=1950-01-01&parameterCd=72019&siteType=GW"
    print(f"  [downloading] {state}...", end=" ")
    r = requests.get(url, timeout=120)
    with open(outpath, "w") as f:
        f.write(r.text)
    print(f"{r.text.count(chr(10))} lines")
    return outpath

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--download-ogallala", action="store_true")
    parser.add_argument("--download-embayment", action="store_true")
    args = parser.parse_args()
    states = OGALLALA_STATES if args.download_ogallala else EMBAYMENT_STATES if args.download_embayment else []
    for s in states:
        download_state(s)
