import { outcome, plan, sum, type Outcome } from "./planner.ts";

type Kind = "points" | "fast";
type Per = "people" | "cars";
interface Replay {
  opened: number; people_below_at_start: number; needed_for_everyone: number; went_to_districts_already_over: number;
  real: { people_lifted: number }; planned: { people_lifted: number };
}
interface Data {
  date: string; width: number; height: number; state: string[]; paths: string[];
  columns: Record<Kind | Per, number[]> & { name: string[]; plate: string[] };
  results: Record<Kind, { replay: Replay }>;
}
declare global { interface Window { CHARGE_GAP: Data } }

const data = window.CHARGE_GAP, { name, plate, people } = data.columns;
const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const form = $<HTMLFormElement>("controls"), budgetInput = $<HTMLInputElement>("budget"), fairInput = $<HTMLInputElement>("fairness");
const whole = (n: number) => Math.round(n).toLocaleString("en-GB");
const millions = (n: number) => `${(n / 1e6).toFixed(1)} million`;
const LIMITS: Record<Kind, { max: number; step: number; start: number }> = {
  points: { max: 30000, step: 500, start: 10000 }, fast: { max: 9000, step: 250, start: 3000 },
};
// Orange below the average, blue above it. Steps are shares of the average.
const STEPS = [
  { upTo: 0.5, colour: "#8f2d00", text: "less than half the average" },
  { upTo: 0.75, colour: "#d9661f", text: "half to three quarters" },
  { upTo: 1, colour: "#f7bd8a", text: "just below average" },
  { upTo: 1.5, colour: "#8fb4e3", text: "average or above" },
  { upTo: Infinity, colour: "#1f55ad", text: "over one and a half times" },
];
const START_BAYS = 18;

const state = { kind: "points" as Kind, per: "people" as Per, budget: 10000, fairness: 0.5, then: true, all: false };
let points: number[], size: number[], line: number, added: number[], result: Outcome;

const rate = (i: number, extra = 0) => (1000 * (points[i] + extra)) / size[i];
const show = (r: number) => (state.per === "cars" ? r.toFixed(0) : r.toFixed(2));
const unit = () => (state.per === "cars" ? "per 1,000 electric cars" : "per 1,000 residents");
const thing = () => (state.kind === "fast" ? "fast charge points" : "charge points");

function colour(i: number): string {
  const share = (points[i] + (state.then ? added[i] : 0)) / size[i] / line;
  return STEPS.find((s) => share < s.upTo - 1e-12)!.colour;
}

function svg(tag: string, attributes: Record<string, string | number>): SVGElement {
  const element = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [key, value] of Object.entries(attributes)) element.setAttribute(key, String(value));
  return element;
}

const map = svg("svg", { viewBox: `-4 -4 ${data.width + 8} ${data.height + 8}`, role: "img",
  "aria-label": "Map of the 400 German districts, coloured by charge points compared with the German average. The list below gives the numbers." });
const areas = data.paths.map((d) => svg("path", { d }));
map.append(...areas);
$("map").append(map);
$("key").innerHTML = STEPS.map((s) => `<li><i style="background:${s.colour}"></i>${s.text}</li>`).join("");
$("names").innerHTML = name.map((n) => `<option>${n}</option>`).join("");

function describe(i: number): string {
  const add = added[i] ? `It gets ${whole(added[i])} more and reaches ${show(rate(i, added[i]))}.` : "It gets none in this plan.";
  return `${whole(points[i])} ${thing()} for ${whole(people[i])} residents: ${show(rate(i))} ${unit()}. ${add}`;
}

function pick(i: number) {
  areas.forEach((a, k) => a.classList.toggle("picked", k === i));
  if (i >= 0) map.append(areas[i]); // draw it last, so that its outline is not covered
}

map.addEventListener("pointermove", (event) => {
  const i = areas.indexOf(event.target as SVGElement), tip = $("tip");
  tip.hidden = i < 0;
  if (i < 0) return;
  tip.innerHTML = `<strong>${name[i]}</strong>${data.state[i]}<br>${describe(i)}`;
  const box = tip.parentElement!.getBoundingClientRect();
  const x = event.clientX - box.left, y = event.clientY - box.top;
  tip.style.left = `${Math.max(0, x + 270 > box.width ? x - tip.offsetWidth - 14 : x + 14)}px`;
  tip.style.top = `${y + 14}px`;
});
map.addEventListener("pointerleave", () => { $("tip").hidden = true; });

