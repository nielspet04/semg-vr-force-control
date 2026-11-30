# Data management

This public repository holds code, templates, synthetic examples, and reviewed shareable summaries. Its ignore rules are not a security boundary and do not replace institutional requirements.

## Storage map

| Material | Local working location | Git policy |
| --- | --- | --- |
| Unmodified recordings | `data/raw/` | Ignored; approved access-controlled storage is authoritative |
| Aligned/cleaned intermediate data | `data/interim/` | Ignored; derived from immutable raw inputs |
| Features and analysis tables | `data/processed/` | Ignored by default; assess disclosure before publishing |
| Third-party datasets | `data/external/` | Ignored; retain source/license and checksum |
| Run output and plots | `results/<run-id>/` | Ignored; curate approved figures into `writing/figures/` |
| Model weights | `models/checkpoints/` | Ignored; metadata and training recipe may be tracked |
| Paper PDFs | `literature/pdfs/` | Ignored; bibliography and your notes are tracked |
| Names, consent, linkage keys, recordings | Institution-approved restricted storage | Never commit; keep linkage separate from coded recordings |

Coded participant identifiers are still potentially sensitive. Do not add real participant codes or session logs to the public experiment registry. Use generic run references only after disclosure review, and keep the detailed registry in approved restricted storage. `data/private/`, `docs/ethics/private/`, and `lab-notebook/private/` are ignored conveniences, not approved storage by themselves.

## Before collection

Agree with supervisors on storage location, access list, transfer method, backup owner, retention/deletion dates, consent version, and the study's approval status. Store those operational details privately. Ensure logging and screenshots cannot accidentally expose identities. Test with synthetic data first.

## File conventions

Use stable coded IDs in restricted storage; never put names in filenames. Record session, trial, condition, protocol version, units, clock domains, calibration/model IDs, and quality flags. Example shape only: `<coded-id>/<session-id>/<trial-id>/`; do not instantiate this with real identities in Git.

Treat raw files as immutable. Each processing step records input hashes, code revision, configuration, excluded samples, and output hashes. Never silently remove invalid intervals.

## Backup and recovery

Use the institution-approved backup system for research data. A local ignored folder is not backed up by GitHub. Verify restore on a synthetic test file, keep manifests/checksums, and document who can restore restricted data. Record deletion/retention decisions with the responsible supervisor.

Before a commit, inspect `git status --short` and `git diff --cached`. Before sharing a figure/table, assess its underlying data and captions. If sensitive information reaches Git, stop publication and follow the institution's incident process; simply deleting the current file does not erase history.
