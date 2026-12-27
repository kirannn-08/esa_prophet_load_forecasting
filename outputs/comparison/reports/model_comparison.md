# Model comparison

Series: Maharashtra, Uttar Pradesh, All India. Values are read from each run's own tables in `outputs/<series>/tables/`.

MAE and RMSE are in demand units and scale with series size; compare series on MAPE, sMAPE, R² and interval coverage (read together with interval width).

| series | selection | test_start | test_end | n | MAE | RMSE | MAPE_% | sMAPE_% | R2 | coverage_% | interval_width_%_of_mean | negative_lower_bound_% | best_seasonality_mode | best_changepoint_prior_scale | best_growth | cv_mean_MAPE_pct |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Maharashtra | cv | 2022-08-18 | 2024-04-28 | 613 | 44.997 | 51.814 | 8.050 | 8.411 | -0.09915 | 80.914 | 24.005 | 0 | additive | 0.001 | linear | 8.807 |
| Uttar Pradesh | cv | 2022-08-18 | 2024-04-28 | 598 | 34.234 | 42.550 | 9.069 | 8.809 | 0.7318 | 83.278 | 30.872 | 0 | multiplicative | 0.001 | linear | 9.141 |
| All India | cv | 2022-08-18 | 2024-04-28 | 608 | 255.327 | 308.418 | 5.742 | 5.934 | 0.2712 | 72.368 | 15.509 | 0 | multiplicative | 0.001 | linear | 4.920 |
