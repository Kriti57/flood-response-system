import json
from pathlib import Path

root = Path(__file__).parent.parent
flood = json.loads((root / "module_a_flood_detection" / "outputs" /
                    "sample_output_DEMO_sen1floods11_chip.json.json").read_text(encoding="utf-8"))
scenarios = json.loads((root / "shared" / "scenarios.json").read_text(encoding="utf-8"))["scenarios"]

out_dir = Path(__file__).parent / "results"
out_dir.mkdir(exist_ok=True)

for s in scenarios:
    rows = [
        {
            "zone_id": z["zone_id"],
            "flood_pct": round(min(1.0, z["flood_pct"] * s["flood_multiplier"]), 4),
            "mask_confidence": z["mask_confidence"],
        }
        for z in flood
    ]
    path = out_dir / f"flood_s{s['id']}.json"
    path.write_text(json.dumps(rows, indent=2), encoding="utf-8")
    print(f"Wrote {path.name} ({s['name']})")