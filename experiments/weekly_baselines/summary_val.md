# Weekly backtest: weekly_baselines (val window)

Origins from 2026-01-01, targets up to 2026-06-18; 1445 division series, at least 3 markets at the origin and 3 matched markets at the target.

`mae_pct` ≈ mean absolute % error of the predicted change; `rel_mae` < 1 beats last value.

## Divisions, by horizon (weeks)

|                   |     n |   rel_mae |   mae_pct |   smape_pct |
|:------------------|------:|----------:|----------:|------------:|
| ('last_value', 1) | 26561 |     1     |      3.51 |        3.5  |
| ('last_value', 2) | 25109 |     1     |      5.85 |        5.81 |
| ('last_value', 4) | 22284 |     1     |      8.78 |        8.67 |
| ('last_value', 8) | 16898 |     1     |     12.11 |       11.86 |
| ('momentum', 1)   | 26561 |     1.297 |      4.55 |        4.53 |
| ('momentum', 2)   | 25109 |     1.435 |      8.39 |        8.27 |
| ('momentum', 4)   | 22284 |     1.484 |     13.03 |       12.64 |
| ('momentum', 8)   | 16898 |     1.609 |     19.48 |       18.55 |
| ('reversal', 1)   | 26561 |     1.672 |      5.87 |        5.83 |
| ('reversal', 2)   | 25109 |     1.523 |      8.91 |        8.79 |
| ('reversal', 4)   | 22284 |     1.452 |     12.75 |       12.48 |
| ('reversal', 8)   | 16898 |     1.369 |     16.58 |       15.99 |
| ('smooth', 1)     | 26561 |     1.73  |      6.07 |        6.03 |
| ('smooth', 2)     | 25109 |     1.298 |      7.59 |        7.52 |
| ('smooth', 4)     | 22284 |     1.122 |      9.85 |        9.72 |
| ('smooth', 8)     | 16898 |     1.014 |     12.28 |       12.04 |

## Paired difference vs last value (% points, 95% CI from a block bootstrap; < 0 = better)

`n_blocks` = origins / horizon ≈ independent periods. With this few, the CIs are too narrow. In a simulation with no real difference, the "95%" CI covered 0 in 92 / 86 / 78 / 51% of runs at h = 1 / 2 / 4 / 8 (validation window sizes). Base claims on h = 1–2; h = 4 is a hint and h = 8 is only descriptive.

| model    |   h |   mean_diff_pct |   ci_low |   ci_high |   n_pairs |   n_origins |   n_blocks |
|:---------|----:|----------------:|---------:|----------:|----------:|------------:|-----------:|
| momentum |   1 |            1.04 |     0.78 |      1.34 |     26561 |          24 |       24   |
| momentum |   2 |            2.54 |     2.08 |      3.09 |     25109 |          23 |       11.5 |
| momentum |   4 |            4.25 |     3.38 |      5.27 |     22284 |          21 |        5.2 |
| momentum |   8 |            7.38 |     6.9  |      7.82 |     16898 |          17 |        2.1 |
| reversal |   1 |            2.36 |     2.11 |      2.63 |     26561 |          24 |       24   |
| reversal |   2 |            3.06 |     2.35 |      3.74 |     25109 |          23 |       11.5 |
| reversal |   4 |            3.97 |     2.78 |      5.2  |     22284 |          21 |        5.2 |
| reversal |   8 |            4.47 |     0.83 |      8.29 |     16898 |          17 |        2.1 |
| smooth   |   1 |            2.56 |     2.28 |      2.84 |     26561 |          24 |       24   |
| smooth   |   2 |            1.74 |     1.36 |      2.12 |     25109 |          23 |       11.5 |
| smooth   |   4 |            1.07 |     0.68 |      1.47 |     22284 |          21 |        5.2 |
| smooth   |   8 |            0.17 |    -0.38 |      0.7  |     16898 |          17 |        2.1 |

## How many forecasts could be scored

|   h |   origins |   forecasts |   scored |
|----:|----------:|------------:|---------:|
|   1 |        24 |       27141 |    0.979 |
|   2 |        23 |       26017 |    0.965 |
|   4 |        21 |       23700 |    0.94  |
|   8 |        17 |       18961 |    0.891 |

## Last value error (%) by price type

