from __future__ import annotations

from pathlib import Path
from typing import Iterable

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parent
CAMPAIGN_DIR = ROOT / "B12_ORCA_campaign_v1"
ASSETS_DIR = ROOT / "report_assets"
FIGURES_DIR = ASSETS_DIR / "figures"
STRUCTURES_DIR = ASSETS_DIR / "structures"
TABLES_DIR = ASSETS_DIR / "tables"

HARTREE_TO_KCAL_MOL = 627.509474


def ensure_dirs() -> None:
    for path in (ASSETS_DIR, FIGURES_DIR, STRUCTURES_DIR, TABLES_DIR):
        path.mkdir(parents=True, exist_ok=True)


def read_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(path)


def numeric(df: pd.DataFrame, columns: Iterable[str]) -> pd.DataFrame:
    result = df.copy()
    for column in columns:
        result[column] = pd.to_numeric(result[column], errors="coerce")
    return result


def rel_kcal(values: pd.Series, reference: float) -> pd.Series:
    return (values - reference) * HARTREE_TO_KCAL_MOL


def setup_matplotlib() -> None:
    plt.style.use("seaborn-v0_8-whitegrid")
    plt.rcParams["figure.dpi"] = 160
    plt.rcParams["savefig.dpi"] = 220
    plt.rcParams["axes.titlesize"] = 12
    plt.rcParams["axes.labelsize"] = 10
    plt.rcParams["legend.fontsize"] = 9


def load_inputs() -> dict[str, pd.DataFrame]:
    stage1_summary = numeric(
        read_csv(CAMPAIGN_DIR / "stage1" / "results" / "summary.csv"),
        ["distance_angstrom", "multiplicity", "energy_hartree"],
    )
    stage1_top = numeric(
        read_csv(CAMPAIGN_DIR / "stage1" / "results" / "top_finished.csv"),
        ["distance_angstrom", "multiplicity", "energy_hartree", "rel_kcal_mol", "rank"],
    )
    stage2_summary = numeric(
        read_csv(CAMPAIGN_DIR / "stage2" / "results" / "summary.csv"),
        [
            "distance_angstrom",
            "multiplicity",
            "energy_hartree",
            "lowest_frequency_cm1",
            "imaginary_count_below_threshold",
        ],
    )
    stage2_validated = numeric(
        read_csv(CAMPAIGN_DIR / "stage2" / "results" / "validated_minima.csv"),
        ["distance_angstrom", "multiplicity", "energy_hartree", "rel_kcal_mol", "lowest_frequency_cm1", "rank"],
    )
    return {
        "stage1_summary": stage1_summary,
        "stage1_top": stage1_top,
        "stage2_summary": stage2_summary,
        "stage2_validated": stage2_validated,
    }


def plot_stage1_outcomes(stage1_summary: pd.DataFrame) -> None:
    finished = stage1_summary["status"].eq("finished")
    stage1_finished = stage1_summary.loc[finished]
    order = (
        stage1_finished.groupby("template", as_index=False)["energy_hartree"].min()
        .sort_values("energy_hartree")
        .loc[:, "template"]
        .tolist()
    )
    counts = stage1_summary.assign(
        outcome=np.where(stage1_summary["status"].eq("finished"), "finished", "failed")
    ).groupby(["template", "outcome"]).size().unstack(fill_value=0)
    counts = counts.reindex(order)

    fig, ax = plt.subplots(figsize=(9, 4.8))
    ax.bar(counts.index, counts["finished"], label="Успешно", color="#4C956C")
    ax.bar(counts.index, counts["failed"], bottom=counts["finished"], label="Failed", color="#C44E52")
    ax.set_title("Stage 1: число успешных и failed-задач по мотивам")
    ax.set_ylabel("Число задач")
    ax.set_xlabel("Структурный мотив")
    ax.tick_params(axis="x", rotation=35)
    ax.legend()
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "stage1_motif_outcomes.png", bbox_inches="tight")
    plt.close(fig)


