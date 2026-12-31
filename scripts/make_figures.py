"""Draw every figure of the repository from the tables in results/ and the datasets in data/.

    python scripts/make_figures.py                 all figures
    python scripts/make_figures.py learning_curves   one figure

The parity plots need the raw predictions (scripts/download_checkpoints.py --predictions).
"""
import sys

import numpy as np
import pandas as pd
from ase import Atoms
from ase.data import covalent_radii
from ase.data.colors import jmol_colors
from ase.neighborlist import natural_cutoffs, neighbor_list
from matplotlib.colors import LogNorm
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch
from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator

from evaluate import ROOT, load_dataset, split_indices
from plot_style import COLOR, DOUBLE, INK, MARKER, SINGLE, SMALL, SOFT, letters, plt, save

RESULTS = ROOT / "results"
FORCE = "Force MAE (meV/Å)"
ENERGY = "Energy MAE (meV/atom)"
DATASETS = ["3BPA", "GeTe", "MAPI-1000K"]
MODELS = ["NequIP", "NequIP-LR", "NequIP-NoQeQ"]

runs = pd.read_csv(RESULTS / "runs.csv")
baselines = pd.read_csv(RESULTS / "baselines.csv").set_index("dataset")


def main_runs(dataset, repeats=False):
    """Runs with the full training set and a 5 A cutoff, leaving out the cancelled run."""
    full = runs[runs.dataset == dataset].n_train.max()
    keep = (runs.dataset == dataset) & (runs.n_train == full) & (runs.r_max == 5)
    if not repeats:
        keep &= ~runs.run.str.contains("repeat")
    return runs[keep & (runs.run != "mapi_lr_1-4")]


def curve(run):
    return pd.read_csv(RESULTS / "training_curves" / f"{run}.csv")


def label(row):
    """Layers as written in the text: 4 for NequIP, 1+3 for the charge models."""
    return f"{row.n1}" if row.model == "NequIP" else f"{row.n1}+{int(row.n2)}"


def architecture():
    """Data flow of the three models."""
    fig, ax = plt.subplots(figsize=(DOUBLE, 3.0))
    ax.set(xlim=(0, 100.5), ylim=(0, 41))
    ax.axis("off")

    def box(x, y, w, text, color, h=7):
        ax.add_patch(FancyBboxPatch((x, y - h / 2), w, h, boxstyle="round,pad=0,rounding_size=1.2",
                                    fc=color + "22", ec=color, lw=0.9))
        ax.text(x + w / 2, y, text, ha="center", va="center", fontsize=SMALL)

    def arrow(start, end):
        ax.add_patch(FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=7, lw=0.8,
                                     color=SOFT, shrinkA=0, shrinkB=0))

    grey = "#8a8883"
    for y, name in zip((37, 23, 9), MODELS):
        c = COLOR[name]
        ax.text(0, y, name, va="center", fontweight="bold", color=INK)
        box(16, y, 10, "positions,\nelements", grey)
        if name == "NequIP":
            arrow((26, y), (50, y))
            box(50, y, 17, "interaction layers\n($n_1$)", c)
            arrow((67, y), (89, y))
        else:
            charges = "charge\nequilibration" if name == "NequIP-LR" else "linear\nreadout"
            arrow((26, y), (29, y))
            box(29, y, 13, "charge network\n($n_1$ layers)", c)
            arrow((42, y), (45, y))
            box(45, y, 12, charges, c)
            arrow((57, y), (60, y))
            box(60, y, 9, "charges\n$q_i$", grey)
            arrow((69, y), (72, y))
            box(72, y, 14, "energy network\n($n_2$ layers)", c)
            arrow((86, y), (89, y))
            ax.plot([64.5, 64.5, 94.5], [y - 3.5, y - 5.6, y - 5.6], color=SOFT, lw=0.8)
            arrow((94.5, y - 5.6), (94.5, y - 3.5))
            ax.text(79.5, y - 6.2, "electrostatic energy", ha="center", va="top", fontsize=SMALL, color=SOFT)
        box(89, y, 11, "energy,\nforces", grey)
    save(fig, "architecture")


