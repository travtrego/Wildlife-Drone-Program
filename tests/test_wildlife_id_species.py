"""Consistency checks for the wildlife_id species list."""

import csv
from pathlib import Path

SPECIES_CSV = Path(__file__).resolve().parents[1] / "wildlife_id" / "species.csv"

# The 24 DeepFaune New England classes as listed in Clarfeld et al. 2025 (see the README).
DFNE_CLASSES = {
    "American marten", "Bird", "Black bear", "Bobcat", "Coyote", "Domestic cat",
    "Domestic cow", "Domestic dog", "Fisher", "Gray fox", "Gray squirrel", "Human",
    "Moose", "Mouse", "No-species", "Opossum", "Raccoon", "Red fox", "Red squirrel",
    "Skunk", "Snowshoe hare", "White-tailed deer", "Wild boar", "Wild turkey",
}  # fmt: skip


def _rows() -> list[dict[str, str]]:
    with SPECIES_CSV.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def test_ids_and_scientific_names_are_unique() -> None:
    rows = _rows()
    assert rows
    for column in ("id", "scientific_name"):
        values = [row[column] for row in rows]
        assert all(values)
        assert len(values) == len(set(values))


def test_fields_use_known_values() -> None:
    for row in _rows():
        assert row["priority"] in {"A", "B", "C"}, row["id"]
        assert row["ri_presence"] in {"cited", "cited_group", "assumed"}, row["id"]
        assert row["dfne_label"] == "" or row["dfne_label"] in DFNE_CLASSES, row["id"]


def test_look_alikes_and_pets_are_top_priority() -> None:
    priority = {row["id"]: row["priority"] for row in _rows()}
    for species in ("coyote", "red_fox", "gray_fox", "domestic_dog", "domestic_cat"):
        assert priority[species] == "A"


def test_species_without_a_dfne_class_are_known() -> None:
    missing = {row["id"] for row in _rows() if not row["dfne_label"]}
    assert missing == {"cottontail", "eastern_chipmunk", "woodchuck"}


def test_priority_a_species_have_a_dfne_class() -> None:
    missing = [row["id"] for row in _rows() if row["priority"] == "A" and not row["dfne_label"]]
    assert not missing


def test_group_only_citations_are_marked_as_such() -> None:
    # The cited source names "fox", not the species, so neither fox is "cited".
    presence = {row["id"]: row["ri_presence"] for row in _rows()}
    assert presence["red_fox"] == presence["gray_fox"] == "cited_group"
