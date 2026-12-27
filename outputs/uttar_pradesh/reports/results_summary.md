# Results summary — Uttar Pradesh

_Generated automatically on 2026-11-03 20:27 by `main.py`. Every value below was computed in this run._

Package versions: prophet 1.5.0, pandas 3.0.2, numpy 2.4.4, scikit-learn 1.9.1, matplotlib 3.10.9, seaborn 0.13.2, holidays 0.108, cmdstanpy 1.3.0

## 1. Dataset
- Title: Daily electricity demand data for Indian states (2014–2024)
- DOI: 10.5281/zenodo.14983362  ·  published 2025-03-06  ·  license cc-by-4.0
- IEEE citation: K. Hunt and H. Bloomfield, "Daily electricity demand data for Indian states (2014–2024)," Zenodo, ver. 1.0, 2025. [Online]. Available: https://doi.org/10.5281/zenodo.14983362
- Files read: corrected_daily_energy_met_MU.csv
- Layout: wide; datetime column `Date`; time-of-day column `None`; state column `None`; demand column `None`
- Target series: **Uttar Pradesh**, daily data, 2013-01-01 00:00:00 → 2024-04-28 00:00:00 (4,135 days)
- Seasonalities supported by the data: daily=False, weekly=True, yearly=True; holiday effects=True

## 2. Preprocessing
| step | value |
|---|---|
| raw_rows | 3955 |
| unparseable_timestamps | 0 |
| exact_duplicate_rows | 1821 |
| conflicting_duplicate_keys | 214 |
| target_state | Uttar Pradesh |
| reported_missing_values | 0 |
| native_frequency | daily |
| start | 2013-01-01 00:00:00 |
| end | 2024-04-28 00:00:00 |
| grid_points | 4136 |
| absent_timestamps | 236 |
| missing_before_cleaning | 236 |
| nonpositive_set_missing | 0 |
| outliers_flagged | 75 |
| outlier_rule | rolling_mad, threshold 6.0, action remove |
| missing_after_cleaning | 311 |
| missing_after_cleaning_pct | 7.519 |
| short_gap_values_interpolated | 199 |
| remaining_missing_long_gaps | 112 |
| longest_gap_steps | 82 |
| model_uses_imputed_values | False |
| processed_file | /Users/kiranvenkatravelli/Downloads/esa_prophet_load_forecasting/data/processed/uttar_pradesh_daily_processed.csv |

## 3. Exploratory findings
- Mean demand 315.309, standard deviation 78.799, range 175.500 – 580.000, skewness 0.8582.
- Sunday mean daily demand differs from the Mon–Fri mean by -1.59 %.
- Highest mean month: Jun; lowest: Nov (ratio 1.425). Season means: Winter 280.431, Pre-monsoon 312.876, Monsoon 362.466, Post-monsoon 277.746.
- Compound annual growth of mean demand 2014–2023: +5.95 % per year.
- Holidays (227 days): mean deviation from same-weekday baseline -0.10 % vs +0.12 % on ordinary days; Mann–Whitney U p = 0.427 (not significant at the 5 % level).

## 4. Hyperparameter experiments (train + validation only)
Strategy `oat`, selection metric **RMSE** (lower is better), scored by rolling-origin CV on train+validation: 5 origins (2017-10-24 … 2021-08-17), horizon 365 days, event-window days not scored. The test set was not used.

