#!/usr/bin/env bash
# Usage: bash environment/install.sh nequip|nequip-lr|nequip-noqeq [--ewald-fix]
set -euo pipefail

model=${1:?choose nequip, nequip-lr or nequip-noqeq}
fix=${2:-}
here=$(cd "$(dirname "$0")" && pwd)
patches=$here/../patches

case $model in
  nequip) commit= ;;
  nequip-lr) commit=60eb4d71221b7d2ac0c3dc5e58559dc3ac6470c0 ;;
  nequip-noqeq) commit=c3813e31b534753ff03d20a2edb0abd51c04d1b5 ;;
  *) echo "unknown model: $model" >&2; exit 1 ;;
esac

target=$here/$model
[ "$fix" = "--ewald-fix" ] && target=$target-fixed
python3.10 -m venv "$target"
source "$target/bin/activate"
pip install --upgrade pip
pip install torch==2.5.1 --index-url https://download.pytorch.org/whl/cu121
pip install torch_scatter==2.1.2 -f https://data.pyg.org/whl/torch-2.5.1+cu121.html
pip install -r "$here/requirements.txt"

if [ -z "$commit" ]; then
  pip install nequip==0.6.1
else
  source_dir=$target/src
  git clone https://github.com/ahmad-research-group/nequip-charge.git "$source_dir"
  git -C "$source_dir" checkout --quiet "$commit"
  git -C "$source_dir" apply "$patches/$model-device.patch"
  if [ "$fix" = "--ewald-fix" ]; then
    git -C "$source_dir" apply "$patches/$model-ewald-fix.patch"
  fi
  pip install --no-deps "$source_dir"
fi

python -W ignore -c "import nequip; print('installed nequip', nequip.__version__, 'in', '$target')"