def plot_stage1_best_by_template(stage1_summary: pd.DataFrame) -> None:
    stage1_finished = stage1_summary.loc[stage1_summary["status"].eq("finished")].copy()
    stage1_best = stage1_finished.groupby("template", as_index=False)["energy_hartree"].min()
    global_best = stage1_best["energy_hartree"].min()
    stage1_best["rel_kcal_mol"] = rel_kcal(stage1_best["energy_hartree"], global_best)
    stage1_best = stage1_best.sort_values("rel_kcal_mol")

    fig, ax = plt.subplots(figsize=(8.6, 4.8))
    ax.barh(stage1_best["template"], stage1_best["rel_kcal_mol"], color="#5B8E7D")
    ax.invert_yaxis()
    ax.set_title("Stage 1: лучшая относительная энергия по мотивам")
    ax.set_xlabel("Относительная энергия, kcal/mol")
    ax.set_ylabel("Мотив")
    for i, value in enumerate(stage1_best["rel_kcal_mol"]):
        ax.text(value + 0.4, i, f"{value:.3f}", va="center", fontsize=8)
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "stage1_best_energy_by_template.png", bbox_inches="tight")
    plt.close(fig)


def plot_stage1_energy_vs_distance(stage1_summary: pd.DataFrame) -> None:
    stage1_finished = stage1_summary.loc[stage1_summary["status"].eq("finished")].copy()
    global_best = stage1_finished["energy_hartree"].min()
    best_by_distance = (
        stage1_finished.groupby(["template", "distance_angstrom"], as_index=False)["energy_hartree"].min()
    )
    best_by_distance["rel_kcal_mol"] = rel_kcal(best_by_distance["energy_hartree"], global_best)

    template_order = (
        best_by_distance.groupby("template", as_index=False)["rel_kcal_mol"].min()
        .sort_values("rel_kcal_mol")
        .loc[:, "template"]
        .tolist()
    )

    fig, ax = plt.subplots(figsize=(9, 5.2))
    colors = plt.get_cmap("tab10")
    for idx, template in enumerate(template_order):
        subset = best_by_distance.loc[best_by_distance["template"].eq(template)].sort_values("distance_angstrom")
        ax.plot(
            subset["distance_angstrom"],
            subset["rel_kcal_mol"],
            marker="o",
            linewidth=1.8,
            markersize=4,
            label=template,
            color=colors(idx % 10),
        )

    ax.set_title("Stage 1: зависимость лучшей энергии от стартового расстояния")
    ax.set_xlabel("Стартовое расстояние, A")
    ax.set_ylabel("Относительная энергия, kcal/mol")
    ax.legend(loc="center left", bbox_to_anchor=(1.02, 0.5), frameon=True)
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "stage1_energy_vs_distance.png", bbox_inches="tight")
    plt.close(fig)


def plot_stage1_top10(stage1_top: pd.DataFrame) -> None:
    top10 = stage1_top.nsmallest(10, "rank").copy()
    labels = [
        f"{row['job_id']} | {row['template']} | M={int(row['multiplicity'])}"
        for _, row in top10.iterrows()
    ]

    fig, ax = plt.subplots(figsize=(9, 4.8))
    ax.barh(labels, top10["rel_kcal_mol"], color="#2A6F97")
    ax.invert_yaxis()
    ax.set_title("Stage 1: топ-10 завершенных структур")
    ax.set_xlabel("Относительная энергия, kcal/mol")
    ax.set_ylabel("Кандидат")
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "stage1_top10.png", bbox_inches="tight")
    plt.close(fig)


def plot_stage2_validated(stage2_validated: pd.DataFrame) -> None:
    validated = stage2_validated.sort_values("rank").copy()
    labels = [
        f"{row['job_id']} | {row['template']} | M={int(row['multiplicity'])}"
        for _, row in validated.iterrows()
    ]

    fig, ax = plt.subplots(figsize=(9, 4.8))
    ax.barh(labels, validated["rel_kcal_mol"], color="#3E5C76")
    ax.invert_yaxis()
    ax.set_title("Stage 2: подтвержденные минимумы")
    ax.set_xlabel("Относительная энергия, kcal/mol")
    ax.set_ylabel("Кандидат")
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "stage2_validated_minima.png", bbox_inches="tight")
    plt.close(fig)


