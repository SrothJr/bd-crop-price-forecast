# Backtest: gbm (val window)

Origins: 2025-01 → 2025-06 (6), horizons 1–3 months, 66 series.

Targets after 2025-07 are purged: they belong to the test period.

`mae_pct` ≈ mean absolute % error of the predicted change; `rel_mae` < 1 beats last value.


## By h

|                       |   n |   rel_mae |   mae_pct |   smape_pct |
|:----------------------|----:|----------:|----------:|------------:|
| ('drift12', 1)        | 339 |     1.232 |     11.49 |       11.15 |
| ('drift12', 2)        | 273 |     1.466 |     16.69 |       15.55 |
| ('drift12', 3)        | 255 |     1.47  |     23.28 |       20.8  |
| ('gbm', 1)            | 339 |     1.156 |     10.79 |       10.6  |
| ('gbm', 2)            | 273 |     1.201 |     13.67 |       13.29 |
| ('gbm', 3)            | 255 |     1.096 |     17.36 |       16.65 |
| ('last_value', 1)     | 339 |     1     |      9.33 |        9.12 |
| ('last_value', 2)     | 273 |     1     |     11.38 |       11.02 |
| ('last_value', 3)     | 255 |     1     |     15.84 |       15.11 |
| ('ma3', 1)            | 339 |     1.285 |     11.99 |       11.61 |
| ('ma3', 2)            | 273 |     1.184 |     13.47 |       13    |
| ('ma3', 3)            | 255 |     1.059 |     16.77 |       15.95 |
| ('seasonal_naive', 1) | 339 |     0.946 |      8.82 |        8.69 |
| ('seasonal_naive', 2) | 273 |     1.052 |     11.98 |       11.61 |
| ('seasonal_naive', 3) | 255 |     1.031 |     16.32 |       15.6  |



## By history × h

|                                |   n |   rel_mae |   mae_pct |   smape_pct |
|:-------------------------------|----:|----------:|----------:|------------:|
| ('drift12', 'long', 1)         |  24 |     1.371 |      1.35 |        1.35 |
| ('drift12', 'long', 2)         |  20 |     1.581 |      2.36 |        2.36 |
| ('drift12', 'long', 3)         |  16 |     1.803 |      3.2  |        3.2  |
| ('drift12', 'short', 1)        | 315 |     1.231 |     12.26 |       11.9  |
| ('drift12', 'short', 2)        | 253 |     1.465 |     17.82 |       16.6  |
| ('drift12', 'short', 3)        | 239 |     1.468 |     24.62 |       21.98 |
| ('gbm', 'long', 1)             |  24 |     1.308 |      1.29 |        1.29 |
| ('gbm', 'long', 2)             |  20 |     1.15  |      1.71 |        1.71 |
| ('gbm', 'long', 3)             |  16 |     1.172 |      2.08 |        2.08 |
| ('gbm', 'short', 1)            | 315 |     1.155 |     11.51 |       11.31 |
| ('gbm', 'short', 2)            | 253 |     1.202 |     14.62 |       14.2  |
| ('gbm', 'short', 3)            | 239 |     1.096 |     18.38 |       17.62 |
| ('last_value', 'long', 1)      |  24 |     1     |      0.99 |        0.99 |
| ('last_value', 'long', 2)      |  20 |     1     |      1.49 |        1.49 |
| ('last_value', 'long', 3)      |  16 |     1     |      1.77 |        1.77 |
| ('last_value', 'short', 1)     | 315 |     1     |      9.96 |        9.74 |
| ('last_value', 'short', 2)     | 253 |     1     |     12.16 |       11.77 |
| ('last_value', 'short', 3)     | 239 |     1     |     16.78 |       16    |
| ('ma3', 'long', 1)             |  24 |     1.371 |      1.35 |        1.35 |
| ('ma3', 'long', 2)             |  20 |     1.249 |      1.86 |        1.86 |
| ('ma3', 'long', 3)             |  16 |     1.184 |      2.1  |        2.1  |
| ('ma3', 'short', 1)            | 315 |     1.284 |     12.8  |       12.39 |
| ('ma3', 'short', 2)            | 253 |     1.183 |     14.39 |       13.88 |
| ('ma3', 'short', 3)            | 239 |     1.058 |     17.75 |       16.88 |
| ('seasonal_naive', 'long', 1)  |  24 |     9.836 |      9.71 |        9.7  |
| ('seasonal_naive', 'long', 2)  |  20 |     6.463 |      9.63 |        9.62 |
| ('seasonal_naive', 'long', 3)  |  16 |     5.367 |      9.52 |        9.51 |
| ('seasonal_naive', 'short', 1) | 315 |     0.879 |      8.76 |        8.62 |
| ('seasonal_naive', 'short', 2) | 253 |     1     |     12.16 |       11.77 |
| ('seasonal_naive', 'short', 3) | 239 |     1     |     16.78 |       16    |



