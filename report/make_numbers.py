r"""Write numbers.tex, which gives the report access to the values in ../results.

    python report/make_numbers.py

In the text, \F{run} is the force error, \E{run} the energy error, \Fbest and \Flast the force errors of the
two sets of weights, and \Q{run} the correlation with the DFT charges. Runs without a value are marked in red.
"""
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parent / "results"


def read(name):
    path = RESULTS / name
    return list(csv.DictReader(open(path))) if path.exists() else []


lines = []


def number(value, digits):
    return f"{float(value):.{digits}f}".replace("-", "$-$")


def define(kind, key, value, digits):
    if value not in ("", None):
        lines.append(rf"\expandafter\def\csname {kind}@{key}\endcsname{{{number(value, digits)}}}")


def macro(name, value):
    lines.append(rf"\newcommand{{\{name}}}{{{value}}}")


runs = read("runs.csv")
for row in runs:
    define("F", row["run"], row["force_mae"], 1)
    define("E", row["run"], row["energy_mae"], 2)
    define("Fbest", row["run"], row["force_mae_best_model"], 1)
    define("Flast", row["run"], row["force_mae_last_model"], 1)
for row in read("charges_vs_dft.csv"):
    define("Q", row["run"], row["pearson_r"], 2)
for row in read("corrected_electrostatics.csv"):
    define("C", row["run"], row["force_mae_corrected"], 0)
    define("P", row["run"], row["force_mae_published"], 1)
for row in read("temperature_transfer.csv"):
    define("T", f"{row['run']}@{row['temperature_K']}", row["force_mae"], 1)

gete = [float(r["force_mae"]) for r in runs if r["dataset"] == "GeTe"]
gete_energy = [float(r["energy_mae"]) for r in runs if r["dataset"] == "GeTe"]
mapi = [r for r in runs if r["dataset"] == "MAPI-1000K" and r["force_mae_last_model"]]
net = {}
for row in read("charges_by_element.csv"):
    if "_noqeq_" in row["run"]:
        net.setdefault(row["run"].split("_")[0], []).append(float(row["net_charge_per_frame"]))
macro("NumRuns", len(runs))
macro("GeTeMin", f"{min(gete):.0f}")
macro("GeTeMax", f"{max(gete):.0f}")
macro("GeTeEnergyMin", f"{min(gete_energy):.1f}")
macro("GeTeEnergyMax", f"{max(gete_energy):.1f}")
macro("MapiRuns", len(mapi))
macro("MapiLast", sum(r["weights"] == "last_model" for r in mapi))
macro("MapiLarge", sum(float(r["force_mae_best_model"]) - float(r["force_mae_last_model"]) > 10 for r in mapi))
macro("ChargeR", f"$r={min(float(r['pearson_r']) for r in read('charges_vs_dft.csv')):.2f}$ to "
      f"${max(float(r['pearson_r']) for r in read('charges_vs_dft.csv')):.2f}$")
for dataset, name in (("3bpa", "Net3BPA"), ("gete", "NetGeTe"), ("mapi", "NetMAPI")):
    macro(name.replace("3BPA", "Bpa"), f"${min(net[dataset]):.0f}$ to ${max(net[dataset]):+.0f}$")

(HERE / "numbers.tex").write_text("\n".join(lines) + "\n")
print(f"wrote {len(lines)} values to report/numbers.tex")
