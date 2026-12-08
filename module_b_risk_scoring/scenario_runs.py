import os
import json
import pandas as pd

POP_PATH = "data/population_per_zone.json"
FLOOD_PATH = "data/flood_input.json"
ROAD_PATH = "data/road_input.json"
OUT_DIR = "scenario_outputs"

# Scenario 3 reuses s2, so only two runs are needed
SCENARIOS = {"s1": 0.5, "s2": 1.0}   # factor applied to Ishita's flood_pct
BASE_WEIGHTS = {"flood": 0.4, "pop": 0.3, "road": 0.2, "rain": 0.1}
RAIN_ADJ = 0.5   # fixed neutral value so every run is reproducible (no live API call)
REQUIRED = {"zone_id", "risk_score", "population_affected",
            "road_accessibility", "priority_rank"}


def load(path):
    with open(path) as f:
        data = json.load(f)
    if isinstance(data, dict):
        data = next(iter(data.values()))
    return pd.DataFrame(data)


def build_inputs(factor):
    pop = load(POP_PATH)
    flood = load(FLOOD_PATH)
    road = load(ROAD_PATH)[["zone_id", "road_accessibility"]]
    df = flood.merge(pop, on="zone_id", how="left").merge(road, on="zone_id", how="left")
    df["flood_pct"] = (df["flood_pct"] * factor).clip(0, 1)
    df["total_population"] = df["total_population"].fillna(0)
    df["road_accessibility"] = df["road_accessibility"].fillna(0.5)
    df["population_affected"] = (df["flood_pct"] * df["total_population"]).round().astype(int)
    max_aff = df["population_affected"].max()
    df["norm_pop"] = df["population_affected"] / max_aff if max_aff > 0 else 0.0
    return df


def score(df, w):
    s = (w["flood"] * df["flood_pct"]
         + w["pop"] * df["norm_pop"]
         + w["road"] * (1 - df["road_accessibility"])
         + w["rain"] * RAIN_ADJ).clip(0, 1).round(2)
    return s


def rank_of(scores):
    return scores.rank(ascending=False, method="first").astype(int)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    inputs = {}

    # ---- risk_s1.json and risk_s2.json (exact schema) ----
    for name, factor in SCENARIOS.items():
        df = build_inputs(factor)
        inputs[name] = df
        df["risk_score"] = score(df, BASE_WEIGHTS)
        df["priority_rank"] = rank_of(df["risk_score"])
        out = df.sort_values("priority_rank")[
            ["zone_id", "risk_score", "population_affected",
             "road_accessibility", "priority_rank"]]
        records = out.to_dict(orient="records")
        for r in records:
            assert set(r) == REQUIRED
        with open(f"{OUT_DIR}/risk_{name}.json", "w") as f:
            json.dump(records, f, indent=2)
        print(f"\n=== risk_{name}.json (flood x {factor}) ===")
        print(out.to_string(index=False))

    # ---- sensitivity.csv: vary each weight by +/-25%, renormalize to sum 1 ----
    rows = []
    for name, df in inputs.items():
        base_score = score(df, BASE_WEIGHTS)
        base_rank = rank_of(base_score)
        variants = [("baseline", dict(BASE_WEIGHTS))]
        for key in BASE_WEIGHTS:
            for label, mult in (("+25%", 1.25), ("-25%", 0.75)):
                w = dict(BASE_WEIGHTS)
                w[key] = w[key] * mult
                total = sum(w.values())
                w = {k: v / total for k, v in w.items()}
                variants.append((f"{key} {label}", w))
        for label, w in variants:
            sc = score(df, w)
            rk = rank_of(sc)
            top3 = ",".join(df.loc[rk.sort_values().index[:3], "zone_id"])
            rows.append({
                "scenario": name, "variant": label,
                "w_flood": round(w["flood"], 3), "w_pop": round(w["pop"], 3),
                "w_road": round(w["road"], 3), "w_rain": round(w["rain"], 3),
                "top3_zones": top3,
                "rank_correlation_vs_baseline": round(rk.corr(base_rank), 3),
                "zones_with_changed_rank": int((rk != base_rank).sum()),
            })
    pd.DataFrame(rows).to_csv(f"{OUT_DIR}/sensitivity.csv", index=False)
    print("\n=== sensitivity.csv ===")
    print(pd.DataFrame(rows).to_string(index=False))
    print(f"\nSaved risk_s1.json, risk_s2.json, sensitivity.csv in {OUT_DIR}/")


if __name__ == "__main__":
    main()