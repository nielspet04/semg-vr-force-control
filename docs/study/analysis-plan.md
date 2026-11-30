# Analysis plan — DRAFT

Define the primary contrast, primary outcome, analysis population, exclusions, and missing-data treatment before the main collection. The unit of inference is the participant; many samples or windows from one person are not independent participants.

## Candidate outcomes

| Outcome | Proposed definition | Choices required |
| --- | --- | --- |
| MAE / RMSE | Error between the specified force signal and target/reference, in Newtons | Which signal, reference, interval, alignment |
| Time in target band | Valid duration within an inclusive target ± tolerance band / eligible valid duration | Tolerance, gap handling, minimum coverage |
| Force stability | SD or another agreed variation measure during a predefined hold phase | Hold onset, drift, target changes |
| Completion time | Time from task start to a predefined success event | Success dwell time, timeout/failure policy |
| Calibration accuracy | Predicted force vs dynamometer on held-out recordings | Split unit, paired comparison, order |
| Perceived control | Agreed questionnaire/item summary with declared scoring | Instrument, permission, missing answers |

`tracking_metrics()` currently implements MAE, RMSE, signed bias, and a sample-weighted band fraction for finite, equally spaced, aligned signals. It does not implement timestamp alignment, stability, completion time, time weighting, inference statistics, or exclusions. Do not treat its fraction as time-in-band for irregular recordings.

## Planned analysis decisions

- Choose an early-to-late practice contrast or trajectory model and justify participant-level aggregation or repeated-measures modeling.
- Separate practice performance from transfer/generalization and calibration accuracy.
- Define how task difficulty, order, fatigue, placement, and session effects are addressed.
- Set an analysis rule for timeouts and incomplete trials, and report valid coverage and dropped samples.
- Report effect estimates and uncertainty alongside the chosen inferential method; assess assumptions for that method.
- Document sample-size rationale with supervisors. Do not invent an arbitrary sample size from the number of windows.
- Keep confirmatory and exploratory analyses labeled separately; document deviations with reasons.

Each final figure/table should link to run IDs, exact code/config, exclusions, units, and a generating command. Statistical packages will be added when the plan requires them.
