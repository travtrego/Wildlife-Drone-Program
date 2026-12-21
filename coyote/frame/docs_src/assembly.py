"""Render the assembly guide to coyote/frame/ASSEMBLY.md and a PDF, from assembly_content.py."""

from __future__ import annotations

import re

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.platypus import (
    BaseDocTemplate,
    CondPageBreak,
    Frame,
    KeepTogether,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Spacer,
    Table,
    TableStyle,
)

from coyote.frame.docs_src import assembly_content as C
from coyote.frame.docs_src.pdfkit import (
    CW,
    DARK,
    DISPLAY,
    DOCS_DIR,
    FRAME_DIR,
    LIGHT,
    MED,
    ORANGE,
    REG,
    TINT,
    H,
    M,
    P,
    W,
    checklist,
    h1,
    header_footer,
    img,
    note,
    numbered,
    table,
)

PDF_NAME = "Coyote-1700_Assembly_Guide_RevA.pdf"
TAPE_HEX = {"green": "#0a9a2a", "blue": "#1f5fbf"}
FIG_WIDTH = {
    "asm_tube": 0.8,
    "plate": 0.55,
    "plate_bottom": 0.55,
    "asm_joints": 0.45,
    "asm_stack": 0.75,
    "asm_arms": 0.46,
    "asm_motors": 0.46,
    "asm_gear": 0.8,
    "asm_deck": 0.42,
    "asm_sensors": 0.8,
    "asm_cg": 0.7,
}


def _md(text: str) -> str:
    return re.sub(r"</?b>", "**", text)


