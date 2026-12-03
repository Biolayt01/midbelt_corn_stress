import os
import time
import requests
import pandas as pd
from pathlib import Path
from dotenv import load_dotenv
from database_con import get_db_connection


load_dotenv()

NASS_API_KEY = os.getenv("NASS_API_KEY")
BASE_URL = "https://quickstats.nass.usda.gov/api/api_GET/"

TARGET_STATES = ["IA", "IL", "NE", "MN", "IN", "SD", "OH", "MO", "WI", "KS", "AR", "MS"]
COMMODITIES = ["CORN"]
OUTPUT_DIR = Path("data/raw/nass")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def fetch_nass_state_crop(state: str, commodity: str, start_year: int = 2000) -> pd.DataFrame:
    """Fetch county-level planted, harvested, and yield metrics for one state and crop."""
    params = {
        "key": NASS_API_KEY,
        "source_desc": "SURVEY",
        "sector_desc": "CROPS",
        "commodity_desc": commodity,
        "agg_level_desc": "COUNTY",
        "state_alpha": state,
        "year__GE": start_year,
        "format": "JSON",
    }

    resp = requests.get(BASE_URL, params=params, timeout=60)
    resp.raise_for_status()
    records = resp.json().get("data", [])

    if not records:
        return pd.DataFrame()

    df = pd.DataFrame(records)
    
    return df
  

# Filter to standard grain/bean survey items (excludes silage/organic splits)
    
    
def clean_df(df: pd.DataFrame) -> pd.DataFrame:  
    """Clean and standardize the NASS DataFrame for county-level crop metrics."""

    valid_items = {
        "CORN": [
            "CORN - ACRES PLANTED",
            "CORN, GRAIN - ACRES HARVESTED",
            "CORN, GRAIN - YIELD, MEASURED IN BU / ACRE",
        ],
        "SOYBEANS": [
            "SOYBEANS - ACRES PLANTED",
            "SOYBEANS - ACRES HARVESTED",
            "SOYBEANS - YIELD, MEASURED IN BU / ACRE",
        ],
    }
    df = df[df["short_desc"].isin(valid_items["CORN"])].copy()

    # Build standardized 5-digit county FIPS (exclude '998' combined/other counties)
    df = df[df["county_code"] != "998"].copy()
    df["county_fips"] = df["state_fips_code"].str.zfill(2) + df["county_code"].str.zfill(3)

    # Clean numeric values (strip commas and suppressed '(D)' flags)
    df["value_clean"] = pd.to_numeric(
        df["Value"].astype(str).str.replace(",", "", regex=False), errors="coerce"
    )

    keep_cols = [
        "county_fips", "state_alpha", "county_name", "year",
        "commodity_desc", "short_desc", "value_clean"
    ]
    return df[keep_cols]


def main():
    if not NASS_API_KEY:
        raise ValueError("Set the NASS_API_KEY environment variable before running.")

    all_frames = []
    for state in TARGET_STATES:
        for crop in COMMODITIES:
            print(f"Fetching NASS data: {state} - {crop}...")
            try:
                df_chunk = fetch_nass_state_crop(state, crop, start_year=2000)
                cleaned_chunk = clean_df(df_chunk)
                all_frames.append(cleaned_chunk)
                time.sleep(0.5)  # Respect API rate limits
            except Exception as e:
                print(f"Failed for {state} {crop}: {e}")

    final_df = pd.concat(all_frames, ignore_index=True)
     
    # output_path = os.path.join(OUTPUT_DIR, "nass_county_crops_2000_2026.csv")
    # final_df.to_csv(output_path, index=False)

    engine = get_db_connection()

    final_df.to_sql(
        name="nass_county_crops",
        con=engine,
        schema="raw",
        if_exists="replace",
        index=False
    )


    print(f"Saved {len(final_df):,} rows to nass_county_crops table")


if __name__ == "__main__":
    main()
    # fetch_nass_state_crop('IA', 'CORN', start_year=2000)
