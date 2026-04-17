#!/usr/bin/env python3
from __future__ import annotations

import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JOBS_DIR = ROOT / "jobs"
RESULTS_DIR = ROOT / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

energy_re = re.compile(r"FINAL SINGLE POINT ENERGY\s+(-?\d+\.\d+)")

rows = []
for jobdir in sorted(JOBS_DIR.glob("job-*")):
    meta = json.loads((jobdir / "metadata.json").read_text(encoding="utf-8"))
    out_path = jobdir / "output.out"
    status = "failed"
    energy = ""
    if out_path.exists():
        text = out_path.read_text(encoding="utf-8", errors="ignore")
        if "ORCA TERMINATED NORMALLY" in text:
            status = "finished"
        matches = energy_re.findall(text)
        if matches:
            energy = matches[-1]
    rows.append({
        "job_id": meta["job_id"],
        "template": meta["template"],
        "distance_angstrom": meta["distance_angstrom"],
        "multiplicity": meta["multiplicity"],
        "status": status,
        "energy_hartree": energy,
        "output_path": str(out_path),
    })

summary_csv = RESULTS_DIR / "summary.csv"
with summary_csv.open("w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=["job_id", "template", "distance_angstrom", "multiplicity", "status", "energy_hartree", "output_path"])
    writer.writeheader()
    writer.writerows(rows)

finished = [r for r in rows if r["status"] == "finished" and r["energy_hartree"] != ""]
finished.sort(key=lambda r: float(r["energy_hartree"]))

top_csv = RESULTS_DIR / "top_finished.csv"
with top_csv.open("w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=["rank", "job_id", "template", "distance_angstrom", "multiplicity", "energy_hartree", "rel_kcal_mol", "output_path"])
    writer.writeheader()
    if finished:
        e0 = float(finished[0]["energy_hartree"])
        for i, row in enumerate(finished, start=1):
            rel = (float(row["energy_hartree"]) - e0) * 627.509474
            writer.writerow({
                "rank": i,
                "job_id": row["job_id"],
                "template": row["template"],
                "distance_angstrom": row["distance_angstrom"],
                "multiplicity": row["multiplicity"],
                "energy_hartree": row["energy_hartree"],
                "rel_kcal_mol": f"{rel:.6f}",
                "output_path": row["output_path"],
            })

best_json = RESULTS_DIR / "best_stage1.json"
if finished:
    best = dict(finished[0])
    best_json.write_text(json.dumps(best, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
else:
    best_json.write_text(json.dumps({"note": "No finished jobs with parsed energy yet."}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

print(f"Wrote {summary_csv}")
print(f"Wrote {top_csv}")
print(f"Wrote {best_json}")
