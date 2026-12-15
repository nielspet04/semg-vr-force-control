# Thesis analysis plan — draft for supervisor review

This plan accompanies the [study design](design.md). Confirm the numerical settings and analysis before collecting main-study outcomes. Keep pilot and main results separate.

## Signals and units

| Quantity | Definition and units |
| --- | --- |
| Target T | Intended VR command at target onset, expressed as a fraction of the fixed personal reference. |
| Displayed command P | Value actually presented in the common test after the fixed control transform, smoothing and display timing. Use the same command scale as T. Log the raw estimate separately. |
| Reference force R | Time-aligned, zero-corrected dynamometer force in N where the participant is using a suitable instrumented grip. The force reference used for normalisation is also recorded in N. |

Use P versus T to assess interface control. Use the raw model prediction converted to N versus R to assess calibration accuracy. Use R versus the target converted to N only in a physical-reference task where that target has the same physical meaning. A free-hand VR command can encode muscular effort even without contact force. Report practice outcomes in percentage points of band time or of reference, as appropriate, with the denominator named. For alignment, retain separate device, host-monotonic and VR display clock domains. Reconstruct valid timestamp intervals before computing metrics.

## Study A — calibration accuracy and consistency

- **Primary estimand.** Mean paired participant difference in held-out force MAE in N, measured-label minus instructed-label. Use the same valid intervals for both. Calculate time-weighted error within each held-out plateau, then average contractions within target level and weight target levels equally within participant. A negative difference favours measured labels. Report the paired estimate, 95% participant-level interval and individual A/B points.
- **Repeatability.** For each model and participant, calculate the SD of mean signed prediction error across independent repeated holds at each common target level, then average the within-level SDs with equal level weights. Report paired change in N. Require a prespecified repeat count, preferably at least three valid independent holds per level, as a pilot design target. Report repeatability as exploratory if the actual design cannot support stable estimates. Report bias, RMSE and transition performance separately.
- **Keep the test independent.** Tune on development recordings only. Evaluate an identical held-out reference for both models, with common rules for validity, clock alignment and force units. Leave the final test set untouched after tuning. Pin any split and report the number of participants, contractions and valid duration. For a known-user new-session comparison, reserve entire sessions. Avoid any new-user claim unless pretraining excluded that user's data.

## Study B — practice, feedback and transfer

- **Primary endpoint.** Participant-average percentage of valid hold time within a prespecified inclusive band around T at delayed retention. Use the same fixed hold window for everyone, starting after the allotted reaching time whether or not the target was reached. Weight the prespecified target levels equally within participant. Lock the target levels, half-band width, valid-coverage and block-scoring rules using pilot feasibility before the main study.
- **Primary estimator.** Compare randomised practice arms on delayed band time under the common live-gauge test, adjusting for baseline band time with ANCOVA. Report the continuous-minus-endpoint difference in percentage points with a 95% CI and participant counts. Use robust standard errors and inspect residuals and ceiling/floor patterns. Predefine any additional stratification variables or sensitivity estimator before seeing main outcomes. Conceal allocation until the common baseline is complete. Use a recorded allocation schedule and retain participants in their assigned arm for analysis.
- **Practice gains.** Report continuous-arm baseline-to-immediate and baseline-to-delayed changes with paired participant-level intervals. Describe the endpoint arm's changes as well. Within-arm change combines practice with retest and familiarisation. Practice-block trajectories are exploratory, since different displays also change immediate assistance. A retention difference is specific to the tested interface and interval.
- **Near transfer.** Compare groups on the unfamiliar object at first exposure, after the retention test. Use the same endpoint, state the object/order allocation, and estimate the between-arm difference with uncertainty. A genuine first-exposure task has no within-person baseline on that object. The trial measures near transfer within VR, with comparable mechanical demands.

