"""Render the historical planning draft; dates require confirmation."""

import argparse
from datetime import date
from pathlib import Path

from reportlab.lib import colors
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas


OUTPUT = Path(__file__).resolve().parents[2] / "results" / "planning" / "gantt-chart.pdf"

PAGE_W = 1000
PAGE_H = 410
LABEL_W = 285
PLOT_LEFT = LABEL_W
PLOT_RIGHT = 982
PLOT_W = PLOT_RIGHT - PLOT_LEFT
START = date(2026, 10, 1)
END = date(2027, 6, 30)


PALETTE = {
    "ink": colors.HexColor("#243746"),
    "muted": colors.HexColor("#647782"),
    "grid": colors.HexColor("#D8E2E7"),
    "month_alt": colors.HexColor("#F5F8FA"),
    "research": colors.HexColor("#277DA1"),
    "build": colors.HexColor("#2A9D8F"),
    "study": colors.HexColor("#E58E38"),
    "delivery": colors.HexColor("#7B5AA6"),
    "deadline": colors.HexColor("#C44536"),
    "dependency": colors.HexColor("#6B7C85"),
    "white": colors.white,
}


TASKS = [
    ("Literature review & research design", date(2026, 10, 1), date(2026, 12, 18), "research"),
    ("Baseline reproduction & audit", date(2026, 10, 1), date(2026, 12, 18), "research"),
    ("Dynamometer acquisition & validation", date(2026, 11, 3), date(2026, 12, 15), "build"),
    ("Personalized calibration pipeline", date(2026, 12, 1), date(2027, 1, 31), "build"),
    ("VR tasks, protocol & ethics", date(2026, 12, 15), date(2027, 2, 28), "build"),
    ("Pilot study & refinement", date(2027, 3, 1), date(2027, 3, 14), "study"),
    ("User study & data collection", date(2027, 3, 15), date(2027, 4, 11), "study"),
    ("Analysis & interpretation", date(2027, 4, 12), date(2027, 5, 5), "study"),
    ("Writing & supervisor feedback", date(2026, 12, 1), date(2027, 5, 20), "delivery"),
]


MONTHS = [
    ("OCT", date(2026, 10, 1), date(2026, 10, 31)),
    ("NOV", date(2026, 11, 1), date(2026, 11, 30)),
    ("DEC", date(2026, 12, 1), date(2026, 12, 31)),
    ("JAN", date(2027, 1, 1), date(2027, 1, 31)),
    ("FEB", date(2027, 2, 1), date(2027, 2, 28)),
    ("MAR", date(2027, 3, 1), date(2027, 3, 31)),
    ("APR", date(2027, 4, 1), date(2027, 4, 30)),
    ("MAY", date(2027, 5, 1), date(2027, 5, 31)),
    ("JUN", date(2027, 6, 1), date(2027, 6, 30)),
]


DEADLINES = [
    (date(2026, 11, 13), "Assignment", "13 Nov"),
    (date(2026, 12, 15), "First defence", "15 Dec"),
    (date(2027, 5, 7), "Poster", "7 May"),
    (date(2027, 5, 20), "Thesis", "20 May"),
    (date(2027, 6, 24), "Defence", "24 Jun"),
]


def x_for(day: date) -> float:
    span = (END - START).days
    return PLOT_LEFT + ((day - START).days / span) * PLOT_W


def fit_text(c: canvas.Canvas, text: str, max_width: float, size: float, font: str = "Helvetica") -> str:
    if stringWidth(text, font, size) <= max_width:
        return text
    ellipsis = "..."
    while text and stringWidth(text + ellipsis, font, size) > max_width:
        text = text[:-1]
    return text + ellipsis


