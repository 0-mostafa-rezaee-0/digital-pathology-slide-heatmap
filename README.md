# Slide heatmap: where you look, what you score

**Live demo:** https://digital-pathology-slide-heatmap.vercel.app

Ki-67 marks cells that are dividing or preparing to, and the Ki-67 index is the share of tumour nuclei that carry it. Nobody counts a whole slide by eye, so a reader picks a few fields, and part of the score is the picking. This project counts the nuclei on whole breast biopsy slides, draws the score of every possible field as a heatmap, and measures how far the answer moves when the field moves.

> Research and teaching demo. Not a medical device, not for diagnosis.

![A needle biopsy with its Ki-67 heatmap, and the hottest field up close. Red circles are brown tumour-like nuclei, blue circles are other tumour-like nuclei. Nuclei without a circle are not counted.](docs/img/heatmap.jpg)

Slide: Naghshineh Kani and others, [CC BY 4.0](https://doi.org/10.5281/zenodo.14131968), shown smaller with the heatmap and circles added.

New to the topic? Read [docs/lesson.md](docs/lesson.md). It needs no background.

## What it found

11 needle biopsies, 247,180 tumour-like nuclei, one hospital, no pathologist reference. "Whole slide" means this counter over all the tissue.

![For each biopsy: the whole-slide index in black, the hottest field in pink, and the range of single fields in grey](docs/img/slides.png)

| Way of choosing | Result |
|---|---|
| Hottest 0.5 mm field | Median 22.8 points above the whole slide (2.6 to 41.1). Another group (5% and 30% cut-offs) in 10 of 11 |
| Hottest field after shuffling the brown labels | Still 9.2 points above. The real one beat luck in 9 of 11 |
| 1, 4 or 10 random fields | Typical error 5.4, 2.8 and 1.3 points |
| 500 cells in one spot, "95%" interval | Holds the whole-slide score 36% of the time |
| Four 0.5 mm fields, "95%" interval that trusts every cell | 44% |
| Same four fields, interval from how the fields disagree | 93%, but 76% on the hardest slide |

The hottest field and the whole slide put the 11 biopsies in nearly the same order (rank correlation 0.95), but that falls to 0.80 when the slides left out for poor stain are put back. Either way they need different cut-offs.

The gap and the changed groups hold when every nucleus is counted, when only strong brown counts, and when those slides are put back ([results/summary.json](results/summary.json)).

## What is not known

- **No ground truth.** The slides came with no pathologist score and no tumour outline.
- **The counter misses pale nuclei.** On 6 labelled tiles (881 nuclei) it found 92% of the brown nuclei and 61% of the blue ones, so its index was 19 points too high on average. On 35 more tiles it was 15 points too high. The slides here look less pale, but the error on them was not measured.
- **Tumour-like is not tumour.** The shape filter was learned on another stain (test AUC 0.90 on 22 slides) and also keeps half of the support cells.
- **Nine of 20 scored slides were left out:** two with fewer than 2,000 tumour-like nuclei, seven with less than 35% of the brown inside nuclei. The second rule is waived when the index is 1% or less, which kept bau-29. Without it the median gap is 23.1 points.
- **Seen by no real browser.** The page is tested in a simulated one.

## Try the page

```bash
cd web && python3 -m http.server 8000
```

Open <http://localhost:8000>. Drop fields, or press **Try it blind** to hide the answers until you have chosen. To put it online, see [DEPLOY.md](DEPLOY.md).

## Score your own slide

Python 3.10 to 3.13. The nucleus model needs torch 2.4 to 2.8, which the command below installs.

```bash
pip install -e ".[score]"
python scripts/download_data.py model
slidemap slide.svs --model data/model/instanseg.pt --out out
```

This writes the heatmap, every nucleus and a short summary. A biopsy with 21 mm² of tissue took 6 minutes on 4 cores.

To rebuild all results, run `pip install -e ".[score,experiments]"` and then `sh scripts/run_all.sh`. It needs 10 GB of disk and about three hours on 4 cores.

## Tests

```bash
pip install -e ".[dev]" && pytest
cd tests/web && npm install && npm test
```

## What is where

| Folder | What it holds |
|---|---|
| [src/slidemap](src/slidemap) | The pipeline and the sampling experiments |
| [scripts](scripts) | One script per step, from download to web data |
| [tests](tests) | Python tests, page tests, and a shared file that keeps both languages equal |
| [web](web) | The demo: plain HTML and JavaScript, no build step |
| [results](results) | Every result across slides |
| [docs](docs) | The lesson and its sources |
| [data](data) | Empty in the repository, filled by a script |

Licences are in [DATA_LICENSES.md](DATA_LICENSES.md), and progress is in [STATUS.md](STATUS.md).

## Part of a series

One of eight research demos on digital scores in cancer pathology. All of them are on [one page](https://digital-pathology-score.vercel.app).
