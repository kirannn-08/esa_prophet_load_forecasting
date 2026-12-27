# Results summary — All India

_Generated automatically on 2026-11-03 20:28 by `main.py`. Every value below was computed in this run._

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
Strategy `oat`, selection metric **RMSE** (lower is better), scored by rolling-origin CV on train+validation: 5 origins (2017-10-24 … 2021-08-17), horizon 365 days, event-window days not scored. The test set was not used.

| experiment | changepoint_prior_scale | seasonality_prior_scale | holidays_prior_scale | seasonality_mode | MAE | RMSE | MAPE_% | R2 | significant_changepoints | fit_seconds |
|---|---|---|---|---|---|---|---|---|---|---|
| changepoint_prior_scale | 0.001 | 10.000 | 10.000 | additive | 183.175 | 239.208 | 5.030 | 0.5419 | 1 | 1.600 |
| changepoint_prior_scale | 0.01 | 10.000 | 10.000 | additive | 228.891 | 296.222 | 6.279 | 0.2975 | 10 | 1.800 |
| changepoint_prior_scale | 0.05 | 10.000 | 10.000 | additive | 248.555 | 304.605 | 6.904 | 0.2572 | 13 | 2.600 |
| changepoint_prior_scale | 0.1 | 10.000 | 10.000 | additive | 256.818 | 312.469 | 7.174 | 0.2184 | 17 | 3.200 |
| changepoint_prior_scale | 0.5 | 10.000 | 10.000 | additive | 273.774 | 360.773 | 7.625 | -0.04196 | 23 | 4.800 |
| seasonality_prior_scale | 0.05 | 0.01 | 10.000 | additive | 246.671 | 303.134 | 6.856 | 0.2644 | 12 | 2.500 |
| seasonality_prior_scale | 0.05 | 0.1 | 10.000 | additive | 244.527 | 300.537 | 6.798 | 0.2769 | 13 | 2.700 |
| seasonality_prior_scale | 0.05 | 1.000 | 10.000 | additive | 246.636 | 302.754 | 6.855 | 0.2662 | 14 | 2.700 |
| seasonality_prior_scale | 0.05 | 10.000 | 10.000 | additive | 248.555 | 304.605 | 6.904 | 0.2572 | 13 | 2.600 |
| holidays_prior_scale | 0.05 | 10.000 | 0.01 | additive | 315.965 | 389.344 | 8.675 | -0.2135 | 11 | 2.400 |
| holidays_prior_scale | 0.05 | 10.000 | 0.1 | additive | 250.695 | 307.477 | 6.960 | 0.2432 | 12 | 2.700 |
| holidays_prior_scale | 0.05 | 10.000 | 1.000 | additive | 245.265 | 301.332 | 6.819 | 0.2731 | 13 | 2.800 |
| holidays_prior_scale | 0.05 | 10.000 | 10.000 | additive | 248.555 | 304.605 | 6.904 | 0.2572 | 13 | 2.600 |
| seasonality_mode | 0.05 | 10.000 | 10.000 | additive | 248.555 | 304.605 | 6.904 | 0.2572 | 13 | 2.600 |
| seasonality_mode | 0.05 | 10.000 | 10.000 | multiplicative | 226.379 | 283.633 | 6.244 | 0.356 | 11 | 2.400 |
| combined_best | 0.001 | 0.1 | 1.000 | multiplicative | 177.818 | 238.098 | 4.856 | 0.5462 | 1 | 1.500 |

Growth comparison (selected parameters):

| growth | MAE | RMSE | MAPE_% | R2 |
|---|---|---|---|---|
| linear | 177.818 | 238.098 | 4.856 | 0.5462 |
| logistic | 183.590 | 245.468 | 4.979 | 0.5176 |

**Selected model:** growth = linear, changepoint_prior_scale = 0.001, seasonality_prior_scale = 0.1, holidays_prior_scale = 1.0, seasonality_mode = multiplicative

Holiday ablation:

| model | MAE | RMSE | MAPE_% | RMSE_change_vs_without_% |
|---|---|---|---|---|
| with holidays | 177.818 | 238.098 | 4.856 | -6.598 |
| without holidays | 188.852 | 254.917 | 5.110 | 0 |

- Adding holiday effects changed rolling-origin CV RMSE by -6.60 % (improvement).

