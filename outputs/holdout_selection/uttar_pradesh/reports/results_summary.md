# Results summary — Uttar Pradesh

_Generated automatically on 2026-11-03 20:29 by `main.py`. Every value below was computed in this run._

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
Strategy `oat`, selection metric **RMSE** (lower is better), scored by single holdout: fitted on train, scored on validation. The test set was not used.

| experiment | changepoint_prior_scale | seasonality_prior_scale | holidays_prior_scale | seasonality_mode | MAE | RMSE | MAPE_% | R2 | significant_changepoints | fit_seconds |
|---|---|---|---|---|---|---|---|---|---|---|
| changepoint_prior_scale | 0.001 | 10.000 | 10.000 | additive | 39.590 | 47.531 | 11.006 | 0.6124 | 0 | 0.3 |
| changepoint_prior_scale | 0.01 | 10.000 | 10.000 | additive | 40.908 | 54.177 | 10.285 | 0.4965 | 7 | 0.4 |
| changepoint_prior_scale | 0.05 | 10.000 | 10.000 | additive | 41.170 | 49.887 | 12.459 | 0.5731 | 11 | 0.5 |
| changepoint_prior_scale | 0.1 | 10.000 | 10.000 | additive | 52.295 | 61.930 | 16.091 | 0.3421 | 16 | 0.8 |
| changepoint_prior_scale | 0.5 | 10.000 | 10.000 | additive | 32.030 | 41.501 | 8.686 | 0.7045 | 23 | 1.300 |
| seasonality_prior_scale | 0.05 | 0.01 | 10.000 | additive | 42.330 | 51.203 | 12.870 | 0.5503 | 13 | 0.5 |
| seasonality_prior_scale | 0.05 | 0.1 | 10.000 | additive | 40.313 | 48.843 | 12.130 | 0.5907 | 11 | 0.5 |
| seasonality_prior_scale | 0.05 | 1.000 | 10.000 | additive | 41.775 | 50.586 | 12.681 | 0.561 | 12 | 0.6 |
| seasonality_prior_scale | 0.05 | 10.000 | 10.000 | additive | 41.170 | 49.887 | 12.459 | 0.5731 | 11 | 0.5 |
| holidays_prior_scale | 0.05 | 10.000 | 0.01 | additive | 41.115 | 50.353 | 12.512 | 0.565 | 10 | 0.4 |
| holidays_prior_scale | 0.05 | 10.000 | 0.1 | additive | 42.530 | 51.575 | 12.966 | 0.5437 | 11 | 0.6 |
| holidays_prior_scale | 0.05 | 10.000 | 1.000 | additive | 42.688 | 51.610 | 13.004 | 0.5431 | 10 | 0.5 |
| holidays_prior_scale | 0.05 | 10.000 | 10.000 | additive | 41.170 | 49.887 | 12.459 | 0.5731 | 11 | 0.5 |
| seasonality_mode | 0.05 | 10.000 | 10.000 | additive | 41.170 | 49.887 | 12.459 | 0.5731 | 11 | 0.5 |
| seasonality_mode | 0.05 | 10.000 | 10.000 | multiplicative | 40.600 | 49.655 | 12.233 | 0.577 | 10 | 0.5 |
| combined_best | 0.5 | 0.1 | 10.000 | multiplicative | 30.766 | 39.277 | 8.651 | 0.7353 | 23 | 1.400 |

Growth comparison (selected parameters):

| growth | MAE | RMSE | MAPE_% | R2 |
|---|---|---|---|---|
| linear | 30.766 | 39.277 | 8.651 | 0.7353 |
| logistic | 53.357 | 62.498 | 15.929 | 0.3299 |

**Selected model:** growth = linear, changepoint_prior_scale = 0.5, seasonality_prior_scale = 0.1, holidays_prior_scale = 10.0, seasonality_mode = multiplicative

Holiday ablation:

| model | MAE | RMSE | MAPE_% | RMSE_change_vs_without_% |
|---|---|---|---|---|
| with holidays | 30.766 | 39.277 | 8.651 | -4.683 |
| without holidays | 32.857 | 41.207 | 9.122 | 0 |

- Adding holiday effects changed validation RMSE by -4.68 % (improvement).

## 5. Test-set performance (final model, evaluated once)
| n | MAE | MSE | RMSE | MAPE_% | sMAPE_% | R2 | coverage_% | interval_width |
|---|---|---|---|---|---|---|---|---|
| 598 | 74.219 | 7,034.5 | 83.872 | 20.968 | 18.404 | -0.04201 | 92.642 | 709.098 |

- MAPE points excluded (|y| near zero): 0

