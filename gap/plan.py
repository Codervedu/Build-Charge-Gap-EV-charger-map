"""Print a plan.

    python -m gap.plan --chargers 10000 --fairness 0.5
"""
import argparse

from gap import districts, planner


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--chargers", type=int, default=10000, help="charge points to place")
    parser.add_argument("--fairness", type=float, default=0.5, help="share for the worst-off districts first, 0 to 1")
    parser.add_argument("--kind", choices=["points", "fast"], default="points", help="all charge points, or only fast ones")
    parser.add_argument("--per", choices=["people", "cars"], default="people", help="compare per resident or per electric car")
    parser.add_argument("--show", type=int, default=12, help="how many districts to list")
    a = parser.parse_args()
    if a.chargers < 0 or not 0 <= a.fairness <= 1:
        parser.error("--chargers must be 0 or more, and --fairness between 0 and 1")
    table = districts.load()
    points, size, people = (table[c].to_numpy() for c in (a.kind, a.per, "people"))
    line = planner.german_rate(points, size)
    added = planner.plan(points, size, people, a.chargers, a.fairness)
    result = planner.outcome(points, size, people, added, line)
    unit = "1,000 " + ("residents" if a.per == "people" else "electric cars")
    print(f"The line: {1000 * line:.2f} per {unit}, today's German average\n")
    print(f"{'District':38}{'today':>8}{'add':>7}{'then':>8}")
    for i in (-added).argsort(kind="stable")[:a.show]:
        if added[i]:
            print(f"{table['name'][i]:38}{1000 * points[i] / size[i]:8.2f}{'+' + str(added[i]):>7}"
                  f"{1000 * (points[i] + added[i]) / size[i]:8.2f}")
    print(f"... {result['districts_served']} districts get chargers\n")
    print(f"Lifted over the line: {result['people_lifted'] / 1e6:.1f} million people in {result['districts_lifted']} districts")
    print(f"Lowest rate: {1000 * (points / size).min():.2f} today, {result['lowest_rate']:.2f} then")


if __name__ == "__main__":
    main()