def datasets():
    """Energy distribution of each split and the largest force of every GeTe frame."""
    colors = {"train": "#8a8883", "validation": "#c7a43c", "test": "#7a4fb5"}
    files = {"3BPA": "3bpa.npz", "GeTe": "gete.npz", "MAPI-1000K": "mapi-1000K.extxyz"}
    splits = {"3BPA": dict(n_train=500, n_val=1669, train_val_split="sequential"),
              "GeTe": dict(n_train=1500, n_val=300, train_val_split="sequential"),
              "MAPI-1000K": dict(n_train="70%", n_val="20%", train_val_split="random", dataset_seed=456)}
    titles = {"3BPA": "3BPA (trained at 300 K, tested at 600 K)", "GeTe": "GeTe (highest 4% of frames not shown)",
              "MAPI-1000K": "MAPI-1000K (random split)"}
    fig, axes = plt.subplots(2, 2, figsize=(DOUBLE, 4.0))
    for ax, name in zip(axes.flat, DATASETS):
        data = load_dataset(ROOT / "data" / files[name])
        energy = 1000 * data["energy"] / len(data["numbers"])
        index = dict(zip(colors, split_indices(splits[name], len(energy))))
        energy = energy - energy[index["train"]].mean()
        shown = energy[energy < np.percentile(energy, 96)] if name == "GeTe" else energy
        bins = np.linspace(shown.min(), shown.max(), 45)
        for split, frames in index.items():
            ax.hist(energy[frames], bins, histtype="stepfilled", alpha=0.45, color=colors[split],
                    density=True, label=f"{split} ({len(frames)})")
        ax.set(xlabel="Energy relative to training mean (meV/atom)", ylabel="Density", title=titles[name])
        ax.legend()
        if name == "GeTe":
            largest = np.abs(data["forces"]).max((1, 2))
            for split, frames in index.items():
                axes[1, 1].plot(frames, largest[frames], ".", ms=2, color=colors[split], label=split)
    axes[1, 1].set(yscale="log", xlabel="GeTe frame", ylabel="Largest force component (eV/Å)",
                   title="GeTe starts far from equilibrium")
    axes[1, 1].legend(markerscale=4)
    letters(axes.flat)
    save(fig, "datasets")


def draw_atoms(ax, atoms, view, size):
    """Ball-and-stick picture seen along the given Euler angles."""
    turned = Atoms(atoms.numbers, atoms.positions)
    for angle, axis in zip(view, "xyz"):
        turned.rotate(angle, axis)
    x, y, depth = turned.positions.T
    order = np.argsort(depth)
    rank = {k: 2 * n for n, k in enumerate(order)}
    i, j, distance = neighbor_list("ijd", turned, natural_cutoffs(turned, mult=1.15))
    for a, b in zip(i, j):
        if a < b:
            ax.plot(x[[a, b]], y[[a, b]], color="#a5a29c", lw=1.4, zorder=min(rank[a], rank[b]) + 1, solid_capstyle="round")
    colors = [(0.33, 0.33, 0.33) if z == 6 else jmol_colors[z] for z in atoms.numbers]
    for k in order:
        ax.add_patch(Circle((x[k], y[k]), size * covalent_radii[atoms.numbers[k]], fc=colors[k], ec="#3a3a38",
                            lw=0.4, zorder=rank[k] + 2))
    ax.set_aspect("equal")
    ax.autoscale_view()
    ax.axis("off")


def structures():
    """One frame of each dataset."""
    shown = [("3bpa.npz", 0, "3BPA, 27 atoms", (0, 0, 0), 0.42), ("gete.npz", 1000, "GeTe, 200 atoms", (8, 12, 0), 0.45),
             ("mapi-1000K.extxyz", 0, "MAPbI$_3$, 96 atoms", (-90, 8, 0), 0.4)]
    fig, axes = plt.subplots(1, 3, figsize=(DOUBLE, 2.4))
    for ax, (file, frame, title, view, size) in zip(axes, shown):
        data = load_dataset(ROOT / "data" / file)
        atoms = Atoms(data["numbers"], data["pos"][frame], cell=data["cell"][frame], pbc=True)
        if file != "3bpa.npz":
            atoms.wrap()
        draw_atoms(ax, atoms, view, size)
        ax.set_title(title)
    save(fig, "structures")


