"""Read the official charging register and turn it into clean rows, one per charging device.

What needs care, and how it is handled:
- ten lines of notes stand above the table, and numbers use a decimal comma;
- about 14,000 rows equal another row in everything but the id. They are real: a car park can have twenty
  of the same charger. Only rows with a repeated id are dropped;
- a "fast" device can also carry a slow plug, so fast points are counted plug by plug;
- a charge point can have two kinds of plug, written as "50; 43" in one cell: the stronger one counts.
"""
import re

import pandas as pd

ADDRESS = ("https://data.bundesnetzagentur.de/Bundesnetzagentur/DE/Fachthemen/ElektrizitaetundGas/"
           "E-Mobilitaet/Ladesaeulenregister_BNetzA_{date}.csv")
FAST_KW = 22  # EU rule: a point above 22 kW is a "high-power" (fast) point


def number(text):
    """'1.234,5' -> 1234.5"""
    return float(text.strip().replace(".", "").replace(",", "."))


def strongest(text):
    """The strongest plug at one charge point, in kW; 0 where nothing is written."""
    parts = [p for p in re.split(r"[;/|]", text) if p.strip()] if isinstance(text, str) else []
    return max(map(number, parts), default=0.0)


def header_line(path):
    with open(path, encoding="utf-8-sig") as lines:
        for row, line in enumerate(lines):
            if line.startswith("Ladeeinrichtungs-ID;"):
                return row
    raise ValueError("This does not look like the charging register: no line starts with Ladeeinrichtungs-ID")


def read(path):
    raw = pd.read_csv(path, sep=";", skiprows=header_line(path), dtype=str, encoding="utf-8-sig")
    points = raw["Anzahl Ladepunkte"].astype(int)
    plugs = pd.DataFrame({i: raw[f"Nennleistung Stecker{i}"].map(strongest) for i in range(1, 7)})
    clean = pd.DataFrame({
        "id": raw["Ladeeinrichtungs-ID"],
        "district_name": raw["Kreis/kreisfreie Stadt"].str.strip(),
        "points": points,
        "fast": (plugs > FAST_KW).sum(axis=1).clip(upper=points),
        "kw": raw["Nennleistung Ladeeinrichtung [kW]"].map(number),
        "opened": pd.to_datetime(raw["Inbetriebnahmedatum"], format="%d.%m.%Y"),
        "lat": raw["Breitengrad"].map(number),
        "lon": raw["Längengrad"].map(number),
    })
    return clean.drop_duplicates("id").reset_index(drop=True)
