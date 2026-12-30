#!/bin/sh
# Rebuild every result and the web data. Needs about 10 GB of disk and three hours on 4 cores.
set -e
cd "$(dirname "$0")/.."
python3 scripts/download_data.py model slides bc nucls
python3 scripts/fit_tumour.py
python3 scripts/check_counter.py
python3 scripts/score_slides.py --first 20 --jobs 4
python3 scripts/check_limits.py
python3 scripts/run_sampling.py --jobs 4
python3 scripts/run_sampling.py --jobs 4 --count all --out results/sampling_every_nucleus.json
python3 scripts/run_sampling.py --jobs 4 --threshold 0.375 --out results/sampling_strict.json
python3 scripts/run_sampling.py --jobs 4 --min-nuclear 0 --out results/sampling_more_slides.json
python3 scripts/check_intervals.py --jobs 4
python3 scripts/summarise.py
python3 scripts/build_web.py --pick bau-09a bau-45 bau-05