def best_models():
    """The model of each family that has the lowest validation force error."""
    fig, axes = plt.subplots(2, 3, figsize=(DOUBLE, 3.7))
    for column, name in enumerate(DATASETS):
        table = main_runs(name, repeats=True).copy()
        table["val"] = [curve(r.run).set_index("epoch").val_force_mae.get(r.epoch_reported) for r in table.itertuples()]
        best = table.loc[table.groupby("model").val.idxmin()].set_index("model").loc[MODELS]
        for row, (key, text) in enumerate([("force_mae", FORCE), ("energy_mae", ENERGY)]):
            ax = axes[row, column]
            bars = ax.bar(range(3), best[key], 0.55, color=[COLOR[m] for m in MODELS])
            ax.bar_label(bars, [f"{v:.1f}" if row == 0 else f"{v:.2f}" for v in best[key]], fontsize=SMALL, padding=2)
            ax.set_xticks(range(3), [f"{r.model}\n{label(r)}" for r in best.reset_index().itertuples()])
            ax.margins(y=0.15)
            ax.grid(axis="x", visible=False)
            if column == 0:
                ax.set_ylabel(text)
            if row == 0:
                ax.set_title(name)
        if name == "GeTe":
            for row, value, text in ((0, baselines.zero_force_mae[name], "zero force"),
                                     (1, baselines.test_mean_energy_mae[name], "constant energy")):
                axes[row, column].axhline(value, color=INK, lw=0.9, ls=":", label=f"{text}: {value:g}")
                axes[row, column].margins(y=0.45)
                axes[row, column].legend(loc="upper right")
    letters(axes.flat)
    save(fig, "best_models")


def layer_allocation():
    """Force error against the number of energy-network layers at fixed total depth."""
    second = runs[runs.run.isin(["3bpa_lr_5-1_repeat1", "mapi_lr_5-1_repeat1", "mapi_lr_2-4_repeat1"])]
    fig, axes = plt.subplots(3, 3, figsize=(DOUBLE, 5.4), sharex="col", sharey="row")
    for row, name in enumerate(DATASETS):
        table = main_runs(name)
        for column, total in enumerate((3, 4, 6)):
            ax = axes[row, column]
            for model in MODELS[1:]:
                line = table[(table.model == model) & (table.n1 + table.n2 == total)].set_index("n2").force_mae
                line = line.reindex(range(total + 1))  # leaves gaps where no model was trained
                ax.plot(line.index, line, marker=MARKER[model], color=COLOR[model], label=model)
                if name == "MAPI-1000K" and line[0] > 110:
                    edge = (line[0] - 110) / (line[0] - line[1])
                    ax.text(edge + 0.1, 101, f"{line[0]:.0f} at $n_2=0$", fontsize=SMALL)
            extra = second[(second.dataset == name) & (second.n1 + second.n2 == total)]
            ax.plot(extra.n2, extra.force_mae, "o", mfc="white", color=COLOR["NequIP-LR"],
                    label="NequIP-LR, second training" if len(extra) else None)
            plain = table[(table.model == "NequIP") & (table.n1 == total)].force_mae
            ax.axhline(plain.iloc[0], color=COLOR["NequIP"], ls="--", label="NequIP, same depth")
            ax.set_xticks(range(total + 1))
            if row == 0:
                ax.set_title(f"{total} layers in total")
            if row == 2:
                ax.set_xlabel("Layers in the energy network, $n_2$")
            if column == 0:
                ax.set_ylabel(f"{name}\n{FORCE}")
        axes[row, 0].set_ylim({"3BPA": (0, 50), "GeTe": (0, 400), "MAPI-1000K": (0, 110)}[name])
        if name == "GeTe":
            for ax in axes[row]:
                ax.axhline(baselines.zero_force_mae[name], color=SOFT, lw=0.9, ls=":")
            axes[row, 0].text(0, baselines.zero_force_mae[name] + 6, "zero-force baseline", fontsize=SMALL, color=SOFT)
    fig.legend(*axes[0, 2].get_legend_handles_labels(), loc="outside upper center", ncol=4)
    save(fig, "layer_allocation")