function find() {
  const text = $<HTMLInputElement>("find").value.trim().toLowerCase();
  let i = name.findIndex((n) => n.toLowerCase() === text);
  if (i < 0 && text) i = name.findIndex((n) => n.toLowerCase().startsWith(text));
  pick(i);
  $("found").textContent = i >= 0 ? `${name[i]}, ${data.state[i]}: ${describe(i)}` : text ? "No district starts with that. Try the name of the Landkreis or the city." : "";
}

function drawStory() {
  const lowest = Math.min(...points.map((_, i) => rate(i)));
  const same = show(result.lowest) === show(lowest);
  $("story").textContent = `${whole(state.budget)} new ${thing()} would go to ${result.served} of 400 districts. `
    + `They lift ${result.lifted ? `${millions(result.lifted)} people in ${result.districts} districts` : "nobody"} to the German average of ${show(1000 * line)} ${unit()}. `
    + (same ? `The worst-off district stays at ${show(lowest)}.` : `The worst-off district rises from ${show(lowest)} to ${show(result.lowest)}.`);
}

function drawBays() {
  const order = added.map((_, i) => i).filter((i) => added[i]).sort((a, b) => added[b] - added[a] || a - b);
  $("park-title").textContent = `${order.length} districts get chargers. The plate shows how many.`;
  $("bays").innerHTML = order.slice(0, state.all ? order.length : START_BAYS).map((i) =>
    `<li><span class="plate" role="img" aria-label="${plate[i]}, ${added[i]} new"><i>D</i><b>${plate[i]}</b><em></em><b>${added[i]} E</b></span>`
    + `<strong>${name[i]}</strong><small>${show(rate(i))} today, ${show(rate(i, added[i]))} then</small></li>`).join("");
  $("more").hidden = order.length <= START_BAYS;
  $("more").textContent = state.all ? `Show only the first ${START_BAYS}` : `Show all ${order.length} districts`;
}

function drawReplay() {
  const r = data.results[state.kind].replay, share = (n: number) => (100 * n) / r.people_below_at_start;
  const bar = (label: string, n: number) => `<div><dt>${label}: ${millions(n)}</dt><dd><i style="width:${share(n)}%"></i></dd></div>`;
  $("replay").innerHTML = `<div><p>In the year to 8 December 2026, at least ${whole(r.opened)} ${thing()} opened.
    ${Math.round((100 * r.went_to_districts_already_over) / r.opened)}% of them went to districts that were already at or above the average of a year ago, per resident.</p>
    <p>Bringing every district up to that average would have taken ${whole(r.needed_for_everyone)}. So the number was large enough. The places were different.</p>
    <p>This is hindsight, and operators have good reasons to choose busy places. It shows the size of the gap, not a mistake.</p></div>
    <dl class="bars" aria-label="People lifted to the average of a year ago">${bar("People lifted to that average, as it happened", r.real.people_lifted)}${bar("With the same number, planned", r.planned.people_lifted)}</dl>`;
}

