# Charge Gap

Say how many new EV chargers Germany gets and what matters most, and Charge Gap picks the districts.

![A map of the 400 German districts. As the priority moves from the worst-off districts to the most people, the dark orange districts come back and more of the map turns blue.](docs/demo.gif)

**[Try the planner in your browser](https://codervedu.github.io/Build-Charge-Gap-EV-charger-map/)**, or run it from a clone, with Python 3.11 or later:

```bash
git clone https://github.com/Codervedu/Build-Charge-Gap-EV-charger-map
cd Build-Charge-Gap-EV-charger-map
pip install -r requirements.txt
python -m gap.plan --chargers 10000 --fairness 0.5
```

The web page also works offline: open [`docs/index.html`](docs/index.html) in your browser.

## Who this helps

On 8 December 2026 the official register listed 216,460 public charge points with 9.7 GW of power. EU law asks for
[1.3 kW per battery-electric car and 0.8 kW per plug-in hybrid](https://nationale-leitstelle.de/en/bestand-ausbau/afir/). Even if all
[3.6 million](https://ecomento.de/2026/11/05/vda-e-ladenetzranking-verhaeltnis-von-oeffentlichen-ladepunkten-zu-e-autos-stagniert/) such cars were battery-electric, that
would be 4.7 GW. So the country as a whole has enough on paper. The chargers are just spread unevenly: Ingolstadt has 10.9 points per 1,000 residents, the district of Kusel 0.9.

This project is for

- **towns and districts** that want to see where they stand, and which neighbours are in the same position;
- **people who write funding rules**, because it shows how much the goal decides the winners;
- **anyone learning** data cleaning, maps and optimisation.

It is a study, not a siting tool. It says "this district", never "this street"; see [Limits](#limits).

## One example

There are 10,000 new charge points. Who gets them? The yardstick is today's German average, 2.59 charge points per 1,000 residents.
246 districts with 52.1 million people are below it.

| How the 10,000 are placed | People lifted to the average | Worst-off district afterwards |
|---|---:|---:|
| Like the chargers of the past year | 4.5 million | 0.88 |
| In proportion to residents | 4.7 million | 0.98 |
| **Goal: most people** | **30.5 million** | 0.87 |
| **Half and half** | 20.5 million | 1.87 |
| **Goal: worst-off first** | 0 | **2.10** |

Neither end is "right":

- **"Most people" helps those who are nearly there.** Lifting Dortmund from 2.32 to 2.59 takes 163 chargers and counts for 600,000 people. Kusel gets nothing.
- **"Worst-off first" lifts nobody to the average.** It spreads the chargers so well that all 146 districts end up at about 2.1.
- **A mix is cheap.** Giving half to the worst-off keeps two thirds of the people and more than doubles the lowest rate.

This is worth knowing whenever a funding programme counts "districts above a threshold": the target rewards the easy cases.

## What if the past year had been planned like this?

The register gives an opening date for every charger, so the map can go back one year.

- At least 29,254 charge points opened in the year to 8 December 2026. 46% of them went to districts that were already at or above the average of a year before.
- They lifted 15.1 million of the 52.3 million people below that average.
- Bringing **every** district up to it would have taken 27,153. The number was large enough; the places were different.

This is hindsight. Operators choose places where chargers get used, and they have to. It measures the gap, not a mistake.

## How fragile is the answer?

Change the question a little and see who stays on the list:

| Change | What happens |
|---|---|
| Per electric car instead of per resident | Of the 122 districts chosen under "most people", 66 are still chosen. Under "worst-off first", 95 of 146. |
| Eastern Germany, without Berlin | 68 of its 75 districts are below the average per resident, but only 12 per electric car. |
| Count half of each neighbour's chargers and residents too | Of the 246 districts below the average, 198 stay below. |

**The second line is the most important result here.** In the east there are few chargers for the residents, but also few electric cars. Is that enough chargers, or the reason
for so few cars? This data cannot tell. Whoever picks the yardstick picks the winners, so the page lets you switch.

## How it works

```
register.py ─┐
             ├─► districts.py ──► planner.py ──► evaluate.py
geo.py ──────┘   one row per      who gets        compare, replay
Eurostat ────┘   district         how many        the past year
```

**Cleaning.** The register has four traps:

1. Some 14,000 rows look like duplicates: they repeat another row in everything but the id. They are real: twenty of the same charger in one car park. Removing them would lose 12% of the devices.
   Only 122 rows repeat an id, and those are dropped.
2. A "fast" device can also have a slow plug. Counting plug by plug gives 57,703 fast points, not 62,111.
3. The register and Eurostat spell district names differently ("Landkreis Region Hannover"). No list of spellings is needed: for every name, the code looks where its
   chargers stand and takes the district that contains most of them. This gives a perfect one-to-one match, with one exception.
4. That exception is Hanau, which left its district on 1 January 2026. Eurostat still counts them together, so the code does too.

**Optimising.** The two goals need two algorithms, both in [`planner.py`](gap/planner.py):

- *Worst-off first* is a queue: give one charger to the district with the lowest rate, put it back, repeat.
- *Most people* is a knapsack problem. Each district below the average has a price (the chargers it is missing) and a value (its residents). Taking the best value for money first is not always
  best, so `most_people()` solves it exactly with dynamic programming. A test compares it with an independent solver.
- The slider spends a share on the first goal and the rest on the second.

The page runs the same planner in TypeScript, in about 10 milliseconds. A test checks that both versions make identical plans in 42 cases.

## Try this next

1. **Set another yardstick.** Pass your own `line` to `plan()`, such as 4 per 1,000 residents. How does the list change?
2. **Fund states, not districts.** Give each state a fixed share of the chargers, then plan inside each state. How many people does that rule cost?
3. **Go one level down.** The register has coordinates. Find the largest distance to a fast charger inside one district you know.

## Limits

- **The average is a yardstick, not a need.** Nobody knows how many chargers a district needs. Where most people have a garage, fewer public ones are enough.
- **Residents are a rough stand-in for demand.** Traffic, tourism, motorways and private chargers are missing. So are cost and grid capacity.
- **Electric cars are estimated per district.** Eurostat publishes them for 38 larger regions, and this project shares them out by residents. Company cars registered at a head office distort this too.
- **A district is large.** One town can have all the chargers while the villages around it have none.
- **The register is incomplete.** It holds only chargers whose paperwork is finished. In the replay, chargers that were taken down are missing, and the newest are not in yet.
- **1,848 devices (1.5%) have coordinates outside the district they name**, partly because the borders are simplified. The name was used.

## Run everything yourself

The totals per district are in the repository. The comparisons take a few seconds:

```bash
python -m gap.evaluate                   # results/results.json
python -m gap.export                     # data for the web page
pip install -r requirements-test.txt && python -m pytest
cd web && npm ci && npm run build && npm test   # needs Node.js 22.18 or later
```

`python -m gap.districts` downloads the register (60 MB) and the Eurostat tables and rebuilds [`data/districts.csv`](data/districts.csv). For a newer register, change `DATE` in `districts.py`.

## Similar projects

The [Ladesäulenkarte](https://www.bundesnetzagentur.de/ladesaeulenkarte) is the official map of every charger. The VDA publishes a
[ranking of districts](https://www.vda.de/en/press/press-releases/2025/251104_PM_VDA_E-Charging_Network_Ranking) by cars per charge point. Researchers have worked on
[exact locations](https://www.mdpi.com/2032-6653/13/6/94). This project asks the question in between, and shows how the answer depends on the goal.

## Sources and licences

- Code: [MIT](LICENSE).
- Chargers: Bundesnetzagentur, Ladesäulenregister, 8 December 2026. The download page names no licence for the file. The agency has
  [referred to CC BY 4.0](https://wiki.openstreetmap.org/wiki/DE:Permissions/Ladesaeulen) in a letter to OpenStreetMap. This repository holds only totals per district, not the register itself.
- Residents (1 January 2025) and battery-electric cars (2025): Eurostat, `demo_r_pjangrp3` and `tran_r_elvehst`.
- District borders: © EuroGeographics for the administrative boundaries, via [Nuts2json](https://github.com/eurostat/Nuts2json). **Non-commercial use only**; see [`data/LICENCE.md`](data/LICENCE.md).
- Font: Barlow, [SIL Open Font License](docs/fonts/OFL.txt).

This is a private learning project. It has no connection to these organisations.
