"""Shared layout helpers and model hooks for the Coyote-1700 PDF builders (reportlab)."""

from __future__ import annotations

from pathlib import Path

from reportlab import rl_config
from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import registerFontFamily
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, Paragraph, Spacer, Table, TableStyle

from coyote.model.endurance import (
    PROFILES,
    apply_changes,
    evaluate,
    load_batteries,
    load_bom,
    load_curve,
)

rl_config.invariant = 1  # reproducible PDFs: no timestamps or random ids

ROOT = Path(__file__).resolve().parents[3]
FRAME_DIR = ROOT / "coyote" / "frame"
PNG_DIR = FRAME_DIR / "build"
DOCS_DIR = FRAME_DIR / "docs"
MODEL_DIR = ROOT / "coyote" / "model"
SCENARIO_NEW = MODEL_DIR / "decisions_2026-12-20.csv"
SCENARIO_OLD = MODEL_DIR / "decisions_2026-10-18.csv"
LB = 0.45359237

# ------------------------------------------------------------------ fonts
_FONT_DIR = Path("/usr/share/fonts/truetype/google-fonts/ofl")
_FIRA = {
    "Fira": "firasans/FiraSans-Regular.ttf",
    "Fira-Light": "firasans/FiraSans-Light.ttf",
    "Fira-Med": "firasans/FiraSans-Medium.ttf",
    "Fira-Semi": "firasans/FiraSans-SemiBold.ttf",
    "Fira-It": "firasans/FiraSans-Italic.ttf",
    "Anton": "anton/Anton-Regular.ttf",
}
if all((_FONT_DIR / f).exists() for f in _FIRA.values()):
    for _name, _file in _FIRA.items():
        pdfmetrics.registerFont(TTFont(_name, str(_FONT_DIR / _file)))
    registerFontFamily(
        "Fira", normal="Fira", bold="Fira-Semi", italic="Fira-It", boldItalic="Fira-Semi"
    )
    REG, LIGHT, MED, SEMI, ITAL, DISPLAY = (
        "Fira",
        "Fira-Light",
        "Fira-Med",
        "Fira-Semi",
        "Fira-It",
        "Anton",
    )
else:  # portable fallback: built-in fonts
    REG, LIGHT, MED, SEMI, ITAL, DISPLAY = (
        "Helvetica",
        "Helvetica",
        "Helvetica",
        "Helvetica-Bold",
        "Helvetica-Oblique",
        "Helvetica-Bold",
    )

_DEJAVU = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
if _DEJAVU.exists():
    pdfmetrics.registerFont(TTFont("DejaVu", str(_DEJAVU)))
    SYMBOL, BOX = "DejaVu", "\u2610"
else:
    SYMBOL, BOX = "Helvetica", "[ ]"

INK = colors.HexColor("#1B232B")
INK2 = colors.HexColor("#5B6670")
RULE = colors.HexColor("#D9DDE1")
ORANGE = colors.HexColor("#f47230")
BLUE = colors.HexColor("#257de0")
GREEN = colors.HexColor("#0a9a2a")
DARK = colors.HexColor("#11171C")
TINT = colors.HexColor("#F4F5F6")
WARMT = colors.HexColor("#FEF1E8")
COOLT = colors.HexColor("#EAF2FC")
STOPT = colors.HexColor("#FDE8E8")
STOPC = colors.HexColor("#c62828")
W, H = letter
M = 0.7 * inch
CW = W - 2 * M

ss: dict[str, ParagraphStyle] = {}


def _style(name: str, **kw) -> None:
    base = dict(fontName=REG, fontSize=9.3, leading=13.4, textColor=INK, spaceAfter=5)
    base.update(kw)
    ss[name] = ParagraphStyle(name, **base)


