// The same planner as gap/planner.py. tests/shared_case.json holds plans made in Python that this file must repeat.

export const sum = (values: ArrayLike<number>) => Array.prototype.reduce.call(values, (a: any, b: any) => a + b, 0) as number;

/** Whole chargers each district needs to reach the line. */
export function missing(points: number[], size: number[], line: number): number[] {
  return points.map((p, i) => Math.max(Math.ceil(line * size[i] - p - 1e-9), 0));
}

/** One charger at a time, always to the district with the lowest rate. */
export function worstFirst(points: number[], size: number[], budget: number): number[] {
  const n = points.length, added = new Array<number>(n).fill(0);
  const rate = points.map((p, i) => p / size[i]);
  const before = (a: number, b: number) => rate[a] < rate[b] || (rate[a] === rate[b] && a < b);
  const heap = points.map((_, i) => i).sort((a, b) => (before(a, b) ? -1 : 1));
  for (let step = 0; step < budget; step++) {
    const top = heap[0];
    added[top]++;
    rate[top] = (points[top] + added[top]) / size[top];
    for (let at = 0; ;) { // sink the district to its new place in the queue
      let child = 2 * at + 1;
      if (child >= n) break;
      if (child + 1 < n && before(heap[child + 1], heap[child])) child++;
      if (!before(heap[child], heap[at])) break;
      [heap[at], heap[child]] = [heap[child], heap[at]];
      at = child;
    }
  }
  return added;
}

/** Knapsack: the set of districts with cost <= budget in total and the most residents. */
export function mostPeople(cost: number[], people: number[], budget: number): number[] {
  const items = cost.map((_, i) => i).filter((i) => cost[i] > 0 && cost[i] <= budget);
  if (sum(items.map((i) => cost[i])) <= budget) return items;
  const best = new Float64Array(budget + 1); // best[b]: most people that b chargers can lift
  const taken = items.map((i) => {
    const row = new Uint8Array(budget + 1);
    for (let b = budget; b >= cost[i]; b--) {
      const withIt = best[b - cost[i]] + people[i];
      if (withIt > best[b]) { best[b] = withIt; row[b] = 1; }
    }
    return row;
  });
  const chosen: number[] = [];
  let left = budget;
  for (let row = items.length - 1; row >= 0; row--) {
    if (taken[row][left]) { chosen.push(items[row]); left -= cost[items[row]]; }
  }
  return chosen;
}

/** Chargers to add per district. `fairness` is the share that goes to the worst-off districts first. */
export function plan(points: number[], size: number[], people: number[], budget: number, fairness: number, line: number): number[] {
  const added = worstFirst(points, size, Math.floor(budget * fairness + 0.5));
  const cost = missing(points.map((p, i) => p + added[i]), size, line);
  for (const i of mostPeople(cost, people, budget - sum(added))) added[i] += cost[i];
  const rest = worstFirst(points.map((p, i) => p + added[i]), size, budget - sum(added));
  return added.map((a, i) => a + rest[i]);
}

export interface Outcome { lifted: number; districts: number; below: number; lowest: number; served: number }

export function outcome(points: number[], size: number[], people: number[], added: number[], line: number): Outcome {
  const then = points.map((p, i) => p + added[i]);
  const was = missing(points, size, line), now = missing(then, size, line);
  const lifted = was.map((w, i) => w > 0 && now[i] === 0);
  return {
    lifted: sum(people.filter((_, i) => lifted[i])),
    districts: lifted.filter(Boolean).length,
    below: sum(people.filter((_, i) => now[i] > 0)),
    lowest: 1000 * Math.min(...then.map((t, i) => t / size[i])),
    served: added.filter((a) => a > 0).length,
  };
}
