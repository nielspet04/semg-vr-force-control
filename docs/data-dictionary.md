# Data dictionary — draft contract

The synthetic CSV contains only `elapsed_s`, `target_force_n`, and `synthetic_force_n`. The following fields describe a proposed real-data schema; verify against the devices and baseline before adopting it. Version each schema.

| Field | Type / units | Meaning |
| --- | --- | --- |
| `schema_version` | integer | Format contract version |
| `session_id`, `trial_id` | string | Coded identifiers in restricted records |
| `sequence` | integer | Per-stream packet/sample sequence |
| `device_timestamp` | device-specific | Original timestamp; document tick units and wraps |
| `capture_time_s` | float, seconds | Capture time and named clock domain |
| `receive_time_s` | float, seconds | Host monotonic arrival time |
| `elapsed_s` | float, seconds | Time relative to a documented trial origin |
| `emg_ch_01` … | device units | Ordered channels; document scaling, placement, saturation |
| `reference_force_n` | float, Newtons | Dynamometer measurement after verified conversion |
| `predicted_force_n` | float, Newtons | Calibrated model estimate if actually expressed in Newtons |
| `predicted_force_normalized` | float, declared range | Alternative output; specify reference and clipping |
| `target_force_n` | float, Newtons | Requested target; use a different named field for normalized targets |
| `condition_id`, `task_id`, `block_index` | categorical / integer | Protocol-defined condition, task, practice order |
| `event_type` | string | Trial start/end, target change, disconnect, etc. |
| `calibration_id`, `model_id`, `config_id` | string | Exact calibration, model, and settings references |
| `valid`, `quality_reason` | boolean / string | Explicit validity and failure reason |

Never assume device clocks and host clocks are interchangeable. Store original clocks and a documented alignment transform, with offset/drift validation. Missing samples remain missing with a reason; zero force is a valid measurement, not a missing-data code. Log dropped frames and intervals so duration-based outcomes can account for gaps.
