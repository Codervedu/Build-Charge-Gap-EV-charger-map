"""Write what the web page needs: docs/data.js, and the plans that the TypeScript version must repeat.

    python -m gap.export
"""
import json
import math
import pathlib

from gap import districts, geo, planner

ROOT = pathlib.Path(__file__).parent.parent
STATES = {"1": "Baden-Württemberg", "2": "Bayern", "3": "Berlin", "4": "Brandenburg", "5": "Bremen", "6": "Hamburg",
          "7": "Hessen", "8": "Mecklenburg-Vorpommern", "9": "Niedersachsen", "A": "Nordrhein-Westfalen",
          "B": "Rheinland-Pfalz", "C": "Saarland", "D": "Sachsen", "E": "Sachsen-Anhalt", "F": "Schleswig-Holstein",
          "G": "Thüringen"}
HEIGHT = 1000  # map units from the northern to the southern tip
COLUMNS = ["name", "plate", "people", "cars", "points", "fast", "points_year_ago", "fast_year_ago"]


def outlines(shapes):
    """SVG paths. A Lambert conic projection keeps areas comparable, so big districts are not shown too big."""
    first, second, middle = (math.radians(a) for a in (48.5, 54.0, 10.5))
    n = (math.sin(first) + math.sin(second)) / 2
    c = math.cos(first) ** 2 + 2 * n * math.sin(first)

    def project(lon, lat):
        radius = math.sqrt(c - 2 * n * math.sin(math.radians(lat))) / n
        angle = n * (math.radians(lon) - middle)
        return radius * math.sin(angle), radius * math.cos(angle)

    flat = {k: [[project(*p) for p in ring] for polygon in v for ring in polygon] for k, v in shapes.items()}
    xs, ys = zip(*(p for rings in flat.values() for ring in rings for p in ring))
    scale = HEIGHT / (max(ys) - min(ys))
    paths = {}
    for key, rings in flat.items():
        text = ""
        for ring in rings:
            spots = [(round((x - min(xs)) * scale), round((y - min(ys)) * scale)) for x, y in ring]
            spots = [p for i, p in enumerate(spots) if i == 0 or p != spots[i - 1]]
            if len(spots) > 3:
                steps = "".join(f"l{b[0] - a[0]} {b[1] - a[1]}" for a, b in zip(spots, spots[1:-1]))
                text += f"M{spots[0][0]} {spots[0][1]}{steps}z"
        paths[key] = text
    return paths, round((max(xs) - min(xs)) * scale)


def shared_case(table):
    """Plans for many settings, made here in Python, for the tests of the TypeScript planner."""
    people = table["people"].to_numpy()
    cases = []
    for kind, budgets in (("points", (1, 777, 10000, 30500)), ("fast", (500, 3000, 9400))):
        for per in ("people", "cars"):
            for budget in budgets:
                for fairness in (0, 0.35, 1):
                    points, size = table[kind].to_numpy(), table[per].to_numpy()
                    added = planner.plan(points, size, people, budget, fairness)
                    cases.append({"kind": kind, "per": per, "budget": budget, "fairness": fairness, "added": added.tolist()})
    return {"districts": {c: table[c].tolist() for c in ("people", "cars", "points", "fast")}, "cases": cases}


def main():
    table = districts.load()
    paths, width = outlines(geo.load(districts.OUTLINES))
    data = {"date": districts.DATE, "width": width, "height": HEIGHT,
            "columns": {c: table[c].tolist() for c in COLUMNS},
            "state": [STATES[code[2]] for code in table["code"]],
            "paths": [paths[code] for code in table["code"]],
            "results": json.loads((ROOT / "results" / "results.json").read_text())}
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    (ROOT / "docs" / "data.js").write_text(f"window.CHARGE_GAP={text};\n", encoding="utf-8")
    (ROOT / "tests" / "shared_case.json").write_text(json.dumps(shared_case(table), separators=(",", ":")) + "\n")
    print(f"docs/data.js: {len(text) // 1024} KB, map {width} x {HEIGHT}")


if __name__ == "__main__":
    main()
