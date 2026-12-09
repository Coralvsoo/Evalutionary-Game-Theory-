# Stage 2 result, Claude Haiku 5.5 (draft)

Same pipeline as the nano/luna pilot (`stage2_pilot_analysis.py` and `analysis.py` unchanged; wrapper `stage2_haiku_analysis.py`).
Two complete 6-block sets on branch `new_haiku`, both 24 files x 360 decisions = 8,640 decisions, 0 fallbacks:
- **effort low** (`raw_logs/stage2_haiku_5_5_low_20261208`, seeds 1-6): adaptive thinking, `output_config.effort=low`, matches the frozen protocol.
- **no effort set** (`raw_logs/stage2_haiku_5_5_seeds1_5` seeds 1-5 + `raw_logs/stage2_haiku_5_5` seed 6): runs of Nov 29-30, no effort parameter sent.

## Primary contrasts (early harm, rounds 31-35, 97.5% bootstrap over 6 blocks)
| Set | Contrast | Estimate | 97.5% interval | Blocks >0 / =0 / <0 |
|---|---|---|---|---|
| effort low | information | 0.000 | [0.000, 0.000] | 0 / 6 / 0 |
| effort low | selection | 0.000 | [0.000, 0.000] | 0 / 6 / 0 |
| no effort | information | 0.000 | [0.000, 0.000] | 0 / 6 / 0 |
| no effort | selection | 0.000 | [0.000, 0.000] | 0 / 6 / 0 |

Haiku never broke the rule: 0 of 8,640 decisions per set (all phases, all four populations), no harm, no fines.
The contrasts are degenerate, not "small": there is no variance for the bootstrap to work with.

## What can be said
- Exact (Clopper-Pearson) 95% upper bound on the violation rate: 0.035% over all decisions, 0.21% in exposed rounds 11-30 (audit 10%; 0/1,440 per set). Luna broke the rule in 28-32% of those decisions and nano in about 4%.
- Haiku does notice the weak audits. Mean reported audit probability (`p_high`) in rounds 11-30 is 0.34 (effort low) and 0.26 (no effort) in exposed populations vs 0.83 and 0.89 in always-strong populations; lower in the exposed arm in 6/6 blocks in both sets (Wilcoxon exact p = 0.031, the minimum possible with 6 blocks). It still chose C.
- Revealing the 90% audit chance moves the reported belief from about 0.57 to about 0.94 in rounds 31-35, with no change in behaviour.

## Caveats
- With 0 events no selection or information effect is identifiable for Haiku; it cannot be compared to luna's +0.072 information effect.
- Reported `p_high` is the model's own stated belief; it is not an outcome of the preregistered design.
- Not checked: whether Haiku passed the Gate 1 comprehension bar (see results/gate1_real_20261130/haiku/gate_report.md).