## 5. Test-set performance (final model, evaluated once)
| n | MAE | MSE | RMSE | MAPE_% | sMAPE_% | R2 | coverage_% | interval_width |
|---|---|---|---|---|---|---|---|---|
| 608 | 255.327 | 95,121.8 | 308.418 | 5.742 | 5.934 | 0.2712 | 72.368 | 667.901 |

- MAPE points excluded (|y| near zero): 0

## 6. Performance by forecast horizon (test set)
| horizon | n | MAE | RMSE | MAPE_% | R2 | coverage_% |
|---|---|---|---|---|---|---|
| 7D | 7 | 141.393 | 153.652 | 3.275 | -1.608 | 100.000 |
| 14D | 14 | 174.171 | 185.169 | 4.003 | -2.943 | 100.000 |
| 30D | 30 | 202.198 | 227.447 | 4.593 | -1.526 | 83.333 |
| 90D | 88 | 168.818 | 205.317 | 4.248 | 0.5786 | 90.909 |
| 180D | 176 | 154.426 | 184.349 | 3.858 | 0.4524 | 95.455 |
| 365D | 356 | 214.154 | 266.868 | 4.936 | 0.4212 | 80.056 |
| full test | 608 | 255.327 | 308.418 | 5.742 | 0.2712 | 72.368 |

## 7. Rolling-origin cross-validation (train + validation)
6 forecast origins, horizon 90 days 00:00:00.

_Hyperparameters were also selected by rolling-origin CV on these data, so these CV errors are not independent of model selection; the test set (Section 5) is the independent estimate._

| cutoff | n | MAE | RMSE | MAPE_% | coverage_% |
|---|---|---|---|---|---|
| 2017-10-24 12:00 | 88 | 54.163 | 69.933 | 1.725 | 98.864 |
| 2018-09-22 19:12 | 89 | 106.885 | 137.388 | 2.987 | 85.393 |
| 2019-08-22 02:24 | 89 | 338.975 | 401.708 | 10.650 | 32.584 |
| 2020-07-20 09:36 | 57 | 112.826 | 156.407 | 3.177 | 84.211 |
| 2021-06-18 16:48 | 87 | 263.052 | 321.346 | 6.301 | 58.621 |
| 2022-05-18 | 87 | 208.166 | 282.525 | 4.677 | 79.310 |

- Mean over folds: RMSE 228.218 (std 126.635), MAPE 4.920 %, coverage 73.164 %.

## 8. Model interpretation
- **Trend:** g(t) moved from 2,610.0 to 4,010.0 between 2013-01-01 and 2022-08-17 (+53.64 %, 145.471 per year on average).
- **Seasonality:** largest component is `yearly` (peak-to-trough 13.40 % of the trend level).

| component | period_days | fourier_order | mode | peak_to_trough | peak_to_trough_%_of_trend |
|---|---|---|---|---|---|
| yearly | 365.250 | 10 | multiplicative | 443.711 | 13.399 |
| weekly | 7.000 | 3 | multiplicative | 132.234 | 3.993 |

- **Changepoints:** 0 of 25 candidates are significant (|δ| ≥ 0.01).

- **Holiday effects (largest 10, final model):**

| holiday | scope | days_in_history | mean_effect | mean_effect_%_of_trend |
|---|---|---|---|---|
| holi | national | 10 | -360.528 | -10.939 |
| covid_lockdown_2020 | event | 66 | -383.137 | -10.430 |
| diwali_deepavali | national | 27 | -278.852 | -8.412 |
| dussehra | national | 9 | -240.808 | -7.282 |
| independence_day | national | 10 | -213.606 | -6.365 |
| republic_day | national | 10 | -183.052 | -5.588 |
| mahatma_gandhi_s_jayanti | national | 9 | -137.636 | -4.167 |
| good_friday | national | 10 | -95.777 | -2.898 |
| ram_navami | national | 8 | -89.496 | -2.784 |
| buddha_purnima | national | 10 | -86.308 | -2.600 |

## 9. Uncertainty calibration
- Test coverage of the 95 % interval: **72.37 %**, below the nominal level — the intervals are too narrow (rule: ±5 points).
- Mean interval width: 667.901 (15.5 % of mean test demand).

## 10. Operational forecast
- Model refitted on all data; forecast 2024-04-29 00:00:00 → 2024-07-27 00:00:00 saved to `future_forecast.csv`.

## Figures and tables
See `figure_index.md` and `table_index.md` in this folder for numbers, files and captions.
