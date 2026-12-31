# Data

| File | System | Atoms | Frames | Used for |
|---|---|---:|---:|---|
| `3bpa.npz` | 3BPA molecule | 27 | 4307 | training, validation and test |
| `gete.npz` | Ge–Te alloy | 200 | 2100 | training, validation and test |
| `mapi-1000K.extxyz` | methylammonium lead iodide, 1000 K | 96 | 500 | training, validation and test |
| `mapi-300K.extxyz`, `mapi-500K.extxyz`, `mapi-700K.extxyz` | the same cell at lower temperatures | 96 | 500 each | transfer tests |

Energies are in eV, forces in eV/Å and positions in Å.

- [docs/datasets.md](../docs/datasets.md): origin, splits, properties and terms of use
- [docs/reading_guide.md](../docs/reading_guide.md#datasets): how to open the files

Check that the files are complete:

```bash
cd data && sha256sum -c SHA256SUMS
```
