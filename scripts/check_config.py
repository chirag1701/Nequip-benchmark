"""Check a training configuration for the mistakes that affected earlier runs of this benchmark.

    python scripts/check_config.py configs/mapi/mapi_lr_4-4.yaml
"""
import sys
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parent.parent


def count_frames(path):
    if path.suffix == ".npz":
        return len(np.load(path)["pos"])
    return sum("Lattice=" in line for line in open(path))


def check(path):
    config = yaml.safe_load(open(path))
    problems, notes = [], []
    data = ROOT / config["dataset_file_name"]
    if not data.exists():
        return [f"dataset {data} not found"], notes
    total = count_frames(data)
    size = lambda v: int(float(v[:-1]) / 100 * total) if str(v).endswith("%") else int(v)
    n_train, n_val = size(config["n_train"]), size(config["n_val"])
    n_test = total - n_train - n_val
    notes.append(f"{total} frames: {n_train} train, {n_val} validation, {n_test} test")
    if min(n_train, n_val) <= 0:
        problems.append("the training or validation set is empty")
    if n_test <= 0:
        problems.append("no frames are left for testing")

    if "num_layers_charge" in config and config.get("pbc") is not True:
        problems.append("charge model without 'pbc: true': the isolated-molecule equations are used on a periodic cell")

    # nequip averages the loss over batches, so a short last batch counts as much as a full one
    batch = config.get("validation_batch_size", config["batch_size"])
    last = n_val % batch
    if last and n_val > batch and config["metrics_key"].endswith("loss"):
        share = 1 / (n_val // batch + 1)
        text = f"the last validation batch has {last} of {n_val} frames and makes up {share:.0%} of the validation loss"
        if share > 0.2:
            problems.append(text + "; use metrics_key: validation_f_mae or a batch size that divides n_val")
        else:
            notes.append(text)
    return problems, notes


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    failed = False
    for path in sys.argv[1:]:
        problems, notes = check(path)
        print(path)
        for line in notes:
            print("  ", line)
        for line in problems:
            print("   PROBLEM:", line)
        failed |= bool(problems)
    sys.exit(failed)


if __name__ == "__main__":
    main()
