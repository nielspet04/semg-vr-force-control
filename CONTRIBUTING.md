# Working together

Use short branches such as `feat/dynamometer-stream`, `docs/calibration-protocol`, or `fix/timestamp-alignment`. Make small commits with a clear purpose. Keep `main` usable; ask the other thesis author to review changes to acquisition, protocols, metrics, or study design.

```bash
git switch main
git pull --ff-only
git switch -c feat/short-description
# edit and run the relevant checks
python -m unittest discover -s tests -v
git status --short
git add path/to/changed-file
git diff --cached
git commit -m "Describe the change"
git push -u origin HEAD
```

Open a pull request on GitHub with the problem, resulting behavior, and validation. New contributors should first read [setup](docs/setup.md) and [data management](docs/data-management.md).

## Research conventions

- Files: descriptive `kebab-case.md`; Python: `snake_case.py`.
- Notes: `YYYY-MM-DD-short-topic.md`. Experiments: `EXP-001`; runs: `EXP-001-r01`.
- Citation keys: stable `AuthorYearKeyword`, linked from paper notes and the thesis bibliography.
- Use explicit units (`force_n`, `elapsed_s`) and specify clock domains. Do not silently convert normalized output into Newtons.
- Record decisions in `docs/decisions/`; proposals remain labeled draft until agreed.
- Keep notebooks small, with input/run references and cleared output before committing; outputs may contain participant information.
- Keep fixes to historical analysis traceable. Never edit raw recordings in place.

## Code and verification

Keep acquisition adapters separate from processing, model inference, and VR transport. Add dependencies to `pyproject.toml` when actually needed, then capture exact versions for reproducible runs. Avoid importing hardware SDKs at package import time so offline analysis still works.

Test behavior where mistakes affect research results: units, timing, synchronization, data validation, calibration splits, and metric definitions. Do not use real participant recordings as public test fixtures. The current CI checks packaging, unit tests, and a synthetic demo; hardware and VR validation must be documented separately.

## Before publishing a change

Review staged files for personal information and licensed material. `.gitignore` is a convenience, not a guarantee. Record third-party source, version, and permission in `docs/third-party.md`. Agree a project license with collaborators and supervisors; this scaffold deliberately does not choose one for everyone.