def plot_relative_energy_vs_template(stage2_summary: pd.DataFrame) -> None:
    best_rows = (
        stage2_summary.sort_values("energy_hartree")
        .groupby("template", as_index=False)
        .head(1)
        .copy()
    )
    global_best = best_rows["energy_hartree"].min()
    best_rows["rel_kcal_mol"] = rel_kcal(best_rows["energy_hartree"], global_best)

    order = ["double_ring_6_6", "hexagonal_prism", "bowl_grid_3x4", "planar_grid_3x4"]
    best_rows = best_rows.set_index("template").loc[order].reset_index()

    fig, ax = plt.subplots(figsize=(8.4, 4.8))
    colors = []
    hatches = []
    for accepted in best_rows["accepted_minimum"]:
        if accepted == "yes":
            colors.append("#4C956C")
            hatches.append("")
        else:
            colors.append("#C44E52")
            hatches.append("//")

    bars = ax.bar(best_rows["template"], best_rows["rel_kcal_mol"], color=colors)
    for bar, hatch in zip(bars, hatches):
        bar.set_hatch(hatch)
        bar.set_edgecolor("#333333")

    for idx, row in best_rows.iterrows():
        label = "minimum" if row["accepted_minimum"] == "yes" else "rejected"
        ax.text(idx, row["rel_kcal_mol"] + 0.18, f"{row['rel_kcal_mol']:.3f}\n{label}", ha="center", va="bottom", fontsize=8)

    ax.set_title("Relative energy vs template (Stage 2)")
    ax.set_ylabel("Относительная энергия, kcal/mol")
    ax.set_xlabel("Семейство структур")
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "relative_energy_vs_template.png", bbox_inches="tight")
    plt.close(fig)


def read_last_xyz_frame(path: Path) -> tuple[list[str], np.ndarray]:
    lines = path.read_text(encoding="utf-8").splitlines()
    cursor = 0
    last_symbols: list[str] = []
    last_coords: np.ndarray | None = None

    while cursor < len(lines):
        atom_count = int(lines[cursor].strip())
        cursor += 2
        symbols = []
        coords = []
        for _ in range(atom_count):
            symbol, x_val, y_val, z_val = lines[cursor].split()[:4]
            symbols.append(symbol)
            coords.append([float(x_val), float(y_val), float(z_val)])
            cursor += 1
        last_symbols = symbols
        last_coords = np.array(coords, dtype=float)

    if last_coords is None:
        raise ValueError(f"Could not parse XYZ trajectory: {path}")

    return last_symbols, last_coords


def write_xyz(path: Path, symbols: list[str], coords: np.ndarray, comment: str) -> None:
    with path.open("w", encoding="utf-8") as handle:
        handle.write(f"{len(symbols)}\n")
        handle.write(f"{comment}\n")
        for symbol, (x_val, y_val, z_val) in zip(symbols, coords):
            handle.write(f"{symbol:2s} {x_val: .8f} {y_val: .8f} {z_val: .8f}\n")


def infer_bonds(coords: np.ndarray) -> list[tuple[int, int]]:
    distances = []
    nearest = []
    for i in range(len(coords)):
        atom_distances = []
        for j in range(len(coords)):
            if i == j:
                continue
            distance = float(np.linalg.norm(coords[i] - coords[j]))
            atom_distances.append(distance)
            if j > i:
                distances.append((i, j, distance))
        nearest.append(min(atom_distances))

    cutoff = min(float(np.median(nearest) * 1.25), 2.05)
    return [(i, j) for i, j, distance in distances if distance <= cutoff]


def set_equal_3d_axes(ax: plt.Axes, coords: np.ndarray) -> None:
    mins = coords.min(axis=0)
    maxs = coords.max(axis=0)
    center = (mins + maxs) / 2.0
    span = (maxs - mins).max()
    if span == 0:
        span = 1.0
    half = span / 2.0
    ax.set_xlim(center[0] - half, center[0] + half)
    ax.set_ylim(center[1] - half, center[1] + half)
    ax.set_zlim(center[2] - half, center[2] + half)
    try:
        ax.set_box_aspect((1, 1, 1))
    except AttributeError:
        pass


def render_structure_png(path: Path, symbols: list[str], coords: np.ndarray, title: str, color: str, elev: int, azim: int) -> None:
    bonds = infer_bonds(coords)
    fig = plt.figure(figsize=(5.2, 5.2))
    ax = fig.add_subplot(111, projection="3d")

    for i, j in bonds:
        segment = coords[[i, j]]
        ax.plot(segment[:, 0], segment[:, 1], segment[:, 2], color="#9AA5B1", linewidth=1.6, zorder=1)

    ax.scatter(coords[:, 0], coords[:, 1], coords[:, 2], s=120, c=color, edgecolors="#1B263B", linewidths=0.8, depthshade=True, zorder=2)
    for symbol, (x_val, y_val, z_val) in zip(symbols, coords):
        ax.text(x_val, y_val, z_val, symbol, fontsize=7, ha="center", va="center", color="#12263A")

    set_equal_3d_axes(ax, coords)
    ax.view_init(elev=elev, azim=azim)
    ax.set_axis_off()
    ax.set_title(title, pad=10)
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight", transparent=False)
    plt.close(fig)


