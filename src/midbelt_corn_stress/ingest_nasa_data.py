import time
import requests
import pandas as pd
from pathlib import Path
from database_con import get_db_connection



NASA_BASE_URL = "https://power.larc.nasa.gov/api/temporal/daily/point"
OUTPUT_DIR = Path("data/raw/nasa_power")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Agroclimatology parameters: Tmax (C), Tmin (C), Precip (mm), Relative Humidity (%), Solar Rad (MJ/m2/day)
PARAMETERS = "T2M_MAX,T2M_MIN,PRECTOTCORR,RH2M,ALLSKY_SFC_SW_DWN"


def fetch_county_weather(fips: str, lat: float, lon: float, start_date: str = "20000101", end_date: str = "20260930") -> pd.DataFrame:
    """Query NASA POWER daily point API for a single county centroid."""
    params = {
        "parameters": PARAMETERS,
        "community": "AG",
        "longitude": round(lon, 4),
        "latitude": round(lat, 4),
        "start": start_date,
        "end": end_date,
        "format": "JSON",
    }

    resp = requests.get(NASA_BASE_URL, params=params, timeout=60)
    resp.raise_for_status()
    payload = resp.json()["properties"]["parameter"]

    df = pd.DataFrame(payload)
    return df


def clean_county_weather(df: pd.DataFrame, fips: str):

    df.index.name = "date_str"
    df = df.reset_index()

    df["date"] = pd.to_datetime(df["date_str"], format="%Y%m%d")
    df["county_fips"] = str(fips).zfill(5)

    # Filter strictly to growing season (May 1 - Sept 30) to keep storage compact
    df = df[df["date"].dt.month.isin([5, 6, 7, 8, 9])].copy()

    # Replace NASA missing value sentinel (-999) with NaN
    metric_cols = ["T2M_MAX", "T2M_MIN", "PRECTOTCORR", "RH2M", "ALLSKY_SFC_SW_DWN"]
    df[metric_cols] = df[metric_cols].replace(-999.0, pd.NA)

    return df[["county_fips", "date"] + metric_cols]


def main():
    # Expects a CSV of county centroids (e.g., from US Census Gazetteer Counties file)
    counties = pd.read_csv("data/dim_county_centroids.csv", dtype={"county_fips": str})

    for idx, row in counties.iterrows():
        fips = row["county_fips"].zfill(5)
        # file_path = OUTPUT_DIR / f"weather_{fips}.csv"

        # Checkpoint skip if already downloaded
        # if file_path.exists():
        #     continue

        try:
            df_weather = fetch_county_weather(fips, row["latitude"], row["longitude"])
            df_clean = clean_county_weather(df_weather, fips)
            # df_clean.to_csv(file_path, index=False)

            engine = get_db_connection()

            df_clean.to_sql(
                name=f"weather_{fips}",
                con=engine,
                schema="raw",
                if_exists="replace",
                index=False
            )

            print(f"[{idx + 1}/{len(counties)}] Saved FIPS {fips} ({len(df_weather)} rows)")
            time.sleep(0.3)
        except Exception as e:
            print(f"Error on FIPS {fips}: {e}")
            time.sleep(2.0)


if __name__ == "__main__":
    main()