def draw_dependency(c: canvas.Canvas, start_idx: int, end_idx: int, row_y: list[float]) -> None:
    sx = x_for(TASKS[start_idx][2]) + 3
    sy = row_y[start_idx]
    ex = x_for(TASKS[end_idx][1]) - 4
    ey = row_y[end_idx]
    bend_x = max(sx + 6, ex - 8)
    c.setStrokeColor(PALETTE["dependency"])
    c.setLineWidth(0.8)
    c.setDash(2, 2)
    path = c.beginPath()
    path.moveTo(sx, sy)
    path.lineTo(bend_x, sy)
    path.lineTo(bend_x, ey)
    path.lineTo(ex, ey)
    c.drawPath(path)
    c.setDash()
    c.setFillColor(PALETTE["dependency"])
    c.setStrokeColor(PALETTE["dependency"])
    c.line(ex, ey, ex - 4, ey + 2.5)
    c.line(ex, ey, ex - 4, ey - 2.5)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    output = parser.parse_args().output
    if output.exists():
        parser.error(f"Output already exists: {output}; choose a new path")
    output.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(output), pagesize=(PAGE_W, PAGE_H))
    c.setTitle("Master thesis Gantt chart")

    # Header
    c.setFillColor(PALETTE["ink"])
    c.setFont("Helvetica-Bold", 17)
    c.drawString(18, 382, "MASTER THESIS PROJECT PLAN")
    c.setFillColor(PALETTE["muted"])
    c.setFont("Helvetica", 9)
    c.drawRightString(PLOT_RIGHT, 384, "October 2026 - June 2027")
    c.setStrokeColor(PALETTE["grid"])
    c.setLineWidth(1)
    c.line(18, 371, PLOT_RIGHT, 371)

    chart_top = 327
    row_height = 25
    chart_bottom = chart_top - row_height * len(TASKS)

    # Month bands and labels
    for i, (label, month_start, month_end) in enumerate(MONTHS):
        x0 = x_for(month_start)
        x1 = x_for(month_end) if month_end == END else x_for(month_end) + PLOT_W / (END - START).days
        if i % 2:
            c.setFillColor(PALETTE["month_alt"])
            c.rect(x0, chart_bottom - 2, x1 - x0, chart_top - chart_bottom + 30, fill=1, stroke=0)
        c.setStrokeColor(PALETTE["grid"])
        c.setLineWidth(0.7)
        c.line(x0, chart_bottom - 2, x0, chart_top + 28)
        c.setFillColor(PALETTE["ink"])
        c.setFont("Helvetica-Bold", 8.5)
        c.drawCentredString((x0 + x1) / 2, chart_top + 15, label)
    c.line(PLOT_RIGHT, chart_bottom - 2, PLOT_RIGHT, chart_top + 28)

    c.setFillColor(PALETTE["muted"])
    c.setFont("Helvetica-Bold", 8)
    c.drawString(18, chart_top + 15, "TASK / WORKSTREAM")

    # Row grid and labels
    row_y = []
    for idx, (name, task_start, task_end, category) in enumerate(TASKS):
        y = chart_top - idx * row_height - row_height / 2
        row_y.append(y)
        c.setStrokeColor(PALETTE["grid"])
        c.setLineWidth(0.35)
        c.line(18, y - row_height / 2, PLOT_RIGHT, y - row_height / 2)

        c.setFillColor(PALETTE["ink"])
        c.setFont("Helvetica", 8.6)
        c.drawString(18, y - 3, fit_text(c, name, LABEL_W - 30, 8.6))

    # Dependency lines behind bars
    dependencies = [
        (1, 3),
        (2, 3),
        (3, 5),
        (4, 5),
        (5, 6),
        (6, 7),
    ]
    for start_idx, end_idx in dependencies:
        draw_dependency(c, start_idx, end_idx, row_y)

    # Task bars
    for idx, (_, task_start, task_end, category) in enumerate(TASKS):
        x0 = x_for(task_start)
        x1 = x_for(task_end)
        y = row_y[idx]
        c.setFillColor(PALETTE[category])
        c.roundRect(x0, y - 6.2, max(5, x1 - x0), 12.4, 3.8, fill=1, stroke=0)
        if x1 - x0 > 62:
            duration = f"{task_start.strftime('%d %b')} - {task_end.strftime('%d %b')}"
            c.setFillColor(PALETTE["white"])
            c.setFont("Helvetica-Bold", 7)
            c.drawCentredString((x0 + x1) / 2, y - 2.4, duration)

    # Deadline strip
    deadline_y = 46
    c.setStrokeColor(PALETTE["grid"])
    c.setLineWidth(0.8)
    c.line(PLOT_LEFT, deadline_y, PLOT_RIGHT, deadline_y)
    c.setFillColor(PALETTE["deadline"])
    c.setFont("Helvetica-Bold", 8)
    c.drawString(18, deadline_y - 3, "HARD DEADLINES")
    for day, label, date_label in DEADLINES:
        x = x_for(day)
        c.setStrokeColor(PALETTE["deadline"])
        c.setLineWidth(0.8)
        c.line(x, deadline_y - 5, x, deadline_y + 8)
        c.setFillColor(PALETTE["deadline"])
        c.saveState()
        c.translate(x, deadline_y)
        c.rotate(45)
        c.rect(-4, -4, 8, 8, fill=1, stroke=0)
        c.restoreState()
        c.setFont("Helvetica-Bold", 7)
        if (day.month == 5 and day.day == 7) or day.month == 6:
            c.drawRightString(x - 5, deadline_y - 14, label)
            c.setFont("Helvetica", 6.5)
            c.drawRightString(x - 5, deadline_y - 23, date_label)
        elif day.month == 5 and day.day == 20:
            c.drawString(x + 5, deadline_y + 12, label)
            c.setFont("Helvetica", 6.5)
            c.drawString(x + 5, deadline_y + 3, date_label)
        else:
            c.drawString(x + 5, deadline_y - 14, label)
            c.setFont("Helvetica", 6.5)
            c.drawString(x + 5, deadline_y - 23, date_label)

    # Legend and note
    legend = [
        ("research", "Research"),
        ("build", "System development"),
        ("study", "Evaluation"),
        ("delivery", "Reporting"),
    ]
    lx = 18
    for key, label in legend:
        c.setFillColor(PALETTE[key])
        c.roundRect(lx, 13, 14, 7, 2, fill=1, stroke=0)
        c.setFillColor(PALETTE["muted"])
        c.setFont("Helvetica", 7)
        c.drawString(lx + 19, 13.5, label)
        lx += 98 if key != "build" else 128
    c.showPage()
    c.save()
    print(output)


if __name__ == "__main__":
    main()