def learning_curves():
    """Force error against the number of training frames."""
    fig, axes = plt.subplots(1, 2, figsize=(DOUBLE, 2.5))
    shape = {"NequIP": (4, None), "NequIP-LR": (4, 4), "NequIP-NoQeQ": (4, 4)}
    for ax, name in zip(axes, ("3BPA", "MAPI-1000K")):
        for model, (n1, n2) in shape.items():
            line = runs[(runs.dataset == name) & (runs.model == model) & (runs.n1 == n1) & (runs.r_max == 5)]
            line = line[line.n2.isna() if n2 is None else line.n2 == n2]
            line = line[~line.run.str.contains("repeat") & (line.epochs > 100)].sort_values("n_train")
            ax.plot(line.n_train, line.force_mae, marker=MARKER[model], color=COLOR[model],
                    label=f"{model} ({label(line.iloc[0])})")
        ax.set(xscale="log", yscale="log", title=name, xlabel="Training frames")
        ticks = [50, 100, 250, 500] if name == "3BPA" else [50, 100, 200, 350]
        ax.xaxis.set_major_locator(FixedLocator(ticks))
        ax.yaxis.set_major_locator(FixedLocator([20, 30, 40, 60, 80, 100]))
        for axis in (ax.xaxis, ax.yaxis):
            axis.set_minor_locator(NullLocator())
            axis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
        ax.legend()
    axes[0].set_ylabel(FORCE)
    letters(axes)
    save(fig, "learning_curves")


def checkpoint_selection():
    """MAPI errors of the saved best model and of the last epoch."""
    table = main_runs("MAPI-1000K").dropna(subset=["force_mae_last_model"]).copy()
    table["order"] = table.model.map(MODELS.index)
    table = table.sort_values(["order", "force_mae"], ascending=[False, False]).reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(4.6, 0.155 * len(table) + 0.7))
    limit = 200
    for y, row in enumerate(table.itertuples()):
        values = row.force_mae_best_model, row.force_mae_last_model
        ax.plot(np.minimum(values, limit), [y, y], color=COLOR[row.model], lw=1, alpha=0.5)
        for value, fill in zip(values, ("white", COLOR[row.model])):
            if value < limit:
                ax.plot(value, y, "o", mfc=fill, color=COLOR[row.model])
            else:
                ax.text(limit + 2, y, f"{value:.0f}", va="center", fontsize=SMALL)
    ax.set_yticks(range(len(table)), [f"{r.model} {label(r)}" for r in table.itertuples()], fontsize=SMALL)
    ax.set(xlim=(0, limit), ylim=(-0.7, len(table) - 0.3), xlabel="Test force MAE (meV/Å)")
    ax.plot([], [], "o", mfc="white", color=SOFT, label="saved best model")
    ax.plot([], [], "o", color=SOFT, label="last epoch")
    ax.legend(loc="lower center", bbox_to_anchor=(0.4, 1.0), ncol=2)
    save(fig, "checkpoint_selection")


def training_curves():
    """Validation force error during training."""
    shown = {"3BPA": ["3bpa_nequip_4", "3bpa_lr_4-4", "3bpa_noqeq_4-4"],
             "GeTe": ["gete_nequip_4", "gete_lr_4-4", "gete_noqeq_4-4"],
             "MAPI-1000K": ["mapi_nequip_4", "mapi_lr_4-4", "mapi_noqeq_4-4"]}
    fig, axes = plt.subplots(1, 3, figsize=(DOUBLE, 2.3))
    for ax, (name, names) in zip(axes, shown.items()):
        for run in names:
            row = runs[runs.run == run].iloc[0]
            history = curve(run)
            ax.plot(history.epoch, history.val_force_mae, color=COLOR[row.model], lw=0.8, label=f"{row.model} ({label(row)})")
            kept = history[history.epoch == row.epoch_saved]
            ax.plot(kept.epoch, kept.val_force_mae, "o", color=COLOR[row.model], mfc="white", ms=5, zorder=4)
        ax.set(xscale="log", yscale="log", xlabel="Epoch", title=name)
        ax.yaxis.set_major_locator(FixedLocator({"3BPA": [10, 20, 50, 100, 200], "GeTe": [250, 300, 400, 500],
                                                 "MAPI-1000K": [50, 100, 200, 400]}[name]))
        ax.yaxis.set_minor_locator(NullLocator())
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
    axes[0].set_ylabel("Validation force MAE (meV/Å)")
    axes[0].legend(loc="upper right")
    letters(axes)
    save(fig, "training_curves")


def electrostatics():
    """Coupling of two charges in the published and in the corrected Ewald sum."""
    table = pd.read_csv(RESULTS / "electrostatic_coupling.csv")
    r = np.linspace(1.2, 12, 200)
    fig, ax = plt.subplots(figsize=(SINGLE, 2.3))
    ax.plot(r, 14.3996 / r, color=SOFT, lw=1, ls="--", label="Coulomb law, $e^2/4\\pi\\varepsilon_0 r$")
    ax.plot(table.distance_A, table.corrected_code_eV, "o", color="#7a4fb5", ms=4, label="corrected code")
    ax.plot(table.distance_A, table.published_code_eV, "s", color="#b3372f", ms=4, label="code used for training")
    ax.set(xlabel="Distance between two unit charges (Å)", ylabel="Coupling (eV)", ylim=(-0.6, 12))
    ax.legend()
    save(fig, "electrostatics")