| experiment | changepoint_prior_scale | seasonality_prior_scale | holidays_prior_scale | seasonality_mode | MAE | RMSE | MAPE_% | R2 | significant_changepoints | fit_seconds |
|---|---|---|---|---|---|---|---|---|---|---|
| changepoint_prior_scale | 0.001 | 10.000 | 10.000 | additive | 38.648 | 46.170 | 12.102 | 0.5745 | 3 | 1.500 |
| changepoint_prior_scale | 0.01 | 10.000 | 10.000 | additive | 47.159 | 56.491 | 14.748 | 0.3631 | 5 | 1.600 |
| changepoint_prior_scale | 0.05 | 10.000 | 10.000 | additive | 65.499 | 78.428 | 21.054 | -0.2277 | 10 | 2.400 |
| changepoint_prior_scale | 0.1 | 10.000 | 10.000 | additive | 71.014 | 85.599 | 22.774 | -0.4625 | 20 | 3.400 |
| changepoint_prior_scale | 0.5 | 10.000 | 10.000 | additive | 61.161 | 76.694 | 19.313 | -0.174 | 23 | 5.300 |
| seasonality_prior_scale | 0.05 | 0.01 | 10.000 | additive | 65.663 | 78.280 | 21.181 | -0.2231 | 10 | 2.500 |
| seasonality_prior_scale | 0.05 | 0.1 | 10.000 | additive | 63.067 | 75.625 | 20.270 | -0.1415 | 9 | 2.400 |
| seasonality_prior_scale | 0.05 | 1.000 | 10.000 | additive | 64.742 | 77.445 | 20.842 | -0.1971 | 10 | 2.600 |
| seasonality_prior_scale | 0.05 | 10.000 | 10.000 | additive | 65.499 | 78.428 | 21.054 | -0.2277 | 10 | 2.400 |
| holidays_prior_scale | 0.05 | 10.000 | 0.01 | additive | 58.519 | 73.106 | 18.881 | -0.06673 | 11 | 2.100 |
| holidays_prior_scale | 0.05 | 10.000 | 0.1 | additive | 63.397 | 76.570 | 20.401 | -0.1702 | 11 | 2.400 |
| holidays_prior_scale | 0.05 | 10.000 | 1.000 | additive | 64.068 | 77.232 | 20.613 | -0.1905 | 10 | 2.500 |
| holidays_prior_scale | 0.05 | 10.000 | 10.000 | additive | 65.499 | 78.428 | 21.054 | -0.2277 | 10 | 2.400 |
| seasonality_mode | 0.05 | 10.000 | 10.000 | additive | 65.499 | 78.428 | 21.054 | -0.2277 | 10 | 2.400 |
| seasonality_mode | 0.05 | 10.000 | 10.000 | multiplicative | 51.815 | 63.345 | 16.166 | 0.1991 | 11 | 2.600 |
| combined_best | 0.001 | 0.1 | 0.01 | multiplicative | 33.611 | 41.699 | 10.452 | 0.6529 | 5 | 1.500 |

Growth comparison (selected parameters):

| growth | MAE | RMSE | MAPE_% | R2 |
|---|---|---|---|---|
| linear | 33.611 | 41.699 | 10.452 | 0.6529 |
| logistic | 34.023 | 41.983 | 10.730 | 0.6482 |

**Selected model:** growth = linear, changepoint_prior_scale = 0.001, seasonality_prior_scale = 0.1, holidays_prior_scale = 0.01, seasonality_mode = multiplicative

Holiday ablation:

| model | MAE | RMSE | MAPE_% | RMSE_change_vs_without_% |
|---|---|---|---|---|
| with holidays | 33.611 | 41.699 | 10.452 | 0.2733 |
| without holidays | 33.489 | 41.585 | 10.414 | 0 |

- Adding holiday effects changed rolling-origin CV RMSE by +0.27 % (no improvement).

## 5. Test-set performance (final model, evaluated once)
| n | MAE | MSE | RMSE | MAPE_% | sMAPE_% | R2 | coverage_% | interval_width |
|---|---|---|---|---|---|---|---|---|
| 598 | 34.234 | 1,810.5 | 42.550 | 9.069 | 8.809 | 0.7318 | 83.278 | 118.821 |

- MAPE points excluded (|y| near zero): 0

