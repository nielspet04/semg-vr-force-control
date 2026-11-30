# Development setup

## Requirements

- Git, VS Code, and Python 3.10 or newer (3.12 recommended).
- Hardware SDKs and a VR engine are not required for the synthetic demo. Their versions remain to be confirmed during baseline handover.
- Internet access for the initial clone and Python build tools. The installed demo itself runs offline.

## macOS / Linux

Run these in a terminal, in a directory where you want the repository:

```bash
git clone https://github.com/nielspet04/semg-vr-force-control.git
cd semg-vr-force-control
python3 --version
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
python -m unittest discover -s tests -v
python -m semg_vr.demo --config configs/demo.json --output results/demo-001
code .
```

If `python3` reports an older version, install a supported Python first and substitute its command, such as `python3.12`. On macOS, if `code` is unavailable, open VS Code, press Cmd+Shift+P, and run **Shell Command: Install 'code' command in PATH**. Open a new terminal, or use **File > Open Folder** directly.

## Windows PowerShell

```powershell
git clone https://github.com/nielspet04/semg-vr-force-control.git
cd semg-vr-force-control
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m semg_vr.demo --config configs/demo.json --output results/demo-001
code .
```

The direct interpreter path avoids changing PowerShell execution policy. Select that interpreter inside VS Code too.

## VS Code

Accept the recommended Python extensions if useful. Run **Python: Select Interpreter** and choose `.venv`. The shared tasks provide **Run tests** and **Run synthetic demo** (Terminal > Run Task). The debugger includes **Synthetic force demo**. The task/debug demo output directories must not already exist; choose a new run name for another invocation. Python test discovery uses `unittest`.

## Already cloned

From a clean checkout of this repository:

```bash
git switch main
git pull --ff-only
source .venv/bin/activate
python -m pip install -e .
```

If Git reports local changes, commit or stash your own work before switching branches. Do not use a hard reset to update.

## Expected demo output

`results/demo-001/` contains a synthetic CSV, metrics JSON, and a manifest with the config, seed, runtime, Git revision/state, and artifact hashes. Use another output name for the next run. These outputs are ignored by Git. No hardware, participant data, model training, or VR rendering is involved.

## Troubleshooting

- Import error: activate `.venv` and run `python -m pip install -e .` from the repository root.
- Existing output error: choose a new `--output` path; historical runs are preserved.
- Hardware unavailable: the demo and tests remain runnable. Follow the handover checklist before installing vendor dependencies.
- Keep virtual environments and generated Unity folders outside cloud synchronization if it causes locking or slow imports. A normal local clone can coexist with the existing OneDrive thesis documents.
