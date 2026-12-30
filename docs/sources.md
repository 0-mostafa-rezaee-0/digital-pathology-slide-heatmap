# Sources

Each line says what the source supports. Those marked background are not quoted in the lesson. "Read" means the full text or its main part was read for this project; "record" means the data or project page was read.

## Guidance on Ki-67

- [Nielsen and others, 2021: Assessment of Ki67 in Breast Cancer, updated recommendations from the International Ki67 in Breast Cancer Working Group](https://pmc.ncbi.nlm.nih.gov/articles/PMC8487652) (read). Average scores across the section were more reproducible than hotspot scores. Only 5% or less, or 30% or more, should guide the decision about chemotherapy. Staining strength is not graded. Core biopsies are preferred. All negative nuclei must be counterstained, or the index comes out too high. Automated scoring was still called investigational.
- [Leung and others, 2016: Analytical validation of a standardized scoring protocol for Ki67, phase 3](https://pmc.ncbi.nlm.nih.gov/articles/PMC5515324) (read). The "global" method: up to four fields, up to 100 tumour nuclei in each. The hotspot method: one field, up to 500 nuclei. Agreement between laboratories (intraclass correlation, where 1 is perfect) was 0.87 for the global method and 0.84 for the hotspot method, with 30 biopsies and 22 laboratories. The paper says this is not enough evidence that the global method is more reproducible.
- [FDA, 3 March 2023: expanded indication for abemaciclib](https://www.fda.gov/drugs/resources-information-approved-drugs/fda-expands-early-breast-cancer-indication-abemaciclib-endocrine-therapy) (read, background). The drug first required a Ki-67 score of at least 20%. This approval removed the Ki-67 test.

## Hotspot, average and sampling

- [Robertson and others, 2020: automated Ki67, different hotspot definitions versus true global score](https://pmc.ncbi.nlm.nih.gov/articles/PMC7376512) (read). In the same tumours the hotspot programs gave a median Ki-67 of 21.6% to 35.7% depending on how a hotspot was defined, against 15.9% for the whole tumour. Hotspot scores also carried information about outcome, so the paper does not show that hotspots are useless. The global score held up better after other risk factors were counted.
- [Besusparis and others, 2016: Impact of tissue sampling on accuracy of Ki67](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC5006256/) (read, background). On 297 whole slides, reaching a 10% error took 5 to 6 small samples in even tumours and 11 to 12 in uneven ones, or roughly 3,000 and 7,000 nuclei.
- [Acs and others, 2022: systematically higher Ki67 scores on core biopsies than on surgical specimens](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9514990/) (read). In 30 patients the biopsy scored higher, with a median difference of 5.3 points. So results from biopsies do not carry over to surgical pieces unchanged.

## Images and labels

- [Naghshineh Kani and others, 2024: Digital Pathology Dataset for Breast Cancer Diagnosis](https://doi.org/10.5281/zenodo.14131968) (record). The slides scored here. CC BY 4.0. It comes without pathologist scores or tumour outlines.
- [Amgad and others, 2022: NuCLS](https://doi.org/10.1093/gigascience/giac037) (record, through the [copy used here](https://huggingface.co/datasets/MedOtter/NuCLS)). Named nuclei from 124 breast cancer slides. The tumour shape filter was learned and tested on it. CC0.
- [Ghahremani and others, 2022: DeepLIIF](https://doi.org/10.1038/s42256-022-00471-x) (record, through the [copy used here](https://huggingface.co/datasets/MedOtter/DeepLIIF)). The labelled breast Ki-67 tiles used to check the counter. CC BY 4.0.

## Method

- [InstanSeg project page](https://github.com/instanseg/instanseg) (record). The published network that outlines the nuclei. Apache 2.0. Its paper is [arXiv 2408.15954](https://arxiv.org/abs/2408.15954), which was not read for this project.
- [Ruifrok and Johnston, 2001: Quantification of histochemical staining by color deconvolution](https://www.scilit.net/publications/590928017f9d8c025daf8582e095d5db) (listing only). Where the method for splitting brown from blue comes from.
