#!/usr/bin/env python3
from __future__ import annotations

import json
import math
from itertools import product
from pathlib import Path

STAGE1_CONFIG = {
    "system_name": "B12 neutral cluster broad scan",
    "charge": 0,
    "multiplicities": [1, 3, 5],
    "distances_angstrom": [1.5, 1.7, 1.9, 2.1, 2.3],
    "maxcore_mb": 2500,
    "method_line": "! r2SCAN-3c TightSCF Opt",
}

STAGE2_CONFIG = {
    "top_n_from_stage1": 12,
    "maxcore_mb": 2500,
    "method_line": "! r2SCAN-3c TightSCF TightOpt NumFreq",
    "imaginary_threshold_cm1": -20.0,
}

PHI = (1.0 + math.sqrt(5.0)) / 2.0


def scale(coords, factor):
    return [(x * factor, y * factor, z * factor) for x, y, z in coords]


def regular_polygon(n: int, edge: float, z: float = 0.0, phase: float = 0.0):
    radius = edge / (2.0 * math.sin(math.pi / n))
    pts = []
    for i in range(n):
        a = phase + 2.0 * math.pi * i / n
        pts.append((radius * math.cos(a), radius * math.sin(a), z))
    return pts


def linear_chain(d: float):
    return [(i * d, 0.0, 0.0) for i in range(12)]


def zigzag_chain(d: float):
    pts = []
    for i in range(12):
        y = 0.35 * d if i % 2 else -0.35 * d
        pts.append((i * d, y, 0.0))
    return pts


def ring12(d: float):
    return regular_polygon(12, d)


def double_ring_6_6(d: float):
    top = regular_polygon(6, d, z=0.55 * d, phase=0.0)
    bottom = regular_polygon(6, d, z=-0.55 * d, phase=math.pi / 6.0)
    return top + bottom


def hexagonal_prism(d: float):
    top = regular_polygon(6, d, z=0.70 * d, phase=0.0)
    bottom = regular_polygon(6, d, z=-0.70 * d, phase=0.0)
    return top + bottom


def planar_grid_3x4(d: float):
    pts = []
    for iy in range(3):
        for ix in range(4):
            x = ix * d + (0.5 * d if iy % 2 else 0.0)
            y = iy * 0.87 * d
            pts.append((x, y, 0.0))
    return pts


def bowl_grid_3x4(d: float):
    pts = []
    for iy in range(3):
        for ix in range(4):
            x = ix * d + (0.5 * d if iy % 2 else 0.0)
            y = iy * 0.87 * d
            z = 0.18 * d * ((ix - 1.5) ** 2 + (iy - 1.0) ** 2)
            pts.append((x, y, z))
    return pts


def icosahedron(d: float):
    raw = []
    for s1 in (-1.0, 1.0):
        for s2 in (-1.0, 1.0):
            raw.append((0.0, s1, s2 * PHI))
            raw.append((s1, s2 * PHI, 0.0))
            raw.append((s1 * PHI, 0.0, s2))
    return scale(raw, d / 2.0)


def cuboctahedron(d: float):
    raw = []
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            raw.append((sx, sy, 0.0))
            raw.append((sx, 0.0, sy))
            raw.append((0.0, sx, sy))
    return scale(raw, d / math.sqrt(2.0))


TEMPLATES = {
    "linear_chain": linear_chain,
    "zigzag_chain": zigzag_chain,
    "ring12": ring12,
    "double_ring_6_6": double_ring_6_6,
    "hexagonal_prism": hexagonal_prism,
    "planar_grid_3x4": planar_grid_3x4,
    "bowl_grid_3x4": bowl_grid_3x4,
    "icosahedron": icosahedron,
    "cuboctahedron": cuboctahedron,
}


def center_coords(coords):
    xs = [p[0] for p in coords]
    ys = [p[1] for p in coords]
    zs = [p[2] for p in coords]
    cx = sum(xs) / len(xs)
    cy = sum(ys) / len(ys)
    cz = sum(zs) / len(zs)
    return [(x - cx, y - cy, z - cz) for x, y, z in coords]


def xyz_text(coords):
    lines = ["12", "B12 generated geometry"]
    for x, y, z in center_coords(coords):
        lines.append(f"B {x: .8f} {y: .8f} {z: .8f}")
    return "\n".join(lines) + "\n"


def stage1_input(method_line: str, maxcore_mb: int, charge: int, mult: int):
    return (
        f"{method_line}\n"
        f"%maxcore {maxcore_mb}\n"
        "%pal\n"
        "  nprocs 1\n"
        "end\n\n"
        f"* xyzfile {charge} {mult} input.xyz\n"
    )


RUN_STAGE1 = r'''#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ORCA_BIN="${ORCA_BIN:-/opt/orca/orca}"
WORKERS="${WORKERS:-2}"

echo "Using ORCA_BIN=$ORCA_BIN"
echo "Using WORKERS=$WORKERS"
echo "Stable mode: nprocs=1 per job"

run_one() {
  local jobdir="$1"
  local out="$jobdir/output.out"
  if grep -q "ORCA TERMINATED NORMALLY" "$out" 2>/dev/null; then
    echo "Skipping $(basename "$jobdir"): already finished"
    return 0
  fi
  echo "=== Running $(basename "$jobdir") ==="
  (
    cd "$jobdir"
    "$ORCA_BIN" input.inp > output.out 2>&1
  )
}
export -f run_one

find "$ROOT_DIR/jobs" -mindepth 1 -maxdepth 1 -type d -name 'job-*' | sort \
  | xargs -I{} -P "$WORKERS" bash -lc 'run_one "$@"' _ {}

python3 "$ROOT_DIR/scripts/summarize_stage1.py"
'''

