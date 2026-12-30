# results

Every result across slides in the README, the lesson and the web page comes from these files.

| File | Made by | Holds |
|---|---|---|
| `sampling.json` | `run_sampling.py` | Each slide: index, hottest field, spread of every way of choosing |
| `sampling_every_nucleus.json` | same, `--count all` | The same with every nucleus counted |
| `sampling_strict.json` | same, `--threshold 0.375` | The same with only clearly brown nuclei |
| `sampling_more_slides.json` | same, `--min-nuclear 0` | The same, keeping biopsies with much brown outside the nuclei |
| `interval_check.json` | `check_intervals.py` | How often a 95% interval from real 0.5 mm fields holds the slide's score |
| `worked_example.json` | same | The example in section 3 of the lesson |
| `summary.json` | `summarise.py` | Medians and counts across slides |
| `counter_check.json` | `check_counter.py` | The counter on labelled breast tiles |
| `tumour_filter.json` | `fit_tumour.py` | The shape filter on slides it had not seen |
| `limits_check.json` | `check_limits.py` | Whether another brightness setting changes the slides' scores |
