# Backtest: gbm (test window)

Origins: 2025-07 → 2026-06 (12), horizons 1–3 months, 66 series.

`mae_pct` ≈ mean absolute % error of the predicted change; `rel_mae` < 1 beats last value.


## By h

|                       |   n |   rel_mae |   mae_pct |   smape_pct |
|:----------------------|----:|----------:|----------:|------------:|
| ('drift12', 1)        | 636 |     1.045 |      9.48 |        9.38 |
| ('drift12', 2)        | 574 |     1.057 |     11.89 |       11.66 |
| ('drift12', 3)        | 513 |     1.099 |     14.82 |       14.51 |
| ('gbm', 1)            | 636 |     1.042 |      9.45 |        9.37 |
| ('gbm', 2)            | 574 |     0.95  |     10.68 |       10.56 |
| ('gbm', 3)            | 513 |     0.904 |     12.19 |       12.05 |
| ('last_value', 1)     | 636 |     1     |      9.07 |        8.98 |
| ('last_value', 2)     | 574 |     1     |     11.25 |       11.04 |
| ('last_value', 3)     | 513 |     1     |     13.48 |       13.2  |
| ('ma3', 1)            | 636 |     1.126 |     10.21 |       10.06 |
| ('ma3', 2)            | 574 |     1.071 |     12.05 |       11.81 |
| ('ma3', 3)            | 513 |     1.024 |     13.81 |       13.48 |
| ('seasonal_naive', 1) | 636 |     1.411 |     12.8  |       12.64 |
| ('seasonal_naive', 2) | 574 |     1.215 |     13.67 |       13.45 |
| ('seasonal_naive', 3) | 513 |     1.094 |     14.75 |       14.49 |



## By history × h

|                                |   n |   rel_mae |   mae_pct |   smape_pct |
|:-------------------------------|----:|----------:|----------:|------------:|
| ('drift12', 'long', 1)         |  41 |     1.161 |      1.52 |        1.52 |
| ('drift12', 'long', 2)         |  38 |     1.207 |      2.31 |        2.31 |
| ('drift12', 'long', 3)         |  35 |     1.202 |      3.43 |        3.43 |
| ('drift12', 'short', 1)        | 595 |     1.044 |     10.02 |        9.92 |
| ('drift12', 'short', 2)        | 536 |     1.055 |     12.57 |       12.32 |
| ('drift12', 'short', 3)        | 478 |     1.098 |     15.65 |       15.32 |
| ('gbm', 'long', 1)             |  41 |     1.167 |      1.53 |        1.53 |
| ('gbm', 'long', 2)             |  38 |     1.187 |      2.27 |        2.27 |
| ('gbm', 'long', 3)             |  35 |     1.079 |      3.08 |        3.08 |
| ('gbm', 'short', 1)            | 595 |     1.041 |     10    |        9.91 |
| ('gbm', 'short', 2)            | 536 |     0.947 |     11.28 |       11.14 |
| ('gbm', 'short', 3)            | 478 |     0.901 |     12.85 |       12.71 |
| ('last_value', 'long', 1)      |  41 |     1     |      1.31 |        1.31 |
| ('last_value', 'long', 2)      |  38 |     1     |      1.91 |        1.91 |
| ('last_value', 'long', 3)      |  35 |     1     |      2.86 |        2.86 |
| ('last_value', 'short', 1)     | 595 |     1     |      9.61 |        9.51 |
| ('last_value', 'short', 2)     | 536 |     1     |     11.91 |       11.68 |
| ('last_value', 'short', 3)     | 478 |     1     |     14.26 |       13.95 |
| ('ma3', 'long', 1)             |  41 |     1.371 |      1.79 |        1.79 |
| ('ma3', 'long', 2)             |  38 |     1.348 |      2.57 |        2.57 |
| ('ma3', 'long', 3)             |  35 |     1.165 |      3.33 |        3.33 |
| ('ma3', 'short', 1)            | 595 |     1.124 |     10.79 |       10.63 |
| ('ma3', 'short', 2)            | 536 |     1.068 |     12.72 |       12.46 |
| ('ma3', 'short', 3)            | 478 |     1.022 |     14.57 |       14.23 |
| ('seasonal_naive', 'long', 1)  |  41 |     6.152 |      8.05 |        8.04 |
| ('seasonal_naive', 'long', 2)  |  38 |     4.195 |      8.01 |        8    |
| ('seasonal_naive', 'long', 3)  |  35 |     2.844 |      8.13 |        8.12 |
| ('seasonal_naive', 'short', 1) | 595 |     1.367 |     13.13 |       12.95 |
| ('seasonal_naive', 'short', 2) | 536 |     1.182 |     14.07 |       13.84 |
| ('seasonal_naive', 'short', 3) | 478 |     1.068 |     15.23 |       14.95 |



