import numpy as np
import pytest
from scipy.optimize import Bounds, LinearConstraint, milp

from gap import districts, evaluate, geo, planner, register

TABLE = districts.load()
POINTS, PEOPLE = TABLE["points"].to_numpy(), TABLE["people"].to_numpy()
LINE = planner.german_rate(POINTS, PEOPLE)


@pytest.mark.parametrize("budget", [500, 3000, 10000])
def test_knapsack_is_as_good_as_an_independent_solver(budget):
    cost = planner.missing(POINTS, PEOPLE, LINE)
    chosen = planner.most_people(cost, PEOPLE, budget)
    solved = milp(-PEOPLE * (cost > 0), integrality=np.ones(len(cost)), bounds=Bounds(0, 1),
                  constraints=LinearConstraint(cost, ub=budget), options={"mip_rel_gap": 0})
    assert solved.success and cost[chosen].sum() <= budget
    assert PEOPLE[chosen].sum() == round(-solved.fun)


def test_worst_first_cannot_be_beaten_on_the_lowest_rate():
    added = planner.worst_first(POINTS, PEOPLE, 5000)
    lowest = ((POINTS + added) / PEOPLE).min()
    assert added.sum() == 5000
    # Lifting every district above this rate would take more chargers than there are.
    assert np.maximum(np.floor(lowest * PEOPLE + 1e-6) + 1 - POINTS, 0).sum() > 5000


@pytest.mark.parametrize("fairness", [0, 0.3, 1])
@pytest.mark.parametrize("budget", [0, 1, 10000, 40000])
def test_every_charger_is_placed_once(budget, fairness):
    added = planner.plan(POINTS, PEOPLE, PEOPLE, budget, fairness)
    assert added.sum() == budget and added.min() >= 0


def test_priorities_pull_in_different_directions():
    people = planner.outcome(POINTS, PEOPLE, PEOPLE, planner.plan(POINTS, PEOPLE, PEOPLE, 10000, 0), LINE)
    worst = planner.outcome(POINTS, PEOPLE, PEOPLE, planner.plan(POINTS, PEOPLE, PEOPLE, 10000, 1), LINE)
    assert people["people_lifted"] > worst["people_lifted"] and people["lowest_rate"] < worst["lowest_rate"]


def test_split_in_proportion_adds_up():
    assert planner.in_proportion(np.array([1, 1, 1]), 10).tolist() == [4, 3, 3]


def test_table_is_complete():
    assert len(TABLE) == 400 and TABLE["code"].is_unique and not TABLE.isna().any().any()
    assert (TABLE["points_year_ago"] <= TABLE["points"]).all() and (TABLE["fast"] <= TABLE["points"]).all()
    links = {(a, b) for a, row in zip(TABLE["code"], TABLE["neighbours"]) for b in row.split()}
    assert links and all((b, a) in links for a, b in links)


def test_stored_results_are_what_the_code_gives():
    import json
    stored = json.loads(evaluate.OUT.read_text())
    for kind, budget in evaluate.BUDGETS.items():
        assert stored[kind]["compare"] == evaluate.compare(TABLE, kind, budget)
        assert stored[kind]["replay"] == evaluate.replay(TABLE, kind)
        assert stored[kind]["fragile"] == evaluate.fragile(TABLE, kind, budget)


def test_numbers_and_plugs():
    assert register.number("1.234,5") == 1234.5
    assert register.strongest("22; 50") == 50
    assert register.strongest(float("nan")) == 0


def test_register_keeps_twins_and_drops_repeated_ids(tmp_path):
    plugs = ";".join(f"Nennleistung Stecker{i}" for i in range(1, 7))
    head = ("Ladeeinrichtungs-ID;Anzahl Ladepunkte;Nennleistung Ladeeinrichtung [kW];Inbetriebnahmedatum;"
            "Kreis/kreisfreie Stadt;Breitengrad;Längengrad;" + plugs)
    row = '2;150,5;01.02.2024;Kreisfreie Stadt Hof;50,3;11,9;"150; 22";22;;;;'
    path = tmp_path / "register.csv"
    path.write_text("\n".join(["Ladesäulenregister;;", "Hinweis;;", head, f"1;{row}", f"2;{row}", f"2;{row}"]), encoding="utf-8-sig")
    devices = register.read(path)
    assert devices["id"].tolist() == ["1", "2"]
    assert devices["points"].tolist() == [2, 2] and devices["fast"].tolist() == [1, 1]
    assert devices["kw"][0] == 150.5 and devices["lat"][0] == 50.3


def test_wrong_file_is_refused(tmp_path):
    path = tmp_path / "other.csv"
    path.write_text("a;b\n1;2\n")
    with pytest.raises(ValueError, match="does not look like the charging register"):
        register.read(path)


def test_locate_and_neighbours():
    square = lambda x: [[np.array([[x, 0], [x + 1, 0], [x + 1, 1], [x, 1], [x, 0]], float)]]
    shapes = {"A": square(0), "B": square(1), "C": square(5)}
    assert geo.locate(shapes, [0.5, 1.5, 3], [0.5, 0.5, 0.5]).tolist() == ["A", "B", ""]
    assert geo.neighbours(shapes) == {"A": {"B"}, "B": {"A"}, "C": set()}


def test_names():
    names = districts.short_names(["Kreisfreie Stadt Hof", "Landkreis Hof", "Kreis Olpe"])
    assert list(names.values()) == ["Hof (city)", "Hof (district)", "Olpe"]
