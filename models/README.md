# Model artifacts

Training and inference code belongs in `src/semg_vr/models/`. Large weights belong in ignored `checkpoints/` or approved artifact storage.

For each actual model, track a shareable model card (template: `../templates/model-card.md`) with source revision, preprocessing, units, training/split procedure, evaluation, calibration compatibility, limits, artifact hash, and storage reference. Keep participant-level provenance private. No pretrained model is supplied by this scaffold.
