# Data and model licences

| What | Where it is used | Licence | In this folder? |
|---|---|---|---|
| Ki-67 slides, [Digital Pathology Dataset for Breast Cancer Diagnosis](https://doi.org/10.5281/zenodo.14131968), Naghshineh Kani and others, Bahçeşehir University, 2024 | All slide results, web demo | CC BY 4.0 | Smaller, recompressed tiles of the demo slides in `web/data/`, and cell positions made from them |
| [NuCLS](https://doi.org/10.1093/gigascience/giac037) corrected single-rater set, Amgad and others, 2022, read from the [MedOtter copy](https://huggingface.co/datasets/MedOtter/NuCLS) | Learning and testing the tumour shape filter | CC0 1.0 | Only the learned weights |
| BC-DeepLIIF tiles, part of [DeepLIIF](https://doi.org/10.1038/s42256-022-00471-x), Ghahremani and others, 2022, read from the [MedOtter copy](https://huggingface.co/datasets/MedOtter/DeepLIIF) | Checking the counter | CC BY 4.0 | Only the results |
| [InstanSeg](https://github.com/instanseg/instanseg) brightfield model 0.1.1, Goldsborough and others | Finding nuclei | Apache 2.0 | No, `scripts/download_data.py` fetches it |

Two privacy points about the slides:

- The original file names look like laboratory case numbers. This project calls the slides `bau-01` to `bau-55`, after the number of the zip file, and does not repeat the original names.
- Slide files can carry a photo of the glass label. No code here opens it.

The code in this folder has no licence yet. That choice belongs to the repository owner.
