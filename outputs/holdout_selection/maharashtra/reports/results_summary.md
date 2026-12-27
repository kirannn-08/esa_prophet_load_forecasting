# Results summary — Maharashtra

_Generated automatically on 2026-11-03 20:28 by `main.py`. Every value below was computed in this run._

Package versions: prophet 1.5.0, pandas 3.0.2, numpy 2.4.4, scikit-learn 1.9.1, matplotlib 3.10.9, seaborn 0.13.2, holidays 0.108, cmdstanpy 1.3.0

## 1. Dataset
- Title: Daily electricity demand data for Indian states (2014–2024)
- DOI: 10.5281/zenodo.14983362  ·  published 2025-03-06  ·  license cc-by-4.0
- IEEE citation: K. Hunt and H. Bloomfield, "Daily electricity demand data for Indian states (2014–2024)," Zenodo, ver. 1.0, 2025. [Online]. Available: https://doi.org/10.5281/zenodo.14983362
- Files read: corrected_daily_energy_met_MU.csv
- Layout: wide; datetime column `Date`; time-of-day column `None`; state column `None`; demand column `None`
- Target series: **Maharashtra**, daily data, 2013-01-01 00:00:00 → 2024-04-28 00:00:00 (4,135 days)
- Seasonalities supported by the data: daily=False, weekly=True, yearly=True; holiday effects=True

## 2. Preprocessing
| step | value |
|---|---|
| raw_rows | 3955 |
| unparseable_timestamps | 0 |
| exact_duplicate_rows | 1821 |
| conflicting_duplicate_keys | 214 |
| target_state | Maharashtra |
| reported_missing_values | 0 |
| native_frequency | daily |
| start | 2013-01-01 00:00:00 |
| end | 2024-04-28 00:00:00 |
| grid_points | 4136 |
| absent_timestamps | 236 |
| missing_before_cleaning | 236 |
| nonpositive_set_missing | 0 |
| outliers_flagged | 18 |
| outlier_rule | rolling_mad, threshold 6.0, action remove |
| missing_after_cleaning | 254 |
| missing_after_cleaning_pct | 6.141 |
| short_gap_values_interpolated | 142 |
| remaining_missing_long_gaps | 112 |
| longest_gap_steps | 82 |
| model_uses_imputed_values | False |
| processed_file | /Users/kiranvenkatravelli/Downloads/esa_prophet_load_forecasting/data/processed/maharashtra_daily_processed.csv |

## 3. Exploratory findings
- Mean demand 439.290, standard deviation 73.950, range 269.300 – 643.800, skewness 0.568.
- Sunday mean daily demand differs from the Mon–Fri mean by -3.61 %.
- Highest mean month: Apr; lowest: Jul (ratio 1.220). Season means: Winter 448.160, Pre-monsoon 475.035, Monsoon 409.720, Post-monsoon 436.139.
- Compound annual growth of mean demand 2014–2023: +4.19 % per year.
- Holidays (257 days): mean deviation from same-weekday baseline -3.52 % vs +0.02 % on ordinary days; Mann–Whitney U p = 2.12e-20 (significant at the 5 % level).

## 4. Hyperparameter experiments (train + validation only)
Strategy `oat`, selection metric **RMSE** (lower is better), scored by single holdout: fitted on train, scored on validation. The test set was not used.

| experiment | changepoint_prior_scale | seasonality_prior_scale | holidays_prior_scale | seasonality_mode | MAE | RMSE | MAPE_% | R2 | significant_changepoints | fit_seconds |
|---|---|---|---|---|---|---|---|---|---|---|
| changepoint_prior_scale | 0.001 | 10.000 | 10.000 | additive | 46.826 | 58.283 | 8.908 | -0.1216 | 3 | 0.4 |
| changepoint_prior_scale | 0.01 | 10.000 | 10.000 | additive | 86.758 | 96.819 | 16.916 | -2.095 | 7 | 0.4 |
| changepoint_prior_scale | 0.05 | 10.000 | 10.000 | additive | 92.950 | 102.743 | 18.174 | -2.486 | 10 | 0.5 |
| changepoint_prior_scale | 0.1 | 10.000 | 10.000 | additive | 118.714 | 129.342 | 23.367 | -4.524 | 15 | 0.9 |
| changepoint_prior_scale | 0.5 | 10.000 | 10.000 | additive | 133.943 | 146.259 | 26.428 | -6.063 | 22 | 1.300 |
| seasonality_prior_scale | 0.05 | 0.01 | 10.000 | additive | 92.841 | 102.699 | 18.144 | -2.483 | 10 | 0.5 |
| seasonality_prior_scale | 0.05 | 0.1 | 10.000 | additive | 92.726 | 102.529 | 18.128 | -2.471 | 10 | 0.6 |
| seasonality_prior_scale | 0.05 | 1.000 | 10.000 | additive | 92.423 | 102.217 | 18.067 | -2.450 | 11 | 0.5 |
| seasonality_prior_scale | 0.05 | 10.000 | 10.000 | additive | 92.950 | 102.743 | 18.174 | -2.486 | 10 | 0.5 |
| holidays_prior_scale | 0.05 | 10.000 | 0.01 | additive | 113.954 | 123.552 | 22.382 | -4.040 | 10 | 0.5 |
| holidays_prior_scale | 0.05 | 10.000 | 0.1 | additive | 97.603 | 107.305 | 19.107 | -2.802 | 11 | 0.6 |
| holidays_prior_scale | 0.05 | 10.000 | 1.000 | additive | 92.245 | 102.042 | 18.031 | -2.438 | 10 | 0.6 |
| holidays_prior_scale | 0.05 | 10.000 | 10.000 | additive | 92.950 | 102.743 | 18.174 | -2.486 | 10 | 0.5 |
| seasonality_mode | 0.05 | 10.000 | 10.000 | additive | 92.950 | 102.743 | 18.174 | -2.486 | 10 | 0.5 |
| seasonality_mode | 0.05 | 10.000 | 10.000 | multiplicative | 90.733 | 100.601 | 17.728 | -2.342 | 13 | 0.5 |
| combined_best | 0.001 | 1.000 | 1.000 | multiplicative | 47.403 | 58.333 | 9.054 | -0.1236 | 4 | 0.4 |

