# web/data

Made by `scripts/build_web.py` and `scripts/summarise.py`. Do not edit by hand.

- `slides.json`: size, tissue box and tile list of each demo slide.
- `<slide>/<level>/<column>_<row>.webp`: 512 pixel tiles. Level 0 is 0.5 micrometres per pixel, and each next level is half as sharp.
- `<slide>/cells.bin`: five bytes a nucleus: x and y in half micrometres (16 bits each), then 1 for brown plus 2 for counted (tumour-like and in a place that can be scored) plus 4 for any nucleus in such a place.
- `results.json`: the numbers behind **What we measured**.

Slides: Naghshineh Kani and others, [doi 10.5281/zenodo.14131968](https://doi.org/10.5281/zenodo.14131968), CC BY 4.0. Changed: made smaller, cut into tiles, recompressed.
