"""Photo permissions and the two-part manifest described in the README.

The restricted record (source ids, credit, checksum) stays with the photos. The
shared record is a projection of it that carries nothing pointing back at the source.
"""

import hashlib
import hmac
import json
import os
import secrets
from datetime import datetime
from pathlib import Path

# Licence code -> may train / evaluate / share. NC rows rely on the owner's
# 2026-12-29 decision that this project is non-commercial. Anything else is refused.
PERMITTED_LICENSES = {
    "cc0": "CC0",
    "cc-by": "CC BY",
    "cc-by-sa": "CC BY-SA",
    "cc-by-nc": "CC BY-NC",
    "cc-by-nc-sa": "CC BY-NC-SA",
}

SHARED_FIELDS = (
    "photo_id",
    "species_id",
    "label_basis",
    "state",
    "day_night",
    "group_id",
    "license",
    "overlap",
)


def permissions(license_code: str) -> dict[str, bool]:
    allowed = license_code in PERMITTED_LICENSES
    return {"train": allowed, "evaluate": allowed, "share": allowed}


def day_night(observed_at: str | None) -> str:
    """Coarse label from the observer's local hour, safe for any Rhode Island date."""
    try:
        hour = datetime.fromisoformat(observed_at or "").hour
    except ValueError:
        return "unknown"
    if 8 <= hour < 16:
        return "day"
    if hour >= 21 or hour < 5:
        return "night"
    return "unknown"


def group_id(key: bytes, source: str, observation_id: int) -> str:
    """Keyed hash, so ids cannot be matched back by trying every observation number."""
    return hmac.new(key, f"{source}:{observation_id}".encode(), hashlib.sha256).hexdigest()[:16]


def new_photo_id() -> str:
    return secrets.token_hex(8)


def shared_record(restricted: dict) -> dict:
    return {field: restricted[field] for field in SHARED_FIELDS}


def credit_line(restricted: dict) -> str:
    """Credit for a shown or published image. The link is the photo file, not the
    observation page, because that page shows where the photo was taken."""
    name = restricted["credit_name"]
    if restricted["license"] == "cc0":
        return f"{name}, no rights reserved (CC0) {restricted['source_url']}"
    licence = PERMITTED_LICENSES[restricted["license"]]
    return f"(c) {name}, some rights reserved ({licence}) {restricted['source_url']}"


class Dataset:
    """Files under one output directory that must be outside any Git checkout."""

    def __init__(self, root: Path) -> None:
        root = Path(root).resolve()
        if any((parent / ".git").exists() for parent in (root, *root.parents)):
            raise ValueError(f"{root} is inside a Git checkout; photos must stay outside Git")
        self.quarantine = root / "quarantine"
        self.provenance = root / "restricted" / "provenance.jsonl"
        self.shared = root / "shared" / "records.jsonl"
        self._key_path = root / "restricted" / "group.key"
        for directory in (self.quarantine, self.provenance.parent, self.shared.parent):
            directory.mkdir(parents=True, exist_ok=True)
        if not self._key_path.exists():
            _write_private(self._key_path, secrets.token_hex(32) + "\n")
        self.key = bytes.fromhex(self._key_path.read_text().strip())
        self.records = []
        if self.provenance.exists():
            lines = self.provenance.read_text(encoding="utf-8").splitlines()
            self.records = [json.loads(line) for line in lines if line]
        self.write_shared()

    def add(self, record: dict, image: bytes) -> None:
        (self.quarantine / f"{record['photo_id']}.jpg").write_bytes(image)
        handle = os.open(self.provenance, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
        with os.fdopen(handle, "a", encoding="utf-8") as out:
            out.write(json.dumps(record, sort_keys=True) + "\n")
        self.records.append(record)

    def write_shared(self) -> None:
        """Rebuild the shared file, so an interrupted run cannot leave it behind."""
        text = "".join(json.dumps(shared_record(r), sort_keys=True) + "\n" for r in self.records)
        partial = self.shared.with_suffix(".tmp")
        partial.write_text(text, encoding="utf-8")
        partial.replace(self.shared)


def _write_private(path: Path, text: str) -> None:
    handle = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(handle, "w", encoding="utf-8") as out:
        out.write(text)