| Secondary outcome | Scoring rule |
| --- | --- |
| Reaching and completion | Time from target onset to first entry, then separately to a prespecified uninterrupted dwell in band. Record timeouts as incomplete and report completion rates with the time limit. Do not silently drop timed-out trials from the success denominator. |
| Target error and stability | Time-weighted MAE and signed bias of P minus T over prespecified intervals. Report SD of P during the fixed plateau hold. Stability and closeness to the target answer different questions. |
| Perceived control, effort, comfort | Report the control item distribution and phase summaries. Report effort and headset discomfort separately. Record interruptions and free-text strategy comments only as approved. |
| VR and sensor quality | Report engagement latency, tracking loss, stale intervals, packet gaps, clipping and rendered-frame coverage by arm and visit. Compare the instrumented anchors to contextualise possible mapping drift after band replacement. |

### Trials, missing data and inference

1. Reconstruct half-open intervals from timestamps. Treat a displayed value as piecewise constant while that frame is valid. Score the actual displayed interval and do not fill long gaps. For physical reference interpolation, set a maximum gap based on effective sample rate and the transition error budget. The project helper currently calculates a sample-weighted fraction for finite, equally spaced inputs. Its output alone is insufficient for time-weighted band time with irregular samples.
2. Prespecify minimum valid trial and block coverage per target, distinguishing signal/tracking faults, valid attempts outside the band, behavioural timeouts and withdrawal. Count valid out-of-band time as such. Report valid duration and repeat the band score with planned duration as a conservative sensitivity analysis. Log technical exclusions without reviewing outcomes by arm where possible. Do not treat dropout as zero force.
3. Keep the participant as the unit of inference. Use aggregate participant endpoints for the primary tests and resample participants, with all associated data, for any bootstrap intervals. Use a secondary repeated-measures model only if justified by sample size and the pattern of valid trials. Label secondary endpoints exploratory unless a testing hierarchy is fixed. Record deviations.
4. Report flow and missing outcomes by arm, including visits missed and failed frozen-mapping checks. Use observed-endpoint ANCOVA as the planned primary estimate under an explicit missingness assumption after adjustment. Set sensitivity scenarios before the main study, including lower plausible delayed scores for missing participants in either arm. If attrition or mapping failure is substantial, qualify causal and retention interpretations. Analyse valid hardware failures, adverse events and withdrawals through the prespecified reporting process.

## Sample-size rationale and decision

Power the randomised comparison in participants using a supervisor-agreed minimum useful difference in delayed percentage points, between-person variability after baseline adjustment and expected attrition. The table illustrates the scale of recruitment for a 10-point difference, two-sided 5% level and approximately 80% power, with equal allocation. It uses a two-group approximation with residual SD after baseline adjustment. Confirm the final design with a simulation that reflects the bounded outcome, pilot coverage and plausible baseline-to-follow-up correlations. A small pilot is suitable for feasibility and plausible variance ranges. Its group effect estimate is too unstable to serve as the sole input.

| Assumed residual SD | Approx. completers per arm | Illustrative enrolment per arm with 15% attrition |
| --- | ---: | ---: |
| 10 percentage points | 17 | 20 |
| 14 percentage points | 32 | 38 |
| 18 percentage points | 52 | 62 |

These are planning scenarios, with modest rounding for finite-sample uncertainty. They are neither commitments nor estimates from this project. Check Study A separately using the precision of the mean paired MAE difference and the SD of participants' paired differences in N. If the planned paired estimate needs a narrower interval, increase the paired sample or declare Study A a precision-limited estimate. When a two-arm study cannot be supported, choose the [single-cohort feasibility fallback](design.md#feasibility-gates-and-order-of-work) before collecting main data. Set its sample around feasibility and precision, and report change with interval estimates and explicit limits.

## Freeze checklist

- Record dated hypotheses, one primary outcome and contrast per study, analysis population, missing-data assumptions, scoring tolerances, tested build, model/calibration identity, split rules and randomisation procedure.
- Produce a traceable test run from raw signals through window labels and trial logs to tables and figures. Check known-force and known-timing cases, and rehearse a tracking failure and a missed visit.
- For reporting, retain raw inputs and record software/configuration, exclusions, units, clock mappings and generation commands for every figure and table. Store anything participant-linked in the approved restricted environment.
