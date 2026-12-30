"""Compare ways of placing chargers, replay the past year, and test how fragile the answer is.

    python -m gap.evaluate        # writes results/results.json
"""
import json
import pathlib

import numpy as np

from gap import districts, planner

OUT = pathlib.Path(__file__).parent.parent / "results" / "results.json"
EAST = ("DE4", "DE8", "DED", "DEE", "DEG")  # the five eastern states without Berlin
BUDGETS = {"points": 10000, "fast": 3000}


def compare(table, kind, budget):
    """The same number of chargers, placed in five ways."""
    points, people = table[kind].to_numpy(), table["people"].to_numpy()
    last_year = points - table[f"{kind}_year_ago"].to_numpy()
    line = planner.german_rate(points, people)
    ways = {
        "as in the past year": planner.in_proportion(last_year, budget),
        "by residents": planner.in_proportion(people, budget),
        "most people over the line": planner.plan(points, people, people, budget, 0),
        "half and half": planner.plan(points, people, people, budget, 0.5),
        "worst-off first": planner.plan(points, people, people, budget, 1),
    }
    return {name: planner.outcome(points, people, people, added, line) for name, added in ways.items()}


def replay(table, kind):
    """Go back one year and place exactly as many chargers as were really opened."""
    before, now = table[f"{kind}_year_ago"].to_numpy(), table[kind].to_numpy()
    people = table["people"].to_numpy()
    line = planner.german_rate(before, people)
    opened = int((now - before).sum())
    real = planner.outcome(before, people, people, now - before, line)
    fewest = next(b for b in range(0, opened + 1, 50) if planner.outcome(
        before, people, people, planner.plan(before, people, people, b, 0), line)["people_lifted"] >= real["people_lifted"])
    return {
        "opened": opened, "line": round(1000 * line, 2),
        "people_below_at_start": int(people[planner.missing(before, people, line) > 0].sum()),
        "needed_for_everyone": int(planner.missing(before, people, line).sum()),
        "went_to_districts_already_over": int((now - before)[planner.missing(before, people, line) == 0].sum()),
        "real": real,
        "planned": planner.outcome(before, people, people, planner.plan(before, people, people, opened, 0), line),
        "chargers_for_the_same_effect": fewest,
    }


def with_neighbours(table, column, weight=0.5):
    """A district's own value plus half of each bordering district's."""
    place = {code: i for i, code in enumerate(table["code"])}
    own = table[column].to_numpy(float)
    return own + weight * np.array([own[[place[c] for c in row.split()]].sum() for row in table["neighbours"]])


def fragile(table, kind, budget):
    """Which districts still get chargers if the question is asked in another reasonable way?"""
    points, people, cars = (table[c].to_numpy() for c in (kind, "people", "cars"))
    result = {}
    for name, fairness in (("most people over the line", 0), ("worst-off first", 1)):
        first = planner.plan(points, people, people, budget, fairness) > 0
        per_car = planner.plan(points, cars, people, budget, fairness) > 0
        result[name] = {"districts": int(first.sum()), "also_per_electric_car": int((first & per_car).sum())}
    below = planner.missing(points, people, planner.german_rate(points, people)) > 0
    east = table["code"].str[:3].isin(EAST).to_numpy()
    below_per_car = planner.missing(points, cars, planner.german_rate(points, cars)) > 0
    result["below in the east"] = {"districts": int(east.sum()), "per_resident": int((below & east).sum()),
                                   "per_electric_car": int((below_per_car & east).sum())}
    wide_points, wide_people = with_neighbours(table, kind), with_neighbours(table, "people")
    wide = wide_points / wide_people < planner.german_rate(points, people)
    result["below the line"] = {"districts": int(below.sum()), "also_with_neighbours": int((below & wide).sum())}
    return result


def main():
    table = districts.load()
    result = {}
    for kind, budget in BUDGETS.items():
        points, people = table[kind].to_numpy(), table["people"].to_numpy()
        line = planner.german_rate(points, people)
        need = planner.missing(points, people, line)
        result[kind] = {
            "total": int(points.sum()), "line": round(1000 * line, 2), "budget": budget,
            "districts_below": int((need > 0).sum()), "people_below": int(people[need > 0].sum()),
            "needed_for_everyone": int(need.sum()), "lowest_rate": round(1000 * float((points / people).min()), 2),
            "compare": compare(table, kind, budget), "replay": replay(table, kind),
            "fragile": fragile(table, kind, budget),
        }
    result["total_kw"] = int(table["kw"].sum())
    OUT.write_text(json.dumps(result, indent=1) + "\n")
    print(OUT.read_text())


if __name__ == "__main__":
    main()
