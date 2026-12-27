# Results summary — Maharashtra

_Generated automatically on 2026-11-03 20:26 by `main.py`. Every value below was computed in this run._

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
Strategy `oat`, selection metric **RMSE** (lower is better), scored by rolling-origin CV on train+validation: 5 origins (2017-10-24 … 2021-08-17), horizon 365 days, event-window days not scored. The test set was not used.

| experiment | changepoint_prior_scale | seasonality_prior_scale | holidays_prior_scale | seasonality_mode | MAE | RMSE | MAPE_% | R2 | significant_changepoints | fit_seconds |
|---|---|---|---|---|---|---|---|---|---|---|
| changepoint_prior_scale | 0.001 | 10.000 | 10.000 | additive | 33.713 | 43.385 | 7.502 | 0.4025 | 0 | 1.700 |
| changepoint_prior_scale | 0.01 | 10.000 | 10.000 | additive | 37.772 | 47.194 | 8.387 | 0.293 | 8 | 1.900 |
| changepoint_prior_scale | 0.05 | 10.000 | 10.000 | additive | 61.537 | 74.758 | 13.728 | -0.7741 | 12 | 2.600 |
| changepoint_prior_scale | 0.1 | 10.000 | 10.000 | additive | 64.075 | 78.405 | 14.282 | -0.9514 | 19 | 3.500 |
| changepoint_prior_scale | 0.5 | 10.000 | 10.000 | additive | 73.119 | 88.979 | 16.297 | -1.513 | 24 | 5.100 |
| seasonality_prior_scale | 0.05 | 0.01 | 10.000 | additive | 62.863 | 76.321 | 14.028 | -0.849 | 12 | 2.600 |
| seasonality_prior_scale | 0.05 | 0.1 | 10.000 | additive | 62.079 | 75.382 | 13.852 | -0.8038 | 12 | 2.800 |
| seasonality_prior_scale | 0.05 | 1.000 | 10.000 | additive | 62.033 | 75.275 | 13.840 | -0.7987 | 13 | 2.600 |
| seasonality_prior_scale | 0.05 | 10.000 | 10.000 | additive | 61.537 | 74.758 | 13.728 | -0.7741 | 12 | 2.600 |
| holidays_prior_scale | 0.05 | 10.000 | 0.01 | additive | 68.451 | 82.944 | 15.215 | -1.184 | 12 | 2.500 |
| holidays_prior_scale | 0.05 | 10.000 | 0.1 | additive | 63.808 | 77.248 | 14.218 | -0.8942 | 12 | 2.300 |
| holidays_prior_scale | 0.05 | 10.000 | 1.000 | additive | 62.043 | 75.234 | 13.842 | -0.7967 | 12 | 2.600 |
| holidays_prior_scale | 0.05 | 10.000 | 10.000 | additive | 61.537 | 74.758 | 13.728 | -0.7741 | 12 | 2.600 |
| seasonality_mode | 0.05 | 10.000 | 10.000 | additive | 61.537 | 74.758 | 13.728 | -0.7741 | 12 | 2.600 |
| seasonality_mode | 0.05 | 10.000 | 10.000 | multiplicative | 60.021 | 72.811 | 13.381 | -0.6828 | 12 | 2.500 |
| combined_best | 0.001 | 10.000 | 10.000 | multiplicative | 34.081 | 43.708 | 7.610 | 0.3936 | 0 | 1.600 |

Growth comparison (selected parameters):

| growth | MAE | RMSE | MAPE_% | R2 |
|---|---|---|---|---|
| linear | 33.713 | 43.385 | 7.502 | 0.4025 |
| logistic | 36.484 | 45.974 | 8.021 | 0.3291 |

**Selected model:** growth = linear, changepoint_prior_scale = 0.001, seasonality_prior_scale = 10.0, holidays_prior_scale = 10.0, seasonality_mode = additive

Holiday ablation:

| model | MAE | RMSE | MAPE_% | RMSE_change_vs_without_% |
|---|---|---|---|---|
| with holidays | 33.713 | 43.385 | 7.502 | -2.925 |
| without holidays | 34.803 | 44.693 | 7.767 | 0 |

- Adding holiday effects changed rolling-origin CV RMSE by -2.92 % (improvement).