_style("body")
_style("lead", fontName=LIGHT, fontSize=11.5, leading=16, spaceAfter=8)
_style("h2", fontName=SEMI, fontSize=12, leading=15, spaceBefore=8, spaceAfter=4)
_style("h3", fontName=SEMI, fontSize=9.6, leading=12.5, spaceBefore=4, spaceAfter=2)
_style("small", fontSize=7.8, leading=10.4, textColor=INK2, spaceAfter=3)
_style("cap", fontName=ITAL, fontSize=7.8, leading=10.4, textColor=INK2, spaceAfter=8)
_style("cell", fontSize=7.7, leading=9.9, spaceAfter=0)
_style("cellh", fontName=SEMI, fontSize=7.6, leading=9.6, textColor=colors.white, spaceAfter=0)
_style("cellr", fontSize=7.7, leading=9.9, alignment=TA_RIGHT, spaceAfter=0)
_style("bullet", leftIndent=11, bulletIndent=0, spaceAfter=2.5)
_style(
    "check",
    leftIndent=16,
    bulletIndent=0,
    spaceAfter=3,
    fontSize=9.6,
    leading=13.6,
    bulletFontName=SYMBOL,
)
_style(
    "numbered",
    leftIndent=16,
    bulletIndent=0,
    spaceAfter=3.5,
    fontSize=9.8,
    leading=13.8,
    bulletFontName=SEMI,
)
_style("num", fontName=DISPLAY, fontSize=25, leading=27, spaceAfter=0)
_style("numo", fontName=DISPLAY, fontSize=25, leading=27, textColor=ORANGE, spaceAfter=0)
_style("tile", fontSize=7.8, leading=10, textColor=INK2, spaceAfter=0)
_style("note", fontSize=8.6, leading=12, spaceAfter=0)
_style("step", fontSize=10, leading=14.2, spaceAfter=4)


def P(text: str, style: str = "body") -> Paragraph:
    return Paragraph(text, ss[style])


def B(items, style: str = "bullet") -> list[Paragraph]:
    return [Paragraph(i, ss[style], bulletText="•") for i in items]


def checklist(items) -> list[Paragraph]:
    return [Paragraph(i, ss["check"], bulletText=BOX) for i in items]


def numbered(items) -> list[Paragraph]:
    return [Paragraph(t, ss["numbered"], bulletText=f"{n}.") for n, t in enumerate(items, start=1)]


def h1(num: str, title: str, sub: str | None = None) -> list:
    out = [
        Table(
            [
                [
                    Paragraph(
                        f'<font color="#f47230">{num}</font>',
                        ParagraphStyle("n", fontName=DISPLAY, fontSize=24, leading=26),
                    ),
                    Paragraph(
                        title.upper(),
                        ParagraphStyle(
                            "t", fontName=DISPLAY, fontSize=24, leading=26, textColor=INK
                        ),
                    ),
                ]
            ],
            colWidths=[0.6 * inch, CW - 0.6 * inch],
            style=[
                ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
            ],
        ),
        Table(
            [[""]],
            colWidths=[CW],
            rowHeights=[6],
            style=[("LINEBELOW", (0, 0), (-1, -1), 1.2, ORANGE)],
        ),
        Spacer(1, 6),
    ]
    if sub:
        out.append(P(sub, "lead"))
    return out


def note(text: str, kind: str = "warm") -> Table:
    bg, bar = {"warm": (WARMT, ORANGE), "cool": (COOLT, BLUE), "stop": (STOPT, STOPC)}[kind]
    return Table(
        [[P(text, "note")]],
        colWidths=[CW],
        style=[
            ("BACKGROUND", (0, 0), (-1, -1), bg),
            ("LINEBEFORE", (0, 0), (0, -1), 2.4, bar),
            ("LEFTPADDING", (0, 0), (-1, -1), 9),
            ("RIGHTPADDING", (0, 0), (-1, -1), 9),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ],
    )


