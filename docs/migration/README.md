# Thesis workspace migration — 30 November 2026

The active checkout is `~/Documents/semg-vr-force-control`. The original OneDrive Thesis workspace remains intact as an archive; this migration copies selected material and does not delete or rename originals.

## What belongs where

| Material | Destination | Git status |
| --- | --- | --- |
| Revised assignment PDF and distinct earlier editable layout | `docs/assignment/` | Tracked |
| Historical standalone Gantt chart and portable generator | `docs/planning/` | Tracked |
| Calibration concept poster and portable generator | `presentations/poster/` | Tracked; concept remains a draft |
| Existing dynamometer pipeline plan | `docs/planning/hand-dynamometer-pipeline-plan.md` | Existing tracked file retained; loose copy identical |
| Four verified bibliography identities and orientation notes | `literature/references.bib`, `reading-matrix.csv`, `notes/` | Tracked |
| Two baseline/related theses and two research papers | `literature/pdfs/` | Ignored local copies |
| University presentation instructions and info-session slides | `docs/local-reference/` | PDFs ignored; guide tracked |
| Technical context extracted from prior discussions | `lab-notebook/meetings/2026-11-30-prior-discussions-summary.md` | Tracked paraphrase |
| Selected raw meeting transcripts | `lab-notebook/private/transcripts/` | Ignored local copies |

The [machine-readable inventory](inventory.json) records relative source/destination names, original SHA-256 values, adaptations, and exclusions. It contains no transcript text, account information, or participant records. GitHub does not back up ignored files; keep the original archive or arrange an approved backup before deleting anything.

## Selection and interpretation

- Kept one copy of each byte-identical Gantt/poster export and the already-tracked pipeline plan.
- Preferred the revised assignment PDF; retained the distinct editable one-page layout with an explicit warning that it does not generate that PDF.
- Preserved historical wording/dates in imported artifacts rather than silently changing earlier proposals. They do not supersede the current pipeline plan or reviewed study design.
- Registered literature from the supplied PDF title pages/abstracts. Notes are orientation only; full critical reading and quantitative extraction remain pending.
- Kept the mixed Teams correspondence, earlier assignment export, temporary extraction directory, previews, and OS metadata in the source archive. Only relevant technical discussion points were paraphrased into the public note.
- Did not restore source code, tests, or templates removed in the repository cleanup.

## Document generation

Optional dependency: `python -m pip install -r docs/requirements.txt`. Each migrated Python generator accepts `--output`, defaults to ignored `results/`, and refuses to overwrite existing output. The poster source now uses portable fonts and is safe to import. Original PDF copies are unchanged; newly rendered variants can differ typographically.

LaTeX `layout-draft.tex` needs an appropriate TeX distribution/packages. It was copied as source, not represented as a newly compiled or formally approved assignment. Open the main project through `README.md`; agent routing is maintained in `AGENTS.md`.
