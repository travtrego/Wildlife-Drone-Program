import csv
from pathlib import Path

import pytest

from coyote.frame.design import (
    DEFAULT,
    MOTORS,
    G,
    arm_check,
    arm_first_mode_hz,
    frame_cost_usd,
    frame_mass_kg,
    hover_force_per_arm_n,
    landing_leg_check,
    load_parts,
    load_sources,
    plate_joint_check,
    tip_gap_mm,
    tip_to_tip_span_mm,
    tube_section,
)
from coyote.model.endurance import (
    PROFILES,
    apply_changes,
    evaluate,
    load_batteries,
    load_bom,
    load_curve,
)

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "coyote" / "model"
SCENARIO = MODEL / "decisions_2026-12-20.csv"


def _scenario_results(profile: str):
    bom = apply_changes(load_bom(ROOT / "coyote" / "bom.csv"), SCENARIO)
    return evaluate(
        bom,
        load_batteries(MODEL / "batteries.csv"),
        load_curve(MODEL / "x8_original_46v.csv"),
        PROFILES[profile],
    )


def test_geometry_gives_72_mm_tip_gap_and_2478_mm_span() -> None:
    assert tip_gap_mm() == pytest.approx(72.0)
    assert tip_to_tip_span_mm() == pytest.approx(2478.0)


def test_1600_mm_wheelbase_would_leave_only_22_mm() -> None:
    from dataclasses import replace

    assert tip_gap_mm(replace(DEFAULT, wheelbase_mm=1600.0)) == pytest.approx(22.0)


def test_tube_section_rejects_impossible_tube() -> None:
    with pytest.raises(ValueError):
        tube_section(40.0, 40.0)


def test_scenario_frame_mass_matches_parts_ledger() -> None:
    with SCENARIO.open(newline="", encoding="utf-8") as handle:
        row = next(r for r in csv.DictReader(handle) if r["id"] == "coyote1700_frame")
    assert float(row["mass_each_kg"]) == pytest.approx(frame_mass_kg(load_parts()), abs=0.0005)


def test_every_ledger_source_is_listed() -> None:
    sources = load_sources()
    for part in load_parts():
        for sid in part.sources.split():
            assert sid in sources, f"{part.id} cites unknown source {sid}"


def test_cost_ledger_totals() -> None:
    parts = load_parts()
    assert frame_cost_usd(parts, "likely", contingency=False) == pytest.approx(2826.43, abs=0.5)
    assert frame_cost_usd(parts, "low") < frame_cost_usd(parts) < frame_cost_usd(parts, "high")


@pytest.mark.parametrize(
    ("battery_id", "takeoff_kg", "minutes"),
    [
        ("tattu_neo_26ah", 21.692, 20.8),
        ("tattu_neo_33ah", 22.660, 25.0),
        ("tattu_neo_36ah", 23.013, 26.7),
    ],
)
def test_conservative_scenario_results(battery_id, takeoff_kg, minutes) -> None:
    result = next(r for r in _scenario_results("conservative") if r.battery.id == battery_id)
    assert result.takeoff_kg == pytest.approx(takeoff_kg, abs=0.001)
    assert result.minutes == pytest.approx(minutes, abs=0.05)
    assert result.under_55_lb is True


def test_light_pack_falls_outside_bench_table_instead_of_extrapolating() -> None:
    result = next(
        r for r in _scenario_results("conservative") if r.battery.id == "tattu_22ah_semisolid"
    )
    assert result.minutes is None


def test_arm_margins() -> None:
    full = arm_check(DEFAULT.max_thrust_kg * G)
    proof = arm_check(1.5 * DEFAULT.max_thrust_kg * G)
    hover = arm_check(hover_force_per_arm_n(22.66))
    assert full.safety_factor > 5.0
    assert proof.safety_factor > 3.5
    assert hover.deflection_mm < 2.0
    assert 20.0 < arm_first_mode_hz() < 32.0


def test_landing_and_plate_checks() -> None:
    assert landing_leg_check(22.66).safety_factor > 4.0
    assert plate_joint_check().bearing_mpa < 60.0


def test_motor_layout_matches_px4_hexa_x_and_alternates() -> None:
    assert sorted(m.number for m in MOTORS) == [1, 2, 3, 4, 5, 6]
    ring = sorted(MOTORS, key=lambda m: m.bearing_deg)
    assert [m.bearing_deg for m in ring] == [30.0, 90.0, 150.0, 210.0, 270.0, 330.0]
    for a, b in zip(ring, ring[1:] + ring[:1], strict=True):
        assert a.direction != b.direction
    for m in MOTORS:
        assert m.tape == ("green" if m.direction == "CW" else "blue")
