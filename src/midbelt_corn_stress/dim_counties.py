import pandas as pd


gaz = pd.read_csv(r"data\raw\2026_Gaz_counties_national.txt", sep="|", dtype={"GEOID": str})
gaz.columns = gaz.columns.str.strip()
target = gaz[gaz["USPS"].isin(["IA", "IL", "NE", "MN", "IN", "SD", "OH", "MO", "WI", "KS", "AR", "MS"])]
target[["GEOID", "USPS", "NAME", "INTPTLAT", "INTPTLONG"]].rename(
    columns={"GEOID": "county_fips", "USPS": "state_abbr", "NAME": "county_name", "INTPTLAT": "latitude", "INTPTLONG": "longitude"}
).to_csv("data/dim_county_centroids.csv", index=False)