## 5. Test-set performance (final model, evaluated once)
| n | MAE | MSE | RMSE | MAPE_% | sMAPE_% | R2 | coverage_% | interval_width |
|---|---|---|---|---|---|---|---|---|
| 613 | 44.997 | 2,684.6 | 51.814 | 8.050 | 8.411 | -0.09915 | 80.914 | 131.037 |

- MAPE points excluded (|y| near zero): 0

## 6. Performance by forecast horizon (test set)
| horizon | n | MAE | RMSE | MAPE_% | R2 | coverage_% |
|---|---|---|---|---|---|---|
| 7D | 7 | 12.557 | 15.513 | 2.724 | -0.2098 | 100.000 |
| 14D | 14 | 26.835 | 31.759 | 5.380 | -0.4712 | 100.000 |
| 30D | 30 | 22.524 | 27.067 | 4.692 | -0.1228 | 100.000 |
| 90D | 87 | 26.945 | 32.461 | 5.816 | -0.3505 | 97.701 |
| 180D | 175 | 37.349 | 41.958 | 7.291 | -0.02264 | 95.429 |
| 365D | 358 | 38.603 | 46.435 | 7.148 | 0.0433 | 90.503 |
| full test | 613 | 44.997 | 51.814 | 8.050 | -0.09915 | 80.914 |

## 7. Rolling-origin cross-validation (train + validation)
6 forecast origins, horizon 90 days 00:00:00.

_Hyperparameters were also selected by rolling-origin CV on these data, so these CV errors are not independent of model selection; the test set (Section 5) is the independent estimate._

| cutoff | n | MAE | RMSE | MAPE_% | coverage_% |
|---|---|---|---|---|---|
| 2017-10-24 12:00 | 88 | 13.793 | 16.792 | 3.345 | 98.864 |
| 2018-09-22 19:12 | 89 | 31.459 | 36.876 | 6.666 | 71.910 |
| 2019-08-22 02:24 | 89 | 63.045 | 70.984 | 16.521 | 33.708 |
| 2020-07-20 09:36 | 57 | 50.049 | 55.117 | 13.493 | 63.158 |
| 2021-06-18 16:48 | 85 | 27.115 | 38.471 | 5.757 | 84.706 |
| 2022-05-18 | 87 | 36.412 | 44.225 | 7.062 | 85.057 |

- Mean over folds: RMSE 43.744 (std 18.292), MAPE 8.807 %, coverage 72.900 %.

## 8. Model interpretation
- **Trend:** g(t) moved from 347.366 to 496.169 between 2013-01-01 and 2022-08-17 (+42.84 %, 15.462 per year on average).
- **Seasonality:** largest component is `yearly` (peak-to-trough 23.55 % of the trend level).

| component | period_days | fourier_order | mode | peak_to_trough | peak_to_trough_%_of_trend |
|---|---|---|---|---|---|
| yearly | 365.250 | 10 | additive | 99.205 | 23.549 |
| weekly | 7.000 | 3 | additive | 19.330 | 4.588 |

- **Changepoints:** 0 of 25 candidates are significant (|δ| ≥ 0.01).

- **Holiday effects (largest 10, final model):**

| holiday | scope | days_in_history | mean_effect | mean_effect_%_of_trend |
|---|---|---|---|---|
| covid_lockdown_2020 | event | 66 | -68.880 | -14.993 |
| diwali_bali_pratipada | regional | 27 | -36.586 | -8.756 |
| holi | national | 10 | -35.852 | -8.641 |
| republic_day | national | 10 | -31.679 | -7.674 |
| independence_day | national | 10 | -32.217 | -7.645 |
| dussehra | national | 9 | -27.635 | -6.628 |
| ganesh_chaturthi | regional | 9 | -27.397 | -6.597 |
| maharashtra_day | regional | 10 | -23.101 | -5.542 |
| diwali_deepavali | national | 27 | -21.906 | -5.243 |
| janmashtami_vaishnava | national | 8 | 19.193 | 4.631 |

## 9. Uncertainty calibration
- Test coverage of the 95 % interval: **80.91 %**, below the nominal level — the intervals are too narrow (rule: ±5 points).
- Mean interval width: 131.037 (24.0 % of mean test demand).

## 10. Operational forecast
- Model refitted on all data; forecast 2024-04-29 00:00:00 → 2024-07-27 00:00:00 saved to `future_forecast.csv`.

## Figures and tables
See `figure_index.md` and `table_index.md` in this folder for numbers, files and captions.
