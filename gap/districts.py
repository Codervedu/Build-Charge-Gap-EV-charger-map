"""Build data/districts.csv: one row per German district with its people, electric cars and chargers.

    python -m gap.districts                  # download everything and rebuild
    python -m gap.districts --register x.csv # use a register file you already have
"""
import argparse
import json
import pathlib
import urllib.request

import pandas as pd

from gap import geo, register

DATA = pathlib.Path(__file__).parent.parent / "data"
TABLE, OUTLINES = DATA / "districts.csv", DATA / "districts.geojson"
DATE = "2026-12-08"
EUROSTAT = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
PEOPLE = "demo_r_pjangrp3?format=JSON&lang=EN&sex=T&age=TOTAL&unit=NR&time=2025"
CARS = "tran_r_elvehst?format=JSON&lang=EN&vehicle=CAR&unit=NR&time=2025"
CITY = ("Kreisfreie Stadt ", "Stadtkreis ")
PREFIXES = CITY + ("Landkreis ", "Kreis ")
# Hanau left the Main-Kinzig district on 1 January 2026. Eurostat still counts them as one.
MERGED = {"Kreisfreie Stadt Hanau": "Landkreis Main-Kinzig-Kreis"}


def eurostat(query):
    """One Eurostat table with a single dimension left open, as {region code: value}."""
    with urllib.request.urlopen(EUROSTAT + query, timeout=120) as reply:
        table = json.load(reply)
    codes = {place: code for code, place in table["dimension"]["geo"]["category"]["index"].items()}
    return {codes[int(place)]: value for place, value in table["value"].items()}


def match(devices, shapes):
    """Official name -> region code, found from where the chargers of that name stand."""
    devices = devices.assign(code=geo.locate(shapes, devices["lon"], devices["lat"]))
    known = devices[devices["code"] != ""]
    codes = known.groupby("district_name")["code"].agg(lambda c: c.mode()[0])
    if codes.nunique() != len(codes) or set(codes) != set(shapes):
        raise ValueError("Names and outlines do not match one to one")
    elsewhere = int((devices["code"] != devices["district_name"].map(codes)).sum())
    return codes, elsewhere


def short_names(names):
    """'Landkreis Hof' -> 'Hof (district)', but only where a city has the same name."""
    bare = {n: next((n[len(p):] for p in PREFIXES if n.startswith(p)), n) for n in names}
    count = pd.Series(list(bare.values())).value_counts()
    return {n: f"{b} ({'city' if n.startswith(CITY) else 'district'})" if count[b] > 1 else b
            for n, b in bare.items()}


def build(devices, people, cars):
    shapes = geo.load(OUTLINES)
    devices = devices.assign(district_name=devices["district_name"].replace(MERGED))
    codes, elsewhere = match(devices, shapes)
    year_ago = pd.Timestamp(DATE) - pd.DateOffset(years=1)
    before = devices["opened"] <= year_ago
    group = devices.groupby("district_name")
    old = devices[before].groupby("district_name")
    names = short_names(codes.index)
    plates = pd.read_csv(DATA / "plates.csv").set_index("district")["plate"]
    table = pd.DataFrame({
        "code": codes,
        "name": pd.Series(names),
        "people": codes.map(people),
        "points": group["points"].sum(),
        "fast": group["fast"].sum(),
        "kw": group["kw"].sum().round().astype(int),
        "points_year_ago": old["points"].sum(),
        "fast_year_ago": old["fast"].sum(),
    })
    table["plate"] = table["name"].map(plates)
    region = table["code"].str[:4]
    in_region = table.groupby(region)["people"].transform("sum")
    # Electric cars are only published for 38 larger regions: share them out by residents.
    table["cars"] = (table["people"] * region.map(cars) / in_region).round().astype(int)
    table["neighbours"] = table["code"].map(lambda c, n=geo.neighbours(shapes): " ".join(sorted(n[c])))
    if table.isna().any().any():
        raise ValueError(f"Missing values: {table[table.isna().any(axis=1)]}")
    return table.sort_values("code").reset_index(drop=True), elsewhere


def load():
    return pd.read_csv(TABLE)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--register", help="a register file you downloaded before")
    path = parser.parse_args().register
    if not path:
        path = DATA / "register.csv"
        print("Downloading the charging register (about 60 MB) ...")
        urllib.request.urlretrieve(register.ADDRESS.format(date=DATE), path)
    devices = register.read(path)
    table, elsewhere = build(devices, eurostat(PEOPLE), eurostat(CARS))
    table.to_csv(TABLE, index=False)
    print(f"{len(devices):,} devices with {devices['points'].sum():,} charge points in {len(table)} districts.")
    print(f"{elsewhere:,} devices have coordinates outside the district they name; the name was used.")


if __name__ == "__main__":
    main()
