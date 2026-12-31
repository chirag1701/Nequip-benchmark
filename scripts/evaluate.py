"""Evaluate a trained model on the held-out frames of its dataset.

    python scripts/evaluate.py 3bpa_lr_4-4
    python scripts/evaluate.py mapi_nequip_4 --weights last_model.pth
    python scripts/evaluate.py gete_noqeq_1-5 --frames 20 --out predictions.npz

Run it in the environment that matches the model (see environment/README.md).
"""
import argparse
import warnings
from pathlib import Path

import numpy as np
import torch
from ase.io import read

warnings.filterwarnings("ignore")

from nequip.data import AtomicData, AtomicDataDict
from nequip.data.transforms import TypeMapper
from nequip.train import Trainer
from nequip.utils import Config, instantiate
from nequip.utils._global_options import _set_global_options
from nequip.utils.torch_geometric import Batch

ROOT = Path(__file__).resolve().parent.parent


def load_dataset(path):
    """Positions, cells, energies (eV) and forces (eV/A) as arrays, one row per frame."""
    path = Path(path)
    if path.suffix == ".npz":
        d = np.load(path)
        n = len(d["pos"])
        return dict(
            pos=d["pos"],
            cell=np.tile(d["cell"], (n, 1, 1)),
            numbers=d["atomic_numbers"],
            energy=d["energy"].ravel(),
            forces=d["forces"],
        )
    frames = read(path, ":")
    return dict(
        pos=np.array([a.positions for a in frames]),
        cell=np.array([a.cell.array for a in frames]),
        numbers=frames[0].numbers,
        energy=np.array([a.get_potential_energy() for a in frames]),
        forces=np.array([a.get_forces() for a in frames]),
    )


def split_indices(config, n_frames):
    """Train, validation and test frame indices, chosen the same way as nequip-train."""

    def count(value):
        value = str(value)
        return int(float(value[:-1]) / 100 * n_frames) if value.endswith("%") else int(value)

    n_train, n_val = count(config["n_train"]), count(config["n_val"])
    if config["train_val_split"] == "random":
        generator = torch.Generator()
        generator.manual_seed(config["dataset_seed"])
        order = torch.randperm(n_frames, generator=generator).numpy()
    else:
        order = np.arange(n_frames)
    return order[:n_train], order[n_train : n_train + n_val], np.sort(order[n_train + n_val :])


def gaussian_encoding(self, data):
    """Encode the charge with Gaussians also when there is only one bin.

    mapi_lr_3-3 was trained this way. The published code passes the charge itself in that case.
    """
    q = data[AtomicDataDict.CHARGES_KEY]
    encoded = torch.exp(-((q - self.filter.to(q.device)) ** 2) / self.var**2)
    encoded = torch.cat((data[AtomicDataDict.NODE_ATTRS_KEY], encoded), dim=1)
    data[AtomicDataDict.NODE_ATTRS_KEY] = encoded
    data[AtomicDataDict.NODE_FEATURES_KEY] = encoded
    return data


def load_model(folder, weights="best_model.pth", device="cpu"):
    """Return the model in evaluation mode together with its configuration."""
    config = Config.from_file(str(Path(folder) / "config.yaml"))
    _set_global_options(config)
    if config.get("num_categories") == 1:
        from nequip.nn.embedding._one_hot import ChargeEncoding

        ChargeEncoding.forward = gaussian_encoding
    model, config = Trainer.load_model_from_training_session(folder, model_name=weights, device=device)
    return model.eval(), config


def predict(model, config, data, frames, batch_size=5, device="cpu"):
    """Energies, forces and, for the charge models, atomic charges and electrostatic energies."""
    to_types, _ = instantiate(TypeMapper, prefix="dataset", optional_args=config)
    extra = {"total_charge": torch.zeros(1)} if "num_layers_charge" in config else {}
    if device == "cpu" and any("hardness" in name for name in model.state_dict()):
        batch_size = 1  # for NequIP-LR, batched linear solves with MKL can give wrong charges in large cells
    out = {}
    for start in range(0, len(frames), batch_size):
        chunk = frames[start : start + batch_size]
        graphs = [
            to_types(
                AtomicData.from_points(
                    pos=data["pos"][i],
                    cell=data["cell"][i],
                    pbc=True,
                    r_max=float(config["r_max"]),
                    atomic_numbers=torch.as_tensor(data["numbers"]),
                    **extra,
                )
            )
            for i in chunk
        ]
        batch = Batch.from_data_list(graphs).to(device)
        result = model(AtomicData.to_AtomicDataDict(batch))
        arrays = {
            "energy": result[AtomicDataDict.TOTAL_ENERGY_KEY].reshape(len(chunk)),
            "forces": result[AtomicDataDict.FORCE_KEY].reshape(len(chunk), -1, 3),
        }
        if "initial_charges" in result:
            arrays["charges"] = result["initial_charges"].reshape(len(chunk), -1)
            arrays["electrostatic_energy"] = result["electrostatic_energy"].reshape(len(chunk))
        for key, value in arrays.items():
            out.setdefault(key, []).append(value.detach().cpu().numpy())
    return {key: np.concatenate(value) for key, value in out.items()}


def errors(prediction, data, frames):
    """Force errors in meV/A and energy errors in meV/atom."""
    f = 1000 * (prediction["forces"] - data["forces"][frames])
    e = 1000 * (prediction["energy"] - data["energy"][frames]) / f.shape[1]
    return dict(
        force_mae=np.abs(f).mean(),
        force_rmse=np.sqrt((f**2).mean()),
        energy_mae=np.abs(e).mean(),
        energy_rmse=np.sqrt((e**2).mean()),
    )


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("run", help="run name, or a folder with config.yaml and weights")
    p.add_argument("--weights", default="best_model.pth")
    p.add_argument("--split", choices=["test", "val", "train"], default="test")
    p.add_argument("--dataset", help="evaluate every frame of another dataset file instead")
    p.add_argument("--frames", type=int, help="use only this many evenly spaced frames")
    p.add_argument("--batch-size", type=int, default=5)
    p.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    p.add_argument("--out", help="write the predictions to this .npz file")
    args = p.parse_args()

    folder = Path(args.run) if Path(args.run, "config.yaml").exists() else ROOT / "checkpoints" / args.run
    if not (folder / args.weights).exists():
        raise SystemExit(f"{folder / args.weights} not found. Run scripts/download_checkpoints.py first.")
    model, config = load_model(folder, args.weights, args.device)
    data = load_dataset(args.dataset or ROOT / config["dataset_file_name"])
    if args.dataset:
        frames = np.arange(len(data["pos"]))
    else:
        frames = dict(zip(["train", "val", "test"], split_indices(config, len(data["pos"]))))[args.split]
    if args.frames:
        frames = frames[np.linspace(0, len(frames) - 1, args.frames).round().astype(int)]

    prediction = predict(model, config, data, frames, args.batch_size, args.device)
    print(f"{folder.name}  {args.weights}  {len(frames)} frames")
    for name, value in errors(prediction, data, frames).items():
        print(f"  {name:12s} {value:9.3f} {'meV/A' if name.startswith('force') else 'meV/atom'}")
    if args.out:
        np.savez_compressed(args.out, frame=frames, **prediction)


if __name__ == "__main__":
    main()
