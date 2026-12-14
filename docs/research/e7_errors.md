---
type: research
status: done (E7)
tags: [module-a, results, errors, e7]
---

# E7: where and why the primary model fails

The source is LightGBM's pooled out-of-fold predictions from [E1](e1_results.md): 89,680 field-years, each predicted by a model that never saw its 10 km block. The report script is `notebooks/results/e7_errors.py`. Protocol: [experiment_protocol.md](../design/experiment_protocol.md), E7. "Accuracy" means agreement with the CDL label.

Groups of a few hundred field-years give unstable macro F1. In small groups, accuracy is the steadier number.

## Results

### By class

| Class | Field-years | Recall | Precision | F1 |
|---|---|---|---|---|
| sugarcane | 55,605 | 0.955 | 0.987 | 0.971 |
| corn | 1,620 | 0.895 | 0.931 | 0.913 |
| fallow | 8,962 | 0.883 | 0.867 | 0.874 |
| soybeans | 14,069 | 0.871 | 0.865 | 0.868 |
| aquaculture | 1,759 | 0.781 | 0.620 | 0.691 |
| pasture | 3,221 | 0.794 | 0.610 | 0.690 |
| rice | 942 | 0.557 | 0.734 | 0.634 |
| other | 3,502 | 0.535 | 0.481 | 0.507 |

Largest confusions (true → predicted):
- sugarcane → soybeans, 1,015;
- sugarcane → fallow, 600;
- other → pasture, 530;
- soybeans → other, 507;
- sugarcane → pasture, 488;
- fallow → other, 417;
- soybeans → pasture, 406;
- other → aquaculture, 401.

### By field size

| Size (ha) | Field-years | Accuracy | Macro F1 | Cane F1 | Accuracy, purity ≥ 0.9 only |
|---|---|---|---|---|---|
| < 1 | 216 | 0.671 | 0.611 | 0.780 | 0.803 (142) |
| 1–2 | 12,720 | 0.767 | 0.649 | 0.906 | 0.892 (8,586) |
| 2–5 | 33,440 | 0.901 | 0.765 | 0.969 | 0.961 (25,043) |
| 5–10 | 23,944 | 0.937 | 0.794 | 0.982 | 0.981 (18,450) |
| 10–20 | 12,176 | 0.958 | 0.831 | 0.990 | 0.980 (10,390) |
| ≥ 20 | 7,184 | 0.963 | 0.863 | 0.994 | 0.975 (6,541) |

**Fields under 2 ha** (12,936 field-years, 1,617 fields), with 95 % block-bootstrap intervals:
- macro F1 **0.649** [0.604, 0.686];
- cane F1 **0.905** [0.890, 0.918];
- accuracy **0.765** [0.737, 0.787].

Only 27 fields (216 field-years) are under 1 ha.

### By purity, real slots, year, place

| Group | Field-years | Accuracy | Macro F1 | Cane F1 |
|---|---|---|---|---|
| purity < 0.6 | 3,841 | 0.416 | 0.388 | 0.479 |
| purity 0.6–0.7 | 2,849 | 0.634 | 0.564 | 0.762 |
| purity 0.7–0.8 | 4,607 | 0.719 | 0.642 | 0.843 |
| purity 0.8–0.9 | 9,231 | 0.848 | 0.753 | 0.933 |
| purity ≥ 0.9 | 69,152 | 0.962 | 0.865 | 0.990 |
| real slots 16–20 | 1,860 | 0.879 | 0.739 | 0.969 |
| real slots 21–25 | 42,155 | 0.896 | 0.762 | 0.969 |
| real slots 26–30 | 43,747 | 0.911 | 0.773 | 0.972 |
| real slots 31–37 | 1,913 | 0.931 | 0.835 | 0.975 |
| 2018 | 11,210 | 0.894 | 0.726 | 0.966 |
| 2019 | 11,210 | 0.899 | 0.768 | 0.974 |
| 2020 | 11,210 | 0.906 | 0.771 | 0.972 |
| 2021 | 11,210 | 0.899 | 0.744 | 0.971 |
| 2022 | 11,210 | 0.890 | 0.728 | 0.960 |
| 2023 | 11,210 | 0.894 | 0.746 | 0.968 |
| 2024 | 11,210 | 0.911 | 0.766 | 0.968 |
| 2025 | 11,210 | 0.937 | 0.832 | 0.986 |
| tile 15RWP | 5,560 | 0.911 | 0.716 | 0.970 |
| tile 15RXP | 58,656 | 0.923 | 0.738 | 0.974 |
| tile 15RXQ | 25,464 | 0.858 | 0.716 | 0.959 |
| Iberia | 45,056 | 0.937 | 0.674 | 0.978 |
| Pointe Coupee | 44,624 | 0.871 | 0.725 | 0.960 |

