# NequIP charge benchmark

How much do charges help an equivariant interatomic potential, and where should its layers go?

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Release](https://img.shields.io/github/v/release/chirag1701/nequip-benchmark)](https://github.com/chirag1701/nequip-benchmark/releases)
![Python 3.10](https://img.shields.io/badge/python-3.10-blue.svg)
![NequIP 0.6.1](https://img.shields.io/badge/NequIP-0.6.1-1baf7a.svg)

This repository compares [NequIP](https://github.com/mir-group/nequip) with two versions of it that also predict atomic
charges, [NequIP-LR and NequIP-NoQeQ](https://github.com/ahmad-research-group/nequip-charge). It contains 141 training
runs on three datasets, with all configurations, trained models, test predictions, training curves and analysis scripts.

![3BPA, GeTe and MAPbI3](figures/structures.png)

**New here?** The [reading guide](docs/reading_guide.md) explains the folders, file names and file formats. The
[technical report](report/report.pdf) describes the whole study in one document.

## Question

NequIP predicts energies and forces from a graph of neighbouring atoms. NequIP-LR and NequIP-NoQeQ split the network in
two. The first part (n1 layers) predicts a charge for every atom, the second part (n2 layers) receives the charges and
predicts the energy.

![Architecture of the three models](figures/architecture.png)

With a fixed number of layers, is it better to spend them on the charges or on the energy? And are the charge models
more accurate than plain NequIP with the same number of layers?

## Results

Test errors (MAE) of the main models, forces in meV/Å and energies in meV/atom. Charge models are written as n1+n2.

| Model | Layers | 3BPA force | 3BPA energy | MAPI force | MAPI energy | GeTe force | GeTe energy |
|---|---|---:|---:|---:|---:|---:|---:|
| NequIP | 4 | 21.4 | 0.36 | 37.9 | 3.83 | 245.9 | 7.03 |
| NequIP | 6 | 21.0 | 0.36 | 32.6 | 2.64 | 242.5 | 5.45 |
| NequIP-LR | 4+4 | 25.1 | 0.40 | 42.0 | 6.48 | 239.8 | 9.39 |
| NequIP-NoQeQ | 4+4 | 20.9 | 0.36 | 32.6 | 2.48 | 240.9 | 5.47 |

![Best model of each family](figures/best_models.png)

*Test errors of the model with the lowest validation force error in each family.*

1. **Charges give no clear improvement.** On 3BPA the best models of the three families have almost the same error, about
   21 meV/Å. On MAPI, NequIP with 6 layers matches the best charge model on the test frames (32.6 meV/Å for both).
   On trajectories at lower temperatures NequIP-NoQeQ 4+2 is better than every NequIP model, by 3 to 4 meV/Å. The
   training settings on MAPI were not the same, so this cannot be attributed to the charges alone.
2. **The division of the layers matters most in small models.** On 3BPA, NequIP-LR 2+1, 1+2 and 2+2 have
   errors of 45.6, 43.2 and 41.3 meV/Å. NequIP with 3 and 4 layers has 26.0 and 21.4. With six layers in total there is
   no clear trend.
3. **The learned charges are not physical charges.** Their correlation with DFT charges on 3BPA lies between −0.66 and
   0.68, depending on the model. They act as learned descriptors of the surroundings of an atom.
4. **The charge models contain no Coulomb interaction.** The Ewald sum in the published code leaves out almost all
   lattice vectors, so two charges do not interact at any distance. These results therefore say nothing about the value
   of long-range electrostatics. A [corrected version](patches) is included, but no model was trained with it.
5. **Checkpoint selection can reverse a conclusion.** On MAPI the training program often saves an early epoch. With the
   saved models, NequIP with 4 layers has an error of 126.0 meV/Å and NequIP-LR 4+4 one of 45.4. With the last epoch
   they have 37.9 and 42.0.
6. **A random split of one trajectory is too optimistic.** The best NequIP model on the MAPI test frames (6 layers,
   32.6 meV/Å at 1000 K) is one of the weaker models at 700 K (58.5).
7. **GeTe cannot rank the models.** Its training set starts with an unrelaxed structure, and every model reaches its
   lowest validation error after one or two epochs.

Details and figures are in [docs/results.md](docs/results.md). Please read the [known issues](docs/known_issues.md)
before using the numbers. Some of these findings contradict earlier versions of this repository; the
[corrections](archive/README.md) are listed in the archive.

## Quick start

```bash
git clone https://github.com/chirag1701/nequip-benchmark.git
cd nequip-benchmark
bash environment/install.sh nequip
source environment/nequip/bin/activate

python scripts/evaluate.py 3bpa_nequip_4 --frames 100     # test a trained model
python scripts/download_checkpoints.py                    # get all trained models
nequip-train configs/3bpa/3bpa_nequip_4.yaml              # train a model
```

The charge models need their own environments, see [environment/README.md](environment/README.md).

## Contents

| Folder | Content |
|---|---|
| [`docs/`](docs) | [reading guide](docs/reading_guide.md), [models](docs/models.md), [datasets](docs/datasets.md), [results](docs/results.md), [known issues](docs/known_issues.md), [how to reproduce](docs/reproduce.md) |
| [`report/`](report) | technical report |
| [`results/`](results) | [errors of all runs](results/runs.csv), training curves, charges, molecular dynamics |
| [`figures/`](figures) | figures as PDF and PNG |
| [`configs/`](configs) | training configuration of every run |
| [`checkpoints/`](checkpoints) | nine trained models; the others are in the [release](https://github.com/chirag1701/nequip-benchmark/releases/tag/v1.0) |
| [`data/`](data) | 3BPA, GeTe and MAPI datasets |
| [`scripts/`](scripts) | evaluation, analysis, figures, molecular dynamics, tests |
| [`patches/`](patches), [`environment/`](environment), [`slurm/`](slurm) | source code patches, installation, cluster job script |
| [`archive/`](archive) | earlier reports, notebooks and outputs |

## Citation

If you use this repository, please cite it (see [`CITATION.cff`](CITATION.cff)) together with the original work:

- S. Batzner et al., *E(3)-equivariant graph neural networks for data-efficient and accurate interatomic potentials*,
  Nat. Commun. 13, 2453 (2022), [10.1038/s41467-022-29939-5](https://doi.org/10.1038/s41467-022-29939-5)
- M. U. Maruf, S. Kim, Z. Ahmad, *Learning long-range interactions in equivariant machine learning interatomic
  potentials via electronic degrees of freedom*, J. Phys. Chem. Lett. 16, 9078 (2025),
  [10.1021/acs.jpclett.5c02352](https://doi.org/10.1021/acs.jpclett.5c02352)
- the [datasets](docs/datasets.md#terms-of-use)

## Acknowledgements

The models were trained on Lonestar6 at the Texas Advanced Computing Center (TACC). The charge models were developed by
the [Ahmad research group](https://github.com/ahmad-research-group).

## Authors and license

- Chirag Sindhwani, Indian Institute of Technology (BHU) Varanasi
- Zeeshan Ahmad, Department of Mechanical Engineering, Texas Tech University

The scripts, documentation, figures, results and trained models are released under the [MIT License](LICENSE). The datasets
stay under their [original terms](docs/datasets.md#terms-of-use). The files in `patches/` contain parts of NequIP and
nequip-charge (MIT License, Copyright (c) 2021 The President and Fellows of Harvard College).
