"""Drawings for the Coyote-1700 proposal and assembly guide.

Writes SVG (committed, rendered in Markdown) to ``coyote/frame/figures/`` and PNG (for the PDF
builders, git-ignored) to ``coyote/frame/build/``. Needs the optional ``docs`` extras::

    pip install -e ".[docs]"
    python -m coyote.frame.docs_src.figures
"""

from __future__ import annotations

import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.transforms as mt  # noqa: E402
from matplotlib import font_manager as fm  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Arc, Circle, FancyBboxPatch, Polygon, Rectangle, Wedge  # noqa: E402

from coyote.frame.design import DEFAULT, MOTORS, load_parts, tip_gap_mm  # noqa: E402

FRAME_DIR = Path(__file__).resolve().parents[1]
SVG_DIR = FRAME_DIR / "figures"
PNG_DIR = FRAME_DIR / "build"

FIRA = Path("/usr/share/fonts/truetype/google-fonts/ofl/firasans")
if FIRA.exists():
    for weight in ("Regular", "Medium", "SemiBold", "Bold", "Italic"):
        fm.fontManager.addfont(str(FIRA / f"FiraSans-{weight}.ttf"))
    plt.rcParams["font.family"] = "Fira Sans"
plt.rcParams.update(
    {"font.size": 8.5, "svg.fonttype": "none", "svg.hashsalt": "coyote-1700", "axes.linewidth": 0.6}
)

INK, INK2, GRID = "#1B232B", "#5B6670", "#D9DDE1"
ORANGE, BLUE = "#f47230", "#257de0"
WARM, COOL, STEEL, FAINT = "#FCEBDD", "#E4EEFA", "#3A4550", "#C9CFD4"
TAPE = {"green": "#0a9a2a", "blue": "#1f5fbf"}
R = DEFAULT.motor_radius_mm
PROP_R = DEFAULT.prop_len_mm / 2
PLATE_R = DEFAULT.plate_circumradius_mm
PIVOT_R = DEFAULT.pivot_radius_mm
ARMS = sorted(m.bearing_deg for m in MOTORS)


def pol(r: float, th: float) -> tuple[float, float]:
    """Plan view: screen x = starboard, screen y = forward; bearing clockwise from the nose."""
    t = math.radians(th)
    return r * math.sin(t), r * math.cos(t)


def bar(ax, r0, r1, th, w, **kw):
    t = math.radians(th)
    ux, uy = math.sin(t), math.cos(t)
    px, py = uy, -ux
    pts = [
        (r0 * ux + w / 2 * px, r0 * uy + w / 2 * py),
        (r1 * ux + w / 2 * px, r1 * uy + w / 2 * py),
        (r1 * ux - w / 2 * px, r1 * uy - w / 2 * py),
        (r0 * ux - w / 2 * px, r0 * uy - w / 2 * py),
    ]
    ax.add_patch(Polygon(pts, closed=True, **kw))


def rect_c(ax, cx, cy, w, h, **kw):
    ax.add_patch(Rectangle((cx - w / 2, cy - h / 2), w, h, **kw))


def hexagon(r, rot=30.0):
    return [pol(r, rot + 60 * k) for k in range(6)]


def dim(ax, p0, p1, text, off=0.0, color=BLUE, fs=8, rot=None, tpos=0.5):
    (x0, y0), (x1, y1) = p0, p1
    ax.annotate(
        "",
        xy=(x1, y1),
        xytext=(x0, y0),
        arrowprops=dict(arrowstyle="<->", color=color, lw=0.7, shrinkA=0, shrinkB=0),
    )
    mx, my = x0 + (x1 - x0) * tpos, y0 + (y1 - y0) * tpos
    ang = math.degrees(math.atan2(y1 - y0, x1 - x0)) if rot is None else rot
    if ang > 90:
        ang -= 180
    if ang < -90:
        ang += 180
    ax.text(
        mx,
        my + off,
        text,
        color=color,
        fontsize=fs,
        ha="center",
        va="center",
        rotation=ang,
        bbox=dict(fc="white", ec="none", pad=1.2),
    )


def callout(ax, xy, xyt, text, color=INK, fs=7.6, ha="left"):
    ax.annotate(
        text,
        xy=xy,
        xytext=xyt,
        fontsize=fs,
        color=color,
        ha=ha,
        va="center",
        zorder=20,
        bbox=dict(fc="white", ec="none", pad=0.6, alpha=0.92),
        arrowprops=dict(arrowstyle="-", color=INK2, lw=0.5, shrinkA=1, shrinkB=1),
    )


def fwd(ax, x, y0, y1, fs=9):
    ax.annotate(
        "FWD",
        xy=(x, y1),
        xytext=(x, y0),
        ha="center",
        fontsize=fs,
        fontweight="bold",
        color=INK,
        arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.2),
    )


def save(fig, name, transparent=False):
    SVG_DIR.mkdir(exist_ok=True)
    PNG_DIR.mkdir(exist_ok=True)
    if not transparent:
        fig.savefig(SVG_DIR / f"{name}.svg", bbox_inches="tight", pad_inches=0.02, metadata={"Date": None})
    fig.savefig(
        PNG_DIR / f"{name}.png",
        dpi=200,
        bbox_inches="tight",
        pad_inches=0.02,
        transparent=transparent,
    )
    plt.close(fig)


# ------------------------------------------------------------------------------ plan views


