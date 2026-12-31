# Datasets

All datasets are neutral and periodic. Energies are in eV, forces in eV/Å and positions in Å.
How to open the files is described in the [reading guide](reading_guide.md#datasets).

| Dataset | File | System | Atoms | Frames | Train / validation / test | Split |
|---|---|---|---:|---:|---|---|
| 3BPA | `data/3bpa.npz` | C₁₂H₁₂N₂O molecule in a 50 Å box | 27 | 4307 | 500 / 1669 / 2138 | sequential |
| GeTe | `data/gete.npz` | Ge₄₀Te₁₆₀ in a 19.1 Å cubic cell | 200 | 2100 | 1500 / 300 / 300 | sequential |
| MAPI-1000K | `data/mapi-1000K.extxyz` | (CH₃NH₃PbI₃)₈, 12.3 × 12.3 × 12.6 Å | 96 | 500 | 350 / 100 / 50 | random, seed 456 |

`data/mapi-300K.extxyz`, `data/mapi-500K.extxyz` and `data/mapi-700K.extxyz` contain 500 frames each of the same
MAPI cell at lower temperatures. They are used only to test how the models transfer between temperatures.

![Energy distributions of the splits](../figures/datasets.png)

## 3BPA

3-(benzyloxy)pyridin-2-amine is a flexible drug-like molecule. The data come from Kovács et al. (2021) and were
computed with ωB97X/6-31G(d). The training and validation frames were sampled at 300 K, and the test frames at 600 K:
the mean test energy lies 0.98 eV above the training mean, against 0.97 eV expected for a harmonic molecule with 27
atoms. The test error therefore measures extrapolation to a higher temperature, not interpolation.

## GeTe

One trajectory of a Ge–Te alloy, distributed with EGraFFBench (Bihani et al., 2024). It starts far from
equilibrium. The largest force component is 352 eV/Å in the first frame, 6 eV/Å after 40 frames and below 4 eV/Å after
60 frames. The training set contains this whole relaxation, while the validation and test sets contain only
equilibrated frames. The effect on the results is described in [known_issues.md](known_issues.md#gete).

## MAPI

Methylammonium lead iodide, a hybrid perovskite with organic cations between lead iodide octahedra. The 300, 500, 700
and 1000 K trajectories start from the same structure. The files do not record the DFT settings or the original
publication, so add that information before using them in new work.

MAPI-1000K is one short trajectory split at random. Test frames are therefore close in time to training frames, and the
test error is lower than it would be for an independent trajectory.

## Total charge

NequIP-LR needs the total charge of each frame. The files contain it as `total_charge`, which is zero everywhere.
Plain NequIP ignores this field, so all models read the same files.

## Terms of use

The datasets were made by others and stay under their original terms. Cite the original publications when using them:

- D. P. Kovács et al., *Linear Atomic Cluster Expansion Force Fields for Organic Molecules: Beyond RMSE*,
  J. Chem. Theory Comput. 17, 7696 (2021), [10.1021/acs.jctc.1c00647](https://doi.org/10.1021/acs.jctc.1c00647)
- V. Bihani et al., *EGraFFBench: Evaluation of Equivariant Graph Neural Network Force Fields for Atomistic
  Simulations*, Digital Discovery 3, 759 (2024), [10.1039/D4DD00027G](https://doi.org/10.1039/D4DD00027G)
