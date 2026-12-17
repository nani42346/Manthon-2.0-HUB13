# Sponsor Report: Agricultural Crop Stress & Yield Risk

## Release Decision: RELEASE ONLY AS A SUPERVISED PILOT
Use the 15% queue to guide human field checks. Automated actions and treatment claims are not allowed.

## Executive Summary
- **Delivered raw records:** 500,000
- **Eligible observations:** 479,216
- **Outside decision view:** 20,784
- **Selected for field review (15% cap):** 71,882

## Model Selection & Unseen Plot Results
- **Models compared:** All 6 ML & DL models (Logistic+Ridge, Random Forest, XGBoost, ANN, RNN/LSTM, Hybrid ANN+CNN).
- **Chosen model:** Logistic + Ridge (ML)
- **Precision (15% cap):** 41.3% (vs 38.6% driest-soil rule, 23.3% random).
- **Recall (15% cap):** 27.1%.
- **Yield-Loss RMSE:** 5.58 percentage points.

## Limitations
1. All data, 8x8 patches, and outcomes are simulated.
2. Canopy patches are tiny 8x8 synthetic arrays, not real photographs.
3. No fixed accuracy is guaranteed; unvisited plots can still experience stress.
4. Historical simulated associations do not establish any treatment benefit or validated crop diagnosis.