def _structure(ax, dark=False, discs=True, hl=(), motor_tags=False, disc_by_dir=False):
    """Draw the frame in plan. ``hl`` names groups to highlight; others go faint."""
    faint = bool(hl)

    def col(group, normal):
        return normal if (not faint or group in hl) else FAINT

    line = "white" if dark else INK
    by_bearing = {m.bearing_deg: m for m in MOTORS}
    if discs:
        for th in ARMS:
            mx, my = pol(R, th)
            m = by_bearing[th]
            ec = TAPE[m.tape] if disc_by_dir else ORANGE
            fc = (
                "none"
                if dark
                else (("#eef7ef" if m.tape == "green" else "#e9f0fb") if disc_by_dir else WARM)
            )
            if faint and "discs" not in hl:
                ec, fc = FAINT, "none"
            ax.add_patch(Circle((mx, my), PROP_R, fc=fc, ec=ec, lw=0.9, ls=(0, (4, 2)), alpha=0.9))
            if disc_by_dir and not (faint and "discs" not in hl):
                a0, a1 = (60, 150) if m.direction == "CW" else (30, 120)
                arc = Arc(
                    (mx, my), PROP_R * 1.5, PROP_R * 1.5, theta1=a0, theta2=a1, color=ec, lw=1.6
                )
                ax.add_patch(arc)
                # arrowhead at the arc end in the rotation sense (seen from above)
                end = math.radians(a0 if m.direction == "CW" else a1)
                ex, ey = mx + PROP_R * 0.75 * math.cos(end), my + PROP_R * 0.75 * math.sin(end)
                sgn = -1 if m.direction == "CW" else 1
                tx, ty = -math.sin(end) * sgn, math.cos(end) * sgn
                ax.annotate(
                    "",
                    xy=(ex + tx * 40, ey + ty * 40),
                    xytext=(ex, ey),
                    arrowprops=dict(arrowstyle="-|>", color=ec, lw=1.6),
                )
    for th in ARMS:
        m = by_bearing[th]
        arm_c = (
            TAPE[m.tape]
            if (motor_tags and (not faint or "arms" in hl))
            else col("arms", "#c8d0d6" if dark else STEEL)
        )
        bar(ax, PIVOT_R, R + 30, th, 40, fc=arm_c, ec="none", alpha=0.95)
        bar(
            ax,
            140,
            265,
            th,
            54,
            fc=col("joints", "#6d7883" if dark else "#9aa5ae"),
            ec=line,
            lw=0.5,
        )
        mx, my = pol(R, th)
        ax.add_patch(
            Circle((mx, my), 44.3, fc=col("motors", "#0d1216" if dark else INK), ec=line, lw=0.8)
        )
        ax.add_patch(Circle((mx, my), 12, fc=col("motors", ORANGE), ec="none"))
        if motor_tags:
            tx, ty = pol(R + 135, th)
            ax.text(
                tx,
                ty,
                f"M{m.number}\n{m.direction}",
                ha="center",
                va="center",
                fontsize=8.5,
                fontweight="bold",
                color=TAPE[m.tape],
                bbox=dict(fc="white", ec=TAPE[m.tape], boxstyle="round,pad=0.3", lw=1.0),
                zorder=25,
            )
    lc = "#8d99a3" if dark else col("legs", INK2)
    for s in (-1, 1):
        ax.plot([s * 300, s * 300], [-300, 300], color=lc, lw=1.8, zorder=2, solid_capstyle="round")
        ax.plot([s * 125, s * 300], [50, 190], color=lc, lw=1.3, zorder=2)
        ax.plot([s * 120, s * 300], [-110, -230], color=lc, lw=1.3, zorder=2)
    ax.add_patch(
        Polygon(
            hexagon(PLATE_R),
            closed=True,
            fc=col("plate", "#26313a" if dark else "#E3E7EA"),
            ec=line,
            lw=1.0,
            zorder=3,
        )
    )
    rect_c(
        ax,
        0,
        -50,
        91,
        215,
        fc=col("battery", "#3b4853" if dark else "#c9d2d9"),
        ec=line,
        lw=0.8,
        zorder=4,
    )
    for sx in (-140, 140):
        ax.add_patch(
            Circle(
                (sx, -60),
                24,
                fc=col("gnss", "#28425e" if dark else COOL),
                ec=col("gnss", BLUE),
                lw=0.8,
                zorder=4,
            )
        )


def _payload(ax, lw=0.9, faint=False):
    c = FAINT if faint else BLUE
    ub = dict(fc="none", ec=c, lw=lw, ls=(0, (3, 1.6)), zorder=5)
    for sx in (-90, 90):
        ax.plot([sx, sx], [-300, 300], color=c, lw=lw, ls=(0, (3, 1.6)), zorder=5)
    rect_c(ax, 0, 205, 350, 170, **ub)
    rect_c(ax, -98, 200, 115, 140, **ub)
    rect_c(ax, 102, 200, 140, 134.5, **ub)
    for cx, rr in ((-98, 90.6), (102, 97.1)):
        ax.add_patch(Circle((cx, 200), rr, fc="none", ec=c, lw=0.5, ls=":", zorder=5))
    rect_c(ax, 0, 320, 97, 23, **ub)
    rect_c(ax, 0, -265, 220, 150, **ub)
    ax.add_patch(Circle((0, -270), 31.25, **ub))


def plan(dark=False, name="plan", labels=True):
    fig, ax = plt.subplots(figsize=(7.2, 7.2) if labels else (7, 7))
    _structure(ax, dark, motor_tags=labels)
    _payload(ax, lw=0.7)
    if labels:
        yd = 1200
        dim(
            ax,
            (-R, yd),
            (R, yd),
            f"{DEFAULT.wheelbase_mm:.0f} mm wheelbase (motor to opposite motor)",
        )
        for xx in (-R, R):
            ax.plot([xx, xx], [60, yd + 20], color=BLUE, lw=0.4, ls=":")
        y0 = -1290
        dim(
            ax,
            (-R - PROP_R, y0),
            (R + PROP_R, y0),
            f"{2 * R + 2 * PROP_R:.0f} mm prop tip to prop tip",
        )
        for xx in (-R - PROP_R, R + PROP_R):
            ax.plot([xx, xx], [y0 - 20, -10], color=BLUE, lw=0.4, ls=":")
        a, b = pol(R, 30), pol(R, 90)
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        callout(ax, mid, (930, 860), f"{tip_gap_mm():.0f} mm rotor tip gap", color=ORANGE)
        ax.add_patch(Circle(mid, 22, fc="none", ec=ORANGE, lw=1.0))
        fwd(ax, 0, 930, 1080)
        callout(ax, (-330, 330), (-1250, 560), "Center body + payload deck\n(see detail figure)")
        h = [
            Line2D([], [], color=STEEL, lw=4, label="Structure"),
            Line2D([], [], color=BLUE, lw=1, ls=(0, (3, 1.6)), label="Under-body payload deck"),
            Line2D([], [], color=ORANGE, lw=1, ls=(0, (4, 2)), label="Rotor disc, 778 mm"),
            Line2D([], [], color=INK2, lw=1.6, label="Landing legs and skids"),
        ]
        ax.legend(
            handles=h, loc="lower left", fontsize=7.2, frameon=False, bbox_to_anchor=(0.0, 0.04)
        )
        ax.text(
            1250,
            1040,
            "M# = PX4 motor number\nCW / CCW seen from above",
            ha="right",
            fontsize=7,
            color=INK2,
        )
    lim = 1300
    ax.set_xlim(-lim, lim)
    ax.set_ylim(-1360 if labels else -lim, 1260 if labels else lim)
    ax.set_aspect("equal")
    ax.axis("off")
    save(fig, name, transparent=dark)