## By scope × h

|                                        |   n |   rel_mae |   mae_pct |   smape_pct |
|:---------------------------------------|----:|----------:|----------:|------------:|
| ('drift12', 'national', 1)             | 198 |     1.062 |      9.19 |        9.09 |
| ('drift12', 'national', 2)             | 180 |     1.077 |     10.77 |       10.66 |
| ('drift12', 'national', 3)             | 163 |     1.152 |     14.62 |       14.44 |
| ('drift12', 'response_area', 1)        | 438 |     1.037 |      9.61 |        9.5  |
| ('drift12', 'response_area', 2)        | 394 |     1.049 |     12.4  |       12.11 |
| ('drift12', 'response_area', 3)        | 350 |     1.077 |     14.91 |       14.54 |
| ('gbm', 'national', 1)                 | 198 |     0.996 |      8.62 |        8.55 |
| ('gbm', 'national', 2)                 | 180 |     0.977 |      9.77 |        9.67 |
| ('gbm', 'national', 3)                 | 163 |     0.915 |     11.62 |       11.53 |
| ('gbm', 'response_area', 1)            | 438 |     1.062 |      9.83 |        9.75 |
| ('gbm', 'response_area', 2)            | 394 |     0.939 |     11.1  |       10.96 |
| ('gbm', 'response_area', 3)            | 350 |     0.899 |     12.45 |       12.29 |
| ('last_value', 'national', 1)          | 198 |     1     |      8.66 |        8.57 |
| ('last_value', 'national', 2)          | 180 |     1     |     10    |        9.89 |
| ('last_value', 'national', 3)          | 163 |     1     |     12.69 |       12.55 |
| ('last_value', 'response_area', 1)     | 438 |     1     |      9.26 |        9.16 |
| ('last_value', 'response_area', 2)     | 394 |     1     |     11.82 |       11.56 |
| ('last_value', 'response_area', 3)     | 350 |     1     |     13.85 |       13.5  |
| ('ma3', 'national', 1)                 | 198 |     1.13  |      9.78 |        9.67 |
| ('ma3', 'national', 2)                 | 180 |     1.131 |     11.31 |       11.19 |
| ('ma3', 'national', 3)                 | 163 |     0.975 |     12.37 |       12.24 |
| ('ma3', 'response_area', 1)            | 438 |     1.124 |     10.41 |       10.24 |
| ('ma3', 'response_area', 2)            | 394 |     1.048 |     12.38 |       12.09 |
| ('ma3', 'response_area', 3)            | 350 |     1.045 |     14.47 |       14.06 |
| ('seasonal_naive', 'national', 1)      | 198 |     1.869 |     16.18 |       15.87 |
| ('seasonal_naive', 'national', 2)      | 180 |     1.683 |     16.83 |       16.5  |
| ('seasonal_naive', 'national', 3)      | 163 |     1.3   |     16.5  |       16.16 |
| ('seasonal_naive', 'response_area', 1) | 438 |     1.218 |     11.28 |       11.17 |
| ('seasonal_naive', 'response_area', 2) | 394 |     1.034 |     12.23 |       12.06 |
| ('seasonal_naive', 'response_area', 3) | 350 |     1.006 |     13.94 |       13.71 |



## By category

