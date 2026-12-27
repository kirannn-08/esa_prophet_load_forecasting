# Results summary — All India

_Generated automatically on 2026-11-03 20:29 by `main.py`. Every value below was computed in this run._

Package versions: prophet 1.5.0, pandas 3.0.2, numpy 2.4.4, scikit-learn 1.9.1, matplotlib 3.10.9, seaborn 0.13.2, holidays 0.108, cmdstanpy 1.3.0

## 1. Dataset
- Title: Daily electricity demand data for Indian states (2014–2024)
- DOI: 10.5281/zenodo.14983362  ·  published 2025-03-06  ·  license cc-by-4.0
- IEEE citation: K. Hunt and H. Bloomfield, "Daily electricity demand data for Indian states (2014–2024)," Zenodo, ver. 1.0, 2025. [Online]. Available: https://doi.org/10.5281/zenodo.14983362
- Files read: corrected_daily_energy_met_MU.csv
- Layout: wide; datetime column `Date`; time-of-day column `None`; state column `None`; demand column `None`
- Target series: **All India**, daily data, 2013-01-01 00:00:00 → 2024-04-28 00:00:00 (4,135 days)
- Seasonalities supported by the data: daily=False, weekly=True, yearly=True; holiday effects=True

## 2. Preprocessing
| step | value |
|---|---|
| raw_rows | 3955 |
| unparseable_timestamps | 0 |
| exact_duplicate_rows | 1821 |
| conflicting_duplicate_keys | 214 |
| target_state | All India |
| reported_missing_values | 0 |
| native_frequency | daily |
| start | 2013-01-01 00:00:00 |
| end | 2024-04-28 00:00:00 |
| grid_points | 4136 |
| absent_timestamps | 236 |
| missing_before_cleaning | 236 |
| nonpositive_set_missing | 0 |
| outliers_flagged | 16 |
| outlier_rule | rolling_mad, threshold 6.0, action remove |
| missing_after_cleaning | 252 |
| missing_after_cleaning_pct | 6.093 |
| short_gap_values_interpolated | 140 |
| remaining_missing_long_gaps | 112 |
| longest_gap_steps | 82 |
| model_uses_imputed_values | False |
| processed_file | /Users/kiranvenkatravelli/Downloads/esa_prophet_load_forecasting/data/processed/all_india_daily_processed.csv |

## 3. Exploratory findings
- Mean demand 3,467.1, standard deviation 567.281, range 2,250.3 – 5,224.3, skewness 0.5005.
- Sunday mean daily demand differs from the Mon–Fri mean by -3.49 %.
- Highest mean month: Jun; lowest: Nov (ratio 1.118). Season means: Winter 3,430.9, Pre-monsoon 3,535.4, Monsoon 3,565.8, Post-monsoon 3,290.2.
- Compound annual growth of mean demand 2014–2023: +4.83 % per year.
- Holidays (195 days): mean deviation from same-weekday baseline -2.39 % vs +0.02 % on ordinary days; Mann–Whitney U p = 9.15e-15 (significant at the 5 % level).

## 4. Hyperparameter experiments (train + validation only)
Strategy `oat`, selection metric **RMSE** (lower is better), scored by single holdout: fitted on train, scored on validation. The test set was not used.

| experiment | changepoint_prior_scale | seasonality_prior_scale | holidays_prior_scale | seasonality_mode | MAE | RMSE | MAPE_% | R2 | significant_changepoints | fit_seconds |
|---|---|---|---|---|---|---|---|---|---|---|
| changepoint_prior_scale | 0.001 | 10.000 | 10.000 | additive | 259.559 | 324.284 | 6.373 | 0.1447 | 4 | 0.4 |
| changepoint_prior_scale | 0.01 | 10.000 | 10.000 | additive | 430.039 | 507.639 | 10.519 | -1.096 | 6 | 0.4 |
| changepoint_prior_scale | 0.05 | 10.000 | 10.000 | additive | 297.170 | 368.147 | 7.254 | -0.1023 | 14 | 0.6 |
| changepoint_prior_scale | 0.1 | 10.000 | 10.000 | additive | 383.595 | 464.818 | 9.343 | -0.7572 | 14 | 1.000 |
| changepoint_prior_scale | 0.5 | 10.000 | 10.000 | additive | 533.227 | 623.921 | 13.048 | -2.166 | 24 | 1.300 |
| seasonality_prior_scale | 0.05 | 0.01 | 10.000 | additive | 284.629 | 353.004 | 6.960 | -0.01348 | 14 | 0.7 |
| seasonality_prior_scale | 0.05 | 0.1 | 10.000 | additive | 284.562 | 352.902 | 6.958 | -0.0129 | 13 | 0.6 |
| seasonality_prior_scale | 0.05 | 1.000 | 10.000 | additive | 289.115 | 358.456 | 7.065 | -0.04503 | 14 | 0.8 |
| seasonality_prior_scale | 0.05 | 10.000 | 10.000 | additive | 297.170 | 368.147 | 7.254 | -0.1023 | 14 | 0.6 |
| holidays_prior_scale | 0.05 | 10.000 | 0.01 | additive | 313.449 | 385.810 | 7.656 | -0.2106 | 10 | 0.7 |
| holidays_prior_scale | 0.05 | 10.000 | 0.1 | additive | 287.681 | 356.651 | 7.032 | -0.03453 | 13 | 0.7 |
| holidays_prior_scale | 0.05 | 10.000 | 1.000 | additive | 291.547 | 361.437 | 7.122 | -0.06248 | 15 | 0.6 |
| holidays_prior_scale | 0.05 | 10.000 | 10.000 | additive | 297.170 | 368.147 | 7.254 | -0.1023 | 14 | 0.6 |
| seasonality_mode | 0.05 | 10.000 | 10.000 | additive | 297.170 | 368.147 | 7.254 | -0.1023 | 14 | 0.6 |
| seasonality_mode | 0.05 | 10.000 | 10.000 | multiplicative | 287.100 | 355.060 | 7.024 | -0.02532 | 13 | 0.6 |
| combined_best | 0.001 | 0.1 | 0.1 | multiplicative | 288.297 | 360.597 | 7.037 | -0.05755 | 4 | 0.5 |