def detail(name="detail", hl=None):
    fig, ax = plt.subplots(figsize=(7.2, 6.4))
    _structure(ax, discs=False)
    _payload(ax)
    left, right = -470, 470
    callout(ax, (-30, 325), (left, 470), "OAK-D Pro W, front bumper", color=BLUE, ha="right")
    callout(
        ax,
        (-98, 255),
        (left, 375),
        "Sony ILX-LR1 + 85 mm on\nGremsy Pixy LR (port)",
        color=BLUE,
        ha="right",
    )
    callout(ax, (-170, 130), (left, 245), "Front cross-plate (2 mm)", color=BLUE, ha="right")
    callout(ax, (-300, 160), (left, 120), "Skid, 600 mm long", ha="right")
    callout(ax, (-160, -60), (left, -70), "Dual GNSS masts (280 mm apart)", ha="right")
    callout(ax, pol(330, 210), (left, -200), "Arm root, 40×36 mm tube", ha="right")
    callout(
        ax,
        (-80, -300),
        (left, -320),
        "Rear plate: LiDAR, IP radio,\ntelemetry radio",
        color=BLUE,
        ha="right",
    )
    callout(
        ax,
        (102, 260),
        (right, 420),
        "SIYI ZT30 zoom / thermal /\nrangefinder (starboard)",
        color=BLUE,
    )
    callout(
        ax,
        (190, 275),
        (right, 305),
        "Yaw sweep circles (dotted),\n12 mm apart at closest",
        color=BLUE,
    )
    callout(ax, (215, 135), (right, 175), "Front landing leg")
    callout(ax, (30, -60), (right, 75), "Battery on sled (top deck),\nslides ±60 mm for CG trim")
    callout(ax, (90, -130), (right, -85), "25 mm payload rails", color=BLUE)
    callout(ax, pol(200, 150), (right, -175), "Fold joint, 40 mm (6×)")
    callout(ax, (25, -270), (right, -280), "Hesai JT128, inverted\n(Option B, adopted)", color=BLUE)
    fwd(ax, 0, 420, 500)
    ax.set_xlim(-760, 760)
    ax.set_ylim(-400, 520)
    ax.set_aspect("equal")
    ax.axis("off")
    save(fig, name)


# ------------------------------------------------------------------------------ side / front


