# Imported planning material

`gantt-chart.pdf` and `generate_gantt.py` preserve the historical October 2026–June 2027 schedule from the Thesis workspace. The standalone chart differs from the chart embedded in the revised assignment PDF. They are historical proposals, not synchronized sources of truth; confirm current deadlines and the assigned presentation slot before updating the roadmap.

The existing [hand-dynamometer pipeline plan](hand-dynamometer-pipeline-plan.md) was byte-identical to the loose copy in Thesis, so the tracked version was retained without duplication. Use that plan for the newer technical direction. Historical meeting ideas and poster timings do not override it.

To render a fresh copy of the original standalone timeline:

```bash
python -m pip install -r docs/requirements.txt
python docs/planning/generate_gantt.py --output results/planning/gantt-chart-review.pdf
```

Use a new output path; the script refuses to overwrite files. The imported PDF remains unchanged. Source schedules and date labels were not silently revised during migration.