## 6. Performance by forecast horizon (test set)
| horizon | n | MAE | RMSE | MAPE_% | R2 | coverage_% |
|---|---|---|---|---|---|---|
| 7D | 6 | 14.389 | 17.312 | 2.914 | -0.03755 | 100.000 |
| 14D | 13 | 13.714 | 16.534 | 2.750 | -0.2387 | 100.000 |
| 30D | 27 | 25.428 | 31.155 | 5.076 | -0.2877 | 77.778 |
| 90D | 87 | 57.570 | 68.555 | 17.095 | 0.3738 | 49.425 |
| 180D | 175 | 51.228 | 59.416 | 15.650 | 0.2876 | 74.857 |
| 365D | 349 | 63.964 | 74.707 | 17.784 | 0.2706 | 87.393 |
| full test | 598 | 74.219 | 83.872 | 20.968 | -0.04201 | 92.642 |

## 7. Rolling-origin cross-validation (train + validation)
6 forecast origins, horizon 90 days 00:00:00.

| cutoff | n | MAE | RMSE | MAPE_% | coverage_% |
|---|---|---|---|---|---|
| 2017-10-24 12:00 | 88 | 33.066 | 34.076 | 11.812 | 31.818 |
| 2018-09-22 19:12 | 88 | 11.589 | 15.584 | 3.880 | 95.455 |
| 2019-08-22 02:24 | 88 | 59.812 | 67.083 | 19.874 | 19.318 |
| 2020-07-20 09:36 | 53 | 24.715 | 31.146 | 6.043 | 71.698 |
| 2021-06-18 16:48 | 76 | 77.906 | 86.123 | 17.593 | 17.105 |
| 2022-05-18 | 80 | 30.806 | 38.641 | 6.696 | 72.500 |

- Mean over folds: RMSE 45.442 (std 26.056), MAPE 10.983 %, coverage 51.316 %.

## 8. Model interpretation
- **Trend:** g(t) moved from 234.539 to 417.602 between 2013-01-01 and 2022-08-17 (+78.05 %, 19.022 per year on average).
- **Seasonality:** largest component is `yearly` (peak-to-trough 44.36 % of the trend level).

| component | period_days | fourier_order | mode | peak_to_trough | peak_to_trough_%_of_trend |
|---|---|---|---|---|---|
| yearly | 365.250 | 10 | multiplicative | 133.600 | 44.358 |
| weekly | 7.000 | 3 | multiplicative | 6.032 | 2.003 |

- **Changepoints:** 25 of 25 candidates are significant (|δ| ≥ 0.01).

| changepoint | delta_scaled | rate_change_per_year | slope_after_per_year |
|---|---|---|---|
| 2014-07-21 | 5.634 | 317.216 | 180.532 |
| 2016-07-14 | 5.280 | 297.278 | 214.221 |
| 2017-11-25 | -4.671 | -262.977 | -99.274 |
| 2013-07-22 | 4.659 | 262.293 | 182.682 |
| 2020-03-13 | 4.461 | 251.171 | 157.169 |

- **Holiday effects (largest 10, final model):**

| holiday | scope | days_in_history | mean_effect | mean_effect_%_of_trend |
|---|---|---|---|---|
| covid_lockdown_2020 | event | 63 | -47.667 | -15.090 |
| id_ul_fitr | national | 10 | 19.966 | 6.865 |
| good_friday | national | 10 | -18.322 | -6.146 |
| maha_shivaratri | national | 4 | -20.748 | -6.097 |
| raksha_bandhan | regional | 10 | -15.965 | -5.285 |
| diwali_deepavali | national | 27 | 14.879 | 4.784 |
| mahatma_gandhi_s_jayanti | national | 9 | -10.627 | -3.510 |
| buddha_purnima | national | 10 | -9.790 | -3.311 |
| janmashtami_vaishnava | national | 8 | -8.110 | -2.802 |
| bhai_duj | regional | 9 | -7.151 | -2.294 |

## 9. Uncertainty calibration
- Test coverage of the 95 % interval: **92.64 %**, close to the nominal level (rule: ±5 points).
- Mean interval width: 709.098 (184.2 % of mean test demand).
- **Caution:** the lower bound is below zero on 35.6 % of test days, which is physically impossible for demand. Coverage here is reached partly through implausibly wide intervals, so it does not by itself show good calibration (judge coverage together with width).

## 10. Operational forecast
- Model refitted on all data; forecast 2024-04-29 00:00:00 → 2024-07-27 00:00:00 saved to `future_forecast.csv`.

## Figures and tables
See `figure_index.md` and `table_index.md` in this folder for numbers, files and captions.