Growth comparison (selected parameters):

| growth | MAE | RMSE | MAPE_% | R2 |
|---|---|---|---|---|
| linear | 46.826 | 58.283 | 8.908 | -0.1216 |
| logistic | 41.232 | 52.323 | 7.839 | 0.09601 |

**Selected model:** growth = logistic, changepoint_prior_scale = 0.001, seasonality_prior_scale = 10.0, holidays_prior_scale = 10.0, seasonality_mode = additive

Holiday ablation:

| model | MAE | RMSE | MAPE_% | RMSE_change_vs_without_% |
|---|---|---|---|---|
| with holidays | 41.232 | 52.323 | 7.839 | 0.8284 |
| without holidays | 40.949 | 51.893 | 7.789 | 0 |

- Adding holiday effects changed validation RMSE by +0.83 % (no improvement).

## 5. Test-set performance (final model, evaluated once)
| n | MAE | MSE | RMSE | MAPE_% | sMAPE_% | R2 | coverage_% | interval_width |
|---|---|---|---|---|---|---|---|---|
| 613 | 50.200 | 3,294.3 | 57.396 | 8.940 | 9.420 | -0.3487 | 66.232 | 124.700 |

- MAPE points excluded (|y| near zero): 0

## 6. Performance by forecast horizon (test set)
| horizon | n | MAE | RMSE | MAPE_% | R2 | coverage_% |
|---|---|---|---|---|---|---|
| 7D | 7 | 9.236 | 11.466 | 1.977 | 0.3391 | 100.000 |
| 14D | 14 | 28.111 | 34.806 | 5.586 | -0.7669 | 100.000 |
| 30D | 30 | 22.451 | 28.100 | 4.623 | -0.2101 | 100.000 |
| 90D | 87 | 25.328 | 30.900 | 5.428 | -0.2237 | 96.552 |
| 180D | 175 | 39.314 | 44.609 | 7.610 | -0.1559 | 83.429 |
| 365D | 358 | 42.503 | 50.398 | 7.824 | -0.127 | 81.564 |
| full test | 613 | 50.200 | 57.396 | 8.940 | -0.3487 | 66.232 |

## 7. Rolling-origin cross-validation (train + validation)
6 forecast origins, horizon 90 days 00:00:00.

| cutoff | n | MAE | RMSE | MAPE_% | coverage_% |
|---|---|---|---|---|---|
| 2017-10-24 12:00 | 88 | 9.150 | 12.100 | 2.193 | 100.000 |
| 2018-09-22 19:12 | 89 | 31.787 | 38.364 | 6.686 | 76.404 |
| 2019-08-22 02:24 | 89 | 60.555 | 67.780 | 15.809 | 38.202 |
| 2020-07-20 09:36 | 57 | 37.912 | 44.721 | 10.355 | 77.193 |
| 2021-06-18 16:48 | 85 | 28.700 | 40.997 | 6.051 | 84.706 |
| 2022-05-18 | 87 | 35.682 | 43.401 | 6.939 | 85.057 |

- Mean over folds: RMSE 41.227 (std 17.769), MAPE 8.005 %, coverage 76.927 %.

## 8. Model interpretation
- **Trend:** g(t) moved from 350.293 to 490.284 between 2013-01-01 and 2022-08-17 (+39.96 %, 14.547 per year on average).
- **Seasonality:** largest component is `yearly` (peak-to-trough 21.67 % of the trend level).

| component | period_days | fourier_order | mode | peak_to_trough | peak_to_trough_%_of_trend |
|---|---|---|---|---|---|
| yearly | 365.250 | 10 | additive | 91.143 | 21.673 |
| weekly | 7.000 | 3 | additive | 18.990 | 4.516 |

- **Changepoints:** 0 of 25 candidates are significant (|δ| ≥ 0.01).

- **Holiday effects (largest 10, final model):**

| holiday | scope | days_in_history | mean_effect | mean_effect_%_of_trend |
|---|---|---|---|---|
| diwali_bali_pratipada | regional | 27 | -40.266 | -9.645 |
| holi | national | 10 | -38.765 | -9.347 |
| republic_day | national | 10 | -35.468 | -8.594 |
| independence_day | national | 10 | -34.437 | -8.183 |
| maharashtra_day | regional | 10 | -30.946 | -7.429 |
| ganesh_chaturthi | regional | 9 | -30.755 | -7.408 |
| diwali_deepavali | national | 27 | -26.053 | -6.241 |
| dussehra | national | 9 | -23.875 | -5.730 |
| id_ul_fitr | national | 10 | 15.075 | 3.599 |
| gudi_padwa | regional | 10 | -13.173 | -3.172 |

## 9. Uncertainty calibration
- Test coverage of the 95 % interval: **66.23 %**, below the nominal level — the intervals are too narrow (rule: ±5 points).
- Mean interval width: 124.700 (22.8 % of mean test demand).

## 10. Operational forecast
- Model refitted on all data; forecast 2024-04-29 00:00:00 → 2024-07-27 00:00:00 saved to `future_forecast.csv`.

## Figures and tables
See `figure_index.md` and `table_index.md` in this folder for numbers, files and captions.
