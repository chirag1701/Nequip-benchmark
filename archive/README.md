# Archive

This folder keeps the earlier reports, notebooks and outputs of the project. Apart from removed file paths they are
unchanged and show how the work developed. Many of their conclusions turned out to be wrong when the runs were checked again. **Use the tables in
[`results/`](../results/) and the text in [`docs/`](../docs/) instead**, and read the corrections below before quoting
anything from here.

## Contents

### `old_reports/`

| File | Content |
|---|---|
| `EGraFFs.pdf` | presentation of the EGraFFBench paper, November 2024 |
| `Comparative_Analysis_300K_vs_1000K.pdf` | first test runs on MAPI at 300 K and 1000 K |
| `Nequip_vs_NequipLR_Report2.pdf` | NequIP and NequIP-LR on MAPI and 3BPA, six layers |
| `Report3.pdf` | three and four layers, cutoff radius, first NequIP-NoQeQ runs |
| `GeTe_report4.pdf` | GeTe |
| `Nequip-benchmark_calc.pdf` | tables with all errors known at that time |
| `box_plots_histograms.pdf` | charges per element for six models |

### `old_outputs/`

Predictions for the test frames in extended XYZ format, one file per model with four charge-network and four
energy-network layers. Energies are in eV and forces in eV/Å. The force errors below were computed from these files.

| File | Run in this repository | Force MAE (meV/Å) |
|---|---|---:|
| `resultsBPA-LR.xyz` | `3bpa_lr_4-4` | 25.1 |
| `resultsBPA-NoQeQ.xyz` | `3bpa_noqeq_4-4` | 20.9 |
| `resultsMAPI-LR.xyz` | `mapi_lr_4-4`, saved best model | 45.4 |
| `resultMAPI-NoQeQ.xyz` | `mapi_noqeq_4-4`, saved best model | 32.6 |
| `resultsGeTe-NoQeQ.xyz` | earlier training of `gete_noqeq_4-4` | 241.0 |
| `resultsGeTe-LR.xyz` | none: **trained without `pbc: true`** | 859.8 |

The last file comes from a model that treated the crystal as an isolated molecule. Do not use it for comparisons. The
corrected run is `gete_lr_4-4`, with an error of 239.8 meV/Å.

### `old_notebooks/` and `old_configs/`

`final_plots.ipynb` and `generate_plots.py` draw the figures of the reports from numbers typed in by hand, so they
contain the same errors as the tables. The other notebooks are the first trainings on Google Colab, based on the
Allegro tutorial. The configurations are examples from the same period. `GeTe_charge.yaml` and `gete_charge4-4.yaml`
do not set `pbc: true`, and the second one describes a 0+4 model despite its name. Use the files in
[`configs/`](../configs/) for new runs.

## How to read the old plots

- "Number of charge layers", or `n_charge`, is the number of layers **after** the charges are computed. In this
  repository it is called n2, the energy network. `n_charge = 0` means that all layers are in the charge network.
