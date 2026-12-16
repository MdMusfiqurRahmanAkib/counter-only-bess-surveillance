#!/usr/bin/env bash
# Runs the complete pipeline. Outputs are written to ./outputs (override with BESS_OUT).
# BESS_DATA selects the input file; BESS_INJECTION_RUNS sets the number of injection runs (default 30).
set -euo pipefail
cd "$(dirname "$0")/src"
export PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}"
python stage1_integrity_features.py
python stage2_field_detection.py
python stage3_forecasting.py
python stage3_forecast_evaluation.py
python stage4_fault_injection.py
python stage4_benchmark_evaluation.py
for part in cp deg shap abl; do python stage5_regimes_trends.py "$part"; done
python stage5_trend_power.py
python stage6_risk_and_replay.py
python stage7_tables.py
python stage7_figures.py
python figure_framework.py
python figure_composite.py
python figure_site_map.py
echo "done: results in ${BESS_OUT:-../outputs}"
