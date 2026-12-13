# Ablations (validation window)

Each config is the reference GBM with one change. Differences are in % points over all horizons, with a 95% CI over origins; negative = better.

Last value, for comparison: 11.89 overall.

Only 6 origins and many configs: read patterns, not the single best row.

| config               | group               | vs reference         | vs last value        |   mae h=1 |   mae h=2 |   mae h=3 |   mae h=all |
|:---------------------|:--------------------|:---------------------|:---------------------|----------:|----------:|----------:|------------:|
| reference            | reference           | +0.00 [+0.00, +0.00] | +1.74 [+0.67, +3.65] |     10.79 |     13.67 |     17.36 |       13.63 |
| last_24_months       | history window      | +0.01 [-0.28, +0.35] | +1.75 [+0.56, +3.58] |     10.91 |     13.28 |     17.63 |       13.63 |
| last_36_months       | history window      | +0.05 [-0.19, +0.32] | +1.78 [+0.54, +3.86] |     10.67 |     13.45 |     17.91 |       13.67 |
| level_target         | target              | +5.17 [+2.92, +7.38] | +6.91 [+4.20, +9.38] |     15.65 |     18.27 |     23.55 |       18.8  |
| drop_own_momentum    | features            | +0.51 [-0.31, +1.18] | +2.25 [+0.72, +4.44] |     10.71 |     14.44 |     18.38 |       14.14 |
| drop_volatility      | features            | -0.21 [-0.36, +0.02] | +1.53 [+0.40, +3.36] |     10.66 |     13.48 |     17.03 |       13.42 |
| drop_market_momentum | features            | +0.22 [-0.08, +0.50] | +1.96 [+0.71, +3.96] |     10.86 |     14    |     17.66 |       13.85 |
| drop_season          | features            | +1.09 [+0.14, +2.04] | +2.83 [+0.90, +5.20] |     11.37 |     15.11 |     18.75 |       14.72 |
| drop_data_age        | features            | +0.32 [-0.08, +0.68] | +2.06 [+0.62, +4.09] |     11.07 |     14.09 |     17.61 |       13.94 |
| drop_category        | features            | -0.52 [-1.31, -0.03] | +1.22 [+0.42, +2.39] |     10.65 |     12.92 |     16.57 |       13.11 |
| drop_item_id         | features            | -0.86 [-1.45, -0.41] | +0.88 [+0.04, +2.30] |      9.73 |     12.62 |     16.94 |       12.76 |
| shrink_0.25          | shrink to no change | -1.36 [-2.84, -0.54] | +0.38 [+0.12, +0.81] |      9.64 |     11.91 |     16.14 |       12.26 |
| shrink_0.5           | shrink to no change | -0.94 [-1.94, -0.39] | +0.80 [+0.27, +1.70] |      9.97 |     12.47 |     16.52 |       12.68 |
| shrink_0.75          | shrink to no change | -0.49 [-0.99, -0.21] | +1.25 [+0.45, +2.65] |     10.36 |     13.05 |     16.93 |       13.14 |
| min_6_months         | history gate        | -0.47 [-1.36, +0.06] | +1.27 [+0.61, +2.25] |     10.76 |     12.83 |     16.69 |       13.16 |
| min_12_months        | history gate        | -1.72 [-3.61, -0.65] | +0.02 [+0.00, +0.04] |      9.35 |     11.4  |     15.85 |       11.91 |
| min_24_months        | history gate        | -1.72 [-3.61, -0.65] | +0.02 [+0.00, +0.04] |      9.35 |     11.4  |     15.85 |       11.91 |
| smaller_trees        | capacity            | -0.57 [-1.36, +0.12] | +1.17 [+0.16, +2.41] |     10.18 |     12.91 |     17.05 |       13.06 |