- `n_charge = 0` was often labelled NequIP. It is NequIP-LR n+0, which is a different model.
- Force errors are in eV/Å. Energy errors `e_mae` are in eV for the whole cell, and `e/N_mae` in eV per atom.
- All MAPI values belong to the saved best model, which was often an early epoch
  ([known issues](../docs/known_issues.md#checkpoint-selection-on-mapi)).

## Corrections

Force errors are in meV/Å and energy errors in meV/atom. Current values come from `results/runs.csv`.

### Applies to all documents

| Earlier claim | What is wrong | Corrected statement |
|---|---|---|
| The charge models describe long-range interactions. | The Ewald sum in the code leaves out the interaction between different atoms ([details](../docs/known_issues.md#electrostatics)). | The charges act as additional atomic features. Nothing here shows an effect of long-range electrostatics. |

### Earlier README

| Earlier claim | What is wrong | Corrected statement |
|---|---|---|
| "more geometric layers → consistently helps" | True for NequIP, but not for the layers before the charges. | NequIP with 3, 4 and 6 layers: 26.0, 21.4, 21.0 on 3BPA and 45.8, 37.9, 32.6 on MAPI. NequIP-LR 3+0, 4+0 and 6+0: 28.6, 24.7, 30.4 on 3BPA. |
| "charge modeling → helps initially, then saturates" | The comparison used values of other models as the NequIP reference. | No clear gain over NequIP. On MAPI the best charge model and NequIP 6 are equal (32.6). On 3BPA NequIP 6 has 21.0 and the charge models with the lowest errors have 20.5 to 20.9. |
| "too many charge layers → hurts performance" | The plots count the layers of the energy network. | Models with all layers in the energy network are among the best on 3BPA: 25.4 (0+3), 22.4 (0+4) and 22.2 (0+6). |
| "3BPA benefits more from charge modeling" | Same reference problem. | NequIP 4 has 21.4, NequIP-LR 4+4 has 25.1 and NequIP-NoQeQ 4+4 has 20.9. |
| "GeTe is unstable with QEq" | The NequIP-LR runs on GeTe did not set `pbc: true`. | With this setting all 17 NequIP-LR runs lie between 234.7 and 248.5, close to NequIP (242.5 to 251.3). GeTe does not separate the models ([details](../docs/known_issues.md#gete)). |
| "MAPI works best with a mix" | The errors belong to early epochs. | The lowest errors are 32.6 for NequIP 6 and 32.6 for NequIP-NoQeQ 4+4. NequIP-LR reaches 39.0 and 36.3 in two trainings of 5+1. |

### `Nequip_vs_NequipLR_Report2.pdf`

| Earlier claim | What is wrong | Corrected statement |
|---|---|---|
| NequIP-LR has a lower error than NequIP on MAPI for `n_charge` 1 and 2. | The NequIP value (43.3, energy 4.10) comes from a run whose model and configuration are lost. | NequIP 6 has 32.6 and an energy error of 2.64. NequIP-LR 5+1 has 39.0 and 5.11 (second training 36.3 and 3.49), NequIP-LR 4+2 has 44.2 and 5.81. |
| "Long range interactions are very significant in 3bpa." | The code contains no long-range interactions, and the NequIP reference (25.7) is too high. | NequIP 6 has 21.0. The best NequIP-LR model with six layers, 1+5, has 20.8. |
| The lowest energy error is reached with `n_charge = 5`, "significantly lower than Nequip". | Same reference value. | Energy errors: 0.389 for NequIP-LR 1+5 and 0.361 for NequIP 6. |

### `Report3.pdf`

| Earlier claim | What is wrong | Corrected statement |
|---|---|---|
| "Adding charge-encoding reduces the errors considerably" on MAPI (three and four layers). | The reference is NequIP-LR 3+0 and 4+0, and the saved models come from epochs 111 and 7. | NequIP has 45.8 with three layers and 37.9 with four. The best NequIP-LR models of the same depth have 57.0 (0+3) and 51.5 (1+3 and 0+4). |
| "Scaling charge layers are not helpful" | The axis shows the energy network. | More layers in the energy network do help. NequIP-LR 0+3, 0+4 and 0+6: 57.0, 51.5, 44.7 on MAPI and 25.4, 22.4, 22.2 on 3BPA. |
| "Smaller nequip-lr models give better results than bigger nequip models" on 3BPA. | NequIP-LR 0+3 (25.4) was compared with the value of 25.7 for NequIP with six layers. | NequIP with six layers has 21.0. |
| The charge-equilibration models are more robust than NequIP-NoQeQ on MAPI. | The errors belong to early epochs. | For the same layers NequIP-NoQeQ has the lower error in most cases, for example 32.6 against 42.0 for 4+4 and 33.5 against 44.2 for 4+2. |

### `GeTe_report4.pdf`

| Earlier claim | What is wrong | Corrected statement |
|---|---|---|
| Charge encoding increases the errors on GeTe because its electrons are delocalised. | The runs did not set `pbc: true`, so the equations for an isolated molecule were applied to a crystal. This caused errors up to 12,000. | With periodic boundary conditions the errors are 234.7 to 248.5. They say nothing about the electronic structure of GeTe. |
| NequIP-NoQeQ gives "a considerable improvement" over the other two models. | The NequIP-NoQeQ runs did set `pbc: true`. | With the same setting the three models agree: 234.7 to 248.5 for NequIP-LR, 234.9 to 262.9 for NequIP-NoQeQ and 242.5 to 251.3 for NequIP. |

### `Nequip-benchmark_calc.pdf`

| Table | What is wrong | Corrected value or statement |
|---|---|---|
| 1.2, `n_charge = 0`, "NEquIP" (184.1) | This is NequIP-LR 4+0, saved at epoch 7. | NequIP 4: 37.9 |
| 1.2.1 and 1.2.2, `n_charge = 0` (43.3) | NequIP with six layers, not a charge model. The model and configuration are lost. | NequIP 6: 32.6 |
| 1.2.1, `n_charge = 1` and 4 (36.3 and 42.2) | Earlier trainings with 20 instead of 15 bins for the charges. They are part of the benchmark as `mapi_lr_5-1_repeat1` and `mapi_lr_2-4_repeat1`. | The trainings with 15 bins gave 39.0 (5+1) and 60.9 (2+4). The difference shows how much two trainings of the same architecture can differ on this small dataset. |
| 1.2.1, `n_charge = 2` (38.4) | No log or model was found. | NequIP-LR 4+2: 44.2 |
| 1.2.1, `n_charge = 3` (53.5) | No log was found. | NequIP-LR 3+3: 46.6 |
| 1.3.2, NequIP cutoff 3 and 4 Å (117.0 and 26.7) | These models were trained and tested on the 700 K frames. | They cannot be compared with the value at 5 Å. |
| 2.2 and 2.4.2, `n_charge = 3` (19.0) | No log or model was found. | NequIP-LR 1+3: 26.1 in both trainings |
| 2.3, `n_charge = 0`, and 2.4.2 and 2.4.3, cutoff 5 Å (25.7) | One earlier NequIP run with six layers, listed for both charge models and also for four layers. | NequIP 6: 21.0, NequIP 4: 21.4, NequIP-LR 6+0: 30.4, NequIP-NoQeQ 6+0: 21.3 |
| 2.4.1 and 2.4.2, "NEquIP (Standard)" at 3 and 4 Å | These are NequIP-LR 3+0 and 4+0. | See `3bpa_lr_3-0_rc3`, `3bpa_lr_3-0_rc4`, `3bpa_lr_4-0_rc3` and `3bpa_lr_4-0_rc4` in `results/runs.csv`. |
| 3.1, 3.2 and 3.3.1, GeTe with NequIP-LR | All runs without `pbc: true`. | See `gete_lr_*` in `results/runs.csv`. |
| 3.3.2, `n_charge = 0` (874.3) | Value of NequIP-LR 6+0 without `pbc: true`. | NequIP-NoQeQ 6+0: 252.2 |
| "It establishes SOTA performance with NequIP-NoQeQ for GeTe." | The report did not check that the published values use the same data split. The energy error of 3.06 is hardly better than predicting a constant energy (3.30). | No such claim can be made. The best force error in the report is 234.9. Predicting zero force gives 363.2. |

### Other reports

| Report | Note |
|---|---|
| `Comparative_Analysis_300K_vs_1000K.pdf` | Shows training and validation errors of single test runs. No test set was used. In the second table the training and validation energy errors at 1000 K are identical, which is probably a copying error. |
| `box_plots_histograms.pdf` | The predicted charges are not physical charges. In the MAPI model iodine is positive and lead negative. The charges on page 4 (GeTe, NequIP-LR) belong to a run without `pbc: true`. |
