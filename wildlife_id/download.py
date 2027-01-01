"""Fetch openly licensed iNaturalist photos of the listed species.

Without --download it only asks the API how many observations match and fetches no
photo. Read "Before any download" in the README first.

    python -m wildlife_id.download
    python -m wildlife_id.download --download --out ~/wildlife-data --terms-checked YYYY-MM-DD
"""

import argparse
import csv
import hashlib
import http.client
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from collections.abc import Callable
from datetime import date
from pathlib import Path

from wildlife_id import manifest
from wildlife_id.jpeg import JpegError, strip_metadata

API_HOST = "api.inaturalist.org"
MEDIA_HOST = "inaturalist-open-data.s3.amazonaws.com"
USER_AGENT = "wildlife-id/0.1 (+https://github.com/travtrego/Wildlife-Drone-Program)"
SPECIES_CSV = Path(__file__).with_name("species.csv")

# iNaturalist ids, looked up through the API on 2027-01-01.
PLACES = {"RI": 8, "MA": 2, "CT": 49}
TAXA = {
    "coyote": 42051,
    "red_fox": 42069,
    "gray_fox": 42076,
    "domestic_dog": 47144,
    "domestic_cat": 118552,
    "white_tailed_deer": 42223,
    "raccoon": 41663,
    "striped_skunk": 41880,
    "virginia_opossum": 42652,
    "fisher": 453109,
    "bobcat": 41976,
    "cottontail": 43096,
    "wild_turkey": 906,
    "gray_squirrel": 46017,
    "red_squirrel": 46260,
    "eastern_chipmunk": 46217,
    "woodchuck": 46095,
    "black_bear": 41638,
}
PETS = {"domestic_dog", "domestic_cat"}

MAX_PHOTO_BYTES = 15_000_000
REQUEST_INTERVAL_S = 1.1
MAX_API_REQUESTS = 2000
MAX_FAILURES_IN_A_ROW = 5


class Stop(RuntimeError):
    """The run cannot continue; the message says why."""


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def http_fetch(url: str, limit: int = MAX_PHOTO_BYTES) -> bytes:
    """GET one URL from an expected host, without following redirects."""
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != "https" or parts.netloc not in (API_HOST, MEDIA_HOST):
        raise Stop(f"unexpected URL host: {parts.netloc}")
    time.sleep(REQUEST_INTERVAL_S)
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    opener = urllib.request.build_opener(_NoRedirect)
    try:
        with opener.open(request, timeout=60) as response:
            data = response.read(limit + 1)
    except urllib.error.HTTPError as error:
        if error.code == 429:
            raise Stop(f"{parts.netloc} says too many requests; try again later") from error
        raise
    except (urllib.error.URLError, TimeoutError) as error:
        raise Stop(f"cannot reach {parts.netloc}: {error}") from error
    except (http.client.HTTPException, ConnectionError) as error:
        raise urllib.error.URLError(f"connection dropped: {error}") from error
    if len(data) > limit:
        raise urllib.error.URLError("file is larger than the size limit")
    return data


def query(species_id: str, state: str, uploaded_since: str | None) -> dict[str, str]:
    params = {
        "taxon_id": str(TAXA[species_id]),
        "place_id": str(PLACES[state]),
        "photos": "true",
        "photo_license": ",".join(manifest.PERMITTED_LICENSES),
        "order_by": "id",
        "order": "desc",
    }
    if species_id in PETS:
        # Pets are "casual" grade on iNaturalist, so research grade would miss most.
        params["identifications"] = "most_agree"
    else:
        params["quality_grade"] = "research"
        params["captive"] = "false"
    if uploaded_since:
        params["created_d1"] = uploaded_since
    return params


def _search(fetch: Callable[[str], bytes], params: dict[str, str]) -> dict:
    url = f"https://{API_HOST}/v1/observations?{urllib.parse.urlencode(params)}"
    try:
        return json.loads(fetch(url))
    except (urllib.error.URLError, json.JSONDecodeError) as error:
        raise Stop(f"observation search failed: {error}") from error


def usable_observation(observation: dict, species_id: str) -> bool:
    """Right taxon, not flagged, and a live animal rather than tracks, scat or a carcass."""
    taxon = observation.get("taxon") or {}
    if TAXA[species_id] not in [taxon.get("id"), *taxon.get("ancestor_ids", [])]:
        return False
    if observation.get("spam") or observation.get("flags"):
        return False
    for note in observation.get("annotations") or []:
        attribute, value = note.get("controlled_attribute_id"), note.get("controlled_value_id")
        if note.get("vote_score", 0) < 0:
            continue
        # 22 is "Evidence of Presence" (24 = organism); 17 is "Alive or Dead" (19 = dead).
        if (attribute == 22 and value != 24) or (attribute == 17 and value == 19):
            return False
    return True


def usable_photo(photo: dict) -> str | None:
    """The 1024 px JPEG URL, or None if the licence, host or format is not accepted."""
    if photo.get("license_code") not in manifest.PERMITTED_LICENSES:
        return None
    if photo.get("hidden") or photo.get("flags"):
        return None
    parts = urllib.parse.urlsplit(photo.get("url") or "")
    folder, _, name = parts.path.rpartition("/")
    size, _, extension = name.partition(".")
    if parts.scheme != "https" or parts.netloc != MEDIA_HOST:
        return None
    if size != "square" or extension.lower() not in ("jpg", "jpeg"):
        return None
    return f"https://{MEDIA_HOST}{folder}/large.{extension}"