def side(name="side", hl=None, cg=False):
    faint = hl is not None

    def c(group, normal):
        return normal if (not faint or group in hl) else FAINT

    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    ground = -400
    ax.axhline(ground, color=INK2, lw=0.8)
    ax.fill_between([-1200, 1200], ground - 30, ground, color="#eceff1", zorder=0)
    for s in (-1, 1):
        mx = s * R * math.cos(math.radians(30))
        x0 = 186 if s > 0 else -736 - 30
        ax.add_patch(Rectangle((x0, -20), 736 + 30 - 186, 40, fc=c("arms", STEEL), ec="none"))
        ax.add_patch(Rectangle((mx - 44.3, 22), 88.6, 47, fc=c("motors", INK), ec="none"))
        ax.add_patch(Rectangle((mx - 30, -26), 60, 48, fc=c("motors", "#7d8891"), ec="none"))
        ax.plot(
            [mx - PROP_R, mx + PROP_R],
            [80, 80],
            color=c("motors", ORANGE),
            lw=2.2,
            solid_capstyle="round",
        )
        jx = 143 if s > 0 else -229
        ax.add_patch(Rectangle((jx, -30), 86, 60, fc=c("joints", "#9aa5ae"), ec=INK, lw=0.4))
    ax.plot([-PROP_R, PROP_R], [80, 80], color=c("motors", ORANGE), lw=1.4, alpha=0.35)
    for z in (30, -33):
        ax.add_patch(Rectangle((-164.5, z), 329, 3, fc=c("plate", INK), ec="none"))
    for x in (-150, -60, 60, 150):
        ax.plot([x, x], [-30, 30], color=c("plate", INK2), lw=0.6)
    ax.add_patch(Rectangle((-100, -26), 200, 46, fc="none", ec=c("tray", BLUE), lw=0.6, ls=":"))
    ax.text(0, -3, "avionics bay", ha="center", fontsize=6, color=c("tray", BLUE))
    ax.add_patch(Rectangle((-180, 33), 260, 3, fc=c("battery", INK2), ec="none"))
    ax.add_patch(
        Rectangle((-157.5, 36), 215, 118, fc=c("battery", "#c9d2d9"), ec=c("battery", INK), lw=0.7)
    )
    ax.text(-50, 95, "battery", ha="center", fontsize=6.5, color=c("battery", INK))
    ax.plot([-60, -60], [33, 200], color=c("gnss", INK2), lw=1.2)
    ax.add_patch(Rectangle((-85, 200), 50, 36, fc=c("gnss", COOL), ec=c("gnss", BLUE), lw=0.7))
    ax.add_patch(
        Rectangle((-300, -84.5), 600, 25, fc=c("payload", "#cfd6dc"), ec=c("payload", INK), lw=0.5)
    )
    for x in (-120, 120):
        ax.add_patch(
            Rectangle(
                (x - 15, -59.5), 30, 26.5, fc=c("payload", "#9aa5ae"), ec=c("payload", INK), lw=0.4
            )
        )
    ax.add_patch(Rectangle((120, -86.5), 170, 2, fc=c("payload", INK), ec="none"))
    ax.add_patch(Rectangle((-340, -86.5), 150, 2, fc=c("payload", INK), ec="none"))
    ax.add_patch(
        FancyBboxPatch(
            (130, -298),
            140,
            186,
            boxstyle="round,pad=0,rounding_size=14",
            fc=c("sensors", COOL),
            ec=c("sensors", BLUE),
            lw=0.9,
        )
    )
    ax.add_patch(
        Rectangle((140, -110), 120, 12, fc=c("sensors", "#9fbde3"), ec=c("sensors", BLUE), lw=0.4)
    )
    ax.add_patch(
        FancyBboxPatch(
            (132.75, -287.5),
            134.5,
            186,
            boxstyle="round,pad=0,rounding_size=10",
            fc="none",
            ec=c("sensors", BLUE),
            lw=0.6,
            ls=(0, (3, 1.6)),
        )
    )
    oak = Rectangle((308.5, -86.75), 23, 29.5, fc=c("sensors", BLUE), ec="none")
    oak.set_transform(mt.Affine2D().rotate_deg_around(320, -72, -15) + ax.transData)
    ax.add_patch(oak)
    if not faint:
        ax.add_patch(Wedge((331, -72), 260, -55, 25, fc=BLUE, alpha=0.07, ec="none"))
        ax.add_patch(Wedge((-270, -160), 230, 180, 360, fc=BLUE, alpha=0.06, ec="none"))
    ax.add_patch(
        Rectangle(
            (-270 - 31.25, -160), 62.5, 73, fc=c("sensors", COOL), ec=c("sensors", BLUE), lw=0.9
        )
    )
    for xt, xb in ((50, 190), (-110, -230)):
        ax.plot([xt, xb], [-33, ground + 16], color=c("legs", INK2), lw=3.2, solid_capstyle="round")
    ax.add_patch(Rectangle((-300, ground), 600, 16, fc=c("legs", INK2), ec="none"))
    if hl is None:
        dim(ax, (1150, ground), (1150, 236), "636 mm overall", rot=90)
        ax.plot([-35, 1165], [236, 236], color=BLUE, lw=0.4, ls=":")
        dim(ax, (300, ground), (300, -298), "102 mm", rot=90)
        ax.text(305, -330, "  gimbal-to-ground", fontsize=6.5, color=BLUE, ha="left")
        dim(ax, (-1150, ground), (-1150, 80), "480 mm to rotor plane", rot=90)
        callout(
            ax,
            (200, -200),
            (430, -215),
            "Pixy LR + ILX-LR1 + 85 mm\n(ZT30 behind, dashed)",
            color=BLUE,
        )
        callout(
            ax, (-300, -125), (-560, -175), "JT128 inverted\n(Option B)", color=BLUE, ha="right"
        )
        callout(ax, (-85, 220), (-330, 280), "GNSS mast", ha="right")
        callout(ax, (-200, -72), (-560, -300), "25 mm payload rails", ha="right")
        callout(ax, (860, 80), (640, 200), "X8 G2 + 30 in prop", color=ORANGE)
    if cg:
        for x in (-736, 736):
            ax.plot([x, 0], [80, 560], color=ORANGE, lw=1.0)
        ax.plot([0, 0], [560, 640], color=ORANGE, lw=1.0)
        ax.plot([0, 0], [80, -420], color=ORANGE, lw=0.8, ls=(0, (5, 3)))
        ax.text(20, 600, "hang point", fontsize=7, color=ORANGE)
        ax.text(
            20,
            -380,
            "plumb line must cross the\nplate center mark ±10 mm",
            fontsize=7,
            color=ORANGE,
        )
        ax.annotate(
            "",
            xy=(-120, 175),
            xytext=(20, 175),
            arrowprops=dict(arrowstyle="<->", color=ORANGE, lw=1.2),
        )
        ax.text(-50, 190, "slide sled to trim", ha="center", fontsize=7, color=ORANGE)
    ax.annotate(
        "FWD",
        xy=(1150, -470),
        xytext=(980, -470),
        va="center",
        fontsize=8,
        fontweight="bold",
        arrowprops=dict(arrowstyle="-|>", color=INK, lw=1),
    )
    ax.set_xlim(-1180, 1180)
    ax.set_ylim(-500, 680 if cg else 320)
    ax.set_aspect("equal")
    ax.axis("off")
    save(fig, name)