Growth comparison (selected parameters):

| growth | MAE | RMSE | MAPE_% | R2 |
|---|---|---|---|---|
| linear | 259.559 | 324.284 | 6.373 | 0.1447 |
| logistic | 211.964 | 263.236 | 5.383 | 0.4364 |

**Selected model:** growth = logistic, changepoint_prior_scale = 0.001, seasonality_prior_scale = 10.0, holidays_prior_scale = 10.0, seasonality_mode = additive

Holiday ablation:

| model | MAE | RMSE | MAPE_% | RMSE_change_vs_without_% |
|---|---|---|---|---|
| with holidays | 211.964 | 263.236 | 5.383 | -20.951 |
| without holidays | 263.603 | 333.006 | 6.462 | 0 |

- Adding holiday effects changed validation RMSE by -20.95 % (improvement).

## 5. Test-set performance (final model, evaluated once)
| n | MAE | MSE | RMSE | MAPE_% | sMAPE_% | R2 | coverage_% | interval_width |
|---|---|---|---|---|---|---|---|---|
| 608 | 263.032 | 103,740.0 | 322.087 | 5.895 | 6.099 | 0.2052 | 68.421 | 642.246 |

- MAPE points excluded (|y| near zero): 0

## 6. Performance by forecast horizon (test set)
| horizon | n | MAE | RMSE | MAPE_% | R2 | coverage_% |
|---|---|---|---|---|---|---|
| 7D | 7 | 176.152 | 187.581 | 4.082 | -2.887 | 100.000 |
| 14D | 14 | 209.082 | 219.067 | 4.807 | -4.519 | 100.000 |
| 30D | 30 | 229.731 | 255.576 | 5.217 | -2.190 | 76.667 |
| 90D | 88 | 184.454 | 222.131 | 4.638 | 0.5067 | 88.636 |
| 180D | 176 | 148.063 | 184.129 | 3.693 | 0.4537 | 94.318 |
| 365D | 356 | 222.194 | 282.075 | 5.095 | 0.3533 | 75.843 |
| full test | 608 | 263.032 | 322.087 | 5.895 | 0.2052 | 68.421 |

## 7. Rolling-origin cross-validation (train + validation)
6 forecast origins, horizon 90 days 00:00:00.

| cutoff | n | MAE | RMSE | MAPE_% | coverage_% |
|---|---|---|---|---|---|
| 2017-10-24 12:00 | 88 | 73.720 | 87.751 | 2.350 | 97.727 |
| 2018-09-22 19:12 | 89 | 108.707 | 132.939 | 3.067 | 80.899 |
| 2019-08-22 02:24 | 89 | 332.108 | 401.680 | 10.499 | 32.584 |
| 2020-07-20 09:36 | 57 | 115.644 | 159.042 | 3.260 | 96.491 |
| 2021-06-18 16:48 | 87 | 234.224 | 284.254 | 5.649 | 59.770 |
| 2022-05-18 | 87 | 208.910 | 281.473 | 4.694 | 73.563 |

- Mean over folds: RMSE 224.523 (std 117.964), MAPE 4.920 %, coverage 73.506 %.

## 8. Model interpretation
- **Trend:** g(t) moved from 2,602.1 to 4,010.9 between 2013-01-01 and 2022-08-17 (+54.14 %, 146.392 per year on average).
- **Seasonality:** largest component is `yearly` (peak-to-trough 13.30 % of the trend level).

| component | period_days | fourier_order | mode | peak_to_trough | peak_to_trough_%_of_trend |
|---|---|---|---|---|---|
| yearly | 365.250 | 10 | additive | 441.072 | 13.304 |
| weekly | 7.000 | 3 | additive | 133.052 | 4.013 |

- **Changepoints:** 0 of 25 candidates are significant (|δ| ≥ 0.01).

- **Holiday effects (largest 10, final model):**

| holiday | scope | days_in_history | mean_effect | mean_effect_%_of_trend |
|---|---|---|---|---|
| covid_lockdown_2020 | event | 66 | -776.357 | -21.066 |
| holi | national | 10 | -295.889 | -9.121 |
| diwali_deepavali | national | 27 | -212.018 | -6.474 |
| dussehra | national | 9 | -178.564 | -5.467 |
| independence_day | national | 10 | -165.247 | -4.999 |
| republic_day | national | 10 | -136.593 | -4.237 |
| mahatma_gandhi_s_jayanti | national | 9 | -99.523 | -3.051 |
| muharram | national | 10 | 65.254 | 1.962 |
| buddha_purnima | national | 10 | -58.917 | -1.803 |
| mahavir_jayanti | national | 10 | -58.323 | -1.792 |

## 9. Uncertainty calibration
- Test coverage of the 95 % interval: **68.42 %**, below the nominal level — the intervals are too narrow (rule: ±5 points).
- Mean interval width: 642.246 (14.9 % of mean test demand).

## 10. Operational forecast
- Model refitted on all data; forecast 2024-04-29 00:00:00 → 2024-07-27 00:00:00 saved to `future_forecast.csv`.

## Figures and tables
See `figure_index.md` and `table_index.md` in this folder for numbers, files and captions.
