# Allocation results: optimized (ILP) vs greedy baseline

**Input provenance:** Risk scores, affected population, and road accessibility are taken from Person B's scenario output files (`risk_s1.json` and `risk_s2.json`). These files contain zone-level risk data for the moderate and severe flood scenarios. The underlying flood-data source (including whether a demo chip was used) is not specified in the JSON files. Fleet sizes and modelling constants are assumptions (see `allocation_common.py`).

Objective = sum over zones of risk_score × people covered (higher is better).

| Scenario | Baseline | Optimized | % improvement |
|---|---:|---:|---:|
| 1. Moderate flood | 71.72 | 73.42 | 2.4% |
| 2. Severe flood | 88.44 | 91.87 | 3.9% |
| 3. Severe flood + fewer resources | 54.00 | 56.08 | 3.9% |

**Details (baseline / optimized):**

| Scenario | Resources in fleet | Resources used | Zones covered | People covered |
|---|---:|---:|---:|---:|
| 1. Moderate flood | 16 | 16 / 16 | 2 / 3 | 106.3 / 125.4 (of 476.5 needed) |
| 2. Severe flood | 16 | 16 / 16 | 2 / 3 | 106.3 / 125.4 (of 953.1 needed) |
| 3. Severe flood + fewer resources | 9 | 9 / 9 | 2 / 3 | 64.8 / 75.1 (of 953.1 needed) |