def write_markdown() -> str:
    out = [
        f"# {C.TITLE} ({C.REV}, {C.DATE})",
        "",
        "<!-- Generated from coyote/frame/docs_src/assembly_content.py by "
        "`python -m coyote.frame.docs_src.build`. Edit the content file, not this one. -->",
        "",
        f"> {_md(C.STATUS)}",
        "",
        f"Printable version: [{PDF_NAME}](docs/{PDF_NAME}). Design record: [README.md](README.md).",
        "",
        "## Read this first",
        "",
    ]
    out += [f"{i}. {_md(r)}" for i, r in enumerate(C.GOLDEN_RULES, start=1)]
    out += ["", f"**{_md(C.STOP_RULE)}**", "", "## How the parts tell you where they go", ""]
    out += ["| Code | Feature | Stops this mistake |", "|---|---|---|"]
    out += [f"| {f.code} | {f.what} | {f.prevents} |" for f in C.FEATURES]
    out += ["", "## Tools", ""] + [f"- {t}" for t in C.TOOLS]
    out += ["", "## Bags", "", "| Bag | Step | Contents |", "|---|---|---|"]
    out += [f"| {s.number} | {s.title} | {_md(s.bag)} |" for s in C.STEPS if s.number > 0]
    for s in C.STEPS:
        out += [
            "",
            f"## Step {s.number}: {s.title}",
            "",
            f"**Goal:** {_md(s.goal)}  ",
            f"**Bag:** {_md(s.bag)}  ",
        ]
        out += [f"**Time:** about {s.minutes} min", ""]
        if s.figure:
            out += [f"![{s.caption}](figures/{s.figure}.svg)", "", f"*{s.caption}*", ""]
        if s.note:
            out += [f"> {_md(s.note)}", ""]
        out += ["**Do**", ""] + [f"{i}. {_md(t)}" for i, t in enumerate(s.do, start=1)]
        if s.extra:
            head, *rows = s.extra
            out += ["", "| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
            out += ["| " + " | ".join(r) + " |" for r in rows]
        out += ["", "**Check before moving on**", ""] + [f"- [ ] {_md(t)}" for t in s.check]
        out += ["", "**STOP if**", ""] + [f"- {_md(t)}" for t in s.stop_if]
        if s.photo:
            out += ["", f"**Photo for Claude:** {_md(s.photo)}"]
    out += ["", "## Pre-flight card", ""] + [f"- [ ] {_md(t)}" for t in C.PREFLIGHT]
    head, *rows = C.INSPECTION
    out += ["", "## Inspection", "", f"| {head[0]} | {head[1]} |", "|---|---|"]
    out += [f"| {a} | {_md(b)} |" for a, b in rows]
    text = "\n".join(out) + "\n"
    (FRAME_DIR / "ASSEMBLY.md").write_text(text, encoding="utf-8")
    return text


# ------------------------------------------------------------------ PDF


def _cover(c, doc):
    c.saveState()
    c.setFillColor(DARK)
    c.rect(0, 0, W, H, fill=1, stroke=0)
    c.setFillColor(ORANGE)
    c.rect(M, H - 1.02 * inch, 0.55 * inch, 4, fill=1, stroke=0)
    c.setFont(MED, 9)
    c.setFillColor(colors.HexColor("#AEB8C1"))
    c.drawString(M, H - 0.85 * inch, f"WILDLIFE DRONE PROGRAM  ·  COYOTE-1700  ·  {C.REV.upper()}")
    c.setFont(DISPLAY, 70)
    c.setFillColor(colors.white)
    c.drawString(M - 2, H - 2.05 * inch, "ASSEMBLY")
    c.setFillColor(ORANGE)
    c.drawString(M - 2, H - 3.0 * inch, "GUIDE")
    c.setFont(LIGHT, 15)
    c.setFillColor(colors.HexColor("#DDE3E8"))
    y = H - 3.6 * inch
    for line in (
        "Fourteen steps. One bag per step.",
        "Parts that only fit one way.",
        "A photo check at every stage.",
    ):
        c.drawString(M, y, line)
        y -= 21
    c.drawImage(
        str(FRAME_DIR / "build" / "cover_plan.png"),
        W - 4.6 * inch,
        0.55 * inch,
        width=4.4 * inch,
        height=4.4 * inch,
        mask="auto",
    )
    c.setFont(REG, 9)
    c.setFillColor(colors.HexColor("#AEB8C1"))
    y = 2.2 * inch
    for line in (
        f"Prepared for Travis  ·  {C.DATE}",
        "Drafted by Claude",
        "Frame only, props OFF throughout",
    ):
        c.drawString(M, y, line)
        y -= 13
    c.restoreState()


def _meta(step) -> Table:
    t = Table(
        [
            [
                P(f"<b>Bag</b>  {step.bag}", "small"),
                P(f"<b>Time</b>  about {step.minutes} min", "small"),
            ]
        ],
        colWidths=[CW * 0.74, CW * 0.26],
    )
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), TINT),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )
    return t


def _motor_table(rows, compact=False):
    styled = [["Motor", "Where", "Spins", "Tape", "Output"] if compact else rows[0]]
    for r in rows[1:]:
        hexc = TAPE_HEX[r[3]]
        styled.append(
            [f"<b>{r[0]}</b>", r[1], r[2], f'<font color="{hexc}"><b>{r[3]}</b></font>', r[4]]
        )
    if compact:
        return table(
            styled, [0.5 * inch, 0.95 * inch, 0.5 * inch, 0.55 * inch, 0.65 * inch], pad=3.0
        )
    return table(styled, [0.6 * inch, 2.4 * inch, 0.7 * inch, 0.8 * inch, 2.6 * inch], pad=2.2)


