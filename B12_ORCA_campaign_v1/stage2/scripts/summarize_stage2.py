#!/usr/bin/env python3
from __future__ import annotations

import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JOBS_DIR = ROOT / "jobs"
RESULTS_DIR = ROOT / "results"
CFG = json.loads((ROOT.parents[0] / "configs" / "stage2_config.json").read_text(encoding="utf-8"))
THRESH = float(CFG["imaginary_threshold_cm1"])
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

energy_re = re.compile(r"FINAL SINGLE POINT ENERGY\s+(-?\d+\.\d+)")
freq_re = re.compile(r"(-?\d+\.\d+)\s*cm(?:\*\*|\^)?-1")

rows = []
validated = []

for jobdir in sorted(JOBS_DIR.glob("validate-*")):
    meta = json.loads((jobdir / "metadata.json").read_text(encoding="utf-8"))
    out_path = jobdir / "output.out"
    status = "failed"
    energy = ""
    imag_count = ""
    lowest_freq = ""
    accepted = False

    if out_path.exists():
        text = out_path.read_text(encoding="utf-8", errors="ignore")
        if "ORCA TERMINATED NORMALLY" in text:
            status = "finished"
        matches = energy_re.findall(text)
        if matches:
            energy = matches[-1]
        freqs = [float(x) for x in freq_re.findall(text)]
        if freqs:
            lowest = min(freqs)
            imag = [f for f in freqs if f < THRESH]
            lowest_freq = f"{lowest:.6f}"
            imag_count = str(len(imag))
            accepted = (status == "finished" and energy != "" and len(imag) == 0)

    row = {
        "job_id": meta["job_id"],
        "source_stage1_job_id": meta["source_stage1_job_id"],
        "template": meta["template"],
        "distance_angstrom": meta["distance_angstrom"],
        "multiplicity": meta["multiplicity"],
        "status": status,
        "energy_hartree": energy,
        "lowest_frequency_cm1": lowest_freq,
        "imaginary_count_below_threshold": imag_count,
        "accepted_minimum": "yes" if accepted else "no",
        "output_path": str(out_path),
    }
    rows.append(row)
    if accepted:
        validated.append(row)

summary_csv = RESULTS_DIR / "summary.csv"
with summary_csv.open("w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=[
            "job_id", "source_stage1_job_id", "template", "distance_angstrom", "multiplicity",
            "status", "energy_hartree", "lowest_frequency_cm1",
            "imaginary_count_below_threshold", "accepted_minimum", "output_path"
        ],
    )
    writer.writeheader()
    writer.writerows(rows)

validated.sort(key=lambda r: float(r["energy_hartree"]))

validated_csv = RESULTS_DIR / "validated_minima.csv"
with validated_csv.open("w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=[
            "rank", "job_id", "source_stage1_job_id", "template", "distance_angstrom", "multiplicity",
            "energy_hartree", "rel_kcal_mol", "lowest_frequency_cm1", "output_path"
        ],
    )
    writer.writeheader()
    if validated:
        e0 = float(validated[0]["energy_hartree"])
        for i, row in enumerate(validated, start=1):
            rel = (float(row["energy_hartree"]) - e0) * 627.509474
            writer.writerow({
                "rank": i,
                "job_id": row["job_id"],
                "source_stage1_job_id": row["source_stage1_job_id"],
                "template": row["template"],
                "distance_angstrom": row["distance_angstrom"],
                "multiplicity": row["multiplicity"],
                "energy_hartree": row["energy_hartree"],
                "rel_kcal_mol": f"{rel:.6f}",
                "lowest_frequency_cm1": row["lowest_frequency_cm1"],
                "output_path": row["output_path"],
            })

best_json = RESULTS_DIR / "best_verified_minimum.json"
if validated:
    best_json.write_text(json.dumps(validated[0], indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
else:
    best_json.write_text(json.dumps({"note": "No validated minima without hard imaginary frequencies yet."}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

print(f"Wrote {summary_csv}")
print(f"Wrote {validated_csv}")
print(f"Wrote {best_json}")
