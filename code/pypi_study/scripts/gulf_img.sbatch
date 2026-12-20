#!/bin/bash
#SBATCH -J fixi_img -N1 -n1 -c10 --mem=24G -t 00:25:00 -w gu06 -o /sciclone/scr10/qvo/fixi/logs/img.log
source /sciclone/scr10/qvo/fixi/code/scripts/env.sh; cd $FIXI; export PYTHONPATH=$FIXI/code SINGULARITY_CACHEDIR=$FIXI/sing/cache SINGULARITY_TMPDIR=/tmp
venv/bin/python code/big/boxdiff.py data/big/final3.json dirty-equals versioningit sqllineage
[ -s sing/full.sif ] || singularity --silent pull sing/full.sif docker://python:3.12-bookworm
mv sing/py.sif sing/slim.sif; cp sing/full.sif sing/py.sif; ls -la sing/*.sif | cut -c20-90
venv/bin/python code/big/boxdiff.py data/big/final3.json dirty-equals versioningit sqllineage
venv/bin/python code/big/boxcheck.py data/big/final3.json 10; echo EXIT