def build_pdf() -> str:
    DOCS_DIR.mkdir(exist_ok=True)
    path = DOCS_DIR / PDF_NAME
    doc = BaseDocTemplate(
        str(path),
        pagesize=letter,
        leftMargin=M,
        rightMargin=M,
        topMargin=0.75 * inch,
        bottomMargin=0.7 * inch,
        title=f"{C.TITLE}, {C.REV}",
        author="Claude for Travis",
        subject="Step-by-step, mistake-proof assembly of the Coyote-1700 frame",
    )
    body = header_footer(
        "COYOTE-1700  ·  ASSEMBLY GUIDE",
        f"{C.REV.upper()}  ·  {C.DATE}",
        "Props OFF throughout. Any doubt = STOP, photo, ask Claude.",
    )
    doc.addPageTemplates(
        [
            PageTemplate("cover", [Frame(0, 0, W, H, id="c")], onPage=_cover),
            PageTemplate(
                "body",
                [
                    Frame(
                        M,
                        0.7 * inch,
                        CW,
                        H - 1.45 * inch,
                        id="b",
                        leftPadding=0,
                        rightPadding=0,
                        topPadding=0,
                        bottomPadding=0,
                    )
                ],
                onPage=body,
            ),
        ]
    )
    st: list = [NextPageTemplate("body"), PageBreak()]
    st += h1("!", "Read this first", C.STATUS)
    st += numbered(C.GOLDEN_RULES)
    st.append(Spacer(1, 6))
    st.append(note(f"<b>{C.STOP_RULE}</b>", "stop"))
    st.append(Spacer(1, 10))
    st.append(P("Tools", "h2"))
    st += checklist(C.TOOLS)
    st.append(PageBreak())
    st += h1(
        "?",
        "How the parts tell you where they go",
        "Every one of these exists so that a wrong assembly either won't fit or looks wrong immediately.",
    )
    st.append(
        table(
            [["Code", "Feature", "Stops this mistake"]]
            + [[f.code, f.what, f.prevents] for f in C.FEATURES],
            [0.5 * inch, 4.0 * inch, 2.6 * inch],
            pad=2.6,
        )
    )
    st.append(PageBreak())
    st.append(P("Bags", "h2"))
    st.append(
        P(
            "Write the bag number and the step name on each bag with a marker. "
            "Counts are what the frame needs; spares live in a separate SPARES bag.",
            "small",
        )
    )
    st.append(
        table(
            [["Bag", "Step", "Contents"]]
            + [[str(s.number), s.title, s.bag] for s in C.STEPS if s.number],
            [0.4 * inch, 1.9 * inch, 4.8 * inch],
            pad=2.6,
        )
    )
    for s in C.STEPS:
        st.append(PageBreak())
        st += h1(f"{s.number:02d}", s.title, s.goal)
        st.append(_meta(s))
        st.append(Spacer(1, 8))
        if s.figure and s.extra:
            fig = img(s.figure, 3.55 * inch)
            pair = Table(
                [[fig[0], _motor_table(s.extra, compact=True)]],
                colWidths=[3.75 * inch, CW - 3.75 * inch],
                style=[
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ],
            )
            st += [pair, P(s.caption, "cap")]
        elif s.figure:
            st += img(s.figure, CW * FIG_WIDTH.get(s.figure, 0.8), s.caption)
        if s.note:
            st.append(note(s.note, "cool"))
            st.append(Spacer(1, 6))
        st.append(CondPageBreak(1.6 * inch))
        st.append(P("Do", "h2"))
        st += numbered(s.do)
        block = [P("Check before moving on", "h2")] + checklist(s.check)
        st.append(KeepTogether(block))
        stop = "<br/>".join(f"• {t}" for t in s.stop_if)
        tail = [Spacer(1, 6), note(f"<b>STOP if</b><br/>{stop}", "stop")]
        if s.photo:
            tail += [Spacer(1, 6), note(f"<b>Photo for Claude:</b> {s.photo}", "cool")]
        st.append(KeepTogether(tail))
    st.append(PageBreak())
    st += h1("PF", "Pre-flight card", "Print this page, laminate it, zip-tie it to the frame.")
    st += checklist(C.PREFLIGHT)
    st.append(Spacer(1, 12))
    st.append(P("Inspection", "h2"))
    st.append(table(C.INSPECTION, [1.6 * inch, 5.5 * inch]))
    st.append(Spacer(1, 10))
    st.append(P("Motor colors at a glance", "h2"))
    st.append(_motor_table(C.STEPS[7].extra))
    st.append(
        P(
            f"Generated from coyote/frame/docs_src/assembly_content.py. Same text as ASSEMBLY.md. "
            f"{C.REV}, {C.DATE}.",
            "small",
        )
    )
    doc.build(st)
    return str(path)