def front(name="front", hl=None):
    faint = hl is not None

    def c(group, normal):
        return normal if (not faint or group in hl) else FAINT

    fig, ax = plt.subplots(figsize=(7.2, 3.3))
    ground = -400
    ax.axhline(ground, color=INK2, lw=0.8)
    ax.fill_between([-1300, 1300], ground - 30, ground, color="#eceff1", zorder=0)
    for s in (-1, 1):
        x0 = 215 if s > 0 else -850 - 30
        ax.add_patch(Rectangle((x0, -20), 850 + 30 - 215, 40, fc=c("arms", STEEL), ec="none"))
        for my, a in ((850, 1.0), (425, 0.45)):
            ax.add_patch(
                Rectangle((s * my - 44.3, 22), 88.6, 47, fc=c("motors", INK), ec="none", alpha=a)
            )
            ax.plot(
                [s * my - PROP_R, s * my + PROP_R],
                [80, 80],
                color=c("motors", ORANGE),
                lw=2.0 if a == 1 else 1.2,
                alpha=a,
                solid_capstyle="round",
            )
        ax.plot(
            [s * 125, s * 300],
            [-33, ground + 8],
            color=c("legs", INK2),
            lw=3.2,
            solid_capstyle="round",
        )
        ax.add_patch(Circle((s * 300, ground + 8), 8, fc=c("legs", INK2), ec="none"))
        ax.add_patch(
            Circle((s * 90, -72), 12.5, fc=c("payload", "#cfd6dc"), ec=c("payload", INK), lw=0.5)
        )
        ax.plot([s * 140, s * 140], [33, 200], color=c("gnss", INK2), lw=1.2)
        ax.add_patch(
            Rectangle((s * 140 - 25, 200), 50, 36, fc=c("gnss", COOL), ec=c("gnss", BLUE), lw=0.7)
        )
    for z in (30, -33):
        ax.add_patch(Rectangle((-190, z), 380, 3, fc=c("plate", INK), ec="none"))
    ax.add_patch(
        Rectangle((-45.5, 36), 91, 118, fc=c("battery", "#c9d2d9"), ec=c("battery", INK), lw=0.7)
    )
    ax.add_patch(Rectangle((-175, -86.5), 350, 2, fc=c("payload", INK), ec="none"))
    ax.add_patch(
        FancyBboxPatch(
            (98 - 57.5, -298),
            115,
            186,
            boxstyle="round,pad=0,rounding_size=14",
            fc=c("sensors", COOL),
            ec=c("sensors", BLUE),
            lw=0.9,
            zorder=6,
        )
    )
    ax.add_patch(
        FancyBboxPatch(
            (-102 - 70, -287.5),
            140,
            186,
            boxstyle="round,pad=0,rounding_size=12",
            fc=c("sensors", COOL),
            ec=c("sensors", BLUE),
            lw=0.9,
            zorder=6,
        )
    )
    ax.add_patch(Circle((98, -230), 39, fc="white", ec=c("sensors", BLUE), lw=0.8, zorder=7))
    ax.add_patch(Circle((-102, -215), 30, fc="white", ec=c("sensors", BLUE), lw=0.8, zorder=7))
    ax.add_patch(Rectangle((-48.5, -86.75), 97, 29.5, fc=c("sensors", BLUE), ec="none"))
    dim(ax, (-300, ground - 60), (300, ground - 60), f"{DEFAULT.skid_track_mm:.0f} mm skid track")
    if hl is None:
        dim(ax, (-850 - PROP_R, 150), (-850 + PROP_R, 150), "778 mm prop", color=ORANGE)
        callout(ax, (98, -150), (330, -150), "Pixy LR / Sony\n(port side)", color=BLUE)
        callout(ax, (-102, -150), (-330, -150), "ZT30\n(starboard side)", color=BLUE, ha="right")
        callout(ax, (0, -72), (420, -40), "OAK-D Pro W", color=BLUE)
        ax.text(
            0,
            -345,
            "Gimbals hang forward of the front legs (legs shown behind)",
            ha="center",
            fontsize=6.5,
            color=INK2,
        )
    else:
        for s, lab in ((1, "FL"), (-1, "FR")):
            ax.text(s * 255, -250, lab, fontsize=9, fontweight="bold", color=ORANGE, ha="center")
        ax.text(
            0,
            -350,
            "Skids parallel: 600 mm apart at the front AND the rear (within 2 mm)",
            ha="center",
            fontsize=7.5,
            color=ORANGE,
            zorder=9,
            bbox=dict(fc="white", ec="none", pad=1),
        )
    ax.text(1150, -470, "PORT", ha="right", fontsize=7, color=INK2)
    ax.text(-1150, -470, "STARBOARD", ha="left", fontsize=7, color=INK2)
    ax.set_xlim(-1260, 1260)
    ax.set_ylim(-500, 260)
    ax.set_aspect("equal")
    ax.axis("off")
    save(fig, name)


# ------------------------------------------------------------------------------ center plate


def plate(name="plate", which="top", assembly=False):
    """Center plate with the mistake-proofing features cut in."""
    fig, ax = plt.subplots(figsize=(6.2, 5.6))
    ax.add_patch(Polygon(hexagon(PLATE_R), closed=True, fc="#2b343c", ec=INK, lw=1.0))
    for k in range(6):
        th = 60 * k
        pts = [pol(150, th - 20), pol(150, th + 20), pol(70, th)]
        cx = sum(p[0] for p in pts) / 3
        cy = sum(p[1] for p in pts) / 3
        shr = [(cx + 0.62 * (p[0] - cx), cy + 0.62 * (p[1] - cy)) for p in pts]
        ax.add_patch(Polygon(shr, closed=True, fc="white", ec="none"))
    by_bearing = {m.bearing_deg: m for m in MOTORS}
    for th in ARMS:
        m = by_bearing[th]
        bar(ax, 135, 178, th, 50, fc="#4a5661", ec=ORANGE, lw=0.8)
        t = math.radians(th)
        ux, uy = math.sin(t), math.cos(t)
        px, py = uy, -ux
        for r in (145, 168):
            for o in (-16, 16):
                ax.add_patch(Circle((r * ux + o * px, r * uy + o * py), 2.2, fc="white", ec="none"))
        # motor-number notches cut into the plate edge beside each pad (count = motor number)
        apothem = PLATE_R * math.cos(math.radians(30))
        for i in range(m.number):
            b = th + 14 + (i - (m.number - 1) / 2) * 3.2
            edge_r = apothem / math.cos(math.radians(th + 30 - b))
            nx, ny = pol(edge_r, b)
            ax.add_patch(Circle((nx, ny), 4.5, fc="white", ec="none"))
        lx, ly = pol(118, th + 14)
        ax.text(
            lx,
            ly,
            f"M{m.number}",
            color=TAPE[m.tape],
            fontsize=8,
            fontweight="bold",
            ha="center",
            va="center",
        )
    for k in range(6):
        for o in (-14, 14):
            ang = 60 * k + o
            keyed = (
                ang == 254
            )  # one standoff moved 6 deg: the plate only fits one way up and around
            x, y = pol(160, ang + 6 if keyed else ang)
            ax.add_patch(
                Circle((x, y), 2.6 if keyed else 2.2, fc=ORANGE if keyed else "white", ec="none")
            )
    ax.add_patch(Circle((0, 0), 25, fc="white", ec="none"))
    # FWD arrow cut through the plate
    ax.add_patch(
        Polygon(
            [(0, 150), (-14, 128), (-5, 128), (-5, 100), (5, 100), (5, 128), (14, 128)],
            fc="white",
            ec="none",
        )
    )
    # top/bottom key notches on the front flat: 1 notch = TOP, 2 notches = BOTTOM
    fy = PLATE_R * math.cos(math.radians(30))
    notches = (0,) if which == "top" else (-18, 18)
    for nx in notches:
        ax.add_patch(
            Polygon([(nx - 7, fy + 1), (nx + 7, fy + 1), (nx, fy - 10)], fc="white", ec="none")
        )
    if which == "top":
        for x in (-55, 55):
            ax.add_patch(
                FancyBboxPatch(
                    (x - 3, -165),
                    6,
                    210,
                    boxstyle="round,pad=0,rounding_size=3",
                    fc="white",
                    ec="none",
                )
            )
            for yy in range(-150, 40, 20):
                ax.plot([x + 5, x + 10], [yy, yy], color="white", lw=0.8)
        for x, y in ((-140, -60), (140, -60)):
            for dx, dy in ((-8, -8), (8, -8), (-8, 8), (8, 8)):
                ax.add_patch(Circle((x + dx, y + dy), 1.6, fc="white", ec="none"))
    else:
        for x in (-120, 120):
            for y in (-90, 90):
                ax.add_patch(Circle((x, y), 1.7, fc="#9fbde3", ec="none"))
    for x in (-70, 70):
        for y in (-95, 95):
            ax.add_patch(Circle((x, y), 1.7, fc=BLUE, ec="none"))
    dim(ax, (-PLATE_R, -232), (PLATE_R, -232), "380 mm across corners")
    for xx in (-PLATE_R, PLATE_R):
        ax.plot([xx, xx], [-240, -5], color=BLUE, lw=0.4, ls=":")
    dim(ax, (-260, -fy), (-260, fy), "329 mm across flats", rot=90)
    for yy in (-fy, fy):
        ax.plot([-268, -100], [yy, yy], color=BLUE, lw=0.4, ls=":")
    label = "TOP plate: 1 notch" if which == "top" else "BOTTOM plate: 2 notches"
    callout(ax, (0, fy - 5), (240, 245), label, color=ORANGE)
    callout(ax, (0, 125), (240, 175), "FWD arrow cut through")
    callout(
        ax, pol(171, 44), (240, 105), "Motor-number notches\n(count = motor number)", color=ORANGE
    )
    callout(
        ax,
        pol(160, 260),
        (-250, -170),
        "Offset standoff hole (orange):\nplate only fits one way",
        color=ORANGE,
        ha="right",
    )
    callout(ax, pol(160, 30), (240, 30), "Fold-joint pad, 4× M4")
    if which == "top":
        callout(ax, (55, 20), (240, -40), "Battery sled slots with\n20 mm tick marks")
        callout(ax, (-140, -60), (-250, -240), "GNSS mast feet", ha="right")
    else:
        callout(ax, (120, -90), (240, -40), "Rail clamp holes", color=BLUE)
    callout(ax, (-70, 95), (-250, 230), "Avionics tray, 4× M3", color=BLUE, ha="right")
    ax.set_xlim(-300, 420)
    ax.set_ylim(-265, 260)
    ax.set_aspect("equal")
    ax.axis("off")
    save(fig, name)


