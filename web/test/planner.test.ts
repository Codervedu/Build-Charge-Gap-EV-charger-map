import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { missing, mostPeople, outcome, plan, sum, worstFirst } from "../src/planner.ts";

const shared = JSON.parse(readFileSync(new URL("../../tests/shared_case.json", import.meta.url), "utf8"));

test("repeats every plan that Python made", () => {
  const d = shared.districts;
  for (const c of shared.cases) {
    const line = sum(d[c.kind]) / sum(d[c.per]);
    assert.deepEqual(plan(d[c.kind], d[c.per], d.people, c.budget, c.fairness, line), c.added,
      `${c.kind} per ${c.per}, ${c.budget} chargers, fairness ${c.fairness}`);
  }
});

test("the knapsack beats taking the cheapest district first", () => {
  // Cheapest first would take A (cost 1) and then have no money for B, which holds more people.
  assert.deepEqual(mostPeople([1, 10], [5, 100], 10), [1]);
});

test("worst-off first levels up", () => {
  assert.deepEqual(worstFirst([0, 5, 9], [10, 10, 10], 6), [6, 0, 0]);
  assert.deepEqual(worstFirst([0, 5, 9], [10, 10, 10], 9), [7, 2, 0]);
});

test("a district exactly on the line needs nothing", () => {
  assert.deepEqual(missing([5, 4], [10, 10], 0.5), [0, 1]);
});

test("no chargers, no change", () => {
  const added = plan([1, 2], [10, 10], [10, 10], 0, 0.5, 0.15);
  assert.deepEqual(added, [0, 0]);
  assert.equal(outcome([1, 2], [10, 10], [10, 10], added, 0.15).lifted, 0);
});