def charges():
    """Predicted charges of 3BPA against MBIS charges from DFT."""
    reference = pd.read_csv(RESULTS / "dft_charges_3bpa.csv")
    frames = np.sort(reference.frame.unique())
    q_dft = reference.sort_values(["frame", "atom"]).q_mbis.values.reshape(len(frames), -1)
    numbers = reference.Z.values[: q_dft.shape[1]]
    correlation = pd.read_csv(RESULTS / "charges_vs_dft.csv").set_index("run").pearson_r
    element = {1: ("H", "#8a8883"), 6: ("C", "#2f2f2f"), 7: ("N", "#2a78d6"), 8: ("O", "#b3372f")}
    fig, axes = plt.subplots(1, 3, figsize=(DOUBLE, 2.5), sharex=True, sharey=True)
    for ax, run in zip(axes, ("3bpa_lr_4-4", "3bpa_noqeq_4-4", "3bpa_noqeq_4-2")):
        prediction = np.load(RESULTS / "predictions" / f"{run}.npz")
        q = prediction["charges"][np.searchsorted(prediction["frame"], frames)]
        ax.axline((0, 0), slope=1, color=SOFT, lw=0.8, ls="--")
        for z, (symbol, color) in element.items():
            ax.plot(q_dft[:, numbers == z].ravel(), q[:, numbers == z].ravel(), ".", ms=2.5, color=color,
                    label=symbol, rasterized=True)
        row = runs[runs.run == run].iloc[0]
        ax.set(title=f"{row.model} ({label(row)}), r = ${correlation[run]:.2f}$", xlabel="DFT charge, MBIS (e)")
    axes[0].set_ylabel("Predicted charge (e)")
    axes[2].legend(markerscale=3, loc="upper left", handletextpad=0.2)
    letters(axes)
    save(fig, "charges")


def cutoff():
    """Force error against the cutoff radius."""
    look = {"0+3": ("#9cc3ee", "o"), "1+3": ("#5a97dd", "^"), "1+5": ("#0f3360", "s"),
            "3+0": ("#9cc3ee", "D"), "4+0": ("#5a97dd", "v"), "4+2": ("#0f3360", "P")}
    fig, axes = plt.subplots(1, 2, figsize=(DOUBLE, 2.6))
    for ax, name in zip(axes, ("3BPA", "MAPI-1000K")):
        table = runs[(runs.dataset == name) & ~runs.run.str.contains("repeat")]
        table = table[table.n_train == table.n_train.max()]
        for key, (color, marker) in look.items():
            line = table[(table.model == "NequIP-LR") & (table.apply(label, axis=1) == key)].sort_values("r_max")
            if len(line) > 1:
                ax.plot(line.r_max, line.force_mae, marker=marker, color=color, label=f"NequIP-LR {key}",
                        ls="--" if key.endswith("0") else "-")
        line = table[(table.model == "NequIP") & (table.n1 == 6)].sort_values("r_max")
        if len(line) > 1:
            ax.plot(line.r_max, line.force_mae, marker="D", color=COLOR["NequIP"], label="NequIP 6")
        ax.set(title=name, xlabel="Cutoff radius (Å)", xticks=[3, 4, 5], ylim=(0, None))
        ax.legend(ncol=2, loc="lower left")
    axes[0].set_ylabel(FORCE)
    letters(axes)
    save(fig, "cutoff")