def download_species(
    dataset: manifest.Dataset,
    species_id: str,
    state: str,
    wanted: int,
    *,
    uploaded_since: str | None,
    terms_checked: str,
    fetch: Callable[[str], bytes],
    budget: dict[str, int],
) -> Counter:
    """Save up to `wanted` photos of one species and state, one per observation."""
    counts: Counter = Counter()
    seen_observations = {r["observation_id"] for r in dataset.records}
    seen_checksums = {r["sha256"] for r in dataset.records}
    have = sum(r["species_id"] == species_id and r["state"] == state for r in dataset.records)
    params = query(species_id, state, uploaded_since) | {"per_page": "100"}
    failures = 0
    while have < wanted:
        if budget["requests"] <= 0:
            raise Stop("API request limit for one run reached")
        budget["requests"] -= 1
        results = _search(fetch, params).get("results", [])
        if not results:
            break
        params["id_below"] = str(min(o["id"] for o in results))
        for observation in results:
            if have >= wanted:
                break
            if observation["id"] in seen_observations:
                continue
            if not usable_observation(observation, species_id):
                counts["observation_rejected"] += 1
                continue
            chosen = next(
                ((p, url) for p in observation.get("photos", []) if (url := usable_photo(p))),
                None,
            )
            if chosen is None:
                counts["no_usable_photo"] += 1
                continue
            photo, url = chosen
            if budget["bytes"] <= 0:
                raise Stop("media size limit for one run reached")
            try:
                raw = fetch(url)
            except urllib.error.URLError as error:
                failures += 1
                counts["fetch_failed"] += 1
                if failures >= MAX_FAILURES_IN_A_ROW:
                    raise Stop(f"{failures} photo downloads failed in a row: {error}") from error
                continue
            failures = 0
            budget["bytes"] -= len(raw)
            try:
                image = strip_metadata(raw)
            except JpegError:
                counts["bad_jpeg"] += 1
                continue
            checksum = hashlib.sha256(image).hexdigest()
            if checksum in seen_checksums:
                counts["duplicate"] += 1
                continue
            user = observation.get("user") or {}
            credit = user.get("name") or user.get("login")
            if not credit and photo["license_code"] != "cc0":
                counts["no_credit_name"] += 1
                continue
            observed_at = observation.get("time_observed_at")
            dataset.add(
                {
                    "photo_id": manifest.new_photo_id(),
                    "species_id": species_id,
                    "label_basis": "community_unverified"
                    if species_id in PETS
                    else "research_grade",
                    "state": state,
                    "day_night": manifest.day_night(observed_at),
                    "group_id": manifest.group_id(dataset.key, "inaturalist", observation["id"]),
                    "license": photo["license_code"],
                    "overlap": "unknown",
                    "source": "inaturalist",
                    "source_photo_id": photo["id"],
                    "source_url": url,
                    "observation_id": observation["id"],
                    "credit_name": credit or "unknown",
                    "permissions": manifest.permissions(photo["license_code"]),
                    "terms_checked": terms_checked,
                    "sha256": checksum,
                },
                image,
            )
            seen_observations.add(observation["id"])
            seen_checksums.add(checksum)
            have += 1
            counts["saved"] += 1
    return counts


def _past_date(text: str) -> str:
    value = date.fromisoformat(text)
    if value > date.today():
        raise argparse.ArgumentTypeError("date is in the future")
    return value.isoformat()


def main(argv: list[str] | None = None, fetch: Callable[[str], bytes] = http_fetch) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--species", nargs="+", choices=sorted(TAXA), help="default: all")
    parser.add_argument("--states", nargs="+", choices=list(PLACES), default=["RI"])
    parser.add_argument("--max-per-species", type=int, default=50, help="per state")
    parser.add_argument("--uploaded-since", type=_past_date, help="YYYY-MM-DD")
    parser.add_argument("--download", action="store_true", help="fetch photos")
    parser.add_argument("--out", type=Path, help="data folder outside the repository")
    parser.add_argument(
        "--terms-checked",
        type=_past_date,
        help="date you rechecked and recorded iNaturalist's terms",
    )
    args = parser.parse_args(argv)
    if args.download and not (args.out and args.terms_checked):
        parser.error("--download needs --out and --terms-checked")
    with SPECIES_CSV.open(newline="", encoding="utf-8") as handle:
        species = args.species or [row["id"] for row in csv.DictReader(handle)]
    dataset = None
    try:
        if not args.download:
            print("species,state,matching_observations")
            for species_id in species:
                for state in args.states:
                    params = query(species_id, state, args.uploaded_since) | {"per_page": "1"}
                    total = _search(fetch, params)["total_results"]
                    print(f"{species_id},{state},{total}")
            return 0
        dataset = manifest.Dataset(args.out.expanduser())
        budget = {"requests": MAX_API_REQUESTS, "bytes": 2_000_000_000}
        for species_id in species:
            for state in args.states:
                counts = download_species(
                    dataset,
                    species_id,
                    state,
                    args.max_per_species,
                    uploaded_since=args.uploaded_since,
                    terms_checked=args.terms_checked,
                    fetch=fetch,
                    budget=budget,
                )
                print(species_id, state, dict(counts))
    except (Stop, ValueError) as error:
        print(f"stopped: {error}", file=sys.stderr)
        return 1
    finally:
        if dataset:
            dataset.write_shared()
    return 0


if __name__ == "__main__":
    sys.exit(main())
