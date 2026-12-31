# Models

The benchmark compares three equivariant message-passing potentials. They share the same interaction layers and differ
in how they use atomic charges.

![Data flow of the three models](../figures/architecture.png)

| Model | Charges | Total charge fixed | Source |
|---|---|---|---|
| NequIP | none | – | [NequIP 0.6.1](https://pypi.org/project/nequip/0.6.1/) |
| NequIP-LR | charge equilibration | yes | [nequip-charge](https://github.com/ahmad-research-group/nequip-charge), branch `charge-encoding` |
| NequIP-NoQeQ | direct prediction for each atom | no | [nequip-charge](https://github.com/ahmad-research-group/nequip-charge), branch `no-Qeq` |

The equations below describe the code that was used for training. The electrostatic part of this code contains an error,
which is explained [below](#effect-of-the-electrostatics-error).

## Layers: n1 and n2

NequIP is one stack of interaction layers. The charge models are two stacks, one after the other:

1. The **charge network** has n1 layers. It starts from the elements and positions, and its output determines the
   atomic charges.
2. The **energy network** has n2 layers. It starts again from the elements, together with the charges, and predicts the
   energy. It does not receive the features of the first network. The charges are the only information that passes from
   one network to the other.

A charge model is written as n1+n2. NequIP-LR 1+3 has one layer in the charge network and three in the energy network.

| | n1 | n2 |
|---|---|---|
| Setting in the configuration | `num_layers` | `num_layers_charge` |
| NequIP | all layers | – |
| Charge models | charge network | energy network |

`num_layers_charge` is easy to misread. It is the number of layers that come *after* the charges have been computed,
not the number of layers that compute them. Earlier plots in `archive/` call it "number of charge layers".

Two limits are useful for reading the results:

- **n1 = 0**: the charge network has no interaction layers, so an atom does not see its surroundings when its charge is
  computed.
- **n2 = 0**: the energy network has no interaction layers. The energy of an atom depends only on its element and its
  charge.

## Equations

### NequIP

The network gives one number ε<sub>i</sub> for each atom. The energy is

```math
E = \sum_i (\sigma\,\varepsilon_i + \mu),
```

where σ is the root mean square force and μ the mean energy per atom of the training set. The forces are the negative
gradient of E. This holds for all three models. The charge models add an electrostatic energy to E.

### Charge encoding

Both charge models turn the charge of an atom into K numbers before the energy network:

```math
g_k(q_i) = \exp\left[-\frac{(q_i - c_k)^2}{w^2}\right], \qquad w = \frac{q_\mathrm{max}-q_\mathrm{min}}{K}.
```

The centres c<sub>k</sub> are evenly spaced from q<sub>min</sub> to q<sub>max</sub>. These numbers are appended to the
one-hot vector of the element. K is `num_categories` in the configuration. The usual settings are K = 10 between −0.5
and 0.5 e for 3BPA, and K = 15 between −1 and 1 e for GeTe and MAPI. The exceptions are listed in the `notes` column of
`results/runs.csv`.

### Electrostatic energy

Each charge is a Gaussian with the covalent radius of its element as its width. The energy of a set of charges is

```math
E_\mathrm{ES} = \tfrac{1}{2}\sum_{ij} q_i\,A_{ij}\,q_j,
```

where A is computed with an Ewald sum that includes the periodic images and the interaction of each charge with itself.

### NequIP-LR: charge equilibration

A linear layer turns the output of the charge network into an electronegativity χ<sub>i</sub>. Each element also has a
trainable hardness J = h², which is added to the diagonal of A. The charges minimise

```math
\sum_i \chi_i q_i + \tfrac{1}{2}\sum_{ij} q_i\,(A_{ij} + \delta_{ij} J_i)\,q_j \qquad \text{with} \qquad \sum_i q_i = Q.
```

The solution comes from one linear system, in which λ keeps the total charge at Q:

```math
\begin{pmatrix} A + J & 1 \\ 1^\mathsf{T} & 0 \end{pmatrix}\begin{pmatrix} q \\ \lambda \end{pmatrix} = \begin{pmatrix} -\chi \\ Q \end{pmatrix}.
```

Q is zero for all datasets here. The minimum of the expression above should be added to the energy. The code used for
these runs adds only the second term; see [known_issues.md](known_issues.md#charge-equilibration-energy).

### NequIP-NoQeQ: direct prediction

A linear layer turns the output of the charge network directly into the charges, q<sub>i</sub> = w·x<sub>i</sub> + b.
There is no hardness and no condition on the total charge. The electrostatic energy is E<sub>ES</sub> as defined above.
The predicted charges of a neutral structure therefore do not add up to zero. `results/charges_by_element.csv` lists the
net charge of every model.

## Effect of the electrostatics error

The Ewald sum in this code leaves out almost all lattice vectors, so every element of A between two different atoms is
zero. Only the diagonal remains:

```math
A_{ii} = \frac{e^2}{4\pi\varepsilon_0}\left(\frac{1}{\sqrt{\pi}\,r_i} - \sqrt{\frac{2}{\pi}}\,\frac{1}{\eta}\right), \qquad \eta = \frac{(V^2/N)^{1/6}}{\sqrt{2\pi}},
```

with the covalent radius r<sub>i</sub>, the cell volume V and the number of atoms N. This changes the models as follows.

**NequIP-LR.** The linear system can be solved by hand:

```math
q_i = -\frac{\chi_i + \lambda}{A_{ii} + J_i}, \qquad \lambda = -\frac{Q + \sum_j \chi_j/(A_{jj}+J_j)}{\sum_j 1/(A_{jj}+J_j)}.
```

The charge of an atom depends on its own surroundings and on one number, λ, that is shared by the whole cell. λ is the
only path by which distant atoms influence each other, and it does not depend on where those atoms are.

**NequIP-NoQeQ.** The electrostatic energy is ½ Σ A<sub>ii</sub> q<sub>i</sub>², a sum over single atoms. The model is
strictly local, with a receptive field of (n1 + n2) × cutoff radius.

**NequIP-LR 0+n.** Without interaction layers in the charge network, χ depends only on the element. The charges are
then the same in every frame, and the model reduces to NequIP with n layers and a different input encoding.

For these reasons the comparison in this repository tests charges as additional atomic features. It does not test
long-range electrostatics.

## Size of the models

All models use a cutoff of 5 Å unless the name of the run says otherwise, 32 features of each parity up to l = 2, 8
radial basis functions and a radial network with 3 layers of 64 neurons.

| Trainable parameters | 3BPA | GeTe | MAPI |
|---|---:|---:|---:|
| NequIP 3 | 278,680 | 239,704 | 298,168 |
| NequIP 4 | 438,936 | 379,480 | 468,664 |
| NequIP 6 | 759,448 | 659,032 | 809,656 |
| NequIP-LR 0+4 | 737,412 | 826,530 | 1,064,453 |
| NequIP-LR 4+0 | 440,452 | 381,090 | 470,373 |
| NequIP-LR 4+4 | 1,324,324 | 1,205,410 | 1,383,781 |
| NequIP-NoQeQ 4+4 | 1,324,320 | 1,205,408 | 1,383,776 |

Layers in the energy network are larger than layers in the charge network, because every one of them also receives the
encoded charges. NequIP-LR has one parameter per element more than NequIP-NoQeQ, the hardness. `results/runs.csv` gives
the number for each run.

## References

- S. Batzner et al., *E(3)-equivariant graph neural networks for data-efficient and accurate interatomic potentials*,
  Nature Communications 13, 2453 (2022), [10.1038/s41467-022-29939-5](https://doi.org/10.1038/s41467-022-29939-5)
- M. U. Maruf, S. Kim, Z. Ahmad, *Learning Long-Range Interactions in Equivariant Machine Learning Interatomic
  Potentials via Electronic Degrees of Freedom*, J. Phys. Chem. Lett. 16, 9078 (2025),
  [10.1021/acs.jpclett.5c02352](https://doi.org/10.1021/acs.jpclett.5c02352)
- A. K. Rappé, W. A. Goddard, *Charge equilibration for molecular dynamics simulations*, J. Phys. Chem. 95, 3358 (1991),
  [10.1021/j100161a070](https://doi.org/10.1021/j100161a070)
- P. P. Ewald, *Die Berechnung optischer und elektrostatischer Gitterpotentiale*, Annalen der Physik 369, 253 (1921),
  [10.1002/andp.19213690304](https://doi.org/10.1002/andp.19213690304)