|                                             |   n |   rel_mae |   mae_pct |   smape_pct |
|:--------------------------------------------|----:|----------:|----------:|------------:|
| ('drift12', 'cereals and tubers')           | 218 |     1.06  |      7.14 |        7.09 |
| ('drift12', 'meat, fish and eggs')          | 216 |     1.113 |      7.81 |        7.8  |
| ('drift12', 'milk and dairy')               |  54 |     1.22  |      2.65 |        2.65 |
| ('drift12', 'miscellaneous food')           | 135 |     1.171 |      6.15 |        6.14 |
| ('drift12', 'non-food')                     | 312 |     1.087 |      6.97 |        6.93 |
| ('drift12', 'oil and fats')                 |  86 |     1.077 |      4.86 |        4.83 |
| ('drift12', 'pulses and nuts')              |  81 |     1.132 |      5.8  |        5.79 |
| ('drift12', 'vegetables and fruits')        | 621 |     1.052 |     21.21 |       20.69 |
| ('gbm', 'cereals and tubers')               | 218 |     1.087 |      7.32 |        7.26 |
| ('gbm', 'meat, fish and eggs')              | 216 |     0.984 |      6.91 |        6.9  |
| ('gbm', 'milk and dairy')                   |  54 |     1.283 |      2.78 |        2.78 |
| ('gbm', 'miscellaneous food')               | 135 |     1.05  |      5.52 |        5.5  |
| ('gbm', 'non-food')                         | 312 |     0.982 |      6.3  |        6.28 |
| ('gbm', 'oil and fats')                     |  86 |     0.984 |      4.44 |        4.42 |
| ('gbm', 'pulses and nuts')                  |  81 |     0.937 |      4.8  |        4.8  |
| ('gbm', 'vegetables and fruits')            | 621 |     0.932 |     18.8  |       18.53 |
| ('last_value', 'cereals and tubers')        | 218 |     1     |      6.73 |        6.69 |
| ('last_value', 'meat, fish and eggs')       | 216 |     1     |      7.02 |        7.01 |
| ('last_value', 'milk and dairy')            |  54 |     1     |      2.17 |        2.17 |
| ('last_value', 'miscellaneous food')        | 135 |     1     |      5.26 |        5.24 |
| ('last_value', 'non-food')                  | 312 |     1     |      6.41 |        6.38 |
| ('last_value', 'oil and fats')              |  86 |     1     |      4.52 |        4.49 |
| ('last_value', 'pulses and nuts')           |  81 |     1     |      5.12 |        5.12 |
| ('last_value', 'vegetables and fruits')     | 621 |     1     |     20.17 |       19.68 |
| ('ma3', 'cereals and tubers')               | 218 |     0.937 |      6.31 |        6.26 |
| ('ma3', 'meat, fish and eggs')              | 216 |     0.974 |      6.84 |        6.83 |
| ('ma3', 'milk and dairy')                   |  54 |     0.964 |      2.09 |        2.09 |
| ('ma3', 'miscellaneous food')               | 135 |     1.088 |      5.72 |        5.7  |
| ('ma3', 'non-food')                         | 312 |     0.914 |      5.86 |        5.84 |
| ('ma3', 'oil and fats')                     |  86 |     1.219 |      5.51 |        5.49 |
| ('ma3', 'pulses and nuts')                  |  81 |     1.051 |      5.38 |        5.38 |
| ('ma3', 'vegetables and fruits')            | 621 |     1.119 |     22.57 |       21.96 |
| ('seasonal_naive', 'cereals and tubers')    | 218 |     2.288 |     15.41 |       14.89 |
| ('seasonal_naive', 'meat, fish and eggs')   | 216 |     1.133 |      7.95 |        7.94 |
| ('seasonal_naive', 'milk and dairy')        |  54 |     2.336 |      5.07 |        5.07 |
| ('seasonal_naive', 'miscellaneous food')    | 135 |     1.696 |      8.91 |        8.89 |
| ('seasonal_naive', 'non-food')              | 312 |     1.062 |      6.81 |        6.79 |
| ('seasonal_naive', 'oil and fats')          |  86 |     1.891 |      8.55 |        8.53 |
| ('seasonal_naive', 'pulses and nuts')       |  81 |     2.166 |     11.09 |       11.07 |
| ('seasonal_naive', 'vegetables and fruits') | 621 |     1.057 |     21.32 |       20.95 |



## Paired difference vs last value (% points, 95% CI over origins; < 0 = better)

| model          |   h |   mean_diff_pct |   ci_low |   ci_high |   n_pairs |   n_origins |
|:---------------|----:|----------------:|---------:|----------:|----------:|------------:|
| ma3            |   1 |            1.14 |     0.13 |      2.17 |       636 |          12 |
| ma3            |   2 |            0.8  |    -0.1  |      1.79 |       574 |          12 |
| ma3            |   3 |            0.33 |    -0.69 |      1.3  |       513 |          12 |
| seasonal_naive |   1 |            3.73 |     1.86 |      5.56 |       636 |          12 |
| seasonal_naive |   2 |            2.42 |     0.84 |      4.14 |       574 |          12 |
| seasonal_naive |   3 |            1.27 |    -0.17 |      2.76 |       513 |          12 |
| drift12        |   1 |            0.41 |     0.21 |      0.62 |       636 |          12 |
| drift12        |   2 |            0.64 |     0.38 |      0.97 |       574 |          12 |
| drift12        |   3 |            1.34 |     0.85 |      2    |       513 |          12 |
| gbm            |   1 |            0.38 |    -0.68 |      1.47 |       636 |          12 |
| gbm            |   2 |           -0.57 |    -1.87 |      0.72 |       574 |          12 |
| gbm            |   3 |           -1.29 |    -2.79 |      0.16 |       513 |          12 |