## By scope × h

|                                        |   n |   rel_mae |   mae_pct |   smape_pct |
|:---------------------------------------|----:|----------:|----------:|------------:|
| ('drift12', 'national', 1)             | 111 |     1.312 |      8.55 |        8.39 |
| ('drift12', 'national', 2)             |  92 |     1.478 |     13.14 |       12.86 |
| ('drift12', 'national', 3)             |  74 |     1.656 |     17.72 |       17.24 |
| ('drift12', 'response_area', 1)        | 228 |     1.208 |     12.93 |       12.5  |
| ('drift12', 'response_area', 2)        | 181 |     1.462 |     18.49 |       16.92 |
| ('drift12', 'response_area', 3)        | 181 |     1.425 |     25.55 |       22.26 |
| ('gbm', 'national', 1)                 | 111 |     1.463 |      9.53 |        9.42 |
| ('gbm', 'national', 2)                 |  92 |     1.452 |     12.91 |       12.71 |
| ('gbm', 'national', 3)                 |  74 |     1.346 |     14.4  |       14.21 |
| ('gbm', 'response_area', 1)            | 228 |     1.065 |     11.4  |       11.17 |
| ('gbm', 'response_area', 2)            | 181 |     1.112 |     14.06 |       13.58 |
| ('gbm', 'response_area', 3)            | 181 |     1.035 |     18.57 |       17.64 |
| ('last_value', 'national', 1)          | 111 |     1     |      6.51 |        6.4  |
| ('last_value', 'national', 2)          |  92 |     1     |      8.89 |        8.76 |
| ('last_value', 'national', 3)          |  74 |     1     |     10.7  |       10.53 |
| ('last_value', 'response_area', 1)     | 228 |     1     |     10.7  |       10.45 |
| ('last_value', 'response_area', 2)     | 181 |     1     |     12.64 |       12.17 |
| ('last_value', 'response_area', 3)     | 181 |     1     |     17.94 |       16.98 |
| ('ma3', 'national', 1)                 | 111 |     1.482 |      9.65 |        9.48 |
| ('ma3', 'national', 2)                 |  92 |     1.219 |     10.84 |       10.66 |
| ('ma3', 'national', 3)                 |  74 |     1.293 |     13.83 |       13.5  |
| ('ma3', 'response_area', 1)            | 228 |     1.226 |     13.12 |       12.64 |
| ('ma3', 'response_area', 2)            | 181 |     1.171 |     14.81 |       14.19 |
| ('ma3', 'response_area', 3)            | 181 |     1.002 |     17.97 |       16.95 |
| ('seasonal_naive', 'national', 1)      | 111 |     1.498 |      9.76 |        9.62 |
| ('seasonal_naive', 'national', 2)      |  92 |     1.199 |     10.66 |       10.53 |
| ('seasonal_naive', 'national', 3)      |  74 |     1.157 |     12.37 |       12.2  |
| ('seasonal_naive', 'response_area', 1) | 228 |     0.782 |      8.37 |        8.24 |
| ('seasonal_naive', 'response_area', 2) | 181 |     1     |     12.64 |       12.17 |
| ('seasonal_naive', 'response_area', 3) | 181 |     1     |     17.94 |       16.98 |



## By category

