# Architecture — proposed integration boundaries

The synthetic demo, initial metrics and a standalone frozen baseline CNN loader are implemented. The complete recording, training and VR pipeline remains to be integrated. The diagram describes the intended architecture, subject to verification against the previous thesis code.

```mermaid
flowchart LR
  EMG[sEMG device] --> ACQ[Acquisition adapters]
  DYN[Dynamometer] --> ACQ
  HAND[Hand tracking] --> VR[VR tasks and feedback]
  ACQ --> SYNC[Timestamp alignment and quality checks]
  SYNC --> CAL[Calibration / training]
  SYNC --> PRE[Windowing and preprocessing]
  CAL --> MODEL[Versioned model artifact]
  PRE --> INF[Force inference]
  MODEL --> INF
  INF --> TRANSPORT[Runtime transport]
  TRANSPORT --> VR
  ACQ --> LOG[Session recording]
  VR --> LOG
  INF --> LOG
  LOG --> ANALYSIS[Offline analysis and thesis figures]
```

| Component | Location | Responsibility |
| --- | --- | --- |
| Acquisition | `src/semg_vr/acquisition/` | Device lifecycle, timestamped samples, disconnects |
| Processing | `src/semg_vr/processing/` | Alignment, filtering, windows, validated features |
| Calibration | `src/semg_vr/calibration/` | Pair sEMG with force labels; fit user-specific settings |
| Models | `src/semg_vr/models/` | Baseline loading, training, inference; no transport logic |
| Runtime | `src/semg_vr/realtime/` | Bounded queues, messages, stale prediction handling |
| VR application | `apps/vr/` | Hand interaction, tasks, visual feedback, trial events |
| Analysis | `src/semg_vr/analysis/` | Quality checks and reproducible outcome calculation |

## Contracts to settle before integration

- Define sampling rates, units, channel ordering, packet shape, and timestamps from measured device behavior.
- Select transport after inspecting the baseline (for example its existing socket or streaming solution). Do not introduce a second transport without evidence.
- Include schema version, sequence number, capture time/clock domain, force units, calibration/model ID, and validity state in prediction messages.
- Define a measured latency budget and a stale-data threshold. On disconnect, stale or invalid input, stop force-driven interaction and visibly ask for recovery; do not leave the last prediction active indefinitely.
- Keep device and model code independently runnable for recording/replay, tests, and offline evaluation.
- Record task events against a shared or explicitly mapped clock, including trial start/end, target changes, calibration changes, and dropped samples.

Document settled choices in [decision records](decisions/README.md). Do not infer force from hand pose unless a specific model and evaluation justify it.
