"""Downloader and manifest tests on made-up fixtures; nothing here uses the network."""

import csv
import json
import urllib.error
import urllib.parse

import pytest

from wildlife_id import download, manifest
from wildlife_id.jpeg import JpegError, strip_metadata

MEDIA = f"https://{download.MEDIA_HOST}/photos"


def segment(marker: int, payload: bytes) -> bytes:
    return bytes([0xFF, marker]) + (len(payload) + 2).to_bytes(2, "big") + payload


def exif(orientation: int) -> bytes:
    entry = b"\x12\x01\x03\x00\x01\x00\x00\x00" + orientation.to_bytes(2, "little") + b"\0\0"
    return segment(0xE1, b"Exif\0\0II*\0\x08\0\0\0\x01\0" + entry + b"GPS-SECRET")


def jpeg(body: bytes = b"\x01\x02", orientation: int = 1) -> bytes:
    scan = segment(0xDA, b"\0") + body + b"\xff\x00\xff\xd0\x03"
    return b"\xff\xd8" + exif(orientation) + segment(0xFE, b"COMMENT") + scan + b"\xff\xd9"


def observation(number: int, license_code: str | None = "cc-by", **extra) -> dict:
    return {
        "id": number,
        "taxon": {"id": 42051, "ancestor_ids": []},
        "time_observed_at": "2026-03-04T23:15:00-05:00",
        "place_guess": "12 Example Street, Portsmouth",
        "location": "41.6,-71.25",
        "user": {"login": "somebody", "name": "Some Body"},
        "photos": [
            {
                "id": 900 + number,
                "license_code": license_code,
                "attribution": "(c) Pat Photographer, some rights reserved (CC BY)",
                "url": f"{MEDIA}/{number}/square.jpg",
            }
        ],
    } | extra


def fake_fetch(observations: list[dict], requested: list[str] | None = None):
    def fetch(url: str) -> bytes:
        if requested is not None:
            requested.append(url)
        parts = urllib.parse.urlsplit(url)
        if parts.netloc == download.MEDIA_HOST:
            return jpeg(parts.path.split("/")[2].encode())
        below = int(dict(urllib.parse.parse_qsl(parts.query)).get("id_below", 10**9))
        page = [o for o in observations if o["id"] < below]
        return json.dumps({"total_results": len(observations), "results": page}).encode()

    return fetch


def run(dataset, observations, wanted=10):
    return download.download_species(
        dataset,
        "coyote",
        "RI",
        wanted,
        uploaded_since=None,
        terms_checked="2027-01-01",
        fetch=fake_fetch(observations),
        budget={"requests": 10, "bytes": 10**9},
    )


def test_every_listed_species_has_a_taxon_id() -> None:
    with download.SPECIES_CSV.open(newline="", encoding="utf-8") as handle:
        assert {row["id"] for row in csv.DictReader(handle)} == set(download.TAXA)


def test_metadata_is_stripped() -> None:
    clean = strip_metadata(jpeg() + b"TRAILING-SECRET")
    assert b"SECRET" not in clean and b"COMMENT" not in clean and b"Exif" not in clean
    assert clean.startswith(b"\xff\xd8\xff\xda") and clean.endswith(
        b"\x01\x02\xff\x00\xff\xd0\x03\xff\xd9"
    )


@pytest.mark.parametrize("data", [b"GIF89a", jpeg()[:-4], jpeg(orientation=6), b"\xff\xd8\xff\xd9"])
def test_unsafe_jpegs_are_rejected(data: bytes) -> None:
    with pytest.raises(JpegError):
        strip_metadata(data)


def test_only_permitted_licences_are_saved(tmp_path) -> None:
    codes = ["cc0", "cc-by", "cc-by-sa", "cc-by-nc", "cc-by-nc-sa", "cc-by-nd", "cc-by-nc-nd", None]
    dataset = manifest.Dataset(tmp_path)
    counts = run(dataset, [observation(9 - i, code) for i, code in enumerate(codes)])
    assert counts["saved"] == 5 and counts["no_usable_photo"] == 3
    assert {r["license"] for r in dataset.records} == set(manifest.PERMITTED_LICENSES)