# ------------------------------------------------------------------------------ assembly figures


def tube():
    fig, ax = plt.subplots(figsize=(7.2, 2.8))
    length = DEFAULT.tube_len_mm
    ax.add_patch(Rectangle((0, -20), length, 40, fc="#d7dde2", ec=INK, lw=0.8))
    ax.add_patch(Rectangle((0, -20), 50, 40, fc="none", ec=ORANGE, lw=1.0, hatch="////"))
    ax.add_patch(Rectangle((52, -21), 6, 42, fc=INK, ec="none"))
    ax.add_patch(Rectangle((75, -21), 22, 42, fc="#f2c94c", ec="none"))
    ax.text(86, 0, "5", ha="center", va="center", fontsize=9, fontweight="bold", color=INK)
    ax.add_patch(Rectangle((length - 120, -21), 30, 42, fc=TAPE["blue"], ec="none"))
    ax.add_patch(Circle((length - 20, 0), 4.6, fc="white", ec=INK, lw=0.8))
    dim(
        ax,
        (0, -45),
        (length, -45),
        f"{length:.0f} mm (final length set from the X8 G2 D40 drawing)",
    )
    marks = [
        (25, "Root end goes into the fold joint. No holes here."),
        (55, "Black line: socket depth. Push in until the line touches the joint."),
        (86, "Number label = motor number (5 shown)."),
        (length - 105, "Color band: green = CW, blue = CCW."),
        (length - 20, "The only hole: X8 G2 rivet, drilled with the jig."),
    ]
    for i, (x, _) in enumerate(marks, start=1):
        ax.plot([x, x], [21, 48], color=INK2, lw=0.5)
        ax.add_patch(Circle((x, 60), 12, fc=ORANGE, ec="none"))
        ax.text(
            x, 60, str(i), ha="center", va="center", fontsize=7.5, fontweight="bold", color="white"
        )
    for i, (_, text) in enumerate(marks, start=1):
        ax.text(0, -80 - (i - 1) * 22, f"{i}   {text}", fontsize=7.2, color=INK, va="center")
    ax.set_xlim(-20, length + 40)
    ax.set_ylim(-180, 80)
    ax.set_aspect("equal")
    ax.axis("off")
    save(fig, "asm_tube")


def asm_plan(name, hl, motor_tags=False, disc_by_dir=False, payload=False, note=None):
    fig, ax = plt.subplots(figsize=(7.0, 6.6))
    _structure(ax, hl=hl, motor_tags=motor_tags, disc_by_dir=disc_by_dir, discs=disc_by_dir)
    _payload(ax, faint=not payload)
    fwd(ax, 0, 1000, 1150)
    if note:
        ax.text(0, -1240, note, ha="center", fontsize=8, color=INK2)
    lim = 1300 if disc_by_dir else 1050
    ax.set_xlim(-lim, lim)
    ax.set_ylim(-1300 if disc_by_dir else -1080, 1200)
    ax.set_aspect("equal")
    ax.axis("off")
    save(fig, name)


def joints():
    fig, ax = plt.subplots(figsize=(6.4, 5.8))
    ax.add_patch(Polygon(hexagon(PLATE_R), closed=True, fc="#E3E7EA", ec=INK, lw=1.0))
    by_bearing = {m.bearing_deg: m for m in MOTORS}
    for th in ARMS:
        m = by_bearing[th]
        bar(ax, 140, 265, th, 54, fc="#9aa5ae", ec=INK, lw=0.8)
        bar(ax, 265, 420, th, 40, fc=TAPE[m.tape], ec="none", alpha=0.35)
        tx, ty = pol(330, th)
        ax.text(
            tx,
            ty,
            f"M{m.number}  {m.direction}\n{'•' * m.number}",
            ha="center",
            va="center",
            fontsize=9,
            fontweight="bold",
            color=TAPE[m.tape],
            bbox=dict(fc="white", ec=TAPE[m.tape], boxstyle="round,pad=0.3"),
        )
    fwd(ax, 0, 380, 470)
    ax.text(
        0,
        -440,
        "Dots = notches cut beside each pad. Count them; match the number on the arm.",
        ha="center",
        fontsize=7.5,
        color=INK2,
    )
    ax.set_xlim(-480, 480)
    ax.set_ylim(-470, 490)
    ax.set_aspect("equal")
    ax.axis("off")
    save(fig, "asm_joints")


