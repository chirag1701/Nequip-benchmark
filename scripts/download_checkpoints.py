"""Download trained models or test-set predictions from the GitHub release.

    python scripts/download_checkpoints.py                 all models
    python scripts/download_checkpoints.py --predictions   test-set predictions
    python scripts/download_checkpoints.py --list          show what is available
"""
import argparse
import csv
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RELEASE = "https://github.com/chirag1701/nequip-benchmark/releases/download/v1.0/"


def fetch(name, target):
    archive = ROOT / name
    if not archive.exists():
        print("downloading", RELEASE + name)
        partial = archive.with_suffix(".part")
        urllib.request.urlretrieve(RELEASE + name, partial)
        partial.rename(archive)
    with zipfile.ZipFile(archive) as z:
        z.extractall(target)
    print(f"unpacked {name} into {target.relative_to(ROOT)}/")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--predictions", action="store_true")
    p.add_argument("--list", action="store_true")
    args = p.parse_args()
    if args.list:
        for row in csv.DictReader(open(ROOT / "results" / "runs.csv")):
            print(f"{row['run']:28s} {row['model']:13s} force MAE {row['force_mae']:>7s} meV/A")
    elif args.predictions:
        fetch("predictions.zip", ROOT / "results")
    else:
        fetch("checkpoints.zip", ROOT)


if __name__ == "__main__":
    main()
