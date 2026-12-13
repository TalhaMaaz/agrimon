---
type: research
status: done
tags: [module-a, validation, splits]
---

# Spatial blocks and folds: as built

Built 2026-12-13 with `src/agrimon/splits.py`, following protocol section 3 ([experiment_protocol.md](../design/experiment_protocol.md)). The outputs are `splits/blocks_10km.parquet` (main) and `splits/blocks_5km.parquet` (E8), next to the v1 tables on the lab PC.

## Method

- **Blocks.** Each field goes to the 10 km UTM square holding its centroid. All 8 years of a field share its block.
- **Folds.** Blocks are grouped into 5 folds with a class-balanced greedy assignment: the best of 500 randomised orders, seed 0. Balance is measured on all field-years before cleaning, so every cleaning variant (E8) uses the same folds.
- **Inner fold.** For outer test fold k, tuning uses fold (k + 1) mod 5.

## Result

| Fold | Blocks | Fields | Sugarcane | Soybeans | Fallow | Other | Pasture | Aquaculture | Corn | Rice |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 6 | 2,088 | 9,881 | 2,707 | 1,862 | 743 | 597 | 243 | 402 | 269 |
| 1 | 11 | 2,489 | 12,896 | 3,125 | 1,919 | 666 | 680 | 310 | 247 | 69 |
| 2 | 7 | 2,442 | 12,703 | 2,932 | 1,860 | 655 | 622 | 329 | 260 | 175 |
| 3 | 10 | 1,887 | 8,715 | 2,503 | 1,256 | 720 | 736 | 596 | 228 | 342 |
| 4 | 9 | 2,304 | 11,410 | 2,802 | 2,065 | 718 | 586 | 281 | 483 | 87 |

(Class counts are field-years, 2018–2025, before cleaning.)

- **Every class is in every fold.** Most classes are within ±30 % of an even share.
- **Rice is the exception, and it cannot be fixed at 10 km.** Two blocks hold 340 and 210 of the 942 rice field-years (58 %). The block with 340 is larger than a fifth of all rice on its own (188), so some fold must hold far more than its share. With 5,000 tries and 3 seeds, the worst relative deviation stayed at 0.81. Rice test sets per fold range from 69 to 342 field-years.
- **5 km blocks** (123 blocks) balance better (worst deviation 0.49), but leave more near neighbours across block borders. They are compared in E8.

## Consequence for scoring

Per-fold rice F1 will be noisy. Per-class F1 is therefore reported on the **pooled out-of-fold predictions**, where every field-year is predicted once by a model that never saw its block, with block-bootstrap intervals. Macro F1 is still reported per fold (mean ± spread). This follows protocol 5.2, with the pooling stated explicitly.
