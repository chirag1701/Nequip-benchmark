# Trained models

Nine models are part of the repository:

| | 3BPA | GeTe | MAPI |
|---|---|---|---|
| NequIP, 4 layers | `3bpa_nequip_4` | `gete_nequip_4` | `mapi_nequip_4` |
| NequIP-LR, 4+4 | `3bpa_lr_4-4` | `gete_lr_4-4` | `mapi_lr_4-4` |
| NequIP-NoQeQ, 4+4 | `3bpa_noqeq_4-4` | `gete_noqeq_4-4` | `mapi_noqeq_4-4` |

The models of all other runs are in the [v1.0 release](https://github.com/chirag1701/nequip-benchmark/releases/tag/v1.0).
This command downloads them and unpacks them into this folder:

```bash
python scripts/download_checkpoints.py
```

## Files

| File | Content |
|---|---|
| `config.yaml` | configuration needed to rebuild the model |
| `best_model.pth` | weights with the lowest validation loss |
| `last_model.pth` | averaged weights of the last epoch, MAPI runs only |

For MAPI, use the file named in the `weights` column of [`results/runs.csv`](../results/runs.csv). The saved best model
is often an early epoch there ([known issues](../docs/known_issues.md#checkpoint-selection-on-mapi)).

A model has to be loaded in the environment it belongs to. The
[reading guide](../docs/reading_guide.md#loading-a-model-in-python) shows how.
