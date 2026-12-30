"""Decide where the next chargers go. web/src/planner.ts does the same, and tests/shared_case.json keeps them equal.

The line is today's German average: charge points per 1,000 residents (or per 1,000 electric cars).
Two goals pull in different directions:
- worst-off first: give each charger to the district with the lowest rate at that moment;
- most people over the line: choose the districts to lift completely, so that as many people as possible
  live at or above the line. That is a knapsack problem, solved exactly here.
"""
import heapq

import numpy as np


def german_rate(points, size):
    return points.sum() / size.sum()


def missing(points, size, line):
    """Whole chargers each district needs to reach the line."""
    return np.maximum(np.ceil(line * size - points - 1e-9), 0).astype(int)


def worst_first(points, size, budget):
    """One charger at a time, always to the district with the lowest rate."""
    added = np.zeros(len(points), int)
    queue = [(points[i] / size[i], i) for i in range(len(points))]
    heapq.heapify(queue)
    for _ in range(budget):
        _, i = queue[0]
        added[i] += 1
        heapq.heapreplace(queue, ((points[i] + added[i]) / size[i], i))
    return added


def most_people(cost, people, budget):
    """Knapsack: the set of districts with cost <= budget in total and the most residents."""
    items = np.flatnonzero((cost > 0) & (cost <= budget))
    if cost[items].sum() <= budget:
        return items
    best = np.zeros(budget + 1, np.int64)  # best[b]: most people that b chargers can lift
    taken = np.zeros((len(items), budget + 1), bool)
    for row, i in enumerate(items):
        with_it = best[:budget + 1 - cost[i]] + people[i]
        taken[row, cost[i]:] = with_it > best[cost[i]:]
        best[cost[i]:] = np.maximum(best[cost[i]:], with_it)
    chosen, left = [], budget
    for row in range(len(items) - 1, -1, -1):  # walk back to see which districts made up the best total
        if taken[row, left]:
            chosen.append(items[row])
            left -= cost[items[row]]
    return np.array(sorted(chosen), int)


def plan(points, size, people, budget, fairness=0.5, line=None):
    """Chargers to add per district. `fairness` is the share that goes to the worst-off districts first."""
    line = german_rate(points, size) if line is None else line
    added = worst_first(points, size, int(np.floor(budget * fairness + 0.5)))
    cost = missing(points + added, size, line)
    chosen = most_people(cost, people, budget - int(added.sum()))
    added[chosen] += cost[chosen]
    # What is left is too little to lift one more district, or everyone is there: give it to the worst-off.
    return added + worst_first(points + added, size, budget - int(added.sum()))


def in_proportion(weights, budget):
    """Split the budget in proportion to the weights, with whole chargers (largest remainders)."""
    share = budget * weights / weights.sum()
    added = np.floor(share).astype(int)
    added[np.argsort(-(share - added), kind="stable")[:budget - added.sum()]] += 1
    return added


def outcome(points, size, people, added, line):
    """What a plan achieves. Rates are per 1,000."""
    was, now = missing(points, size, line) > 0, missing(points + added, size, line) > 0
    return {
        "people_lifted": int(people[was & ~now].sum()),
        "districts_lifted": int((was & ~now).sum()),
        "people_below": int(people[now].sum()),
        "lowest_rate": round(1000 * float(((points + added) / size).min()), 2),
        "districts_served": int((added > 0).sum()),
    }