|                                             |   n |   rel_mae |   mae_pct |   smape_pct |
|:--------------------------------------------|----:|----------:|----------:|------------:|
| ('drift12', 'cereals and tubers')           | 116 |     1.271 |      9.25 |        9.17 |
| ('drift12', 'meat, fish and eggs')          | 110 |     1.107 |      6.06 |        6.05 |
| ('drift12', 'milk and dairy')               |  26 |     0.776 |      2.61 |        2.61 |
| ('drift12', 'miscellaneous food')           |  67 |     1.142 |      8.17 |        8.12 |
| ('drift12', 'non-food')                     | 156 |     1.148 |      2.96 |        2.95 |
| ('drift12', 'oil and fats')                 |  43 |     1.334 |      7.42 |        7.36 |
| ('drift12', 'pulses and nuts')              |  41 |     0.887 |      4.02 |        4.01 |
| ('drift12', 'vegetables and fruits')        | 308 |     1.485 |     36    |       32.62 |
| ('gbm', 'cereals and tubers')               | 116 |     1.048 |      7.63 |        7.59 |
| ('gbm', 'meat, fish and eggs')              | 110 |     1.09  |      5.97 |        5.96 |
| ('gbm', 'milk and dairy')                   |  26 |     0.97  |      3.27 |        3.27 |
| ('gbm', 'miscellaneous food')               |  67 |     1.035 |      7.4  |        7.38 |
| ('gbm', 'non-food')                         | 156 |     1.115 |      2.87 |        2.87 |
| ('gbm', 'oil and fats')                     |  43 |     1.212 |      6.74 |        6.69 |
| ('gbm', 'pulses and nuts')                  |  41 |     0.968 |      4.38 |        4.38 |
| ('gbm', 'vegetables and fruits')            | 308 |     1.175 |     28.49 |       27.38 |
| ('last_value', 'cereals and tubers')        | 116 |     1     |      7.28 |        7.23 |
| ('last_value', 'meat, fish and eggs')       | 110 |     1     |      5.48 |        5.47 |
| ('last_value', 'milk and dairy')            |  26 |     1     |      3.37 |        3.37 |
| ('last_value', 'miscellaneous food')        |  67 |     1     |      7.15 |        7.13 |
| ('last_value', 'non-food')                  | 156 |     1     |      2.58 |        2.57 |
| ('last_value', 'oil and fats')              |  43 |     1     |      5.56 |        5.51 |
| ('last_value', 'pulses and nuts')           |  41 |     1     |      4.53 |        4.52 |
| ('last_value', 'vegetables and fruits')     | 308 |     1     |     24.24 |       23.13 |
| ('ma3', 'cereals and tubers')               | 116 |     1.308 |      9.52 |        9.34 |
| ('ma3', 'meat, fish and eggs')              | 110 |     1.076 |      5.9  |        5.89 |
| ('ma3', 'milk and dairy')                   |  26 |     1.149 |      3.87 |        3.87 |
| ('ma3', 'miscellaneous food')               |  67 |     1.009 |      7.21 |        7.2  |
| ('ma3', 'non-food')                         | 156 |     1.063 |      2.74 |        2.74 |
| ('ma3', 'oil and fats')                     |  43 |     1.151 |      6.39 |        6.35 |
| ('ma3', 'pulses and nuts')                  |  41 |     1.248 |      5.65 |        5.64 |
| ('ma3', 'vegetables and fruits')            | 308 |     1.171 |     28.4  |       26.97 |
| ('seasonal_naive', 'cereals and tubers')    | 116 |     1.212 |      8.82 |        8.78 |
| ('seasonal_naive', 'meat, fish and eggs')   | 110 |     1.01  |      5.53 |        5.53 |
| ('seasonal_naive', 'milk and dairy')        |  26 |     0.995 |      3.35 |        3.35 |
| ('seasonal_naive', 'miscellaneous food')    |  67 |     0.905 |      6.48 |        6.46 |
| ('seasonal_naive', 'non-food')              | 156 |     0.944 |      2.43 |        2.43 |
| ('seasonal_naive', 'oil and fats')          |  43 |     2.009 |     11.17 |       11.11 |
| ('seasonal_naive', 'pulses and nuts')       |  41 |     1.232 |      5.58 |        5.57 |
| ('seasonal_naive', 'vegetables and fruits') | 308 |     0.962 |     23.32 |       22.28 |



## Paired difference vs last value (% points, 95% CI over origins; < 0 = better)

| model          |   h |   mean_diff_pct |   ci_low |   ci_high |   n_pairs |   n_origins |
|:---------------|----:|----------------:|---------:|----------:|----------:|------------:|
| ma3            |   1 |            2.66 |     0.87 |      4.44 |       339 |           6 |
| ma3            |   2 |            2.09 |     0.93 |      3.75 |       273 |           5 |
| ma3            |   3 |            0.93 |    -1.31 |      3.75 |       255 |           4 |
| seasonal_naive |   1 |           -0.5  |    -2.7  |      0.84 |       339 |           6 |
| seasonal_naive |   2 |            0.6  |     0.48 |      0.93 |       273 |           5 |
| seasonal_naive |   3 |            0.49 |     0.44 |      0.54 |       255 |           4 |
| drift12        |   1 |            2.16 |     1.44 |      2.86 |       339 |           6 |
| drift12        |   2 |            5.3  |     2.12 |      8.05 |       273 |           5 |
| drift12        |   3 |            7.44 |     3.15 |     11.77 |       255 |           4 |
| gbm            |   1 |            1.46 |     0.52 |      3.09 |       339 |           6 |
| gbm            |   2 |            2.29 |     0.76 |      4.56 |       273 |           5 |
| gbm            |   3 |            1.52 |     0.14 |      3.72 |       255 |           4 |

