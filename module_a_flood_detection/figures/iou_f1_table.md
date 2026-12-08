# Flood detection results (Sen1Floods11 test split, not Nepal imagery)

Overall, held-out test split (pixels without labels ignored):
- IoU 0.59
- F1 0.742

Example chips used for the figures:

| File | Chip ID | Quality | True flood fraction | IoU | F1 |
|---|---|---|---|---|---|
| chip_1.png | 713926 | good | 0.31 | 0.93 | 0.96 |
| chip_2.png | 657443 | good | 0.25 | 0.90 | 0.95 |
| chip_3.png | 1167260 | average | 0.16 | 0.55 | 0.71 |
| chip_4.png | 12849 | weak | 0.19 | 0.22 | 0.36 |

Per-chip F1 is calculated from IoU as F1 = 2 x IoU / (1 + IoU).
Per-chip numbers differ from the overall figure because the overall figure pools all test pixels.