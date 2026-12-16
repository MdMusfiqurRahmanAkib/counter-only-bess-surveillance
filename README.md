# Counter-only health surveillance of residential battery storage

Analysis code for the manuscript

> M. M. R. Akib, P. Paul, R. Akter and R. S. Goopta, "Explainable counter-only health surveillance of
> residential battery storage under load-shedding: a Bangladesh field study", submitted to *IET Renewable
> Power Generation*.

The framework works on the only signals that many residential storage installations export: the daily
charge and discharge energy counters of a vendor portal and their cumulative registers. It comprises

1. an **integrity operator** that reconciles daily and cumulative registers, detects commissioning and masks
   constant-value plateau segments (runs of at least five identical non-zero daily values);
2. a **causal feature map** of 157 features in seven families (`docs/FEATURES.md`);
3. **label-free detectors** (Hampel filter, Tukey fence, isolation forest, local outlier factor) and the
   **cross-family consensus** rule (Hampel or Tukey) and (isolation forest or LOF);
4. **cross-unit forecasting** of next-day charge and discharge (unit-specific, pooled and zero-shot
   leave-one-unit-out regimes) with a persistence-first cold-start rule;
5. **change-point and trend inference** with a block-bootstrap power analysis;
6. an **additive operational risk index** with exact component attribution;
7. a **fault-injection benchmark** with four counter-level archetypes that supplies ground truth for
   recall, detection delay, false-alarm rate and ranking quality.

All components are causal: every quantity for day *t* uses observations up to and including *t*, and every
model is fitted on data that precede the block it is applied to.

## Repository layout

```
src/
  settings.py                       paths, seeds and fixed settings
  common.py                         integrity operator, features, detectors, models, risk index
  stage1_integrity_features.py      audit, commissioning, plateau mask, feature tables
  stage2_field_detection.py         field detection, pooled throughput forecasts, risk index, detector agreement
  stage3_forecasting.py             rolling-origin forecasting (regimes A, B, C and baselines)
  stage3_forecast_evaluation.py     accuracy, Diebold-Mariano tests, Holm adjustment, cold-start comparisons
  stage4_fault_injection.py         Monte Carlo fault injection (day-level outputs per run)
  stage4_benchmark_evaluation.py    recall, delay, FAR, AUC, matched operating points, cluster bootstrap
  stage5_regimes_trends.py          PELT change points, trend tests, TreeSHAP, feature-family ablation
  stage5_trend_power.py             block-bootstrap power of the trend test and its sensitivity
  stage6_risk_and_replay.py         weight and band stability of the risk index, chronological replay
  stage7_tables.py, stage7_figures.py, figure_*.py   tables and figures of the paper
data/
  synthetic_counters.csv            synthetic dataset with the structure of the field export (see data/README.md)
  bangladesh_adm3.geojson           geoBoundaries ADM3 boundaries for the site map (CC BY 4.0)
docs/FEATURES.md                    definition of every feature
tools/                              synthetic-data generator and feature-dictionary script
results/tables/                     result tables of the paper, computed from the field record
counter_bess_surveillance.ipynb     notebook that runs the stages in order
run_all.sh                          the same sequence from the command line
```

## Installation and use

Python 3.10 or later is required. The results in the paper were produced with Python 3.13, scikit-learn 1.9,
LightGBM 4.7, XGBoost 3.4, SHAP 0.54, ruptures 1.1, pymannkendall 1.4, pandas 3.0 and NumPy 2.5.

```bash
pip install -r requirements.txt
bash run_all.sh
```

Outputs are written to `outputs/` (tables as CSV, LaTeX table bodies, 600 dpi figures). Environment variables:

| Variable | Meaning | Default |
|---|---|---|
| `BESS_DATA` | input file (CSV or XLSX with the columns listed in `data/README.md`) | field file if present, otherwise the synthetic file |
| `BESS_OUT` | output folder | `outputs/` |
| `BESS_INJECTION_RUNS` | number of Monte Carlo injection runs | 30 |

The complete run with 30 injection runs takes about 1.5 hours on a two-core machine; each injection run
takes 1 to 2 minutes. For a quick check, set `BESS_INJECTION_RUNS=2`.

## Data

The field record (three storage units, 1 May 2024 to 31 August 2026) belongs to the owner of a residential
installation and cannot be redistributed for privacy reasons; it is available from the corresponding author
on reasonable request with the owner's permission. The repository contains a synthetic dataset with the same
columns and calendar span so that every stage can be executed. Its values are drawn from simple parametric
processes and do not reproduce the field data, so results obtained from it differ from those of the paper. The
tables in `results/tables/` are the outputs of the pipeline on the field record.

## Correspondence between outputs and the paper

| Paper | Output |
|---|---|
| Table 1 (audit) | `tables/T_audit.csv` |
| Table 3 (field flag rates) | `tables/T_detector_counts.csv` |
| Table 4, Figure 6 (benchmark) | `tables/T_injection_R.csv`, `T_inj_auc_R.csv`, `T_matched.csv`, `T_bootstrap_ci.csv` |
| Table 5, Figure 8 (trends, power) | `tables/T_degradation.csv`, `T_trend_power.csv`, `T_power_sensitivity.csv` |
| Table 6, Figures 9 and 10 (forecasting) | `tables/T_forecast.csv`, `T_coldstart_pairs.csv` |
| Table 7, Figure 13 (risk index) | `tables/T_top_risk.csv`, `T_weight_sensitivity.csv`, `T_band_stability.csv` |
| Figure 7 (change points) | `tables/T_changepoints.csv`, `T_cp_sensitivity.csv`, `T_cp_convergence.csv` |
| Figure 11 (SHAP), Figure 12 (ablation) | `shap_summary.json`, `tables/T_ablation.csv` |
| Chronological replay | `tables/replay_summary.json` |
| Mask-aware features | `tables/T_field_masked.csv`; variant `M` in the benchmark and forecasting tables |

## Fault-injection configuration

| Archetype | Perturbation | Duration |
|---|---|---|
| F1 progressive throughput fade | E_c and E_d scaled linearly to 1 - delta, delta ~ U(0.35, 0.55) | 14 days |
| F2 telemetry dropout | E_c = E_d = 0 | 3 to 6 days |
| F3 energy spike | E_c and E_d multiplied by U(2.5, 4.0) | 1 day |
| F4 energy-return collapse | E_d reduced by U(60, 80) %, E_c unchanged | 10 days |

Up to two events of each archetype per unit and run on U1 and U2; onsets at least 60 days after
commissioning and 20 days before the end of the record, events at least 30 days apart, no plateau day from
seven days before to three days after an event; detection grace of three days and recovery buffer of seven
days. Run *r* uses seed 1000 + *r* for placement and 42 + *r* for model fitting.

## License

The code is released under the MIT License (`LICENSE`). The boundary file in `data/` is distributed under
its own CC BY 4.0 licence (geoBoundaries, Runfola et al., 2020).
