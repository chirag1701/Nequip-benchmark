# Results

Force errors are in meV/Å and energy errors in meV/atom, always on the test frames. The numbers come from
[`results/runs.csv`](../results/runs.csv), which lists every run. Charge models are written as n1+n2, for example
NequIP-LR 1+3 for one layer in the charge network and three in the energy network.

Read this page together with the [known issues](known_issues.md). The most important one: the charge models contain no
Coulomb interaction between atoms.

- [Accuracy of the three models](#accuracy-of-the-three-models)
- [Dividing a fixed number of layers](#dividing-a-fixed-number-of-layers)
- [Number of training frames](#number-of-training-frames)
- [Cutoff radius](#cutoff-radius)
- [Charges](#charges)
- [Which epoch is saved](#which-epoch-is-saved)
- [Temperature transfer](#temperature-transfer)
- [Molecular dynamics](#molecular-dynamics)
- [What the results do and do not show](#what-the-results-do-and-do-not-show)

## Accuracy of the three models

| Model | Layers | 3BPA force | 3BPA energy | MAPI force | MAPI energy | GeTe force | GeTe energy |
|---|---|---:|---:|---:|---:|---:|---:|
| NequIP | 3 | 26.0 | 0.47 | 45.8 | 4.03 | 251.3 | 3.46 |
| NequIP | 4 | 21.4 | 0.36 | 37.9 | 3.83 | 245.9 | 7.03 |
| NequIP | 6 | 21.0 | 0.36 | 32.6 | 2.64 | 242.5 | 5.45 |
| NequIP-LR | 4+4 | 25.1 | 0.40 | 42.0 | 6.48 | 239.8 | 9.39 |
| NequIP-LR | 5+1 | 21.6 | 0.35 | 39.0 | 5.11 | 237.8 | 4.04 |
| NequIP-NoQeQ | 4+4 | 20.9 | 0.36 | 32.6 | 2.48 | 240.9 | 5.47 |
| NequIP-NoQeQ | 4+2 | 20.8 | 0.36 | 33.5 | 2.76 | 241.3 | 4.17 |

![Best model of each family](../figures/best_models.png)

*Test error of the model with the lowest validation force error in each family. NequIP-LR 5+1 on MAPI is the second
training of this model.*

On 3BPA the best models of the three families are within 1 meV/Å of each other. NequIP with 4 layers reaches
21.4 meV/Å with 439,000 parameters. NequIP-NoQeQ 4+4 reaches 20.9 with 1.3 million.

On MAPI, NequIP with 6 layers (32.6) and NequIP-NoQeQ 4+4 (32.6) are the most accurate models.
NequIP-LR is less accurate. Its best architecture is 5+1, with 39.0 and 36.3 meV/Å in two trainings. The order of the models
is different at other temperatures, see [below](#temperature-transfer).

On GeTe all models lie between 235 and 263 meV/Å. Predicting zero force gives 363 meV/Å. The differences between
the models carry no information, for the reason given in the [known issues](known_issues.md#gete).

![Predicted and reference forces](../figures/parity.png)

## Dividing a fixed number of layers

![Force error for each division of the layers](../figures/layer_allocation.png)

*The open circles are second trainings with other settings for the charge encoding or the length of the training.*

**3BPA**, force MAE

| Total | Model | n2 = 0 | n2 = 1 | n2 = 2 | n2 = 3 | n2 = 4 | n2 = 5 | n2 = 6 | NequIP |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 3 | NequIP-LR | 28.6 | 45.6 | 43.2 | 25.4 |  |  |  | 26.0 |
| 3 | NequIP-NoQeQ | 27.6 | – | – | – |  |  |  | 26.0 |
| 4 | NequIP-LR | 24.7 | 25.7 | 41.3 | 26.1 | 22.4 |  |  | 21.4 |
| 4 | NequIP-NoQeQ | 21.9 | – | – | – | 22.5 |  |  | 21.4 |
| 6 | NequIP-LR | 30.4 | 21.6 | 22.8 | 30.9 | 22.0 | 20.8 | 22.2 | 21.0 |
| 6 | NequIP-NoQeQ | 21.3 | – | 20.8 | 25.3 | 22.2 | 22.4 | 24.5 | 21.0 |

**MAPI-1000K**, force MAE

| Total | Model | n2 = 0 | n2 = 1 | n2 = 2 | n2 = 3 | n2 = 4 | n2 = 5 | n2 = 6 | NequIP |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 3 | NequIP-LR | 60.4 | – | 61.8 | 57.0 |  |  |  | 45.8 |
| 3 | NequIP-NoQeQ | 45.0 | – | – | – |  |  |  | 45.8 |
| 4 | NequIP-LR | 184.1 | 55.0 | 53.9 | 51.5 | 51.5 |  |  | 37.9 |
| 4 | NequIP-NoQeQ | 35.4 | – | – | – | 38.5 |  |  | 37.9 |
| 6 | NequIP-LR | 133.2 | 39.0 | 44.2 | 46.6 | 60.9 | 51.5 | 44.7 | 32.6 |
| 6 | NequIP-NoQeQ | 43.2 | 40.0 | 33.5 | 44.2 | 53.8 | 101.7 | – | 32.6 |

**GeTe**, force MAE

| Total | Model | n2 = 0 | n2 = 1 | n2 = 2 | n2 = 3 | n2 = 4 | n2 = 5 | n2 = 6 | NequIP |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 3 | NequIP-LR | 239.1 | 248.5 | 239.9 | 240.5 |  |  |  | 251.3 |
| 3 | NequIP-NoQeQ | 262.9 | – | – | – |  |  |  | 251.3 |
| 4 | NequIP-LR | 246.0 | 244.1 | 240.0 | 234.7 | 235.4 |  |  | 245.9 |
| 4 | NequIP-NoQeQ | 258.2 | – | – | – | – |  |  | 245.9 |
| 6 | NequIP-LR | 241.5 | 237.8 | 237.2 | 240.8 | 240.2 | 239.9 | 237.2 | 242.5 |
| 6 | NequIP-NoQeQ | 252.2 | 244.3 | 241.3 | 239.6 | 241.5 | 234.9 | – | 242.5 |

*A dash means that no model was trained.*

**3BPA.** With all layers in the energy network, NequIP-LR has the same error as NequIP (25.4, 22.4
and 22.2 against 26.0, 21.4 and 21.0 for 3, 4 and 6 layers). This is
expected, because the two models are then almost identical. Dividing a small number of layers evenly is much worse:
45.6 for 2+1, 43.2 for 1+2 and 41.3 for 2+2. The energy network starts again from the
element and one charge per atom, so neither of the two networks sees the surroundings as deeply as one network with all
the layers. With six layers there is no clear trend. The errors lie between 20.8 and 30.9 meV/Å, and two trainings of 5+1
gave 21.6 (50 charge bins, 4298 epochs) and 28.3 (10 charge bins, 2000 epochs).

**No energy network.** NequIP-NoQeQ 4+0 and 6+0 have errors of 21.9 and 21.3 meV/Å on 3BPA,
the same as NequIP. In these models the energy of an atom depends only on its element and its charge. One number per
atom is enough to carry everything the energy needs. It is a learned descriptor and not a physical charge.

**MAPI.** NequIP-LR 0+3, 0+4 and 0+6 have errors of 57.0, 51.5 and 44.7 meV/Å, NequIP with
the same number of layers 45.8, 37.9 and 32.6. These models are almost identical, so
the difference of 11 to 14 meV/Å shows the effect of the [training settings](known_issues.md#differences-between-the-configurations),
which were not the same on MAPI. Differences of this size between NequIP and the charge models should not be attributed
to the architecture. NequIP-NoQeQ and NequIP-LR were trained with similar settings, and NequIP-NoQeQ is more accurate for
8 of the 10 divisions that both have in common. NequIP-LR 4+0 and 6+0 became unstable during the training.

## Number of training frames

![Learning curves](../figures/learning_curves.png)

The test frames are the same for every training set. The charge models do not need fewer data than NequIP. On 3BPA,
NequIP-LR 4+4 has the largest error at every size, for example 59.9 meV/Å with 100 frames against
43.6 for NequIP with 4 layers. The run of NequIP-LR 4+4 with 50 frames of 3BPA stopped after 32 epochs and
is not shown.

## Cutoff radius

![Force error against the cutoff radius](../figures/cutoff.png)

On MAPI, a cutoff of 3 Å gives errors of about 140 meV/Å. The Pb–I distance is about 3.2 Å, so these models do not see
the lead iodide framework. If the charge models had long-range interactions, they could make up for part of this. On
3BPA the errors at 3 Å are 25 to 36 meV/Å, and those at 4 Å are close to the ones at 5 Å.
NequIP behaves in the same way: with 6 layers it has 25.3 meV/Å at 3 Å and 21.0 at 5 Å.

## Charges

![Predicted charges and DFT charges](../figures/charges.png)

I computed MBIS charges with DFT for 100 test frames of 3BPA. The calculations reproduce the forces of the dataset to
within 3.4 meV/Å, so the level of theory is the same.

The predicted charges do not agree with them. The correlation is 0.14 for NequIP-LR 4+4 and −0.45 for
NequIP-NoQeQ 4+4. Over all 54 models it lies between −0.66 and 0.68, and the sign is arbitrary. This is plausible: the
models were trained on energies and forces only, and without Coulomb interactions nothing distinguishes a positive from
a negative charge.

NequIP-NoQeQ does not fix the total charge. The charges of a neutral frame add up to −5.8 to +1.7 e on 3BPA, −31.7 to +52.4 e on GeTe and
−21.6 to +23.3 e on MAPI, depending on the model. NequIP-LR is neutral by construction.

## Which epoch is saved

![Saved model and last epoch](../figures/checkpoint_selection.png)

On MAPI the training program often saves an early epoch, because a few validation frames dominate the loss
([explanation](known_issues.md#checkpoint-selection-on-mapi)). In 39 of 47 MAPI runs the last epoch has a lower
validation force error than the saved model, and in 18 of them the test error drops by more than 10 meV/Å.

This changes the ranking of the models:

| Model | Saved model | Last epoch |
|---|---:|---:|
| NequIP 4 | 126.0 | 37.9 |
| NequIP 6 | 129.9 | 32.6 |
| NequIP-LR 4+4 | 45.4 | 42.0 |
| NequIP-NoQeQ 4+4 | 32.6 | 32.6 |

With the saved models, the charge models look three to four times better than NequIP. With the last epoch, the advantage
is gone. Earlier versions of this repository drew the wrong conclusion from the saved models.

![Validation error during training](../figures/training_curves.png)

*Validation force error during the training. The open circles mark the saved epoch.*

## Temperature transfer

![Force error at other temperatures](../figures/temperature_transfer.png)

The MAPI models were trained at 1000 K and tested on the trajectories at 300, 500 and 700 K. All values are in
[`results/temperature_transfer.csv`](../results/temperature_transfer.csv).

- **The test error at 1000 K is too optimistic.** The forces at 700 K are slightly smaller than at 1000 K, but the errors of
  the accurate models are larger. The test frames at 1000 K come from the same trajectory as the training frames, the
  frames at 700 K do not.
- **The ranking changes.** NequIP 6 (32.6) and NequIP-NoQeQ 4+2 (33.5) are nearly equal at 1000 K. At 700 K, NequIP 6
  has an error of 58.5 meV/Å, NequIP 4 has 47.6, and NequIP-NoQeQ 4+2 has 43.8, the lowest of all models. The order is the
  same at 300 and 500 K.
- NequIP-NoQeQ is therefore the most accurate model at the other temperatures, by 3 to 4 meV/Å. This may come from the
  charges, but also from the [training settings](known_issues.md#differences-between-the-configurations), which were
  different for NequIP on MAPI. The runs cannot separate the two.

## Molecular dynamics

<p align="center"><img src="../figures/md_stability.png" width="560" alt="Stability of the simulations"></p>

Each simulation had a length of 50 ps and was stopped when a force exceeded 50 eV/Å, the temperature exceeded three
times its target, or two atoms came too close. The three 3BPA models are stable at 600 K. All GeTe models fail at 1000 K,
after 0.9 to 31.3 ps. On MAPI both charge models fail within 6 ps at 1000 K. At 500 K, NequIP-NoQeQ 4+4 is stable and
NequIP-LR 4+4 fails after 41.4 ps. A low test error does not guarantee a stable simulation. Each simulation was run once,
with the saved models, and NequIP was not simulated on MAPI.

## What the results do and do not show

They show that

- charges learned from energies and forces give no clear improvement over NequIP on these datasets, when they enter only as
  features of the atoms;
- a random split of one short trajectory hides differences between models that appear at other temperatures;
- dividing a small number of layers evenly between charges and energy is a poor choice on 3BPA;
- such charges should not be interpreted as physical charges.

They do not show

- whether long-range electrostatics helps, because the models do not contain it;
- which of two models is better if their errors differ by a few meV/Å. Every configuration was trained with one seed. On
  MAPI, changing only the number of charge bins from 15 to 20 changed the error of NequIP-LR 5+1 from 39.0 to
  36.3 meV/Å and that of 2+4 from 60.9 to 42.2. Such a small change to the model
  should matter little, so differences of this size between single MAPI runs may be due to chance;
- anything about GeTe.