def temperature_transfer():
    """Force error of models trained at 1000 K on trajectories at lower temperatures."""
    table = pd.read_csv(RESULTS / "temperature_transfer.csv").merge(runs[["run", "model", "n1", "n2", "force_mae"]],
                                                                    on="run", suffixes=("", "_1000K"))
    shown = ["mapi_nequip_4", "mapi_nequip_6", "mapi_lr_4-4", "mapi_lr_5-1", "mapi_noqeq_4-4", "mapi_noqeq_4-2"]
    fig, ax = plt.subplots(figsize=(4.2, 2.6))
    for k, run in enumerate(shown):
        rows = table[table.run == run].sort_values("temperature_K")
        first = rows.iloc[0]
        ax.plot([*rows.temperature_K, 1000], [*rows.force_mae, first.force_mae_1000K], marker=MARKER[first.model],
                color=COLOR[first.model], ls="--" if k % 2 else "-", mfc="white" if k % 2 else COLOR[first.model],
                label=f"{first.model} {label(first)}")
    ax.set(xlabel="Temperature of the test frames (K)", ylabel=FORCE, ylim=(0, None), xticks=[300, 500, 700, 1000])
    ax.legend(loc="lower right")
    save(fig, "temperature_transfer")


def md_stability():
    """Simulated time before a trajectory became unphysical."""
    table = pd.read_csv(RESULTS / "md_summary.csv")
    table = table.merge(runs[["run", "dataset", "model", "n1", "n2"]], on="run")
    table["system"] = table.dataset.str.replace("-1000K", "") + table.temperature_K.map(", {} K".format)
    table = table.iloc[::-1].reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(5.0, 2.5))
    for y, row in enumerate(table.itertuples()):
        ax.barh(y, row.simulated_ps, 0.6, color=COLOR[row.model])
        text = "50 ps, stable" if row.outcome == "completed" else f"{row.simulated_ps:.1f} ps"
        ax.text(row.simulated_ps + 0.8, y, text, va="center", fontsize=SMALL)
    ax.set_yticks(range(len(table)), [f"{r.system}   {r.model} ({label(r)})" for r in table.itertuples()], fontsize=SMALL)
    ax.set(xlabel="Simulated time before failure (ps)", xlim=(0, 62))
    ax.grid(axis="y", visible=False)
    save(fig, "md_stability")


def parity():
    """Predicted against reference forces for the 4+4 charge models and the 4-layer NequIP model."""
    names = {"3BPA": "3bpa", "GeTe": "gete", "MAPI-1000K": "mapi"}
    files = {"3BPA": "3bpa.npz", "GeTe": "gete.npz", "MAPI-1000K": "mapi-1000K.extxyz"}
    fig, axes = plt.subplots(3, 3, figsize=(DOUBLE, 6.6), sharex="row", sharey="row")
    for row, name in enumerate(DATASETS):
        reference = load_dataset(ROOT / "data" / files[name])["forces"]
        limit = {"3BPA": 10, "GeTe": 4, "MAPI-1000K": 12}[name]
        for column, model in enumerate(MODELS):
            run = names[name] + {"NequIP": "_nequip_4", "NequIP-LR": "_lr_4-4", "NequIP-NoQeQ": "_noqeq_4-4"}[model]
            entry = runs[runs.run == run].iloc[0]
            suffix = "_last" if entry.weights == "last_model" else ""
            prediction = np.load(RESULTS / "predictions" / f"{run}{suffix}.npz")
            ax = axes[row, column]
            ax.hist2d(reference[prediction["frame"]].ravel(), prediction["forces"].ravel(), 120,
                      [[-limit, limit]] * 2, norm=LogNorm(), cmap="viridis", rasterized=True)
            ax.axline((0, 0), slope=1, color=INK, lw=0.6, ls="--")
            ax.text(0.05, 0.93, f"MAE {entry.force_mae:.1f} meV/Å", transform=ax.transAxes, va="top", fontsize=SMALL)
            ax.set_aspect("equal")
            ticks = {"3BPA": [-10, -5, 0, 5, 10], "GeTe": [-4, -2, 0, 2, 4], "MAPI-1000K": [-10, -5, 0, 5, 10]}[name]
            ax.set(xticks=ticks, yticks=ticks)
            ax.grid(False)
            if row == 0:
                ax.set_title(f"{model} ({label(entry)})")
            if row == 2:
                ax.set_xlabel("DFT force (eV/Å)")
            if column == 0:
                ax.set_ylabel(f"{name}\nPredicted force (eV/Å)")
    save(fig, "parity")


FIGURES = [architecture, structures, datasets, best_models, layer_allocation, learning_curves, checkpoint_selection,
           training_curves, electrostatics, charges, cutoff,
           temperature_transfer, md_stability, parity]

if __name__ == "__main__":
    chosen = sys.argv[1:] or [f.__name__ for f in FIGURES]
    for figure in FIGURES:
        if figure.__name__ in chosen:
            figure()
