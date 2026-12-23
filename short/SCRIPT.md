# ChokepointAtlas — Short-Equivalent Video Script (45–50 s, 9:16)

> Zero renders or uploads. Every spoken number maps directly to `main/paper/results/study_results.json`.

## Spoken Script (129 words)

What actually happened when global shipping abandoned the Red Sea?

Across eighty-one thousand daily satellite records from twenty-eight world chokepoints, transits through Bab el-Mandeb dropped fifty-three point six percent. Container ships fell sixty-eight point three percent.

Did global trade stop? No. Traffic around the Cape of Good Hope jumped ninety-one point two percent.

Here is the physics catch. Going around Africa adds sixteen roundtrip days at eighteen knots. That absorbs nearly twenty-five percent of loop fleet capacity — and trying to speed up to stay on schedule cubes fuel demand, adding twelve point six five million tonnes of CO₂ a year on diverted containers alone.

Meanwhile, Panama's El Niño drought cut daily transits thirty-one percent — proving water, not just war, rations global trade.

## Number Provenance Map
| Spoken Number | JSON Key (`study_results.json`) | Exact Value |
|---|---|---|
| eighty-one thousand daily records | `exp1_concentration.daily_rows` | `81,508` |
| twenty-eight world chokepoints | `exp1_concentration.n_chokepoints` | `28` |
| fifty-three point six percent | `exp2_red_sea.corridors.bab_el_mandeb.n_total.pct_change` | `-53.6%` |
| sixty-eight point three percent | `exp2_red_sea.corridors.bab_el_mandeb.n_container.pct_change` | `-68.3%` |
| ninety-one point two percent | `exp2_red_sea.corridors.cape_good_hope.n_total.pct_change` | `+91.2%` |
| sixteen roundtrip days | `exp2_red_sea.cube_law_speed_sweep[18kn].extra_days_roundtrip` | `+15.97` |
| nearly twenty-five percent | `exp2_red_sea.cube_law_speed_sweep[18kn].fleet_absorption_pct` | `24.57%` |
| twelve point six five million tonnes | `exp2_red_sea.cube_law_speed_sweep[18kn].annual_extra_co2_mt` | `12.65` |
| thirty-one percent | `exp3_climate.panama_drought_2023_2024_transits.pct_change` | `-31.0%` |
