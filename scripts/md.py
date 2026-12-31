"""Run constant-temperature molecular dynamics with a trained model and stop when it becomes unstable.

    python scripts/md.py mapi_noqeq_4-4 --temperature 500 --timestep 0.5 --time 50 --out md_mapi

The trajectory counts as failed when a force exceeds 50 eV/A, the temperature exceeds three times
its target, a pair with a hydrogen atom comes closer than 0.5 A or any other pair closer than 0.7 A.
Writes thermo.csv, trajectory.extxyz and summary.json.
"""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
import torch
from ase import Atoms, units
from ase.calculators.calculator import Calculator, all_changes
from ase.io import write
from ase.md.langevin import Langevin
from ase.md.velocitydistribution import MaxwellBoltzmannDistribution, Stationary, ZeroRotation
from ase.neighborlist import neighbor_list

from evaluate import ROOT, load_dataset, load_model, predict


class ModelCalculator(Calculator):
    implemented_properties = ["energy", "forces"]

    def __init__(self, folder, weights, device):
        super().__init__()
        self.model, self.config = load_model(folder, weights, device)
        self.device = device

    def calculate(self, atoms=None, properties=("energy",), system_changes=all_changes):
        super().calculate(atoms, properties, system_changes)
        data = dict(pos=atoms.positions[None], cell=atoms.cell.array[None], numbers=atoms.numbers)
        out = predict(self.model, self.config, data, np.array([0]), 1, self.device)
        self.results = {"energy": float(out["energy"][0]), "forces": out["forces"][0].astype(float)}


def failure(atoms, target):
    """Reason why the structure is unphysical, or None."""
    forces = atoms.get_forces()
    largest = np.linalg.norm(forces, axis=1).max()
    if not np.isfinite(forces).all():
        return "forces are not finite"
    if largest > 50:
        return f"force of {largest:.1f} eV/A"
    if atoms.get_temperature() > 3 * target:
        return f"temperature of {atoms.get_temperature():.0f} K"
    i, j, distance = neighbor_list("ijd", atoms, 0.7)
    has_h = (atoms.numbers[i] == 1) | (atoms.numbers[j] == 1)
    for k in np.flatnonzero(distance < np.where(has_h, 0.5, 0.7)):
        return f"{atoms.symbols[i[k]]}{i[k]}-{atoms.symbols[j[k]]}{j[k]} distance of {distance[k]:.2f} A"
    return None


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("run")
    p.add_argument("--weights", default="best_model.pth")
    p.add_argument("--dataset", help="file with the starting structure (default: the training dataset)")
    p.add_argument("--frame", type=int, default=0, help="index of the starting structure")
    p.add_argument("--temperature", type=float, required=True, help="K")
    p.add_argument("--timestep", type=float, default=0.5, help="fs")
    p.add_argument("--time", type=float, default=50, help="ps")
    p.add_argument("--friction", type=float, default=0.002, help="1/fs")
    p.add_argument("--molecule", action="store_true", help="remove the initial rotation")
    p.add_argument("--seed", type=int, default=1234)
    p.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    p.add_argument("--out", required=True)
    args = p.parse_args()

    calculator = ModelCalculator(ROOT / "checkpoints" / args.run, args.weights, args.device)
    data = load_dataset(args.dataset or ROOT / calculator.config["dataset_file_name"])
    atoms = Atoms(data["numbers"], data["pos"][args.frame], cell=data["cell"][args.frame], pbc=True)
    MaxwellBoltzmannDistribution(
        atoms, temperature_K=args.temperature, force_temp=True, rng=np.random.default_rng(args.seed)
    )
    Stationary(atoms)
    if args.molecule:
        ZeroRotation(atoms)
    atoms.calc = calculator
    dynamics = Langevin(
        atoms,
        args.timestep * units.fs,
        temperature_K=args.temperature,
        friction=args.friction / units.fs,
        rng=np.random.default_rng(args.seed + 1),
    )

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    n_steps = round(1000 * args.time / args.timestep)
    reason = None
    with open(out / "thermo.csv", "w", newline="") as f:
        table = csv.writer(f)
        table.writerow(["time_ps", "potential_energy_eV", "temperature_K", "max_force_eV_per_A"])
        for step in range(n_steps + 1):
            if step:
                dynamics.run(1)
            time = step * args.timestep / 1000
            reason = failure(atoms, args.temperature)
            if step % 20 == 0 or reason:
                largest = np.linalg.norm(atoms.get_forces(), axis=1).max()
                table.writerow([f"{time:.4f}", f"{atoms.get_potential_energy():.5f}",
                                f"{atoms.get_temperature():.1f}", f"{largest:.3f}"])
            if step % 100 == 0 or reason:
                write(out / "trajectory.extxyz", atoms, append=step > 0)
            if reason:
                break
    summary = dict(run=args.run, weights=args.weights, temperature_K=args.temperature,
                   timestep_fs=args.timestep, completed=reason is None, time_ps=time, reason=reason)
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
