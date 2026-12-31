"""Test the Ewald sum of the installed NequIP-LR or NequIP-NoQeQ package.

    python scripts/test_ewald.py
    python scripts/test_ewald.py --curve coupling.csv

Rock salt has a known Madelung constant (1.747565). The code used for the runs in this repository
gives 1.414214, because its lattice sum contains a single lattice vector and the interaction
between different atoms is therefore zero. It also drops the term chi*q from the energy when all
frames of a batch have the same number of atoms. With patches/nequip-*-ewald-fix.patch both
checks pass. The second command also writes the coupling of two unit charges against distance.
"""
import argparse
import math
import warnings

import torch
from nequip.nn._ewald import EwaldAuxiliary, EwaldQeq

warnings.filterwarnings("ignore")
torch.set_default_dtype(torch.float64)
COULOMB = 14.399645478  # e^2 / (4 pi eps0) in eV A
MADELUNG = 1.7475646


def madelung(a=5.64):
    fcc = torch.tensor([[0, 0, 0], [0.5, 0.5, 0], [0.5, 0, 0.5], [0, 0.5, 0.5]])
    positions = a * torch.cat([fcc, fcc + torch.tensor([0.5, 0.0, 0.0])])
    charges = torch.tensor([1.0] * 4 + [-1.0] * 4)
    ewald = EwaldAuxiliary(cell=a * torch.eye(3), pos=positions, sigmas=None, point_charge=True)
    return -(ewald.calc_energy(charges) / 4).item() * (a / 2) / COULOMB


def coupling(distance=3.0, box=50.0):
    """Matrix element between two unit charges, in eV."""
    positions = torch.tensor([[0.0, 0.0, 0.0], [distance, 0.0, 0.0]])
    ewald = EwaldAuxiliary(cell=box * torch.eye(3), pos=positions, sigmas=torch.tensor([0.7, 0.7]), point_charge=False)
    return ewald.energy_matrix[0, 1].item()


def charge_equilibration():
    """Largest deviation of the electrostatic energy from the QEq minimum, chi*q/2 for neutral cells (eV)."""
    torch.manual_seed(0)
    n_frames, n_atoms = 2, 8
    layer = EwaldQeq(atomic_numbers=[1, 8], irreps_in={"pos": "1x1o", "node_features": "4x0e"}).double()
    data = {
        "pos": 6 * torch.rand(n_frames * n_atoms, 3),
        "cell": 6 * torch.eye(3).repeat(n_frames, 1, 1),
        "atom_types": torch.tensor([[0], [1]] * (n_frames * n_atoms // 2)),
        "node_features": torch.randn(n_frames * n_atoms, 4),
        "total_charge": torch.zeros(n_frames, 1),
        "batch": torch.arange(n_frames).repeat_interleave(n_atoms),
        "ptr": torch.arange(n_frames + 1) * n_atoms,
    }
    out = layer(data)
    minimum = 0.5 * (out["electronegativity"] * out["initial_charges"]).reshape(n_frames, n_atoms).sum(1)
    return (out["electrostatic_energy"].ravel() - minimum).abs().max().item()


parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
parser.add_argument("--curve", metavar="FILE")
args = parser.parse_args()
if args.curve:
    with open(args.curve, "w") as f:
        f.write("distance_A,coupling_eV\n")
        f.writelines(f"{d / 10:.1f},{coupling(d / 10):.6f}\n" for d in range(10, 125, 5))

checks = []
value = madelung()
checks.append(math.isclose(value, MADELUNG, abs_tol=1e-4))
print(f"Madelung constant of NaCl: {value:.6f} (exact {MADELUNG:.6f})")
print(f"Coupling of two charges 3 A apart: {coupling():.4f} eV")
error = charge_equilibration()
checks.append(error < 1e-6)
print(f"Error of the charge-equilibration energy: {error:.2e} eV")
print("PASS" if all(checks) else "FAIL")
raise SystemExit(not all(checks))
