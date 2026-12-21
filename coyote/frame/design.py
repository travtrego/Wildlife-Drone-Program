"""Coyote-1700 airframe: geometry, mass/cost ledger and screening structural checks.

DESIGN ESTIMATE ONLY. Masses come from geometry or listings, prices from listings or
estimates (see ``parts.csv`` and ``sources.csv``). Nothing here is weighed, purchased,
load-tested or flight-qualified. Requirements live in ``coyote/DECISIONS.md``.

Run from the repository root::

    python -m coyote.frame.design
"""

from __future__ import annotations

import csv
import math
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

FRAME_DIR = Path(__file__).resolve().parent
PARTS_CSV = FRAME_DIR / "parts.csv"
SOURCES_CSV = FRAME_DIR / "sources.csv"
G = 9.80665


@dataclass(frozen=True)
class FrameParams:
    """Rev B design inputs (mm, kg, MPa unless noted)."""

    wheelbase_mm: float = 1700.0  # motor axis to opposite motor axis
    prop_len_mm: float = 778.0  # Hobbywing MFP 30x11S tip to tip (sources S3)
    plate_circumradius_mm: float = 190.0  # center plate corner radius (380 mm across corners)
    pivot_radius_mm: float = 215.0  # fold-joint pivot radius
    plate_spacing_mm: float = 63.0  # between top/bottom plate mid-planes
    tube_od_mm: float = 40.0  # X8 G2 D40 clamp (S1, S3)
    tube_id_mm: float = 36.0
    tube_len_mm: float = 620.0  # nominal cut length; final from X8 G2 D40 drawing + joint
    density_g_cm3: float = 1.55  # roll-wrapped carbon tube
    modulus_mpa: float = 55_000.0  # conservative placeholder until vendor data / proof test
    allowable_mpa: float = 300.0  # conservative placeholder until vendor data / proof test
    max_thrust_kg: float = 17.5  # X8 G2 per axis, sea level (S2)
    motor_tip_mass_kg: float = 0.95  # X8 G2 unit share at the arm tip
    joint_bolts_per_plate: int = 4  # M4 per joint per plate
    bolt_diameter_mm: float = 4.0
    plate_thickness_mm: float = 3.0
    leg_od_mm: float = 25.0
    leg_id_mm: float = 21.0
    leg_len_mm: float = 420.0
    leg_splay_deg: float = 20.0
    skid_track_mm: float = 600.0

    @property
    def motor_radius_mm(self) -> float:
        return self.wheelbase_mm / 2.0

    @property
    def lever_mm(self) -> float:
        """Cantilever from fold-joint pivot to motor axis."""
        return self.motor_radius_mm - self.pivot_radius_mm


DEFAULT = FrameParams()


@dataclass(frozen=True)
class Motor:
    """One rotor of the PX4 Hexarotor x layout (airframe 6001, sources S29/S30)."""

    number: int  # PX4 motor number as shown in QGroundControl (rotor index + 1)
    bearing_deg: float  # clockwise from the nose, seen from above
    position: str
    direction: str  # "CW" or "CCW" seen from above
    tape: str  # mistake-proofing color band on the arm and motor


# PX4 6001: rotor0 (0, +0.5) right, KM -0.05 -> CW; rotor1 left; rotor2 front-left, CW;
# rotor3 rear-right; rotor4 front-right; rotor5 rear-left, CW. Unset KM rotors are CCW.
# Tape colors follow the PX4 airframe reference legend (green = CW, blue = CCW).
MOTORS: tuple[Motor, ...] = (
    Motor(1, 90.0, "right", "CW", "green"),
    Motor(2, 270.0, "left", "CCW", "blue"),
    Motor(3, 330.0, "front-left", "CW", "green"),
    Motor(4, 150.0, "rear-right", "CCW", "blue"),
    Motor(5, 30.0, "front-right", "CCW", "blue"),
    Motor(6, 210.0, "rear-left", "CW", "green"),
)


