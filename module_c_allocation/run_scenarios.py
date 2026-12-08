"""Run baseline vs optimized allocation on the 3 Phase 2 scenarios and write the results.

Scenarios (shared/scenarios.json):
  1 Moderate flood                    -> Person B's risk_s1.json, full fleet
  2 Severe flood                      -> Person B's risk_s2.json, full fleet
  3 Severe flood + fewer resources    -> Person B's risk_s2.json, HALF the fleet

Fleet rule for scenario 3: for each resource type keep ceil(count x resource_multiplier)
of the resources (at least 1), in their original order. With 5/8/3 this gives 3/4/2.

Outputs (in module_c_allocation/scenario_outputs/):
  allocation_s1.json, allocation_s2.json, allocation_s3.json   (optimized, schema 3)
  results.md                                                    (comparison table)

Run from the repo root:
  python module_c_allocation/run_scenarios.py --risk-s1 PATH --risk-s2 PATH
"""
import argparse
import json
import math
from pathlib import Path

from allocation_common import HERE, evaluate, load_resources, load_zones, save_json, to_schema_output
from baseline import run_baseline
from allocate import run_optimized

ROOT = HERE.parent
OUT = HERE / "scenario_outputs"
DEFAULT_SCENARIOS = [
    {"id": 1, "name": "Moderate flood", "flood_multiplier": 0.5, "resource_multiplier": 1.0},
    {"id": 2, "name": "Severe flood", "flood_multiplier": 1.0, "resource_multiplier": 1.0},
    {"id": 3, "name": "Severe flood + fewer resources", "flood_multiplier": 1.0, "resource_multiplier": 0.5},
]


def load_scenarios():
    path = ROOT / "shared" / "scenarios.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))["scenarios"]
    print("NOTE: shared/scenarios.json not found, using the built-in copy of the 3 scenarios.")
    return DEFAULT_SCENARIOS


def scale_fleet(resources, multiplier):
    """Keep ceil(count x multiplier) resources of each type (min 1), preserving the original order."""
    if multiplier >= 1:
        return list(resources)
    keep = set()
    for rtype in dict.fromkeys(r["type"] for r in resources):
        group = [r for r in resources if r["type"] == rtype]
        n = max(1, math.ceil(len(group) * multiplier))
        keep.update(r["resource_id"] for r in group[:n])
    return [r for r in resources if r["resource_id"] in keep]


def zones_covered(result):
    return sum(1 for p in result["per_zone"] if p["covered"] > 1e-9)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--risk-s1", required=True, help="Person B's risk_s1.json (moderate flood)")
    ap.add_argument("--risk-s2", required=True, help="Person B's risk_s2.json (severe flood; also used for scenario 3)")
    ap.add_argument("--resources", default=None, help="resources.json (default: module_c_allocation/resources.json)")
    ap.add_argument("--note", default="Risk inputs: Person B's scenario outputs. Fleet and modelling constants are assumptions (see allocation_common.py).",
                    help="one-line description of the inputs, written into results.md")
    args = ap.parse_args()

    full_fleet = load_resources(args.resources)
    risk_files = {1: args.risk_s1, 2: args.risk_s2, 3: args.risk_s2}
    OUT.mkdir(exist_ok=True)

    rows = []
    for sc in load_scenarios():
        sid = sc["id"]
        zones = load_zones(risk_files[sid])
        fleet = scale_fleet(full_fleet, sc["resource_multiplier"])
        base_assign = run_baseline(zones, fleet)
        opt_assign = run_optimized(zones, fleet)
        base = evaluate(base_assign, zones, fleet)
        opt = evaluate(opt_assign, zones, fleet)
        gain = 100 * (opt["objective"] - base["objective"]) / base["objective"] if base["objective"] else 0.0
        save_json(to_schema_output(opt_assign, fleet), OUT / f"allocation_s{sid}.json")
        rows.append({"id": sid, "name": sc["name"], "fleet": len(fleet), "base": base, "opt": opt, "gain": gain})
        print(f"[S{sid}] {sc['name']}: fleet={len(fleet)}  baseline={base['objective']:.2f}  "
              f"optimized={opt['objective']:.2f}  improvement={gain:.1f}%")

    lines = ["# Allocation results: optimized (ILP) vs greedy baseline", "", args.note, "",
             "Objective = sum over zones of risk_score x people covered (higher is better).", "",
             "| Scenario | Baseline | Optimized | % improvement |", "|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['id']}. {r['name']} | {r['base']['objective']:.2f} | {r['opt']['objective']:.2f} | {r['gain']:.1f}% |")
    lines += ["", "Details (baseline / optimized):", "",
              "| Scenario | Resources in fleet | Resources used | Zones covered | People covered |", "|---|---|---|---|---|"]
    for r in rows:
        b, o = r["base"], r["opt"]
        lines.append(f"| {r['id']}. {r['name']} | {r['fleet']} | {b['resources_used']} / {o['resources_used']} | "
                     f"{zones_covered(b)} / {zones_covered(o)} | {b['total_covered']:.1f} / {o['total_covered']:.1f} "
                     f"(of {o['total_need']:.1f} needed) |")
    flat = [r for r in rows if r["gain"] < 0.05]
    if flat:
        ids = ", ".join(str(r["id"]) for r in flat)
        lines += ["", f"Note: in scenario(s) {ids} the optimized method gives no improvement; both methods choose "
                      "essentially the same assignment (for example when one zone's need exceeds the whole fleet)."]
    (OUT / "results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {OUT / 'results.md'} and allocation_s1/s2/s3.json")


if __name__ == "__main__":
    main()