def test_tracks_carcasses_and_other_taxa_are_skipped(tmp_path) -> None:
    track = {"controlled_attribute_id": 22, "controlled_value_id": 26, "vote_score": 0}
    dead = {"controlled_attribute_id": 17, "controlled_value_id": 19}
    rejected = [
        observation(3, annotations=[track]),
        observation(2, annotations=[dead]),
        observation(1, taxon={"id": 42069}),
    ]
    assert run(manifest.Dataset(tmp_path), rejected)["observation_rejected"] == 3
    assert not list((tmp_path / "quarantine").iterdir())


def test_other_hosts_and_formats_are_not_fetched() -> None:
    good = observation(1)["photos"][0]
    assert download.usable_photo(good) == f"{MEDIA}/1/large.jpg"
    for url in ("https://static.inaturalist.org/photos/1/square.jpg", f"{MEDIA}/1/square.png"):
        assert download.usable_photo(good | {"url": url}) is None
    with pytest.raises(download.Stop):
        download.http_fetch("https://example.com/x.jpg")


def test_shared_record_cannot_point_back_to_the_source(tmp_path) -> None:
    dataset = manifest.Dataset(tmp_path)
    run(dataset, [observation(777123)])
    dataset.write_shared()
    text = dataset.shared.read_text()
    for secret in (
        "777123",
        "http",
        "somebody",
        "Some Body",
        "Photographer",
        "Portsmouth",
        "41.6",
        "2026-03",
    ):
        assert secret not in text
    shared = json.loads(text)
    assert set(shared) == set(manifest.SHARED_FIELDS)
    assert shared["day_night"] == "night" and shared["overlap"] == "unknown"
    restricted = dataset.provenance.read_text()
    assert "Portsmouth" not in restricted and "41.6" not in restricted
    # The credit is the photo's own attribution, not the observation's uploader.
    assert manifest.credit_line(dataset.records[0]) == (
        f"(c) Pat Photographer, some rights reserved (CC BY) {MEDIA}/777123/large.jpg"
    )
    assert "Some Body" not in restricted


def test_photo_without_attribution_is_not_saved(tmp_path) -> None:
    bare = observation(1)
    del bare["photos"][0]["attribution"]
    assert run(manifest.Dataset(tmp_path), [bare])["no_attribution"] == 1


def test_second_run_adds_no_duplicates_and_keeps_the_limit(tmp_path) -> None:
    observations = [observation(number) for number in (3, 2, 1)]
    run(manifest.Dataset(tmp_path), observations, wanted=2)
    assert run(manifest.Dataset(tmp_path), observations, wanted=2)["saved"] == 0
    assert run(manifest.Dataset(tmp_path), observations, wanted=5)["saved"] == 1
    assert len(list((tmp_path / "quarantine").glob("*.jpg"))) == 3


def test_repeated_failures_stop_the_run(tmp_path) -> None:
    search = fake_fetch([observation(number) for number in range(9, 0, -1)])

    def fetch(url: str) -> bytes:
        if download.MEDIA_HOST in urllib.parse.urlsplit(url).netloc:
            raise urllib.error.URLError("refused")
        return search(url)

    with pytest.raises(download.Stop):
        download.download_species(
            manifest.Dataset(tmp_path), "coyote", "RI", 9, uploaded_since=None,
            terms_checked="2027-01-01", fetch=fetch, budget={"requests": 10, "bytes": 10**9},
        )  # fmt: skip


def test_data_folder_inside_a_checkout_is_refused(tmp_path) -> None:
    (tmp_path / ".git").mkdir()
    with pytest.raises(ValueError):
        manifest.Dataset(tmp_path / "data")


def test_default_run_fetches_no_photo(capsys) -> None:
    requested: list[str] = []
    fetch = fake_fetch([observation(1)], requested)
    assert download.main(["--species", "coyote"], fetch=fetch) == 0
    assert "coyote,RI,1" in capsys.readouterr().out
    assert all(urllib.parse.urlsplit(url).netloc == download.API_HOST for url in requested)


def test_download_needs_the_terms_date(tmp_path) -> None:
    with pytest.raises(SystemExit):
        download.main(["--download", "--out", str(tmp_path)], fetch=fake_fetch([]))


def test_pet_query_does_not_demand_research_grade() -> None:
    assert "quality_grade" not in download.query("domestic_dog", "RI", None)
    assert download.query("coyote", "RI", "2026-01-01")["created_d1"] == "2026-01-01"
