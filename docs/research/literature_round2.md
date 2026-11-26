---
type: research-note
status: living
tags: [literature, methods, module-a]
phase: preprocessing
---

# Literature round 2: checks made for the preprocessing brief

Made on 2026-11-13. "Verified" means read at the source in that session; anything else is marked.

| Topic | Source | What was found | Status |
|---|---|---|---|
| Pixel-set encoder (PSE-TAE) | Garnot, Landrieu, Giordano, Chehata 2020, PDF in `papers/` | 64 pixels per parcel in the main model; 16 and 32 give a small drop. The same pixel set is used for all dates of a parcel and redrawn at each training step. Pooling is the mean and standard deviation. Four geometric features are added (perimeter, pixel count, cover ratio, perimeter over surface). 10 bands, 20 m resampled to 10 m; cloudy pixels linearly interpolated; per-date channel normalisation. Adam 1e-3, batch 128, focal loss (gamma 1), 100 epochs, about 164k parameters, one 1080Ti. Data: 191,703 parcels, one tile in France, 24 dates. A model on pre-computed means and standard deviations scored 48.9 mIoU against 50.9 for the PSE. | verified |
| L-TAE | Garnot and Landrieu 2020, arXiv 2007.00586 | Same PSE, lighter temporal encoder: channels split across heads, a learned master query, positions encoded as days since the start of the sequence. A 9k-parameter L-TAE beat a roughly 110k-parameter TAE and a 700k TempCNN in mIoU on their data. | verified (venue not confirmed) |
| TempCNN | Pelletier, Webb, Petitjean 2019, PDF in `papers/` | Three convolution layers (64 units, filter 5), one dense layer (256), dropout 0.5, batch 32; gaps filled by linear interpolation on a regular grid. | verified |
| Attention pooling | Ilse, Tomczak, Welling, ICML 2018, arXiv 1802.04712 | A permutation-invariant attention operator that pools instances into a bag and shows each instance's weight. | verified (abstract); use in remote sensing not checked |
| Cane calendar | LSU AgCenter Sugarcane Production Handbook 2014; LSU pages via search | Harvest from late September or early October to December; plant cane through third stubble. Planting August to September and spring regrowth from late February come from search summaries of LSU pages. | partly verified |
| Parish yields | NASS notice, 2020-02-13 | County-level estimates for sugarcane discontinued from the 2019 crop year. | verified |
| Pakistan data | Zenodo 10.5281/zenodo.22806700 (NUST) | 85,618 surveyed fields, 79 districts, Rabi 2022 and Kharif 2023, sugarcane in both, CC BY 4.0, one 51 MB file. Per field: 7 monthly composites of mean and standard deviation for 10 bands and 4 indices. No pixels. Sugarcane count, label method and geometry not stated on the page. | verified (page only; file not opened) |
| Baseline offset | Planetary Computer example notebook (via search), confirmed in our own files | From baseline 04.00 (2022-01-25) values carry +1000. | verified in data (S03) |
| CSB releases | NASS pages via search | First release July 2023 (2015 to 2022); each release stacks eight years of CDL. Release schedule not found. | partly verified |
| Early-season evaluation | | Not checked yet. | open |
| Foundation models for a 6 GB GPU | | Not checked yet. | open |

## What this changes

- **Pixel count per field:** 64 is the paper's default, not 32. Store enough pixels per field to sample 64.
- **Correction (2026-11-27):** an earlier version said a plain mean-and-standard-deviation baseline is close to the PSE (48.9 against 50.9 mIoU). That misread the paper: 48.9 is MS+TAE, i.e. mean+std fed into the *deep* temporal encoder. The Random Forest on mean+std scores 91.6 OA but only 32.5 mIoU (Garnot et al. 2020, Table 2). So field statistics are a strong input for a deep temporal model, while Random Forest on them is close in overall accuracy but weak on rare classes.
- **Module C:** with no parish yields from 2019 on, a parish-level yield model cannot be trained or checked on Sentinel-2 years. State level gives one number per year. This points to the feasibility-note option for Module C.
- **Stage 2 and the paper idea:** the NUST data supports only field statistics (representation A) at monthly steps, not pixel sets. A transfer test to Pakistan is still possible, but only with a model that takes monthly field statistics.