def stack():
    fig, ax = plt.subplots(figsize=(7.2, 2.6))
    for z, lab in ((30, "TOP plate (1 notch)"), (-33, "BOTTOM plate (2 notches)")):
        ax.add_patch(Rectangle((-190, z), 380, 3, fc=INK, ec="none"))
        ax.text(205, z + 1.5, lab, va="center", fontsize=8, color=INK)
    for x in (-160, -80, 80, 160):
        ax.add_patch(Rectangle((x - 3, -30), 6, 60, fc="#9aa5ae", ec=INK, lw=0.4))
    ax.text(-160, -48, "standoffs, M4 × 60", ha="center", fontsize=7, color=INK2)
    for x in (-190, 190 - 86):
        ax.add_patch(Rectangle((x, -30), 86, 60, fc="#b9c2c9", ec=INK, lw=0.6))
    ax.text(-147, 0, "fold joint", ha="center", va="center", fontsize=7)
    ax.add_patch(Rectangle((-100, -18), 200, 3, fc=BLUE, ec="none"))
    for x in (-70, 70):
        ax.add_patch(Circle((x, -21), 3.5, fc="#3b3b3b", ec="none"))
    ax.add_patch(Rectangle((-63, -15), 126, 38, fc=COOL, ec=BLUE, lw=0.8))
    ax.text(
        0,
        4,
        "autopilot / Jetson board\n(arrow forward)",
        ha="center",
        va="center",
        fontsize=7,
        color=BLUE,
    )
    callout(ax, (70, -21), (300, -60), "4 dampers under the tray", color=BLUE)
    ax.annotate(
        "",
        xy=(-260, 31.5),
        xytext=(-260, -31.5),
        arrowprops=dict(arrowstyle="<->", color=BLUE, lw=0.7),
    )
    ax.text(-268, 0, "63 mm", rotation=90, va="center", ha="right", fontsize=7.5, color=BLUE)
    ax.set_xlim(-300, 470)
    ax.set_ylim(-80, 60)
    ax.set_aspect("equal")
    ax.axis("off")
    save(fig, "asm_stack")


# ------------------------------------------------------------------------------ charts

MASS_GROUPS = {
    "Arm tubes (6)": ("arm_tube",),
    "Fold joints (6)": ("fold_joint",),
    "Center body": ("center_plate", "standoff", "avionics_tray"),
    "Landing gear": ("leg_tube", "skid_tube", "leg_top_clamp", "leg_tee"),
    "Payload deck + sensor mounts": (
        "payload_rail",
        "rail_clamp",
        "front_cross_plate",
        "rear_plate",
        "pixy_damping_plate",
        "oak_bracket",
        "lidar_bracket",
    ),
    "Battery sled": ("battery_sled",),
    "GNSS + antenna mounts": ("gnss_mast", "antenna_mounts"),
    "Fasteners": ("fasteners",),
    "Weather canopy (optional)": ("canopy",),
}

COST_GROUPS = {
    "Arm tubes, 40x36 mm (7)": ("arm_tube",),
    "Fold joints, RJX3763 (7)": ("fold_joint",),
    "Center plates, 3 mm (2)": ("center_plate",),
    "Deck and tray plates, 2 mm (5)": ("deck_plates",),
    "Fit-check cut set": ("fit_check_set",),
    "25 mm and 16 mm tubes": ("rail_leg_tube", "skid_tube"),
    "Clamps and tees": ("tube_clamp", "leg_tee"),
    "Dampers, masts, standoffs": ("damper_balls", "gnss_mast", "standoff"),
    "Fasteners, straps, sled rails": ("fasteners", "straps_rails"),
    "Printed brackets, jigs, canopy": ("printed_parts",),
    "Labels + torque screwdriver": ("labeling_kit", "torque_driver"),
    "Load-test kit": ("load_test_kit",),
}


def _style(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(INK2)
    ax.tick_params(colors=INK2, labelsize=7.5)
    ax.grid(axis="x", color=GRID, lw=0.6)
    ax.set_axisbelow(True)


def grouped(groups, value):
    parts = {p.id: p for p in load_parts()}
    used = {pid for ids in groups.values() for pid in ids}
    missing = sorted(set(parts) - used)
    if value == "mass":
        missing = [m for m in missing if parts[m].installed_mass_kg > 0]
    else:
        missing = [m for m in missing if parts[m].cost_usd("high") > 0]
    if missing:
        raise ValueError(f"ledger rows not assigned to a chart group: {missing}")
    return {name: [parts[i] for i in ids] for name, ids in groups.items()}


def mass_chart():
    rows = [
        (n, sum(p.installed_mass_kg for p in ps)) for n, ps in grouped(MASS_GROUPS, "mass").items()
    ]
    rows.sort(key=lambda r: r[1])
    fig, ax = plt.subplots(figsize=(6.6, 2.9))
    ax.barh([r[0] for r in rows], [r[1] for r in rows], color=BLUE, height=0.62)
    for i, (_, v) in enumerate(rows):
        ax.text(v + 0.02, i, f"{v:.2f} kg", va="center", fontsize=7.5, color=INK)
    _style(ax)
    ax.set_xlim(0, 1.75)
    ax.set_xlabel("kg", color=INK2)
    ax.tick_params(axis="y", labelsize=8, labelcolor=INK)
    save(fig, "chart_mass")


def cost_chart():
    rows = []
    for name, ps in grouped(COST_GROUPS, "cost").items():
        rows.append((name, *(sum(p.cost_usd(w) for p in ps) for w in ("low", "likely", "high"))))
    rows.sort(key=lambda r: r[2])
    fig, ax = plt.subplots(figsize=(6.8, 3.6))
    for i, (_, lo, likely, hi) in enumerate(rows):
        ax.plot([lo, hi], [i, i], color=BLUE, lw=5, alpha=0.28, solid_capstyle="round")
        ax.plot([likely], [i], "o", color=BLUE, ms=6.5, mec="white", mew=1.2)
        ax.text(
            hi + 18,
            i,
            f"${likely:,.0f}  (${lo:,.0f}-${hi:,.0f})",
            va="center",
            fontsize=7,
            color=INK,
        )
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r[0] for r in rows], fontsize=7.8, color=INK)
    _style(ax)
    ax.set_xlim(0, 1200)
    ax.set_xlabel(
        "USD before contingency (dot = likely, bar = low to high)", color=INK2, fontsize=8
    )
    save(fig, "chart_cost")


