#!/usr/bin/env python3
from __future__ import annotations

import csv
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STAGE1 = ROOT / "stage1"
STAGE2 = ROOT / "stage2"

stage2_cfg = json.loads((ROOT / "configs" / "stage2_config.json").read_text(encoding="utf-8"))
stage1_cfg = json.loads((ROOT / "configs" / "stage1_config.json").read_text(encoding="utf-8"))

top_n = int(stage2_cfg["top_n_from_stage1"])
top_path = STAGE1 / "results" / "top_finished.csv"
if not top_path.exists():
    raise SystemExit(f"Missing {top_path}. Run stage1 summarize first.")

rows = list(csv.DictReader(top_path.open(encoding="utf-8")))
selected = rows[:top_n]

jobs_dir = STAGE2 / "jobs"
jobs_dir.mkdir(parents=True, exist_ok=True)

for old in jobs_dir.glob("validate-*"):
    if old.is_dir():
        shutil.rmtree(old)

method_line = stage2_cfg["method_line"]
maxcore_mb = int(stage2_cfg["maxcore_mb"])
charge = int(stage1_cfg["charge"])

for idx, row in enumerate(selected, start=1):
    src_job = STAGE1 / "jobs" / row["job_id"]
    src_xyz = src_job / "input.xyz"
    if not src_xyz.exists():
        continue
    job_id = f"validate-{idx:03d}-{row['job_id']}"
    jobdir = jobs_dir / job_id
    jobdir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src_xyz, jobdir / "start.xyz")
    mult = int(row["multiplicity"])
    inp = (
        f"{method_line}\n"
        f"%maxcore {maxcore_mb}\n"
        "%pal\n"
        "  nprocs 1\n"
        "end\n\n"
        f"* xyzfile {charge} {mult} start.xyz\n"
    )
    (jobdir / "input.inp").write_text(inp, encoding="utf-8")
    meta = {
        "job_id": job_id,
        "source_stage1_job_id": row["job_id"],
        "template": row["template"],
        "distance_angstrom": float(row["distance_angstrom"]),
        "multiplicity": mult,
    }
    (jobdir / "metadata.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

print(f"Generated {len(selected)} stage2 validation jobs in {jobs_dir}")
