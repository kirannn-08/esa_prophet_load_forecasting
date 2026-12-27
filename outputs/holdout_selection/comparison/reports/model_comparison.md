# Model comparison

Series: Maharashtra, Uttar Pradesh, All India. Values are read from each run's own tables in `outputs/<series>/tables/`.

MAE and RMSE are in demand units and scale with series size; compare series on MAPE, sMAPE, R² and interval coverage (read together with interval width).

| series | selection | test_start | test_end | n | MAE | RMSE | MAPE_% | sMAPE_% | R2 | coverage_% | interval_width_%_of_mean | negative_lower_bound_% | best_seasonality_mode | best_changepoint_prior_scale | best_growth | cv_mean_MAPE_pct |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Maharashtra | holdout | 2022-08-18 | 2024-04-28 | 613 | 50.200 | 57.396 | 8.940 | 9.420 | -0.3487 | 66.232 | 22.844 | 0 | additive | 0.001 | logistic | 8.005 |
| Uttar Pradesh | holdout | 2022-08-18 | 2024-04-28 | 598 | 74.219 | 83.872 | 20.968 | 18.404 | -0.04201 | 92.642 | 184.235 | 35.619 | multiplicative | 0.5 | linear | 10.983 |
| All India | holdout | 2022-08-18 | 2024-04-28 | 608 | 263.032 | 322.087 | 5.895 | 6.099 | 0.2052 | 68.421 | 14.914 | 0 | additive | 0.001 | logistic | 4.920 |