RUN_STAGE2 = r'''#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ORCA_BIN="${ORCA_BIN:-/opt/orca/orca}"
WORKERS="${WORKERS:-2}"

echo "Using ORCA_BIN=$ORCA_BIN"
echo "Using WORKERS=$WORKERS"
echo "Stable mode stage2: nprocs=1 per job"

run_one() {
  local jobdir="$1"
  local out="$jobdir/output.out"
  if grep -q "ORCA TERMINATED NORMALLY" "$out" 2>/dev/null; then
    echo "Skipping $(basename "$jobdir"): already finished"
    return 0
  fi
  echo "=== Running $(basename "$jobdir") ==="
  (
    cd "$jobdir"
    "$ORCA_BIN" input.inp > output.out 2>&1
  )
}
export -f run_one

find "$ROOT_DIR/jobs" -mindepth 1 -maxdepth 1 -type d -name 'validate-*' | sort \
  | xargs -I{} -P "$WORKERS" bash -lc 'run_one "$@"' _ {}

python3 "$ROOT_DIR/scripts/summarize_stage2.py"
'''

SUMMARIZE_STAGE1 = r'''#!/usr/bin/env python3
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
'''

GENERATE_STAGE2 = r'''#!/usr/bin/env python3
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
'''

SUMMARIZE_STAGE2 = r'''#!/usr/bin/env python3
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
'''

README_GENERATED = """# B12 ORCA campaign (generated)

This folder was generated by `B12_campaign_generator/make_b12_campaign.py`.

- stage1: broad scan over several B12 motifs, distance grid, and multiplicities
- stage2: validation of the lowest-energy stage1 candidates with `NumFreq`
- accepted minima are those without frequencies below the configured threshold

Recommended on your 8 vCPU / 24 GB VPS:
- start with `WORKERS=2`
- ORCA in serial per job (`nprocs 1`)
- run under `tmux`

## Run

```bash
cd /root/B12_ORCA_campaign_v1/stage1
ORCA_BIN=/opt/orca/orca WORKERS=2 bash scripts/run_stage1_parallel_safe.sh | tee stage1_run.log

cd /root/B12_ORCA_campaign_v1
python3 stage2/scripts/generate_stage2_from_stage1.py

cd /root/B12_ORCA_campaign_v1/stage2
ORCA_BIN=/opt/orca/orca WORKERS=2 bash scripts/run_stage2_parallel_safe.sh | tee stage2_run.log
```
"""


def main():
    out = Path("B12_ORCA_campaign_v1").resolve()
    configs_dir = out / "configs"
    stage1 = out / "stage1"
    stage2 = out / "stage2"
    for p in [
        configs_dir,
        stage1 / "jobs",
        stage1 / "scripts",
        stage1 / "results",
        stage2 / "jobs",
        stage2 / "scripts",
        stage2 / "results",
    ]:
        p.mkdir(parents=True, exist_ok=True)

    (configs_dir / "stage1_config.json").write_text(json.dumps(STAGE1_CONFIG, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (configs_dir / "stage2_config.json").write_text(json.dumps(STAGE2_CONFIG, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (out / "README.md").write_text(README_GENERATED, encoding="utf-8")

    job_counter = 1
    for template_name, distance, mult in product(TEMPLATES.keys(), STAGE1_CONFIG["distances_angstrom"], STAGE1_CONFIG["multiplicities"]):
        coords = TEMPLATES[template_name](float(distance))
        job_id = f"job-{job_counter:04d}"
        job_counter += 1
        jobdir = stage1 / "jobs" / job_id
        jobdir.mkdir(parents=True, exist_ok=True)
        (jobdir / "input.xyz").write_text(xyz_text(coords), encoding="utf-8")
        (jobdir / "input.inp").write_text(
            stage1_input(
                STAGE1_CONFIG["method_line"],
                int(STAGE1_CONFIG["maxcore_mb"]),
                int(STAGE1_CONFIG["charge"]),
                int(mult),
            ),
            encoding="utf-8",
        )
        meta = {
            "job_id": job_id,
            "template": template_name,
            "distance_angstrom": float(distance),
            "multiplicity": int(mult),
        }
        (jobdir / "metadata.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    (stage1 / "scripts" / "run_stage1_parallel_safe.sh").write_text(RUN_STAGE1, encoding="utf-8")
    (stage1 / "scripts" / "summarize_stage1.py").write_text(SUMMARIZE_STAGE1, encoding="utf-8")
    (stage2 / "scripts" / "generate_stage2_from_stage1.py").write_text(GENERATE_STAGE2, encoding="utf-8")
    (stage2 / "scripts" / "run_stage2_parallel_safe.sh").write_text(RUN_STAGE2, encoding="utf-8")
    (stage2 / "scripts" / "summarize_stage2.py").write_text(SUMMARIZE_STAGE2, encoding="utf-8")

    print(f"Generated campaign at: {out}")
    print(f"Stage1 jobs: {job_counter - 1}")
    print("Recommended first run: ORCA_BIN=/opt/orca/orca WORKERS=2 bash stage1/scripts/run_stage1_parallel_safe.sh")


if __name__ == "__main__":
    main()