const curveCache = new Map<string, Outcome[]>();
let curveTimer = 0;
function drawCurve() {
  clearTimeout(curveTimer);
  const key = `${state.kind} ${state.per} ${state.budget}`, known = curveCache.get(key);
  if (!known) {
    curveTimer = window.setTimeout(() => {
      curveCache.set(key, Array.from({ length: 11 }, (_, k) => outcome(points, size, people, plan(points, size, people, state.budget, k / 10, line), line)));
      drawCurve();
    }, 150);
    return;
  }
  const W = 420, H = 230, left = 8, right = 14, top = 26, bottom = 46;
  const all = [...known, result];
  const maxX = Math.max(1e6, ...all.map((o) => o.lifted)), minY = Math.min(...all.map((o) => o.lowest)), maxY = Math.max(...all.map((o) => o.lowest));
  const x = (o: Outcome) => left + (o.lifted / maxX) * (W - left - right);
  const y = (o: Outcome) => H - bottom - ((o.lowest - minY) / (maxY - minY || 1)) * (H - top - bottom);
  const chart = svg("svg", { viewBox: `0 0 ${W} ${H}`, role: "group", "aria-label": "People lifted to the average against the rate of the worst-off district" });
  chart.append(svg("path", { d: `M${left} ${top - 8}V${H - bottom + 10}H${W - right}`, fill: "none", stroke: "#9aa5a9" }));
  chart.append(svg("polyline", { points: known.map((o) => `${x(o)},${y(o)}`).join(" "), fill: "none", stroke: "#59636a", "stroke-width": 2 }));
  const label = (text: string, at: Record<string, string | number>) => { const t = svg("text", at); t.textContent = text; chart.append(t); };
  label("0", { x: left, y: H - bottom + 27 });
  label(`${millions(maxX)} people lifted to the average`, { x: W - right, y: H - bottom + 27, "text-anchor": "end" });
  label(`Worst-off district: ${show(maxY)}`, { x: left + 8, y: top - 12 });
  label(show(minY), { x: left + 6, y: H - bottom + 3 });
  known.forEach((o, k) => {
    const hit = svg("circle", { class: "hit", cx: x(o), cy: y(o), r: 14 }), title = svg("title", {});
    title.textContent = `${k * 10}% to the worst-off first: ${millions(o.lifted)} people lifted, worst-off district at ${show(o.lowest)}`;
    hit.append(title);
    hit.addEventListener("click", () => { fairInput.value = String(100 - k * 10); update(); });
    chart.append(svg("circle", { class: "dot", cx: x(o), cy: y(o), r: 4 }), hit);
  });
  const on = svg("circle", { class: "on", cx: x(result), cy: y(result), r: 8 });
  chart.append(on);
  const low = y(result) + 30 > H - bottom; // no room between the dot and the axis
  const roomLeft = x(result) > 90; // the curve bends down to the right, so below left of it is free
  label("Your plan", { class: "now", x: x(result) + (low ? -20 : roomLeft ? -6 : 0), y: y(result) + (low ? 5 : 26), "text-anchor": low || roomLeft ? "end" : "start" });
  $("curve").replaceChildren(chart);
}

function update() {
  const chosen = new FormData(form);
  const kind = chosen.get("kind") as Kind;
  const limit = LIMITS[kind];
  if (kind !== state.kind || !budgetInput.max || budgetInput.max === "100") {
    Object.assign(budgetInput, { min: String(limit.step), max: String(limit.max), step: String(limit.step), value: String(limit.start) });
  }
  Object.assign(state, { kind, per: chosen.get("per") as Per, budget: Number(budgetInput.value), fairness: 1 - Number(fairInput.value) / 100 });
  points = data.columns[state.kind];
  size = data.columns[state.per];
  line = sum(points) / sum(size);
  added = plan(points, size, people, state.budget, state.fairness, line);
  result = outcome(points, size, people, added, line);
  $("budget-out").textContent = whole(state.budget);
  $("fairness-out").textContent = state.fairness === 0 ? "Most people" : state.fairness === 1 ? "Worst-off" : `${Math.round(100 * state.fairness)}% to the worst-off`;
  drawStory();
  drawMap();
  drawBays();
  drawReplay();
  drawCurve();
  if ($<HTMLInputElement>("find").value) find();
}

function drawMap() { areas.forEach((a, i) => a.setAttribute("fill", colour(i))); }

$("intro").textContent = `The official register lists ${whole(sum(data.columns.points))} public charge points, ${(1000 * sum(data.columns.points) / sum(people)).toFixed(1)} for every 1,000 people. `
  + "Some districts have four times that, others a third. Say how many new ones there are and what matters most, and the planner finds the places.";
form.addEventListener("input", update);
form.addEventListener("submit", (event) => event.preventDefault());
document.querySelectorAll<HTMLInputElement>("input[name=when]").forEach((r) => r.addEventListener("change", () => { state.then = r.value === "then"; drawMap(); }));
$("find").addEventListener("input", find);
$("more").addEventListener("click", () => { state.all = !state.all; drawBays(); });
update();
