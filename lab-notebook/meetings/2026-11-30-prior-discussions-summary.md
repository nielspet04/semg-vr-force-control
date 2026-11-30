# Prior technical discussions — migration summary

This retrospective note was prepared on 30 November 2026 from the old transcription notes and technical parts of the Teams discussion. The original meeting dates and automated transcription accuracy are not independently established. This is not a new meeting or a record of newly agreed decisions. Raw meeting transcripts remain local in ignored `lab-notebook/private/transcripts/`; the mixed Teams chat remains in the original archive.

## Useful technical context

- Early application trials suggested both calibration difficulties and a learning curve. Treat these as informal observations, not study results.
- Reusing the previous force-prediction and VR work was discussed as a starting point; verify the baseline before claiming it works in this repository.
- Live measured force was proposed to improve personal calibration instead of relying only on nominal spring/target levels.
- Different task contexts with comparable muscle control were discussed to help separate learning control from simply memorizing one task.
- Consistent armband position across users/sessions, mounting stability, fatigue/rest, and session duration were identified as design concerns.
- An underpowered laptop reportedly throttled during informal use; validate performance on the actual study host.
- Custom hardware, PASCO, haptic gloves, recalibration during gameplay, and cross-session/foundation-model alternatives appeared as earlier options. They are not all accepted scope items.

## How to use this context now

The [30 November pipeline plan](../../docs/planning/hand-dynamometer-pipeline-plan.md) is the newer working technical direction: Vernier acquisition, development-time labelled blocks/retraining, and a fixed model/scaler/reference during the main practice session. Do not reinstate older gameplay-recalibration ideas as agreed requirements. The [study design](../../docs/study/design.md) still needs concrete reviewed choices.

No quoted performance percentages from conversation were carried over as evidence. Private logistics and account details were excluded. Verify claims against code, device documentation, papers, and experiment records before using them in the thesis.
