# Reading guide

This page explains how the repository is organised, how runs are named, and how to open each type of file.

- [I want to…](#i-want-to)
- [How runs are named](#how-runs-are-named)
- [Folders](#folders)
- [File formats](#file-formats)
- [Loading a model in Python](#loading-a-model-in-python)
- [Release files](#release-files)
- [Terms](#terms)

## I want to…

| Goal | Where to look |
|---|---|
| see the main results | [README](../README.md), then [results.md](results.md) |
| compare the errors of all models | [`results/runs.csv`](../results/runs.csv) |
| know what to be careful about | [known_issues.md](known_issues.md) |
| understand the three models | [models.md](models.md) |
| run a trained model | [Loading a model in Python](#loading-a-model-in-python) |
| train a model again | [reproduce.md](reproduce.md) |
| use the datasets | [datasets.md](datasets.md) |
| read one document from start to end | [`report/report.pdf`](../report/report.pdf) |
| learn to run jobs on a cluster | [`docs/hpc_guide.pdf`](hpc_guide.pdf) |

## How runs are named

One name identifies a run everywhere: its configuration, weights, training curve and predictions.

```
<dataset>_<model>_<layers>[_rc<cutoff>][_n<frames>][_repeat<k>]
```

| Part | Values | Meaning |
|---|---|---|
| dataset | `3bpa`, `gete`, `mapi` | training dataset; `mapi` is the 1000 K set |
| model | `nequip`, `lr`, `noqeq` | NequIP, NequIP-LR or NequIP-NoQeQ |
| layers | `4` or `1-3` | number of layers; for the charge models, charge network and energy network |
| `_rc3`, `_rc4` | optional | cutoff radius in Å, if it is not 5 |
| `_n50`, … | optional | number of training frames, if it is not the full training set |
| `_repeat1` | optional | second training with the same layers; the `notes` column of `runs.csv` says if other settings differ |

Examples:

- `3bpa_nequip_4` is NequIP with 4 layers on 3BPA.
- `mapi_lr_1-3` is NequIP-LR on MAPI with 1 layer in the charge network and 3 in the energy network. In the text and
  figures the same model is written "NequIP-LR 1+3".
- `mapi_noqeq_4-4_n50` is NequIP-NoQeQ 4+4 trained on 50 frames.

The files that belong to `mapi_lr_1-3` are:

```
configs/mapi/mapi_lr_1-3.yaml               settings
results/runs.csv                            one row with its errors
results/training_curves/mapi_lr_1-3.csv     errors after every epoch
checkpoints/mapi_lr_1-3/                    trained weights (from the release)
results/predictions/mapi_lr_1-3.npz         predictions for the test frames (from the release)
```

## Folders

| Folder | Content |
|---|---|
| `data/` | datasets |
| `configs/` | one training configuration per run, sorted by dataset |
| `results/` | tables with errors, training curves, charges and molecular dynamics |
| `figures/` | all figures, as PDF and PNG |
| `checkpoints/` | trained models; nine are included, the others are in the release |
| `scripts/` | evaluation, analysis, figures, molecular dynamics and tests |
| `patches/` | changes to the source code of the charge models |
| `environment/` | installation of the three Python environments |
| `slurm/` | job script for training on a cluster |
| `docs/` | documentation |
| `report/` | technical report, as PDF and LaTeX |
| `archive/` | earlier reports, notebooks and outputs, with a [list of corrections](../archive/README.md) |

## File formats

### Datasets

`data/3bpa.npz` and `data/gete.npz` are NumPy archives:

```python
import numpy as np

d = np.load("data/3bpa.npz")
d["pos"]             # (frames, atoms, 3)  positions in Å
d["forces"]          # (frames, atoms, 3)  forces in eV/Å
d["energy"]          # (frames, 1)         total energy in eV
d["atomic_numbers"]  # (atoms,)            the same for every frame
d["cell"]            # (3, 3)              cell vectors in Å, the same for every frame
```

The MAPI files are in extended XYZ format, which ASE, OVITO and VMD can read:

```python
from ase.io import read

frames = read("data/mapi-1000K.extxyz", ":")
frames[0].get_potential_energy(), frames[0].get_forces()
```

### `results/runs.csv`

One row per run.

| Column | Meaning |
|---|---|
| `run`, `dataset`, `model` | name, dataset and model |
| `n1`, `n2` | layers; for the charge models, charge network and energy network |
| `r_max` | cutoff radius (Å) |
| `n_train`, `n_val`, `n_test` | number of frames |
| `parameters` | trainable parameters |
| `epochs`, `stopped_by`, `hours` | length of the training, why it ended, and the time on one NVIDIA A100 GPU |
| `weights`, `epoch_reported` | which weights give the errors in this row, and the epoch they come from |
| `force_mae`, `force_rmse` | test errors of the force components (meV/Å) |
| `energy_mae`, `energy_rmse` | test errors of the total energy (meV/atom) |
| `epoch_saved` | epoch of `best_model.pth` |
| `*_best_model`, `*_last_model` | errors of both sets of weights; `val_` marks the validation set |
| `notes` | settings that differ from the other runs, and problems |

For 3BPA and GeTe only the saved best model is available, so the `*_last_model` columns are empty.

```python
import pandas as pd

runs = pd.read_csv("results/runs.csv")
runs[runs.dataset == "MAPI-1000K"].sort_values("force_mae")[["run", "force_mae", "energy_mae"]].head()
```

### Other tables in `results/`

| File | Content |
|---|---|
| `training_curves/<run>.csv` | loss, learning rate and errors after every epoch; force errors in meV/Å, energy errors in meV/atom |
| `baselines.csv` | errors of predicting zero force and a constant energy |
| `force_errors_by_element.csv` | force error for each element |
| `charges_by_element.csv` | mean and spread of the predicted charges |
| `charges_vs_dft.csv` | correlation of the 3BPA charges with DFT charges |
| `dft_charges_3bpa.csv` | DFT charges of 100 3BPA test frames: MBIS, Mulliken and Löwdin |
| `electrostatic_coupling.csv` | energy of two charges against distance, before and after the correction |
| `corrected_electrostatics.csv` | errors of six trained models before and after the correction |
| `temperature_transfer.csv` | errors of MAPI models at temperatures they were not trained on |
| `md_summary.csv`, `md_traces.csv` | stability of the molecular dynamics runs |

### Predictions

`results/predictions/<run>.npz` holds the raw predictions for the test frames. Files ending in `_last.npz` come from
`last_model.pth`.

| Array | Shape | Unit |
|---|---|---|
| `frame` | (n_test,) | index of the frame in the dataset file, starting at 0 |
| `energy` | (n_test,) | eV |
| `forces` | (n_test, atoms, 3) | eV/Å |
| `charges` | (n_test, atoms) | e, charge models only |
| `electrostatic_energy` | (n_test,) | eV, charge models only |

```python
import numpy as np

data = np.load("data/3bpa.npz")
p = np.load("results/predictions/3bpa_nequip_4.npz")
error = p["forces"] - data["forces"][p["frame"]]
print(1000 * abs(error).mean(), "meV/Å")
```

### Configurations

The files in `configs/` are input files for `nequip-train`. The comment in the first line names the model. The settings
that matter most here:

| Setting | Meaning |
|---|---|
| `num_layers` | layers of NequIP, or of the charge network in the charge models (n1) |
| `num_layers_charge` | layers of the energy network that receives the charges (n2); despite its name, not a charge layer |
| `r_max` | cutoff radius (Å) |
| `num_categories`, `qmin`, `qmax` | bins and range used to encode the charge of an atom |
| `n_train`, `n_val`, `train_val_split`, `dataset_seed` | data split; all remaining frames are test frames |

### Checkpoints

`checkpoints/<run>/` contains:

| File | Content |
|---|---|
| `config.yaml` | complete configuration written by the training program; needed to rebuild the model |
| `best_model.pth` | weights with the lowest validation loss |
| `last_model.pth` | averaged weights of the last epoch, MAPI runs only |

The `.pth` files are PyTorch state dictionaries. They contain only the weights, so they have to be loaded together with
`config.yaml` in the [environment](../environment/README.md) of the model.

## Loading a model in Python

```bash
bash environment/install.sh nequip-noqeq
source environment/nequip-noqeq/bin/activate
python scripts/evaluate.py mapi_noqeq_4-4 --weights last_model.pth
```

The functions in `scripts/evaluate.py` can also be used from your own code:

```python
import sys
sys.path.insert(0, "scripts")
import numpy as np
from evaluate import load_dataset, load_model, predict

model, config = load_model("checkpoints/mapi_noqeq_4-4", "last_model.pth")
data = load_dataset("data/mapi-1000K.extxyz")
result = predict(model, config, data, frames=np.array([0, 1, 2]))
result["energy"], result["forces"], result["charges"]
```

`predict` accepts any dictionary with the keys `pos`, `cell` and `numbers`, so other structures with the same elements
work as well.

## Release files

Large files are attached to the [v1.0 release](https://github.com/chirag1701/nequip-benchmark/releases/tag/v1.0).

| File | Content |
|---|---|
| `checkpoints.zip` | weights and configuration of all runs |
| `predictions.zip` | raw test predictions of all runs |
| `training_logs.zip` | original log and metrics file of every run |
| `md_trajectories.zip` | molecular dynamics trajectories |
| `other_runs.zip` | runs outside the benchmark: GeTe without periodic electrostatics, MAPI at other temperatures, early tests |
| `extra_data.zip` | MAPI frames in a cell of twice the size, and the full output of the DFT calculations |

`python scripts/download_checkpoints.py` downloads the models and puts them in the right place. Add `--predictions` for
the predictions.

## Terms

| Term | Meaning |
|---|---|
| MAE, RMSE | mean absolute error, root mean square error |
| charge network | first set of layers in the charge models; its output determines the atomic charges |
| energy network | second set of layers; receives the elements and charges and predicts the energy |
| QEq | charge equilibration: charges from minimising an energy with a fixed total charge |
| MBIS | method for dividing a DFT electron density into atomic charges |
| receptive field | distance up to which atoms influence each other: number of layers × cutoff radius |
