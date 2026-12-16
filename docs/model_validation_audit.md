# AgentWeather validation audit

The comparison uses November 20 training outputs in AgentWeather_Model_Audit.zip. Each method has 24 unique leads for each of six metrics. All 720 embedded baseline RMSE values match baseline_regression_by_horizon.csv exactly. The tuned Ridge run is 20261120T132247043738. Later snapshots are excluded from this ranking. Aggregate scores alone cannot establish identical source timestamps or rule out leakage.

Mean scores give equal weight to each lead. Mean R² averages separate R² scores. The October held-out test remains separate. The best mean RMSE choices agree with the six selections in the technical report.

## Mean validation scores across 24 leads

Sorted by RMSE within each metric.

|Metric|Method|RMSE|MAE|R²|
|---|---|---:|---:|---:|
|humidity_pct|LSTM|4.60691|3.48318|0.81332|
|humidity_pct|Previous day|4.72457|3.38449|0.80478|
|humidity_pct|SARIMAX|4.90066|3.61919|0.78452|
|humidity_pct|Tuned Ridge|5.67784|4.48072|0.71406|
|humidity_pct|Random Forest|5.79299|4.37641|0.70314|
|humidity_pct|Ridge|6.46646|5.26387|0.62118|
|precipitation_mm|LSTM|0.03211|0.01158|0.01989|
|precipitation_mm|SARIMAX|0.03219|0.01054|0.01427|
|precipitation_mm|Tuned Ridge|0.03220|0.01436|0.01419|
|precipitation_mm|Random Forest|0.03231|0.01085|0.00658|
|precipitation_mm|Ridge|0.03412|0.01688|-0.10791|
|precipitation_mm|Previous day|0.04216|0.00917|-0.68978|
|temperature_c|SARIMAX|0.84154|0.57121|0.84446|
|temperature_c|Previous day|0.90807|0.61009|0.82150|
|temperature_c|LSTM|1.08333|0.83185|0.74534|
|temperature_c|Tuned Ridge|1.19520|0.92117|0.68632|
|temperature_c|Ridge|1.28877|1.03000|0.63563|
|temperature_c|Random Forest|1.40718|1.10670|0.57048|
|us_aqi|Random Forest|5.26711|3.57122|0.70276|
|us_aqi|Tuned Ridge|5.28086|3.67743|0.68924|
|us_aqi|LSTM|5.88501|3.59814|0.62710|
|us_aqi|Ridge|6.13019|4.40679|0.55198|
|us_aqi|SARIMAX|6.79802|4.22068|0.50563|
|us_aqi|Previous day|8.75634|5.73649|0.22986|
|uv_index|Random Forest|0.57456|0.25242|0.94211|
|uv_index|LSTM|0.59379|0.30863|0.93811|
|uv_index|SARIMAX|0.65621|0.30378|0.92430|
|uv_index|Previous day|0.68157|0.27721|0.91927|
|uv_index|Tuned Ridge|0.74868|0.39931|0.89875|
|uv_index|Ridge|0.87670|0.63073|0.85626|
|wind_speed_ms|LSTM|0.95174|0.74615|0.65644|
|wind_speed_ms|Tuned Ridge|0.97187|0.76916|0.63996|
|wind_speed_ms|Random Forest|0.98978|0.78989|0.62740|
|wind_speed_ms|SARIMAX|1.06413|0.84822|0.56611|
|wind_speed_ms|Ridge|1.09076|0.89176|0.53510|
|wind_speed_ms|Previous day|1.24197|0.97880|0.43460|

## Validation at exactly 24 hours

Sorted by RMSE within each metric.

|Metric|Method|RMSE|MAE|R²|
|---|---|---:|---:|---:|
|humidity_pct|Previous day|4.70335|3.36458|0.80618|
|humidity_pct|LSTM|4.74335|3.57108|0.80287|
|humidity_pct|SARIMAX|5.21168|3.87214|0.76203|
|humidity_pct|Random Forest|5.62634|4.29788|0.72265|
|humidity_pct|Tuned Ridge|5.68901|4.55607|0.71644|
|humidity_pct|Ridge|7.88301|6.61021|0.45555|
|precipitation_mm|Random Forest|0.03183|0.00936|0.03699|
|precipitation_mm|LSTM|0.03222|0.01149|0.01343|
|precipitation_mm|Tuned Ridge|0.03224|0.01400|0.01229|
|precipitation_mm|SARIMAX|0.03242|0.01066|0.00115|
|precipitation_mm|Ridge|0.03345|0.01622|-0.06349|
|precipitation_mm|Previous day|0.04216|0.00917|-0.68978|
|temperature_c|Previous day|0.89572|0.60118|0.82666|
|temperature_c|SARIMAX|0.90670|0.60678|0.82239|
|temperature_c|Tuned Ridge|0.91150|0.64567|0.82050|
|temperature_c|LSTM|1.04542|0.79599|0.76388|
|temperature_c|Ridge|1.16190|0.91321|0.70833|
|temperature_c|Random Forest|1.40233|1.08512|0.57513|
|us_aqi|Random Forest|7.85908|6.07082|0.40283|
|us_aqi|LSTM|8.10109|5.74050|0.36549|
|us_aqi|Tuned Ridge|8.62968|6.96715|0.27999|
|us_aqi|Previous day|8.76622|5.74653|0.25702|
|us_aqi|SARIMAX|9.31077|6.44590|0.16185|
|us_aqi|Ridge|11.51414|9.43157|-0.28178|
|uv_index|Random Forest|0.60834|0.26591|0.93558|
|uv_index|LSTM|0.61443|0.29838|0.93429|
|uv_index|Tuned Ridge|0.63034|0.27684|0.93084|
|uv_index|Ridge|0.63669|0.32525|0.92944|
|uv_index|SARIMAX|0.67513|0.30341|0.92066|
|uv_index|Previous day|0.68049|0.27594|0.91940|
|wind_speed_ms|Tuned Ridge|1.14024|0.90689|0.52302|
|wind_speed_ms|LSTM|1.16483|0.91900|0.50222|
|wind_speed_ms|SARIMAX|1.20248|0.96867|0.46953|
|wind_speed_ms|Random Forest|1.21575|0.98205|0.45776|
|wind_speed_ms|Previous day|1.23775|0.97633|0.43796|
|wind_speed_ms|Ridge|1.34414|1.10252|0.33719|

## Other outputs

Random Forest achieved a mean rain probability Brier score of 0.04586 versus 0.07361 for the previous day. Ridge wind direction achieved angular MAE of 10.26° versus 11.95°. The archive provides aggregate comparisons for these outputs.

## Registry and candidate review

Version 1 matched 576 of 576 archived forecast values within tolerance across three prediction times, 24 leads and eight outputs. This checks reproducibility only.

Applying the review rule to snapshot_comparison_20261204T120437855833 gives the results below. The December 3 summary repeats the same scores for these two metrics. Treat these as one comparison. The rule requires a 5% RMSE reduction against both comparators and no MAE increase against the current model.

|Metric|Current RMSE|Ridge RMSE|Previous day RMSE|Current MAE|Ridge MAE|Decision|
|---|---:|---:|---:|---:|---:|---|
|AQI|7.7841|7.4973|19.1435|6.2918|5.9746|Keep current, 3.68% improvement|
|Wind speed|1.5131|1.3449|1.9408|1.2537|1.0642|Review candidate, 11.12% improvement|

Before any replacement, verify the exact candidate identity, training cutoff and independent evaluation period. The archive does not prove registry replacement or a completed independent promotion run. No model changes were made.
