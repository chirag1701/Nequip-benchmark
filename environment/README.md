# Environments

The three models are three versions of the same Python package, `nequip`, so each one needs its own environment.

| Environment | Used for | Source |
|---|---|---|
| `nequip` | runs named `*_nequip_*` | [NequIP 0.6.1](https://pypi.org/project/nequip/0.6.1/) from PyPI |
| `nequip-lr` | runs named `*_lr_*` | [nequip-charge](https://github.com/ahmad-research-group/nequip-charge), branch `charge-encoding`, commit `60eb4d7` |
| `nequip-noqeq` | runs named `*_noqeq_*` | [nequip-charge](https://github.com/ahmad-research-group/nequip-charge), branch `no-Qeq`, commit `c3813e3` |

Everything was run with Python 3.10, PyTorch 2.5.1 and CUDA 12.1. The scripts also work on a CPU.

## Installation

`install.sh` creates one environment in `environment/<name>`:

```bash
bash environment/install.sh nequip
bash environment/install.sh nequip-lr
bash environment/install.sh nequip-noqeq
```

Activate the one you need before running a script:

```bash
source environment/nequip-lr/bin/activate
python scripts/evaluate.py mapi_lr_4-4 --weights last_model.pth
```

The scripts that only read tables and predictions (`analyze_predictions.py`, `make_figures.py`, `check_config.py`)
run in any of the three.

## Patches

`install.sh` applies `patches/nequip-lr-device.patch` or `patches/nequip-noqeq-device.patch`. They fix an indexing
error on the GPU and do not change any number. All results in this repository were produced with this version.

`patches/nequip-lr-ewald-fix.patch` and `patches/nequip-noqeq-ewald-fix.patch` correct the electrostatic energy
described in [docs/known_issues.md](../docs/known_issues.md). They are not applied by default, because the trained
models only reproduce their published errors with the code they were trained with. Use them for new training runs:

```bash
bash environment/install.sh nequip-lr --ewald-fix
```

This creates `environment/nequip-lr-fixed` next to the original environment.

## DFT charges

`scripts/dft_charges.py` needs Psi4, which is easiest to install with conda:

```bash
conda create -n psi4 -c conda-forge python=3.11 psi4=1.11 ase
```
