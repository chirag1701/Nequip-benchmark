# Known issues

Read this page before drawing conclusions from the numbers. The issues were found while the runs were being checked for
this repository. None of the models was retrained afterwards.

| Issue | Affects | Consequence |
|---|---|---|
| [Missing terms in the Ewald sum](#electrostatics) | every NequIP-LR and NequIP-NoQeQ model | the charge models contain no Coulomb interaction between atoms |
| [Dropped χ·q term](#charge-equilibration-energy) | every NequIP-LR model | the electrostatic energy is not the charge-equilibration energy |
| [Unrelaxed training frames](#gete) | every GeTe model | GeTe does not separate good models from bad ones |
| [Uneven validation batches](#checkpoint-selection-on-mapi) | MAPI models | the saved "best" model is often an early epoch |
| [Different charge encoding](#charge-encoding-of-mapi_lr_3-3) | `mapi_lr_3-3` | the published code loads the model but predicts wrong forces |
| [Linear solver on CPUs](#linear-solver-on-cpus) | NequIP-LR on a CPU | wrong charges for batches of large cells |
| [One seed per configuration](#one-seed) | all | differences of a few meV/Å are not significant |

## Electrostatics

For periodic systems the charge models compute the electrostatic energy with an Ewald sum. In the code used here, the
function that lists the lattice vectors (`get_shifts_within_cutoff` in `nequip/nn/_ewald.py`) returns one vector,
`(s, s, s)`, instead of all vectors from `-s` to `s`:

```python
torch.arange(float(shift[0]), float(shift[0]) + 1)    # as published
torch.arange(-float(shift[0]), float(shift[0]) + 1)   # corrected
```

Almost the whole sum is missing. For rock salt the code gives a Madelung constant of 1.4142 instead of 1.7476, and the
interaction energy of two charges is zero at any distance.

<p align="center"><img src="../figures/electrostatics.png" width="420" alt="Coupling of two charges"></p>

What remains is a term proportional to the square of each charge. The consequences are:

- No charge model in this repository describes long-range electrostatics. The results show the effect of adding charges
  as extra atomic features, not the effect of adding Coulomb interactions.
- In NequIP-LR, atoms influence each other beyond the receptive field only through the constraint on the total charge.
- With `n1 = 0`, the NequIP-LR charges depend only on the element. NequIP-LR 0+n is then nearly the same model as
  NequIP with n layers. On 3BPA, where both were trained in the same way, their errors agree within 1.2 meV/Å.
- The trained models work only with the code they were trained with. With the corrected sum, the force error of
  `mapi_lr_4-4` rises from 45 to 649 meV/Å on 50 test frames (`results/corrected_electrostatics.csv`).

The error is in the public code at the commits listed in [environment/README.md](../environment/README.md).
`patches/nequip-*-ewald-fix.patch` corrects it, and `scripts/test_ewald.py` tests it:

```console
$ python scripts/test_ewald.py            # published code
Madelung constant of NaCl: 1.414214 (exact 1.747565)
Coupling of two charges 3 A apart: 0.0000 eV
Error of the charge-equilibration energy: 9.21e-01 eV
FAIL
```

With the patch the Madelung constant is exact, the energy of a batch equals the energies of its frames, and the forces
agree with finite differences of the energy to 10⁻⁶ eV/Å.

## Charge-equilibration energy

NequIP-LR finds the charges that minimise χ·q + ½ q·A·q. When all frames of a batch have the same number of atoms, as
in every dataset here, the code multiplies the charges of each frame by the electronegativity χ of a single atom
instead of each atom's own value. The charges sum to zero, so the term χ·q vanishes and the energy is ½ q·A·q. The
charges themselves are correct. The same patch fixes this.

## GeTe

The training set starts with about 60 frames of an unrelaxed structure, with forces up to 352 eV/Å. The validation and
test sets contain only equilibrated frames with forces below 4 eV/Å. The first frames set the normalisation and
dominate the loss, so every GeTe model has its lowest validation error after one or two epochs and gets worse from
there. All of them end at 235–263 meV/Å. Predicting zero force gives 363 meV/Å, and predicting a constant energy gives a
lower energy error (3.3 meV/atom) than most models.

The GeTe numbers are included for completeness. They do not support a ranking of the models. New runs should leave out
the first 60 frames.

## Checkpoint selection on MAPI

`nequip-train` saves the model with the lowest validation loss, and it averages that loss over batches. The 100 MAPI
validation frames form batches of 32, 32, 32 and 4 frames, so the last four frames make up a quarter of the loss. One
of them has a force of 33 eV/Å. The saved model is therefore often an early epoch: for `mapi_nequip_4` it is epoch 8 of
769, with a validation force error of 128 meV/Å, against 41 meV/Å at the end of the training.

For this reason the MAPI folders contain two sets of weights, `best_model.pth` and `last_model.pth`. The results use
the one with the lower force error on the validation frames. `results/runs.csv` lists both. The test frames play no part
in this choice.

![Saved model and last epoch](../figures/checkpoint_selection.png)

The problem can be avoided with `metrics_key: validation_f_mae`, or with a validation batch size that divides the number
of validation frames. `scripts/check_config.py` checks for it.

## Charge encoding of `mapi_lr_3-3`

This run was trained with a single charge bin (`num_categories: 1`). In that case the published code passes the charge
to the energy network unchanged. The version used for this run still applied the Gaussian encoding. If the model is
loaded with the published code, its validation force error is 735 meV/Å instead of the 54.6 meV/Å in its training log.
With the Gaussian encoding the logged value is reproduced exactly. `load_model` in `scripts/evaluate.py` takes care of
this. No other run uses a single bin.

## Linear solver on CPUs

NequIP-LR solves a linear system for each frame. On an AMD CPU with several threads, PyTorch 2.5.1 with MKL returned
wrong solutions for batches of 200-atom cells, sometimes without an error message. `predict` in `scripts/evaluate.py`
therefore evaluates one frame at a time on a CPU. Keep a batch size of 1 if you run the model from your own code.

## Differences between the configurations

The runs were made over a longer period and not all settings are the same. These differences matter most:

- On MAPI, NequIP used a batch size of 1 and stopped after 200 epochs without improvement. The charge models used a batch
  size of 5 and a limit of 50 epochs (100 for `mapi_noqeq_4-4` and `mapi_noqeq_1-5`). NequIP therefore made more
  optimisation steps.
- Some charge models use a different number of bins or range for the charge encoding (`num_categories`, `qmin`,
  `qmax`). The `notes` column of `results/runs.csv` lists them.
- A few runs ended at the time limit of the cluster. The `stopped_by` column shows which.

## One seed

Each configuration was trained with one seed, so the spread between seeds is unknown. The runs ending in `_repeat1` are
second trainings with the same seed. Nine of them use the same settings as the first training and give nearly the same
errors. The other three differ in the number of charge bins, and one of them also in the length of the training. The errors of
these pairs differ by 7 meV/Å on 3BPA (`3bpa_lr_5-1`) and by 3 and 19 meV/Å on MAPI (`mapi_lr_5-1`, `mapi_lr_2-4`). A single
run is therefore uncertain, above all on the small MAPI dataset.
