# Reproducing the results

The steps go from a fresh clone to the trained models, tables and figures. Run all commands from the root of the
repository. Each part can also be done on its own: to redraw the figures you do not need to train anything.

1. [Set up](#1-set-up)
2. [Evaluate a trained model](#2-evaluate-a-trained-model)
3. [Train a model](#3-train-a-model)
4. [Rebuild the tables and figures](#4-rebuild-the-tables-and-figures)
5. [Molecular dynamics](#5-molecular-dynamics)
6. [DFT charges](#6-dft-charges)
7. [Test of the electrostatics](#7-test-of-the-electrostatics)

## 1. Set up

```bash
git clone https://github.com/chirag1701/nequip-benchmark.git
cd nequip-benchmark
bash environment/install.sh nequip
bash environment/install.sh nequip-lr
bash environment/install.sh nequip-noqeq
```

Each model needs its own environment, because all three are versions of the same package. Activate the one that belongs
to the run: `nequip` for `*_nequip_*`, `nequip-lr` for `*_lr_*` and `nequip-noqeq` for `*_noqeq_*`. More details are in
[environment/README.md](../environment/README.md).

The clone contains nine trained models. This downloads the others from the release:

```bash
python scripts/download_checkpoints.py
```

## 2. Evaluate a trained model

```bash
source environment/nequip-noqeq/bin/activate
python scripts/evaluate.py mapi_noqeq_4-4 --weights last_model.pth
```

The output should agree with the row of the run in `results/runs.csv`. The column `weights` in that table says which of
the two files, `best_model.pth` or `last_model.pth`, was used.

| Option | Meaning |
|---|---|
| `--weights last_model.pth` | weights of the last epoch, MAPI runs only |
| `--split val` | evaluate the validation or training frames instead of the test frames |
| `--dataset data/mapi-500K.extxyz` | evaluate all frames of another file |
| `--frames 20` | use only 20 evenly spaced frames, for a quick check |
| `--batch-size 1` | use less memory |
| `--device cpu` | run without a GPU |
| `--out predictions.npz` | save the predictions |

## 3. Train a model

Check the configuration first:

```bash
python scripts/check_config.py configs/3bpa/3bpa_lr_4-4.yaml
```

The script reports an empty training, validation or test set, a charge model without periodic electrostatics, and
validation batches of very different size. It reports the last problem for every MAPI configuration. The files in
`configs/` are the original settings, and this problem was part of the original runs. For new runs on MAPI, change one line:

```yaml
metrics_key: validation_f_mae
```

Then train:

```bash
source environment/nequip-lr/bin/activate
nequip-train configs/3bpa/3bpa_lr_4-4.yaml
```

The results go to `runs/3bpa_lr_4-4/`. A training that was interrupted continues when the same command is run again.
Evaluate the new model by giving the folder instead of a name:

```bash
python scripts/evaluate.py runs/3bpa_lr_4-4
```

`last_model.pth` in a new training folder is not the same as in this repository. `nequip-train` stores the raw weights of
the last epoch there. The files in the release contain the averaged weights, which are the ones used for validation.

### On a cluster

`slurm/train.slurm` trains one configuration on one GPU. Set the partition, account and time limit for your cluster,
then submit it from the root of the repository:

```bash
sbatch slurm/train.slurm configs/3bpa/3bpa_lr_4-4.yaml
```

The job picks the environment from the name of the configuration.

### Training times

Hours on one NVIDIA A100 for the complete trainings with the full training set (median, and range in brackets):

| | 3BPA | GeTe | MAPI |
|---|---|---|---|
| NequIP | 7.6 (6.0–14.6) | 3.9 (3.4–9.6) | 8.8 (6.5–10.3) |
| NequIP-LR | 15.3 (8.1–25.5) | 5.8 (2.4–15.0) | 1.3 (0.3–6.0) |
| NequIP-NoQeQ | 20.9 (15.8–26.1) | 6.1 (2.6–16.1) | 2.7 (1.2–6.3) |

3BPA runs last longest because almost all of them use the full 2000 epochs. GeTe and MAPI runs stop early. The spread
is large, because the time also depends on the number of layers.

Repeating a training with the same seed does not give exactly the same model, because some GPU operations are not
deterministic. For most runs the difference is small, but it can change when the training stops.

### With corrected electrostatics

No model in this repository was trained with the corrected Ewald sum. To do so, install the patched version and use the
same configurations:

```bash
bash environment/install.sh nequip-lr --ewald-fix
source environment/nequip-lr-fixed/bin/activate
```

## 4. Rebuild the tables and figures

These scripts run in any of the three environments.

```bash
python scripts/download_checkpoints.py --predictions
python scripts/analyze_predictions.py
python scripts/make_figures.py
```

`analyze_predictions.py` computes all errors again from the raw predictions, compares them with `results/runs.csv` and
stops with an error message if they differ. It also writes the baselines and the tables for elements and charges.
`make_figures.py` draws all figures as PDF and PNG. Give a name to draw only one:

```bash
python scripts/make_figures.py learning_curves
```

## 5. Molecular dynamics

`scripts/md.py` runs Langevin dynamics at constant temperature with a friction of 0.002 fs⁻¹ and stops when the
structure becomes unphysical. These commands correspond to the rows of `results/md_summary.csv`:

| System | Environment | Command |
|---|---|---|
| 3BPA, 600 K | `nequip` | `python scripts/md.py 3bpa_nequip_4_repeat1 --temperature 600 --frame -1 --molecule --out md/3bpa_nequip` |
| 3BPA, 600 K | `nequip-lr` | `python scripts/md.py 3bpa_lr_1-5 --temperature 600 --frame -1 --molecule --out md/3bpa_lr` |
| 3BPA, 600 K | `nequip-noqeq` | `python scripts/md.py 3bpa_noqeq_4-4 --temperature 600 --frame -1 --molecule --out md/3bpa_noqeq` |
| GeTe, 1000 K | `nequip` | `python scripts/md.py gete_nequip_6 --temperature 1000 --timestep 2 --frame -1 --out md/gete_nequip` |
| GeTe, 1000 K | `nequip-lr` | `python scripts/md.py gete_lr_3-0 --temperature 1000 --timestep 2 --frame -1 --out md/gete_lr` |
| GeTe, 1000 K | `nequip-noqeq` | `python scripts/md.py gete_noqeq_1-5 --temperature 1000 --timestep 2 --frame -1 --out md/gete_noqeq` |
| MAPI, 1000 K | `nequip-lr` | `python scripts/md.py mapi_lr_4-4 --temperature 1000 --out md/mapi_lr_1000K` |
| MAPI, 1000 K | `nequip-noqeq` | `python scripts/md.py mapi_noqeq_4-4 --temperature 1000 --out md/mapi_noqeq_1000K` |
| MAPI, 500 K | `nequip-lr` | `python scripts/md.py mapi_lr_4-4 --temperature 500 --out md/mapi_lr_500K` |
| MAPI, 500 K | `nequip-noqeq` | `python scripts/md.py mapi_noqeq_4-4 --temperature 500 --out md/mapi_noqeq_500K` |

The defaults are a time step of 0.5 fs, a length of 50 ps and the saved `best_model.pth`. `--frame -1` starts from the
last frame of the dataset. Without it the run starts from the first frame.

The script is a shorter version of the program that was used for the results. The settings and the failure limits are
the same, but the random numbers are not. A new trajectory therefore follows a different path and fails at a different
time. One trajectory per model shows whether a model is roughly stable, not how long it is stable on average.

## 6. DFT charges

The reference charges of 100 3BPA test frames were computed with Psi4 at the level of theory of the dataset,
ωB97X/6-31G(d):

```bash
conda activate psi4
python scripts/dft_charges.py --frames 100 --threads 8 --out results/dft_charges_3bpa.csv
```

The script prints the difference between its energies and forces and those in the dataset.

## 7. Test of the electrostatics

```bash
source environment/nequip-lr/bin/activate
python scripts/test_ewald.py
```

With the code used for the runs the test ends with `FAIL`. With the patched version it ends with `PASS`. The numbers
and their meaning are in [known_issues.md](known_issues.md#electrostatics).
