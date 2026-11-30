"""Render the historical calibration concept; not an approved protocol."""

import argparse
from pathlib import Path
from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import A3
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfgen import canvas


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parents[2] / "results" / "poster" / "calibration-process-poster.pdf")
    output = parser.parse_args().output
    if output.exists():
        parser.error(f"Output already exists: {output}; choose a new path")
    output.parent.mkdir(parents=True, exist_ok=True)
    INK = HexColor("#202D33")
    MUTED = HexColor("#5B686F")
    ACCENT = HexColor("#167487")
    LINE = HexColor("#D9E0E3")
    PALE = HexColor("#EDF5F6")

    W, H = A3
    c = canvas.Canvas(str(output), pagesize=A3, pageCompression=1)
    c.setTitle("Calibration in VR - proposed procedure")
    c.setAuthor("Niels Peters and Emiel Digneffe")
    c.setSubject("Short VR calibration using synchronized sEMG and dynamometer measurements")


    def txt(x, y, text, size=18, font="Helvetica", color=INK):
        c.setFillColor(color)
        c.setFont(font, size)
        c.drawString(x, y, text)


    def right(x, y, text, size=12, color=MUTED):
        c.setFillColor(color)
        c.setFont("Helvetica", size)
        c.drawRightString(x, y, text)


    def rule(x1, y1, x2, y2, color=LINE, width=0.7):
        c.setStrokeColor(color)
        c.setLineWidth(width)
        c.line(x1, y1, x2, y2)


    def arrow(x1, y1, x2, y2, color=ACCENT, width=1.3):
        import math

        rule(x1, y1, x2, y2, color, width)
        angle = math.atan2(y2 - y1, x2 - x1)
        for offset in (-0.45, 0.45):
            rule(
                x2,
                y2,
                x2 - 6 * math.cos(angle + offset),
                y2 - 6 * math.sin(angle + offset),
                color,
                width,
            )


    def polyline(points, color=ACCENT, width=2.3):
        p = c.beginPath()
        p.moveTo(*points[0])
        for point in points[1:]:
            p.lineTo(*point)
        c.setStrokeColor(color)
        c.setLineWidth(width)
        c.setLineJoin(1)
        c.drawPath(p)


    def step(number, top, title, lines, height):
        txt(58, top - 29, f"{number:02d}", 24, "Helvetica-Bold", ACCENT)
        txt(116, top - 29, title, 25, "Helvetica-Bold")
        for i, line in enumerate(lines):
            assert pdfmetrics.stringWidth(line, "Helvetica", 17) <= 465, line
            txt(116, top - 61 - 23 * i, line, 17)
        rule(58, top - height, W - 58, top - height)


    def range_graph(top):
        x, y = 625, top - 101
        rule(x, y, 782, y)
        polyline([(x + 10, y), (x + 19, y + 57), (x + 26, y), (x + 100, y), (x + 109, y + 66), (x + 116, y), (x + 148, y)])
        c.setDash(2.5, 3)
        rule(x, y + 66, 782, y + 66, MUTED, 0.6)
        c.setDash()
        right(782, y + 75, "personal reference", 11)
        txt(x + 52, y + 10, "rest", 11, color=MUTED)


    def ramp_graph(top):
        x, y = 625, top - 104
        rule(x, y, 782, y)
        c.setDash(2.5, 3)
        rule(x, y + 61, 782, y + 61, LINE, 0.7)
        c.setDash()
        polyline([(x, y), (x + 32, y + 61), (x + 64, y), (x + 91, y), (x + 124, y + 61), (x + 156, y)])
        txt(x, y - 18, "0%", 11, color=MUTED)
        txt(x, y + 72, "80%", 11, color=MUTED)


    def hold_graph(top):
        x, y = 625, top - 103
        rule(x, y, 782, y)
        for dx, percent in [(4, 50), (58, 30), (112, 70)]:
            h = percent * 0.67
            c.setFillColor(PALE)
            c.rect(x + dx, y, 35, h, stroke=0, fill=1)
            rule(x + dx, y + h, x + dx + 35, y + h, ACCENT, 2)
            txt(x + dx + 3, y + h + 10, f"{percent}%", 12, color=ACCENT)
        txt(x + 1, y - 18, "3 s at each target", 11, color=MUTED)


    def train_graph(top):
        x, y = 625, top - 62
        txt(x, y + 5, "sEMG", 14, "Helvetica-Bold", ACCENT)
        txt(x, y - 25, "Force", 14, "Helvetica-Bold", ACCENT)
        rule(x + 52, y + 10, x + 68, y + 10, ACCENT, 1)
        rule(x + 52, y - 20, x + 68, y - 20, ACCENT, 1)
        rule(x + 68, y - 20, x + 68, y + 10, ACCENT, 1)
        arrow(x + 68, y - 5, x + 86, y - 5)
        c.setFillColor(PALE)
        c.rect(x + 92, y - 23, 64, 37, fill=1, stroke=0)
        txt(x + 103, y - 10, "Model", 14, "Helvetica-Bold", ACCENT)


    def check_graph(top):
        x, y = 625, top - 123
        rule(x, y, 782, y)
        true_points = [(x, y + 2), (x + 21, y + 39), (x + 52, y + 39), (x + 68, y + 1), (x + 83, y + 1), (x + 102, y + 65), (x + 135, y + 65), (x + 154, y + 1)]
        pred_points = [(x, y), (x + 22, y + 43), (x + 36, y + 35), (x + 52, y + 41), (x + 69, y + 4), (x + 84, y), (x + 104, y + 68), (x + 120, y + 60), (x + 136, y + 66), (x + 156, y + 3)]
        polyline(true_points, MUTED, 1.2)
        polyline(pred_points, ACCENT, 2)
        rule(x, y - 23, x + 15, y - 23, ACCENT, 2)
        txt(x + 23, y - 27, "sEMG prediction", 11, color=MUTED)
        rule(x, y - 42, x + 15, y - 42, MUTED, 1.2)
        txt(x + 23, y - 46, "Measured force", 11, color=MUTED)


    # White, unboxed layout. All artwork is vector and remains sharp when printed.
    c.setFillColor(white)
    c.rect(0, 0, W, H, stroke=0, fill=1)
    txt(58, H - 96, "Calibration in VR", 46, "Helvetica-Bold")
    txt(58, H - 131, "Targets, feedback and rest - all inside VR.", 20, color=MUTED)
    rule(58, H - 160, W - 58, H - 160, INK, 1)

    top = H - 178
    step(1, top, "Set the personal range", [
        "Two 3 s comfortable maximum squeezes.",
        "Rest 30-45 s between attempts.",
        "Highest valid measurement sets 100%.",
    ], 158)
    range_graph(top)

    top -= 158
    step(2, top, "Follow a moving target", [
        "Two 8-10 s ramps: 0% to 80% and back.",
        "Rest 20-30 s between ramps.",
        "VR shows the measured force.",
    ], 158)
    ramp_graph(top)

    top -= 158
    step(3, top, "Hold three targets", [
        "Hold 30%, 50% and 70% for 3 s each.",
        "Use random order; rest 10 s between targets.",
        "VR shows the measured force.",
    ], 158)
    hold_graph(top)

    top -= 158
    step(4, top, "Train the model", [
        "Pair sEMG with the actual measured force.",
        "Scale force to the personal reference.",
        "The participant rests during training.",
    ], 158)
    train_graph(top)

    top -= 158
    step(5, top, "Check in game", [
        "Reach and hold 40% and 60%, then release.",
        "The game responds to the sEMG prediction.",
        "Compare it with the measured force.",
        "Keep these contractions out of model training.",
    ], 181)
    check_graph(top)

    footer_top = top - 181
    txt(58, footer_top - 35, "Then continue to the main experiment if the check passes.", 16, "Helvetica-Bold")

    c.showPage()
    c.save()
    print(output)


if __name__ == "__main__":
    main()