def tip_gap_mm(p: FrameParams = DEFAULT) -> float:
    """Clearance between adjacent prop tips. On a hex, adjacent motors sit one radius apart."""
    return p.motor_radius_mm - p.prop_len_mm


def prop_inner_radius_mm(p: FrameParams = DEFAULT) -> float:
    """Distance from the aircraft center to the nearest point of any rotor disc."""
    return p.motor_radius_mm - p.prop_len_mm / 2.0


def tip_to_tip_span_mm(p: FrameParams = DEFAULT) -> float:
    return p.wheelbase_mm + p.prop_len_mm


@dataclass(frozen=True)
class Section:
    area_mm2: float
    inertia_mm4: float
    modulus_mm3: float  # section modulus I / c


def tube_section(od_mm: float, id_mm: float) -> Section:
    if not 0 <= id_mm < od_mm:
        raise ValueError("tube inner diameter must be non-negative and smaller than the outer")
    area = math.pi / 4.0 * (od_mm**2 - id_mm**2)
    inertia = math.pi / 64.0 * (od_mm**4 - id_mm**4)
    return Section(area, inertia, inertia / (od_mm / 2.0))


def tube_mass_kg(p: FrameParams = DEFAULT) -> float:
    sec = tube_section(p.tube_od_mm, p.tube_id_mm)
    return sec.area_mm2 * p.tube_len_mm * p.density_g_cm3 / 1e6


@dataclass(frozen=True)
class ArmCheck:
    force_n: float
    moment_nm: float
    stress_mpa: float
    deflection_mm: float
    safety_factor: float


def arm_check(force_n: float, p: FrameParams = DEFAULT) -> ArmCheck:
    """Cantilever tube from the fold-joint pivot with a point load at the motor axis."""
    sec = tube_section(p.tube_od_mm, p.tube_id_mm)
    moment = force_n * p.lever_mm  # N mm
    stress = moment / sec.modulus_mm3
    deflection = force_n * p.lever_mm**3 / (3.0 * p.modulus_mpa * sec.inertia_mm4)
    return ArmCheck(force_n, moment / 1000.0, stress, deflection, p.allowable_mpa / stress)


def hover_force_per_arm_n(takeoff_kg: float) -> float:
    return takeoff_kg / 6.0 * G


def arm_first_mode_hz(p: FrameParams = DEFAULT, modulus_mpa: float | None = None) -> float:
    """First bending mode with a tip mass plus 0.24 of the tube mass (Rayleigh estimate)."""
    e = p.modulus_mpa if modulus_mpa is None else modulus_mpa
    sec = tube_section(p.tube_od_mm, p.tube_id_mm)
    stiffness_n_per_m = 3.0 * e * sec.inertia_mm4 / p.lever_mm**3 * 1000.0
    mass = p.motor_tip_mass_kg + 0.24 * tube_mass_kg(p)
    return math.sqrt(stiffness_n_per_m / mass) / (2.0 * math.pi)


def hover_rotor_hz(
    per_motor_kg: float, ref_thrust_g: float = 2539.0, ref_rpm: float = 1645.0
) -> float:
    """Scale the X8 table point (S4) with thrust proportional to rpm squared."""
    rpm = ref_rpm * math.sqrt(per_motor_kg * 1000.0 / ref_thrust_g)
    return rpm / 60.0


@dataclass(frozen=True)
class LegCheck:
    vertical_n: float
    lateral_n: float
    moment_nm: float
    stress_mpa: float
    safety_factor: float


def landing_leg_check(
    takeoff_kg: float, g_load: float = 2.5, friction: float = 0.5, p: FrameParams = DEFAULT
) -> LegCheck:
    """Hard landing shared by four splayed legs, each treated as a cantilever."""
    vertical = g_load * takeoff_kg * G / 4.0
    lateral = vertical * math.tan(math.radians(p.leg_splay_deg)) + friction * vertical
    sec = tube_section(p.leg_od_mm, p.leg_id_mm)
    moment = lateral * p.leg_len_mm
    stress = moment / sec.modulus_mm3
    return LegCheck(vertical, lateral, moment / 1000.0, stress, p.allowable_mpa / stress)


