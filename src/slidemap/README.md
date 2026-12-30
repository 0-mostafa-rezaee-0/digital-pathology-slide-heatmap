# slidemap

| File | Job |
|---|---|
| `slide.py` | Reads any part of a slide at a chosen sharpness |
| `tissue.py` | Finds the tissue and lists the tiles worth reading |
| `nuclei.py` | Outlines nuclei with InstanSeg and measures each one |
| `stain.py` | Splits colour into blue and brown dye |
| `haze.py` | Measures brown haze between the cells, which would fake a hotspot |
| `tumour.py`, `tumour_weights.json` | Keeps nuclei shaped like tumour |
| `counter.py` | The decisions: scorable place, brown, tumour-like |
| `pipeline.py` | Slide in, table of nuclei out |
| `stainqc.py` | Is the brown inside the nuclei? |
| `fields.py` | Scores a circle anywhere, picks fields, computes intervals |
| `sampling.py` | Repeats a choice of region and measures the spread |
| `cli.py` | The `slidemap` command |