def table(rows, widths, head=True, zebra=True, align_right=(), pad=3.4) -> Table:
    data = []
    for i, r in enumerate(rows):
        row = []
        for j, c in enumerate(r):
            if isinstance(c, str):
                st = "cellh" if (head and i == 0) else ("cellr" if j in align_right else "cell")
                row.append(Paragraph(c, ss[st]))
            else:
                row.append(c)
        data.append(row)
    t = Table(data, colWidths=widths, repeatRows=1 if head else 0)
    st = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), pad - 0.2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), pad + 0.2),
        ("LINEBELOW", (0, 0), (-1, -1), 0.35, RULE),
    ]
    if head:
        st += [("BACKGROUND", (0, 0), (-1, 0), INK)]
    if zebra:
        for i in range(1 if head else 0, len(rows)):
            if i % 2 == 0:
                st.append(("BACKGROUND", (0, i), (-1, i), TINT))
    t.setStyle(TableStyle(st))
    return t


def img(name: str, width: float, cap: str | None = None) -> list:
    path = str(PNG_DIR / f"{name}.png")
    iw, ih = ImageReader(path).getSize()
    out = [Image(path, width=width, height=width * ih / iw)]
    if cap:
        out.append(P(cap, "cap"))
    return out


def tiles(items, cols: int = 3) -> Table:
    gap = 8
    w = (CW - (cols - 1) * gap) / cols
    rows, row = [], []
    for big, color, label in items:
        row.append(
            [
                Paragraph(big, ss["numo" if color == "o" else "num"]),
                Spacer(1, 2),
                Paragraph(label, ss["tile"]),
            ]
        )
        if len(row) == cols:
            rows.append(row)
            row = []
    widths = []
    for c in range(cols):
        widths += [w] + ([gap] if c < cols - 1 else [])
    st = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
    ]
    data = []
    for ri, r in enumerate(rows):
        line = []
        for ci, cell in enumerate(r):
            line.append(cell)
            if ci < cols - 1:
                line.append("")
        data.append(line)
        tr = len(data) - 1
        for ci in range(cols):
            st += [
                ("BACKGROUND", (2 * ci, tr), (2 * ci, tr), TINT),
                ("LINEBEFORE", (2 * ci, tr), (2 * ci, tr), 2.4, ORANGE),
            ]
        if ri < len(rows) - 1:
            data.append([""] * len(line))
            n = len(data) - 1
            st += [("TOPPADDING", (0, n), (-1, n), 0), ("BOTTOMPADDING", (0, n), (-1, n), 0)]
    heights = [None if i % 2 == 0 else gap for i in range(len(data))]
    t = Table(data, colWidths=widths, rowHeights=heights, hAlign="LEFT")
    t.setStyle(TableStyle(st))
    return t


def header_footer(title: str, rev: str, footer: str):
    def draw(c, doc):
        c.saveState()
        c.setFont(MED, 7.2)
        c.setFillColor(INK2)
        c.drawString(M, H - 0.45 * inch, title)
        c.drawRightString(W - M, H - 0.45 * inch, rev)
        c.setStrokeColor(RULE)
        c.setLineWidth(0.5)
        c.line(M, H - 0.5 * inch, W - M, H - 0.5 * inch)
        c.setFillColor(ORANGE)
        c.rect(M, H - 0.505 * inch, 0.4 * inch, 1.6, fill=1, stroke=0)
        c.setFont(REG, 7)
        c.setFillColor(INK2)
        c.drawString(M, 0.45 * inch, footer)
        c.setFont(SEMI, 8)
        c.setFillColor(INK)
        c.drawRightString(W - M, 0.45 * inch, str(doc.page))
        c.restoreState()

    return draw


# ------------------------------------------------------------------ model hooks
def scenario_results(changes: Path, profile: str):
    bom = apply_changes(load_bom(ROOT / "coyote" / "bom.csv"), changes)
    return evaluate(
        bom,
        load_batteries(MODEL_DIR / "batteries.csv"),
        load_curve(MODEL_DIR / "x8_original_46v.csv"),
        PROFILES[profile],
    )


def by_battery(results) -> dict[str, object]:
    return {r.battery.id: r for r in results}