| price_type   |   series |    1 |   2 |    4 |     8 |
|:-------------|---------:|-----:|----:|-----:|------:|
| retail       |      720 | 3.3  | 5.5 | 8.25 | 11.39 |
| wholesale    |      725 | 3.72 | 6.2 | 9.31 | 12.84 |

## Last value error (%) by item group

| group      |   series |    1 |     2 |     4 |     8 |
|:-----------|---------:|-----:|------:|------:|------:|
| Dal        |      130 | 0.59 |  0.98 |  1.57 |  2.45 |
| Egg        |       48 | 2    |  3.45 |  5.66 |  9.06 |
| Fish       |      135 | 0.55 |  0.92 |  1.49 |  2.42 |
| Foodgrains |      216 | 0.46 |  0.8  |  1.37 |  2.29 |
| Fruit      |       68 | 2.3  |  4.16 |  8.06 | 15.27 |
| Meat       |       32 | 0.26 |  0.47 |  0.84 |  1.7  |
| Milk       |        3 | 0.11 |  0.23 |  0.43 |  0.64 |
| Oil        |       51 | 0.37 |  0.69 |  1.27 |  2.49 |
| Others     |       41 | 0.3  |  0.51 |  0.81 |  1.32 |
| Poultry    |       54 | 2.61 |  4.4  |  7.39 | 11.53 |
| Spices     |      131 | 5.43 |  8.83 | 12.97 | 18.36 |
| Vegetable  |      530 | 7.87 | 13.25 | 19.86 | 27.49 |
| কলাই       |        6 | 0.36 |  0.58 |  0.87 |  1.55 |

## Last value error (%) by division

| division   |   series |    1 |    2 |     4 |     8 |
|:-----------|---------:|-----:|-----:|------:|------:|
| Barishal   |      115 | 4.33 | 7.05 | 10.53 | 13.6  |
| Chattogram |      223 | 2.54 | 4.38 |  6.92 | 10.01 |
| Dhaka      |      260 | 2.65 | 4.57 |  7.13 |  9.89 |
| Khulna     |      198 | 4.05 | 6.75 |  9.93 | 13.46 |
| Mymensingh |      102 | 4.14 | 7.01 | 10.64 | 15.13 |
| Rajshahi   |      217 | 3.79 | 6.37 |  9.49 | 12.5  |
| Rangpur    |      162 | 4.16 | 6.9  | 10    | 13.67 |
| Sylhet     |      168 | 3.74 | 5.83 |  8.47 | 12.54 |

## Last value error (%) by markets at the origin

| markets   |   series |    1 |    2 |     4 |     8 |
|:----------|---------:|-----:|-----:|------:|------:|
| 3-4       |      968 | 3.09 | 5.08 |  7.56 | 10.7  |
| 5-9       |      888 | 3.77 | 6.22 |  9.23 | 12.64 |
| 10+       |      353 | 3.8  | 6.6  | 10.22 | 13.9  |

## National series, by horizon

|                   |    n |   rel_mae |   mae_pct |   smape_pct |
|:------------------|-----:|----------:|----------:|------------:|
| ('last_value', 1) | 8616 |     1     |      2.16 |        2.16 |
| ('last_value', 2) | 8166 |     1     |      3.83 |        3.81 |
| ('last_value', 4) | 7309 |     1     |      6.22 |        6.16 |
| ('last_value', 8) | 5690 |     1     |      9.44 |        9.29 |
| ('momentum', 1)   | 8616 |     1.196 |      2.58 |        2.57 |
| ('momentum', 2)   | 8166 |     1.337 |      5.12 |        5.07 |
| ('momentum', 4)   | 7309 |     1.421 |      8.84 |        8.65 |
| ('momentum', 8)   | 5690 |     1.527 |     14.42 |       13.83 |
| ('reversal', 1)   | 8616 |     1.757 |      3.8  |        3.77 |
| ('reversal', 2)   | 8166 |     1.606 |      6.15 |        6.1  |
| ('reversal', 4)   | 7309 |     1.517 |      9.44 |        9.28 |
| ('reversal', 8)   | 5690 |     1.327 |     12.53 |       12.18 |
| ('smooth', 1)     | 8616 |     1.924 |      4.16 |        4.14 |
| ('smooth', 2)     | 8166 |     1.385 |      5.31 |        5.27 |
| ('smooth', 4)     | 7309 |     1.17  |      7.28 |        7.2  |
| ('smooth', 8)     | 5690 |     1.029 |      9.71 |        9.55 |