## 6. Performance by forecast horizon (test set)
| horizon | n | MAE | RMSE | MAPE_% | R2 | coverage_% |
|---|---|---|---|---|---|---|
| 7D | 6 | 49.742 | 52.126 | 10.154 | -8.406 | 50.000 |
| 14D | 13 | 53.445 | 54.978 | 10.800 | -12.694 | 61.538 |
| 30D | 27 | 60.361 | 63.937 | 11.930 | -4.423 | 44.444 |
| 90D | 87 | 50.647 | 57.746 | 13.784 | 0.5557 | 60.920 |
| 180D | 175 | 34.995 | 43.644 | 9.949 | 0.6156 | 80.571 |
| 365D | 349 | 36.288 | 45.303 | 9.508 | 0.7318 | 78.223 |
| full test | 598 | 34.234 | 42.550 | 9.069 | 0.7318 | 83.278 |

## 7. Rolling-origin cross-validation (train + validation)
6 forecast origins, horizon 90 days 00:00:00.

_Hyperparameters were also selected by rolling-origin CV on these data, so these CV errors are not independent of model selection; the test set (Section 5) is the independent estimate._

| cutoff | n | MAE | RMSE | MAPE_% | coverage_% |
|---|---|---|---|---|---|
| 2017-10-24 12:00 | 88 | 12.445 | 14.512 | 4.501 | 97.727 |
| 2018-09-22 19:12 | 88 | 29.158 | 32.251 | 10.570 | 68.182 |
| 2019-08-22 02:24 | 88 | 44.329 | 49.340 | 14.221 | 51.136 |
| 2020-07-20 09:36 | 53 | 34.382 | 40.626 | 8.152 | 79.245 |
| 2021-06-18 16:48 | 76 | 34.131 | 44.606 | 7.791 | 75.000 |
| 2022-05-18 | 80 | 48.404 | 57.237 | 9.609 | 55.000 |

- Mean over folds: RMSE 39.762 (std 14.935), MAPE 9.141 %, coverage 71.048 %.

## 8. Model interpretation
- **Trend:** g(t) moved from 206.439 to 386.859 between 2013-01-01 and 2022-08-17 (+87.40 %, 18.748 per year on average).
- **Seasonality:** largest component is `yearly` (peak-to-trough 39.04 % of the trend level).

| component | period_days | fourier_order | mode | peak_to_trough | peak_to_trough_%_of_trend |
|---|---|---|---|---|---|
| yearly | 365.250 | 10 | multiplicative | 116.726 | 39.042 |
| weekly | 7.000 | 3 | multiplicative | 5.827 | 1.949 |

- **Changepoints:** 2 of 25 candidates are significant (|δ| ≥ 0.01).

| changepoint | delta_scaled | rate_change_per_year | slope_after_per_year |
|---|---|---|---|
| 2017-07-30 | -0.01388 | -0.7817 | 18.236 |
| 2016-03-10 | -0.01113 | -0.6267 | 19.265 |

- **Holiday effects (largest 10, final model):**

| holiday | scope | days_in_history | mean_effect | mean_effect_%_of_trend |
|---|---|---|---|---|
| id_ul_fitr | national | 10 | 1.277 | 0.4231 |
| buddha_purnima | national | 10 | -1.143 | -0.3811 |
| bhai_duj | regional | 9 | -1.066 | -0.3558 |
| chitragupt_s_jayanti | regional | 9 | -1.066 | -0.3558 |
| good_friday | national | 10 | -0.9956 | -0.3341 |
| muharram | national | 10 | 0.9297 | 0.303 |
| raksha_bandhan | regional | 10 | -0.7609 | -0.2497 |
| diwali_deepavali | national | 27 | 0.7239 | 0.2417 |
| covid_lockdown_2020 | event | 63 | -0.6301 | -0.1824 |
| mahatma_gandhi_s_jayanti | national | 9 | -0.505 | -0.1695 |

## 9. Uncertainty calibration
- Test coverage of the 95 % interval: **83.28 %**, below the nominal level — the intervals are too narrow (rule: ±5 points).
- Mean interval width: 118.821 (30.9 % of mean test demand).

## 10. Operational forecast
- Model refitted on all data; forecast 2024-04-29 00:00:00 → 2024-07-27 00:00:00 saved to `future_forecast.csv`.

## Figures and tables
See `figure_index.md` and `table_index.md` in this folder for numbers, files and captions.