### By label history and pixels

| Group | Field-years | Accuracy | Macro F1 | Cane F1 |
|---|---|---|---|---|
| label unchanged from the year before | 48,433 | 0.915 | 0.699 | 0.976 |
| label changed | 30,037 | 0.889 | 0.766 | 0.957 |
| first year (2018) | 11,210 | 0.894 | 0.726 | 0.966 |
| one-year switch year (C2) | 10,858 | 0.885 | 0.653 | 0.452 |
| other years | 78,822 | 0.906 | 0.753 | 0.974 |
| edge pixels only (no pixel 20 m inside) | 336 | 0.845 | 0.627 | 0.908 |
| inner pixels | 89,344 | 0.904 | 0.769 | 0.971 |

In the one-year switch years, 285 field-years are labelled sugarcane. The model calls 137 of them cane, and calls 184 field-years with another label cane. That is why cane F1 is low in this small group, while accuracy (0.885) is close to the other years.

## Observations

1. **Label purity is the strongest factor:** accuracy goes from 0.42 (purity < 0.6) to 0.96 (≥ 0.9).
2. **Small fields are harder, even when their labels are clean.** Accuracy is 0.77 for 1–2 ha against 0.94–0.96 above 5 ha. On purity ≥ 0.9 alone, the gap shrinks but remains: 0.89 against 0.98.
3. **The biggest confusion by count is cane → soybeans** (1,015). Then come cane → fallow and the `other` ↔ pasture/aquaculture/soybeans mix-ups. Pasture and aquaculture lose mostly on precision (0.61–0.62): other classes are wrongly called pasture or aquaculture.
4. **Cloud cover matters a little:** accuracy rises from 0.88 to 0.93 between the fewest and the most real slots.
5. **Years are similar (0.89–0.91), except 2025 (0.94, macro F1 0.83).**
6. **Tile 15RXQ (northern Pointe Coupee) is the weakest tile** (0.86).
7. **Changed labels are only slightly harder than unchanged ones** (0.889 against 0.915). In one-year switch years, the model mostly agrees with the switch label rather than with the neighbouring years.

## Interpretation

- **Small fields:** fewer inner pixels and more edge mixing make a field's median curve noisier. This is the main warning for Stage 2, where Punjab fields are mostly small. The under-2-ha score (macro F1 0.65, cane F1 0.91) is the closest Louisiana proxy we have.
- **Cane → soybeans and cane → fallow:** plausibly plant-cane years and fields replanted or harvested at unusual times, or CDL label errors. This needs a look at example curves before any claim.
- **The model does not simply copy the previous year's crop:** it does about as well on changed labels and follows switch years. So it reads the current season's signal. That is evidence against a "memorised field" shortcut. (The model never sees the field ID or the previous label, but neighbouring years of the same field are in training.)
- **2025:** CDL is at 10 m from 2024, and Sentinel-2C joined in 2025, which gives more images. Either could explain the better score. E2 (leave one year out) tests years separately.
- **Iberia's higher accuracy with lower macro F1** reflects its class mix: it is mostly cane, with few rare-class fields. Corn has only 11 field-years there.