def model_chart():
    from coyote.frame.docs_src.pdfkit import (
        LB,
        SCENARIO_NEW,
        SCENARIO_OLD,
        by_battery,
        scenario_results,
    )

    old = by_battery(scenario_results(SCENARIO_OLD, "conservative"))
    new = by_battery(scenario_results(SCENARIO_NEW, "conservative"))
    ids = ["tattu_neo_26ah", "tattu_neo_33ah", "tattu_neo_36ah", "tattu_22ah_smart"]
    names = ["Neo 26Ah", "Neo 33Ah", "Neo 36Ah", "Conventional\n22Ah smart"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.2, 2.9), sharey=True)
    h = 0.36
    for ax, key, ref, label, lim, lo in (
        (a1, "min", 20, "Modeled hover minutes (conservative)", 31, 0),
        (a2, "lb", 55, "Takeoff weight (lb)", 59, 40),
    ):
        for k, (res, color, lab) in enumerate(
            ((old, BLUE, "E616P baseline"), (new, ORANGE, "Coyote-1700"))
        ):
            ys = [i + (h / 2 if k == 0 else -h / 2) for i in range(len(ids))]
            vals = [
                (res[i].minutes or 0.0) if key == "min" else res[i].takeoff_kg / LB for i in ids
            ]
            ax.barh(ys, [v - lo for v in vals], h, left=lo, color=color, label=lab)
            for y, v in zip(ys, vals, strict=True):
                ax.text(
                    v + 0.3,
                    y,
                    f"{v:.1f}",
                    va="center",
                    fontsize=7,
                    color=INK,
                    bbox=dict(fc="white", ec="none", pad=0.4),
                )
        ax.axvline(ref, color=INK, lw=0.9, ls=(0, (4, 2)))
        ax.text(
            ref,
            -0.75,
            "R5 target: 20 min" if key == "min" else "Part 107: 55 lb",
            ha="center",
            va="bottom",
            fontsize=7,
            bbox=dict(fc="white", ec="none", pad=0.6),
        )
        ax.set_ylim(len(ids) - 0.5, -0.95)
        _style(ax)
        ax.set_xlim(lo, lim)
        ax.set_xlabel(label, color=INK2, fontsize=8)
    a1.set_yticks(range(len(ids)))
    a1.set_yticklabels(names, fontsize=8, color=INK)
    hs, ls_ = a1.get_legend_handles_labels()
    fig.legend(
        hs,
        ls_,
        loc="upper center",
        ncol=2,
        fontsize=7.5,
        frameon=False,
        bbox_to_anchor=(0.55, 1.07),
    )
    fig.tight_layout(w_pad=2)
    save(fig, "chart_model")


def gantt():
    tasks = [
        ("You buy 1 fold joint + 1 tube; measure them", 0, 1.5, "o"),
        ("Parametric CAD, DXFs, printable jigs and dummies", 1, 2.5, "d"),
        ("Fit-check cut (plywood/ABS) arrives; dry assembly", 2.5, 3.5, "b"),
        ("Order remaining tubes + joints (long lead)", 3, 5.5, "o"),
        ("Rev C fixes; order carbon plates", 3.5, 4.5, "o"),
        ("Single-arm proof, twist and tap tests", 5.5, 6.5, "t"),
        ("Full frame build, weigh-in, CG, model update", 6.5, 7.5, "b"),
        ("Propulsion + avionics integration (outside frame scope)", 7.5, 9, "x"),
        ("Tethered hover + vibration survey (after X500, R8)", 9, 10, "t"),
    ]
    col = {"d": BLUE, "b": STEEL, "o": ORANGE, "t": "#00a888", "x": "#9aa5ae"}
    fig, ax = plt.subplots(figsize=(7.2, 3.0))
    for i, (name, s, e, k) in enumerate(tasks):
        ax.barh(i, e - s, left=s, height=0.55, color=col[k])
        ax.text(-0.15, i, name, ha="right", va="center", fontsize=7.4, color=INK)
    ax.set_yticks([])
    ax.invert_yaxis()
    ax.set_xlim(0, 10)
    ax.set_xticks(range(0, 11))
    ax.set_xticklabels([f"W{w}" for w in range(0, 11)], fontsize=7, color=INK2)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.grid(axis="x", color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)
    handles = [
        Line2D([], [], color=c, lw=6, label=lab)
        for c, lab in (
            (BLUE, "Design (Claude)"),
            (ORANGE, "Order / lead time"),
            (STEEL, "Build (you)"),
            ("#00a888", "Test"),
            ("#9aa5ae", "Outside frame scope"),
        )
    ]
    ax.legend(
        handles=handles,
        ncol=5,
        fontsize=6.8,
        frameon=False,
        loc="upper center",
        bbox_to_anchor=(0.2, -0.1),
    )
    save(fig, "chart_gantt")


def build_all() -> None:
    plan()
    plan(dark=True, name="cover_plan", labels=False)
    detail()
    side()
    front()
    plate("plate", "top")
    plate("plate_bottom", "bottom")
    tube()
    joints()
    stack()
    asm_plan("asm_arms", hl=("arms", "joints", "plate"), motor_tags=True)
    asm_plan(
        "asm_motors",
        hl=("arms", "motors", "discs", "plate", "joints"),
        motor_tags=True,
        disc_by_dir=True,
    )
    front("asm_gear", hl=("legs",))
    asm_plan("asm_deck", hl=("plate", "legs"), payload=True)
    side("asm_sensors", hl=("sensors", "payload", "gnss"))
    side("asm_cg", hl=("battery",), cg=True)
    mass_chart()
    cost_chart()
    model_chart()
    gantt()


if __name__ == "__main__":
    build_all()
