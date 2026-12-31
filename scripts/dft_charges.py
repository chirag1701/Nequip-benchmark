"""Reference atomic charges for 3BPA test frames: wB97X/6-31G(d) with Psi4.

    python scripts/dft_charges.py --frames 100 --threads 8 --out results/dft_charges_3bpa.csv

Computes MBIS, Mulliken and Lowdin charges, and compares the energy and forces with the dataset
to check that the level of theory is the same. Takes a few minutes per frame on 8 cores.
"""
import argparse
import csv
from pathlib import Path

import numpy as np
import psi4
from ase.data import chemical_symbols

ROOT = Path(__file__).resolve().parent.parent
HARTREE = 27.211386245988  # eV
BOHR = 0.529177210903  # A
FIRST_TEST_FRAME = 2169


def single_point(numbers, positions):
    lines = [f"{chemical_symbols[z]} {x:.10f} {y:.10f} {w:.10f}" for z, (x, y, w) in zip(numbers, positions)]
    molecule = psi4.geometry("0 1\n" + "\n".join(lines) + "\nunits angstrom\nno_com\nno_reorient\nsymmetry c1\n")
    gradient, wfn = psi4.gradient("wb97x", molecule=molecule, return_wfn=True)
    psi4.oeprop(wfn, "MBIS_CHARGES", "MULLIKEN_CHARGES", "LOWDIN_CHARGES")
    charges = {k: np.asarray(wfn.array_variable(f"{k.upper()} CHARGES")).ravel() for k in ("mbis", "mulliken", "lowdin")}
    energy, forces = wfn.energy() * HARTREE, -np.asarray(gradient) * HARTREE / BOHR
    psi4.core.clean()
    return energy, forces, charges


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--frames", type=int, default=100)
    p.add_argument("--threads", type=int, default=8)
    p.add_argument("--memory", default="12GB")
    p.add_argument("--out", default="dft_charges.csv")
    args = p.parse_args()

    psi4.set_num_threads(args.threads)
    psi4.set_memory(args.memory)
    psi4.set_options({
        "basis": "6-31G*", "puream": True, "scf_type": "df", "reference": "rks",
        "e_convergence": 1e-8, "d_convergence": 1e-8,
        "dft_spherical_points": 590, "dft_radial_points": 99,
    })
    d = np.load(ROOT / "data" / "3bpa.npz")
    frames = np.linspace(FIRST_TEST_FRAME, len(d["pos"]) - 1, args.frames).round().astype(int)
    with open(args.out, "w", newline="") as f:
        table = csv.writer(f)
        table.writerow(["frame", "atom", "Z", "q_mbis", "q_mulliken", "q_lowdin"])
        for i in frames:
            energy, forces, q = single_point(d["atomic_numbers"], d["pos"][i])
            print(f"frame {i}: energy differs by {energy - d['energy'].ravel()[i]:+.4f} eV, "
                  f"forces by {1000 * np.abs(forces - d['forces'][i]).mean():.1f} meV/A", flush=True)
            for atom, z in enumerate(d["atomic_numbers"]):
                table.writerow([i, atom, z, q["mbis"][atom], q["mulliken"][atom], q["lowdin"][atom]])


if __name__ == "__main__":
    main()