def export_structures(stage2_summary: pd.DataFrame) -> None:
    structure_specs = [
        ("best_minimum", "validate-001-job-0049", "Лучший подтвержденный минимум", "#4C956C", 24, 38),
        ("hexagonal_prism", "validate-007-job-0071", "Метастабильный изомер hexagonal_prism", "#2A6F97", 24, 46),
        ("bowl_grid_3x4", "validate-009-job-0091", "Метастабильный изомер bowl_grid_3x4", "#D17B0F", 28, 36),
        ("planar_grid_3x4_rejected", "validate-004-job-0088", "Отклоненный planar_grid_3x4", "#C44E52", 25, 42),
    ]

    summary_by_id = stage2_summary.set_index("job_id")

    for slug, job_id, title, color, elev, azim in structure_specs:
        row = summary_by_id.loc[job_id]
        trj_path = CAMPAIGN_DIR / "stage2" / "jobs" / job_id / "input_trj.xyz"
        symbols, coords = read_last_xyz_frame(trj_path)
        xyz_name = f"{slug}.xyz"
        png_name = f"{slug}.png"
        comment = f"{job_id} | {row['template']} | M={int(row['multiplicity'])} | E={row['energy_hartree']:.12f} Eh"
        write_xyz(STRUCTURES_DIR / xyz_name, symbols, coords, comment)
        render_structure_png(FIGURES_DIR / png_name, symbols, coords, title, color, elev, azim)


