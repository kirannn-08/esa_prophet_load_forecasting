"""
Source package of the ESA term-paper project
"Electricity Load Forecasting Using Facebook Prophet".

Modules map one-to-one onto the pipeline stages run by main.py:
    data_loader      Stage 1  download, inspection, loading
    preprocessing    Stage 2  cleaning, regular grid, outliers, missing values
    eda              Stage 3  exploratory data analysis
    holidays_india   Stage 4  Indian holiday / event calendar
    splitting        Stage 5  chronological train / validation / test split
    tuning, model    Stage 6  hyperparameter experiments, Prophet model
    model            Stage 7  final fit and forecasts
    evaluation       Stage 8  metrics, horizons, rolling-origin CV
    visualization    Stage 9  result figures
    report           Stage 10 auto-generated results summary
    workflow_diagram          methodology block diagram
    utils                     logging, saving, formatting helpers
"""
