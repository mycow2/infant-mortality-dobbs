"""Build county-level exposure to bans and to nearby open states.

For each county in a ban state and each year 2018-2024:
  months_banned      months its state had a ban in effect
  months_near_open   of those, months it was within NEAR_MILES of a county in an open state
  share_near_open    months_near_open / months_banned (blank if never banned that year)
  mean_dist_open_mi  average distance to the nearest open-state county during banned months

Also writes the county groups to select in CDC WONDER (one pull per state x group).

Distance = straight line from county center to the nearest county center in a state
without a ban that month (a stand-in for distance to the border).

Input: Census Gazetteer county file (2020_Gaz_counties_national.txt), from
https://www.census.gov/geographies/reference-files/time-series/geo/gazetteer-files.html

Run from the repo root:
    python Border/build_exposure.py
"""
import sys

import numpy as np
import pandas as pd

GAZETTEER = "Data/Raw/Border/2020_Gaz_counties_national.txt"
BAN_DATES = "Border/ban_dates.csv"
OUT_ANNUAL = "Data/Clean/county_exposure.csv"
OUT_GROUPS = "Data/Clean/wonder_county_groups.csv"

NEAR_MILES = 100
YEARS = range(2018, 2025)

STATE_NAMES = {
    "AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas", "CA": "California",
    "CO": "Colorado", "CT": "Connecticut", "DE": "Delaware", "DC": "District of Columbia",
    "FL": "Florida", "GA": "Georgia", "HI": "Hawaii", "ID": "Idaho", "IL": "Illinois",
    "IN": "Indiana", "IA": "Iowa", "KS": "Kansas", "KY": "Kentucky", "LA": "Louisiana",
    "ME": "Maine", "MD": "Maryland", "MA": "Massachusetts", "MI": "Michigan", "MN": "Minnesota",
    "MS": "Mississippi", "MO": "Missouri", "MT": "Montana", "NE": "Nebraska", "NV": "Nevada",
    "NH": "New Hampshire", "NJ": "New Jersey", "NM": "New Mexico", "NY": "New York",
    "NC": "North Carolina", "ND": "North Dakota", "OH": "Ohio", "OK": "Oklahoma", "OR": "Oregon",
    "PA": "Pennsylvania", "RI": "Rhode Island", "SC": "South Carolina", "SD": "South Dakota",
    "TN": "Tennessee", "TX": "Texas", "UT": "Utah", "VT": "Vermont", "VA": "Virginia",
    "WA": "Washington", "WV": "West Virginia", "WI": "Wisconsin", "WY": "Wyoming",
}


def load_counties(path):
    df = pd.read_csv(path, sep="\t", dtype={"GEOID": str})
    df.columns = df.columns.str.strip()  # last header has trailing spaces in Census files
    df = df[df["USPS"].isin(STATE_NAMES)]  # drops Puerto Rico
    df = df[~df["USPS"].isin(["AK", "HI"])]  # no land border with other states
    return pd.DataFrame({
        "geoid": df["GEOID"].str.zfill(5),
        "state": df["USPS"].map(STATE_NAMES),
        "county": df["NAME"],
        "lat": df["INTPTLAT"].astype(float),
        "lon": df["INTPTLONG"].astype(float),
    }).reset_index(drop=True)


def banned_states_by_month(bans):
    """Return {(year, month): set of states with a ban in effect that month}."""
    out = {}
    for y in YEARS:
        for m in range(1, 13):
            ym = f"{y}-{m:02d}"
            on = (bans["ban_start"] <= ym) & (bans["ban_end"].isna() | (ym < bans["ban_end"]))
            out[(y, m)] = set(bans.loc[on, "state"])
    return out


def dist_to_each_state(counties):
    """Miles from every county to the nearest county center in each state (counties x states)."""
    lat = np.radians(counties["lat"].to_numpy())
    lon = np.radians(counties["lon"].to_numpy())
    cols = {}
    for s, idx in counties.groupby("state").groups.items():
        dlat = lat[:, None] - lat[idx][None, :]
        dlon = lon[:, None] - lon[idx][None, :]
        a = np.sin(dlat / 2) ** 2 + np.cos(lat[:, None]) * np.cos(lat[idx][None, :]) * np.sin(dlon / 2) ** 2
        cols[s] = (3958.8 * 2 * np.arcsin(np.sqrt(a))).min(axis=1)
    d = pd.DataFrame(cols, index=counties.index)
    for s in d.columns:  # never count a county's own state
        d.loc[counties["state"] == s, s] = np.inf
    return d


def main(gazetteer=GAZETTEER):
    counties = load_counties(gazetteer)
    bans = pd.read_csv(BAN_DATES, dtype=str)
    unknown = set(bans["state"]) - set(counties["state"])
    if unknown:
        sys.exit(f"States in {BAN_DATES} not found in gazetteer: {unknown}")

    banned = banned_states_by_month(bans)
    dist = dist_to_each_state(counties)
    all_states = list(dist.columns)

    rows = []
    for (y, m), ban_set in banned.items():
        open_states = [s for s in all_states if s not in ban_set]
        d_open = dist[open_states].min(axis=1)
        is_banned = counties["state"].isin(ban_set)
        rows.append(pd.DataFrame({
            "geoid": counties["geoid"], "year": y, "month": m,
            "banned": is_banned.astype(int),
            "near_open": (is_banned & (d_open <= NEAR_MILES)).astype(int),
            "dist_open_mi": d_open.where(is_banned),
        }))
    monthly = pd.concat(rows)

    annual = monthly.groupby(["geoid", "year"]).agg(
        months_banned=("banned", "sum"),
        months_near_open=("near_open", "sum"),
        mean_dist_open_mi=("dist_open_mi", "mean"),
    ).reset_index()
    annual["share_near_open"] = annual["months_near_open"] / annual["months_banned"].replace(0, np.nan)
    annual = counties[["geoid", "state", "county"]].merge(annual, on="geoid")
    annual = annual[annual["state"].isin(bans["state"])]  # ever-ban states only
    annual["mean_dist_open_mi"] = annual["mean_dist_open_mi"].round(1)
    annual["share_near_open"] = annual["share_near_open"].round(3)
    annual.to_csv(OUT_ANNUAL, index=False)

    # WONDER groups: within each ban state, counties with the same near-open history over banned months
    m = monthly[monthly["banned"] == 1]
    hist = m.groupby("geoid")["near_open"].agg(["min", "max"])
    hist["group"] = np.select(
        [hist["min"] == 1, hist["max"] == 0],
        ["always_near_open", "never_near_open"],
        default="changed",
    )
    # split "changed" into lost vs gained access by whether the first banned month was near-open
    first_ban = m.groupby("geoid")["near_open"].first()
    hist.loc[(hist["group"] == "changed") & (first_ban == 1), "group"] = "lost_access"
    hist.loc[(hist["group"] == "changed") & (first_ban == 0), "group"] = "gained_access"
    groups = counties.merge(hist[["group"]], left_on="geoid", right_index=True)
    groups = groups[["state", "group", "geoid", "county"]].sort_values(["state", "group", "county"])
    groups.to_csv(OUT_GROUPS, index=False)

    print(f"Wrote {OUT_ANNUAL} ({len(annual)} rows) and {OUT_GROUPS}")
    print(groups.groupby(["state", "group"]).size().unstack(fill_value=0).to_string())


if __name__ == "__main__":
    main(*sys.argv[1:])
