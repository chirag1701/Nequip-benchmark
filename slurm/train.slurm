#!/bin/bash
# Train one configuration on a single GPU:
#   sbatch slurm/train.slurm configs/mapi/mapi_lr_4-4.yaml
# Submit from the root of the repository and set partition, account and time for your cluster.
#SBATCH -J nequip-train
#SBATCH -o slurm-%x-%j.out
#SBATCH -p gpu-a100-small
#SBATCH -N 1
#SBATCH -n 1
#SBATCH -t 48:00:00

set -euo pipefail
config=${1:?give a configuration file}
run=$(basename "$config" .yaml)

case $run in
  *_nequip_*) environment=nequip ;;
  *_lr_*) environment=nequip-lr ;;
  *_noqeq_*) environment=nequip-noqeq ;;
esac
source "environment/$environment/bin/activate"

python scripts/check_config.py "$config" || echo "training anyway, see the message above"
nequip-train "$config"
