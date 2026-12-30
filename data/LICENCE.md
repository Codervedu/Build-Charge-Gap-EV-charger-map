The files here are not covered by the MIT licence of the code.

- `districts.geojson`: © EuroGeographics for the administrative boundaries. Taken from
  [Eurostat Nuts2json](https://github.com/eurostat/Nuts2json) (NUTS 2024, 1:3 million) and cut down to Germany.
  [Eurostat's terms](https://ec.europa.eu/eurostat/web/gisco/geodata/statistical-units) allow non-commercial use with this notice.
  The outlines in `docs/data.js` are made from it.
- `districts.csv`: totals per district, worked out for this project from the
  [Ladesäulenregister of the Bundesnetzagentur](https://www.bundesnetzagentur.de/DE/Fachthemen/ElektrizitaetundGas/E-Mobilitaet/start.html)
  (8 December 2026) and from Eurostat (`demo_r_pjangrp3` for residents on 1 January 2025, `tran_r_elvehst` for battery-electric cars in 2025).
- `plates.csv`: the letters on German number plates, typed by hand. Used only as labels.
