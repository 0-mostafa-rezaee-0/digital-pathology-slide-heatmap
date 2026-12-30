# scripts

Run them in this order to rebuild everything. `run_all.sh` does it in one go.

| Script | Makes | Time on 4 cores |
|---|---|---|
| `download_data.py` | `data/` | depends on the line |
| `fit_tumour.py` | `src/slidemap/tumour_weights.json`, `results/tumour_filter.json` | 20 min, one core |
| `check_counter.py` | `results/counter_check.json` | 5 min, one core |
| `score_slides.py --first 20` | `data/cells/` | about 2 hours |
| `check_limits.py` | `results/limits_check.json` | 5 min, one core |
| `run_sampling.py` | `results/sampling.json` | a few minutes |
| `check_intervals.py` | `results/interval_check.json`, `results/worked_example.json` | seconds |
| `summarise.py` | `results/summary.json`, `web/data/results.json` | seconds |
| `build_web.py` | tiles and cells in `web/data/` | minutes |
| `make_golden.py` | `tests/golden.json` | seconds |