@dataclass(frozen=True)
class PlateJointCheck:
    couple_n: float
    bolt_shear_n: float
    bearing_mpa: float


def plate_joint_check(p: FrameParams = DEFAULT) -> PlateJointCheck:
    """Arm root moment at full thrust reacted as a push-pull couple across the two plates."""
    moment_nmm = arm_check(p.max_thrust_kg * G, p).moment_nm * 1000.0
    couple = moment_nmm / p.plate_spacing_mm
    shear = couple / p.joint_bolts_per_plate
    bearing = shear / (p.bolt_diameter_mm * p.plate_thickness_mm)
    return PlateJointCheck(couple, shear, bearing)


# ----------------------------------------------------------------------------- ledger


@dataclass(frozen=True)
class Part:
    id: str
    part: str
    spec: str
    qty_installed: int
    qty_buy: int
    mass_each_kg: float
    mass_basis: str
    price_low_usd: float
    price_likely_usd: float
    price_high_usd: float
    price_basis: str
    sources: str
    notes: str

    @property
    def installed_mass_kg(self) -> float:
        return self.qty_installed * self.mass_each_kg

    def cost_usd(self, which: str = "likely") -> float:
        unit = {
            "low": self.price_low_usd,
            "likely": self.price_likely_usd,
            "high": self.price_high_usd,
        }[which]
        return self.qty_buy * unit


def load_parts(path: Path = PARTS_CSV) -> list[Part]:
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    return [
        Part(
            id=r["id"],
            part=r["part"],
            spec=r["spec"],
            qty_installed=int(r["qty_installed"]),
            qty_buy=int(r["qty_buy"]),
            mass_each_kg=float(r["mass_each_kg"]),
            mass_basis=r["mass_basis"],
            price_low_usd=float(r["price_low_usd"]),
            price_likely_usd=float(r["price_likely_usd"]),
            price_high_usd=float(r["price_high_usd"]),
            price_basis=r["price_basis"],
            sources=r["sources"],
            notes=r["notes"],
        )
        for r in rows
    ]


def load_sources(path: Path = SOURCES_CSV) -> dict[str, dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return {r["id"]: r for r in csv.DictReader(handle)}


def frame_mass_kg(parts: Sequence[Part]) -> float:
    return sum(p.installed_mass_kg for p in parts)


CONTINGENCY = 0.10


def frame_cost_usd(parts: Sequence[Part], which: str = "likely", contingency: bool = True) -> float:
    subtotal = sum(p.cost_usd(which) for p in parts)
    return subtotal * (1.0 + CONTINGENCY) if contingency else subtotal


def main() -> int:
    p = DEFAULT
    parts = load_parts()
    mass = frame_mass_kg(parts)
    print("Coyote-1700 Rev B  (DESIGN ESTIMATE - not weighed, load-tested or qualified)")
    print(
        f"wheelbase {p.wheelbase_mm:.0f} mm, prop {p.prop_len_mm:.0f} mm, "
        f"tip gap {tip_gap_mm(p):.0f} mm, span {tip_to_tip_span_mm(p):.0f} mm"
    )
    print(f"frame mass {mass:.3f} kg over {len(parts)} ledger rows")
    for which in ("low", "likely", "high"):
        print(f"frame cost {which}: ${frame_cost_usd(parts, which):,.0f} incl. 10% contingency")
    full = arm_check(p.max_thrust_kg * G, p)
    print(
        f"arm at full thrust: {full.moment_nm:.0f} N m, {full.stress_mpa:.1f} MPa, "
        f"{full.deflection_mm:.1f} mm, SF {full.safety_factor:.1f}"
    )
    print(f"arm first mode ~{arm_first_mode_hz(p):.1f} Hz")
    for m in MOTORS:
        print(f"motor {m.number}: {m.position:<11} {m.direction:<3} tape {m.tape}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
