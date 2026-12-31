"""Recompute the result tables from the raw test-set predictions.

    python scripts/download_checkpoints.py --predictions
    python scripts/analyze_predictions.py

Compares every error in results/runs.csv with the value obtained from the predictions, then writes

    results/baselines.csv                 errors of predicting zero force and a constant energy
    results/force_errors_by_element.csv   force MAE for each element
    results/charges_by_element.csv        mean and spread of the predicted charges
    results/charges_vs_dft.csv            3BPA charges against MBIS charges from DFT
"""
import csv

import numpy as np
from ase.data import chemical_symbols

from evaluate import ROOT, errors, load_dataset, split_indices

RESULTS = ROOT / "results"
FILES = {"3BPA": "3bpa.npz", "GeTe": "gete.npz", "MAPI-1000K": "mapi-1000K.extxyz"}
SPLITS = {
    "3BPA": dict(n_train=500, n_val=1669, train_val_split="sequential"),
    "GeTe": dict(n_train=1500, n_val=300, train_val_split="sequential"),
    "MAPI-1000K": dict(n_train="70%", n_val="20%", train_val_split="random", dataset_seed=456),
}


def write(name, rows):
    with open(RESULTS / name, "w", newline="") as f:
        table = csv.DictWriter(f, list(rows[0]))
        table.writeheader()
        table.writerows(rows)
    print(f"wrote results/{name} ({len(rows)} rows)")


def baselines(datasets):
    rows = []
    for name, data in datasets.items():
        train, _, test = split_indices(SPLITS[name], len(data["pos"]))
        n = len(data["numbers"])
        energy = data["energy"] / n * 1000
        rows.append({
            "dataset": name,
            "zero_force_mae": round(1000 * np.abs(data["forces"][test]).mean(), 1),
            "train_mean_energy_mae": round(np.abs(energy[test] - energy[train].mean()).mean(), 2),
            "test_mean_energy_mae": round(np.abs(energy[test] - energy[test].mean()).mean(), 2),
        })
    return rows


def main():
    datasets = {name: load_dataset(ROOT / "data" / file) for name, file in FILES.items()}
    write("baselines.csv", baselines(datasets))

    reference = {}
    for row in csv.DictReader(open(RESULTS / "dft_charges_3bpa.csv")):
        reference.setdefault(int(row["frame"]), []).append(float(row["q_mbis"]))
    dft_frames = np.array(sorted(reference))
    dft = np.array([reference[i] for i in dft_frames])

    by_element, charges, against_dft, differences = [], [], [], []
    for run in csv.DictReader(open(RESULTS / "runs.csv")):
        suffix = "_last" if run["weights"] == "last_model" else ""
        path = RESULTS / "predictions" / f"{run['run']}{suffix}.npz"
        data = datasets[run["dataset"]]
        prediction = np.load(path)
        frames = prediction["frame"]
        for key, value in errors(prediction, data, frames).items():
            if abs(value - float(run[key])) > 0.001:
                differences.append(f"{run['run']} {key}: table {run[key]}, predictions {value:.3f}")

        elements = [z for z in np.unique(data["numbers"])[::-1]]
        error = 1000 * np.abs(prediction["forces"] - data["forces"][frames])
        for z in elements:
            by_element.append({"run": run["run"], "element": chemical_symbols[z],
                               "force_mae": f"{error[:, data['numbers'] == z].mean():.2f}"})
        if "charges" not in prediction.files:
            continue
        q = prediction["charges"]
        for z in elements:
            selected = q[:, data["numbers"] == z]
            charges.append({"run": run["run"], "element": chemical_symbols[z],
                            "mean_charge": f"{selected.mean():.4f}", "std_charge": f"{selected.std():.4f}",
                            "net_charge_per_frame": f"{q.sum(1).mean():.4f}"})
        if run["dataset"] == "3BPA":
            selected = q[np.searchsorted(frames, dft_frames)]
            against_dft.append({"run": run["run"],
                                "pearson_r": f"{np.corrcoef(selected.ravel(), dft.ravel())[0, 1]:.3f}",
                                "charge_mae": f"{np.abs(selected - dft).mean():.3f}"})

    write("force_errors_by_element.csv", by_element)
    write("charges_by_element.csv", charges)
    write("charges_vs_dft.csv", against_dft)
    print("\n".join(differences) if differences else "all errors in results/runs.csv agree with the predictions")
    raise SystemExit(bool(differences))


if __name__ == "__main__":
    main()