def export_tables(stage1_summary: pd.DataFrame, stage2_summary: pd.DataFrame) -> None:
    stage2_best = stage2_summary.loc[stage2_summary["energy_hartree"].idxmin(), "energy_hartree"]

    best_double = stage2_summary.loc[
        stage2_summary["template"].eq("double_ring_6_6") & stage2_summary["accepted_minimum"].eq("yes")
    ].nsmallest(1, "energy_hartree").iloc[0]
    best_hex = stage2_summary.loc[
        stage2_summary["template"].eq("hexagonal_prism") & stage2_summary["accepted_minimum"].eq("yes")
    ].nsmallest(1, "energy_hartree").iloc[0]
    best_bowl = stage2_summary.loc[
        stage2_summary["template"].eq("bowl_grid_3x4") & stage2_summary["accepted_minimum"].eq("yes")
    ].nsmallest(1, "energy_hartree").iloc[0]
    best_planar_rejected = stage2_summary.loc[
        stage2_summary["template"].eq("planar_grid_3x4") & stage2_summary["accepted_minimum"].eq("no")
    ].nsmallest(1, "energy_hartree").iloc[0]

    diploma_summary = pd.DataFrame(
        [
            {
                "rank": "1",
                "family": "double_ring_6_6",
                "multiplicity": int(best_double["multiplicity"]),
                "energy_hartree": best_double["energy_hartree"],
                "delta_e_kcal_mol": 0.0,
                "imaginary_modes_below_threshold": 0,
                "conclusion": "global candidate",
            },
            {
                "rank": "2",
                "family": "hexagonal_prism",
                "multiplicity": int(best_hex["multiplicity"]),
                "energy_hartree": best_hex["energy_hartree"],
                "delta_e_kcal_mol": round(rel_kcal(pd.Series([best_hex["energy_hartree"]]), stage2_best).iloc[0], 6),
                "imaginary_modes_below_threshold": 0,
                "conclusion": "metastable isomer",
            },
            {
                "rank": "3",
                "family": "bowl_grid_3x4",
                "multiplicity": int(best_bowl["multiplicity"]),
                "energy_hartree": best_bowl["energy_hartree"],
                "delta_e_kcal_mol": round(rel_kcal(pd.Series([best_bowl["energy_hartree"]]), stage2_best).iloc[0], 6),
                "imaginary_modes_below_threshold": 0,
                "conclusion": "metastable isomer",
            },
            {
                "rank": "-",
                "family": "planar_grid_3x4",
                "multiplicity": int(best_planar_rejected["multiplicity"]),
                "energy_hartree": best_planar_rejected["energy_hartree"],
                "delta_e_kcal_mol": round(rel_kcal(pd.Series([best_planar_rejected["energy_hartree"]]), stage2_best).iloc[0], 6),
                "imaginary_modes_below_threshold": int(best_planar_rejected["imaginary_count_below_threshold"]),
                "conclusion": "rejected after NumFreq",
            },
        ]
    )
    diploma_summary.to_csv(TABLES_DIR / "thesis_summary_table.csv", index=False, float_format="%.6f")

    failed_rows = stage1_summary.loc[~stage1_summary["status"].eq("finished"), ["job_id", "template", "distance_angstrom", "multiplicity"]].copy()
    failed_rows["terminal_cause"] = "SCF not converged in LEANSCF"
    failed_rows["category"] = failed_rows["template"].map(
        {
            "linear_chain": "stretched linear-chain open-shell instability",
            "zigzag_chain": "zigzag-chain open-shell instability",
            "ring12": "ring open-shell instability at largest start distance",
        }
    )
    failed_rows["supporting_diagnostics"] = ""
    diagnostics = {
        "job-0012": "open-shell state; internal-coordinate rebuilds; stretched geometry",
        "job-0014": "open-shell state; internal-coordinate rebuilds; stretched geometry",
        "job-0015": "open-shell state; internal-coordinate rebuilds; stretched geometry",
        "job-0044": "open-shell ring; large start distance",
        "job-0017": "open-shell zigzag chain; internal-coordinate rebuilds",
        "job-0021": "open-shell zigzag chain; Cartesian fallback during optimization",
        "job-0024": "open-shell zigzag chain; prolonged TRAH-SCF cycles",
        "job-0026": "small HOMO-LUMO gap warnings; stretched geometry",
        "job-0027": "small HOMO-LUMO gap warnings; stretched geometry",
        "job-0029": "negative HOMO-LUMO gap warnings; many negative Hessian diagonals",
        "job-0030": "open-shell zigzag chain; internal-coordinate rebuilds",
    }
    for job_id, note in diagnostics.items():
        failed_rows.loc[failed_rows["job_id"].eq(job_id), "supporting_diagnostics"] = note
    failed_rows.to_csv(TABLES_DIR / "stage1_failed_jobs_classification.csv", index=False)

    failed_summary = pd.DataFrame(
        [
            {"category": "failed_jobs_total", "count": len(failed_rows), "note": "all failed jobs ended with SCF non-convergence in LEANSCF"},
            {"category": "failed_triplets", "count": int((failed_rows["multiplicity"] == 3).sum()), "note": "triplet states among failed jobs"},
            {"category": "failed_quintets", "count": int((failed_rows["multiplicity"] == 5).sum()), "note": "quintet states among failed jobs"},
            {"category": "failed_distance_ge_2_1A", "count": int((failed_rows["distance_angstrom"] >= 2.1).sum()), "note": "stretched initial distances"},
            {"category": "failed_zigzag_chain", "count": int((failed_rows["template"] == "zigzag_chain").sum()), "note": "zigzag-chain family"},
            {"category": "failed_linear_chain", "count": int((failed_rows["template"] == "linear_chain").sum()), "note": "linear-chain family"},
            {"category": "failed_ring12", "count": int((failed_rows["template"] == "ring12").sum()), "note": "ring12 family"},
        ]
    )
    failed_summary.to_csv(TABLES_DIR / "stage1_failed_jobs_summary.csv", index=False)


def main() -> None:
    ensure_dirs()
    setup_matplotlib()
    data = load_inputs()

    plot_stage1_outcomes(data["stage1_summary"])
    plot_stage1_best_by_template(data["stage1_summary"])
    plot_stage1_energy_vs_distance(data["stage1_summary"])
    plot_stage1_top10(data["stage1_top"])
    plot_stage2_validated(data["stage2_validated"])
    plot_relative_energy_vs_template(data["stage2_summary"])
    export_structures(data["stage2_summary"])
    export_tables(data["stage1_summary"], data["stage2_summary"])

    print(f"Generated report assets in {ASSETS_DIR}")


if __name__ == "__main__":
    main()
