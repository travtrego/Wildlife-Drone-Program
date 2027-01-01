# Wildlife ID

Identify local animals, including neighbourhood pets, around Portsmouth and the rest of Rhode Island from a camera frame. Owner: Travis. **Status (2027-01-01): design and photo downloader.** The downloader is tested on made-up fixtures only. No real photo or model has been downloaded, and no accuracy result exists.

## Goal

1. Given one frame, report each animal's species, a confidence and a bounding box.
2. Get dog vs coyote vs fox right, including at night.
3. Later, recognise individual coyotes, Travis's own dogs, and pets whose owners chose to send him photos.
4. Plug into the flight software on a Jetson Orin NX.

The intended consumer is Coyote's companion computer (the X500 carries no perception or AI, owner decision 2026-10-21). Requirements stay in [DECISIONS.md](../coyote/DECISIONS.md), and identity stays human-confirmed there (R4). The existing [sighting record](../coyote/perception/README.md) stores reviews; this folder only produces suggestions for it.

**Coyote work is paused** (since 2026-12-03, [program status](../docs/STATUS.md)). This folder is software only: it changes nothing under `coyote/`, and putting it on Coyote (the integration and Jetson work in steps 4 and 7) waits for the owner to lift the pause.

## Design

```
frame -> detector (animal / person / vehicle) -> crop -> species classifier -> detections
                        person -> discarded
```

Planned flight interface (step 4; names may change until then):

| | Fields |
|---|---|
| Input | RGB `uint8` array `(height, width, 3)`, capture time (timezone-aware), sensor name |
| Output, per animal | `species_id` (from [species.csv](species.csv), or `unknown_animal`), `species_confidence`, `detector_confidence`, `box` as `(x_min, y_min, x_max, y_max)` in 0-1 of the frame, `model_version` |

- Output is advisory. This code never connects to or commands a vehicle; PX4 and the pilot keep authority.
- The inference module never imports flight-control code (`x500/`, `fighter_vtol/`, `coyote/autonomy/`, `simulation/`, MAVSDK or pymavlink).
- A low-confidence or unsupported animal is `unknown_animal`, never forced into a class.
- Detector and classifier sit behind a small backend interface, so a model can be swapped for licence, speed or accuracy without changing the output.

## Species

[species.csv](species.csv) is the list. Priority **A**: coyote, red fox, gray fox, domestic dog, domestic cat. **B** and **C** are other mammals and wild turkey.

`ri_presence` records what the list rests on, not what lives where:

- `cited`: the [URI Rhode Island Woods wildlife page](https://web.uri.edu/rhodeislandwoods/wildlife/) names the species.
- `cited_group`: the page names only the group (it says "fox", not which fox), so the species itself is an assumption.
- `assumed`: no source checked; listed because it is expected (pets, for example).

This is a general web page, not occurrence records, and the labels were taken on 2026-12-29 without a recheck since. Presence on Aquidneck Island has not been checked. The [2018-2023 Rhode Island camera-trap dataset](https://pmc.ncbi.nlm.nih.gov/articles/PMC12062420/) (below) is the likeliest source to turn assumptions into documented presence.

## Models (not yet downloaded or run)

| Model | Why | Licence as found 2026-12-29 | Watch out |
|---|---|---|---|
| [DeepFaune New England](https://pmc.ncbi.nlm.nih.gov/articles/PMC12617260/) | 24 northeastern classes, includes dog and cat; needs a separate detector | [USGS software page](https://www.usgs.gov/software/deepfaune-new-england) points to a CC0 catalogue entry. Built on DeepFaune, one of whose [model cards](https://huggingface.co/DeepFaune/deepfaune-vit_small_patch16_dinov3.lvd1689m) says CC BY-SA 4.0. **Confirm the weights' licence on download** | No cottontail, chipmunk or woodchuck class |
| [SpeciesNet](https://github.com/google/cameratrapai) | Over 2,000 labels, with US state filtering | Code and [package](https://pypi.org/project/speciesnet/) Apache-2.0; no separate weights licence found | Version 5.0.7 depends on `megadetector-yolov5`, which is GPL-3.0 |
| [MegaDetector](https://microsoft.github.io/MegaDetector/model_zoo/) | Finds animals, people, vehicles | [V6 varies by variant](https://microsoft.github.io/MegaDetector/model_zoo/): MIT, Apache-2.0 or AGPL-3.0. [V5 code](https://huggingface.co/agentmorris/megadetector/blob/main/README.md) MIT with GPL dependencies | For the flight build prefer an MIT or Apache-2.0 V6 variant, if it measures well enough |

## Photo sources

| Source | Use | Terms as found 2026-12-29 |
|---|---|---|
| iNaturalist (RI, then MA and CT) | Local species photos | Per-photo licence. [Terms](https://www.inaturalist.org/pages/terms) bar using **any** iNaturalist data to train AI for commercial purposes |
| [ENA24-detection](https://lila.science/datasets/ena24detection) (LILA) | Camera-trap images with boxes, eastern North America | CDLA permissive; images with people removed |
| [AMMonitor](https://lila.science/datasets/ammonitor-camera-traps/) (LILA) | New England and Minnesota camera traps | Page gives no licence for the composite; says parts are public domain, asks users to notify dataset owners and cite each. **Not used until Travis decides** |
| [NACTI](https://lila.science/datasets/nacti) (LILA) | Extra North American images | CDLA permissive |
| [Oxford-IIIT Pet](https://huggingface.co/datasets/timm/oxford-iiit-pet/blob/main/README.md) | Dog and cat variety | CC BY-SA 4.0 (dataset metadata on a mirror) |
| [Open Images](https://www.github.com/openimages/dataset/blob/main/READMEV2.md) | More dogs and cats | Images listed CC BY 2.0, annotations CC BY 4.0; each image must be verified |
| Stanford Dogs | **Excluded** | [Licence listed only as "other"](https://huggingface.co/datasets/ksaml/Stanford_dogs/blob/main/README.md) |

A [2018-2023 Rhode Island camera-trap dataset](https://pmc.ncbi.nlm.nih.gov/articles/PMC12062420/) publishes detections, not images. It may later help check which species to expect.

No social media. Every terms entry is rechecked when its downloader is written. The terms above are as read on 2026-12-29 and are not legal advice; where a term is unclear, the source is not used until Travis decides.

### Permitted uses

Each photo gets three separate permissions in its restricted record (below): **train**, **evaluate** (test and report scores) and **share** (show or publish the image itself). A photo is used only for what all of its terms allow.

| Licence or terms | Train | Evaluate | Share the image |
|---|---|---|---|
| CC0, public domain | yes | yes | yes |
| CC BY, CC BY-SA, CDLA permissive | yes | yes | yes, with the required credit (BY-SA: shared adaptations under the same licence) |
| CC BY-NC, BY-NC-SA | only for non-commercial use | only for non-commercial use | non-commercial only, with credit |
| No-derivatives, unlicensed, "all rights reserved", licence unclear | no | no | no |

- The non-commercial (NC) limit covers **evaluation as well as training**. Testing a model is still a use of the photo, so NC photos are not a free "testing only" pool. If the project, a model, or a report built on NC photos is ever used commercially, those photos and anything built on them come out.
- iNaturalist's site terms apply on top of each photo's licence: they bar using any iNaturalist data to train AI for commercial purposes, whatever the photo licence says.
- AMMonitor stays unused until Travis decides. Its page gives no licence for the whole set.

### Before any download

The downloader (step 2) is built and tested on fixtures only. No real photo or weight file is downloaded until Travis has recorded, in this README:

1. that the project is non-commercial, or that NC photos are excluded entirely;
2. for each source to be used, that its terms were rechecked on that date and allow the planned uses;
3. the AMMonitor decision;
4. for each model, the licence of the weights actually downloaded (DeepFaune's weights may differ from its code or catalogue entry).

Recorded so far:

| Item | Record |
|---|---|
| 1. Non-commercial | **Recorded.** Owner decision, Travis, 2026-12-29: the project is non-commercial. CC BY-NC sources may be used within their terms, keeping attribution. Each source's other terms still apply |
| 2. Terms rechecked | Not recorded. An agent reread iNaturalist's [terms](https://www.inaturalist.org/pages/terms) (AI training barred for commercial purposes) and [API practices](https://www.inaturalist.org/pages/api+recommended+practices) on 2027-01-01 from stored copies; that is not the owner's record |
| 3. AMMonitor | Not decided |
| 4. Weights licences | Not recorded |

### Downloader

Run from the repository root with Python 3.11 or newer; no extra packages.

```bash
# Counts only: asks the API how many observations match, fetches no photo.
python -m wildlife_id.download --states RI MA CT

# Photos. Only after "Before any download" above is recorded.
python -m wildlife_id.download --download --out ~/wildlife-data \
    --terms-checked YYYY-MM-DD --uploaded-since 2026-01-01 --max-per-species 50
```

Hosts needed: `api.inaturalist.org` and `inaturalist-open-data.s3.amazonaws.com`.

- `--out` must be outside any Git checkout. It gets `quarantine/` (images, not yet screened for people), `restricted/` (provenance and the grouping key; keep private) and `shared/records.jsonl`.
- One photo per observation, the 1024 px JPEG, only CC0, BY, BY-SA, BY-NC or BY-NC-SA. Metadata is stripped; photos that rely on an EXIF rotation are rejected.
- Wild species: research-grade, not marked captive. Dogs and cats: identifications mostly agree, labelled `community_unverified`.
- Observations annotated as tracks, scat, other non-animal evidence or dead are skipped. Many are not annotated, so labels still need review (step 5).
- `day_night` comes from the observation's local time (day 08:00-15:59, night 21:00-04:59, otherwise `unknown`), not from the image.

Observations matching the query in Rhode Island on 2027-01-01, before the filters above (an upper bound on usable photos):

| Species | All | Uploaded since 2026-01-01 |
|---|---|---|
| Coyote | 203 | 50 |
| Red fox | 120 | 15 |
| Gray fox | 15 | 2 |
| Domestic dog | 52 | 11 |
| Domestic cat | 69 | 19 |
| Bobcat | 46 | 22 |
| Fisher | 32 | 5 |
| Black bear | 21 | 4 |

Rhode Island alone is thin for gray fox, fisher and black bear; `--states RI MA CT` adds neighbours.

### iNaturalist limits

Follow the [API recommended practices](https://www.inaturalist.org/pages/api+recommended+practices): about 1 request per second and 10,000 a day, a custom User-Agent, media under 5 GB per hour and 24 GB per day (more can get a permanent block). The API is not meant for bulk downloads; use exports, GBIF or the open-data bucket for large sets.

## Privacy

Photo records are split in two, so that results can be shared without pointing back at where an animal or its owner was.

**Restricted provenance record** (kept with the photos, outside Git, never shared or attached to results): source, source photo id and URL, observation id, the photographer's name or username as the licence requires it to be credited, licence, the three permissions above, the date the terms were checked, and the file checksum.

**Shared record** (what results, reports and the review tool use): an internal photo id that cannot be turned back into a source id without the restricted record, species label and how it was established, state, day/night, a keyed-hash group id for train/test splitting, the licence code and the overlap label (see *Testing honestly*). It never holds a source URL, an observation link, a photographer's name or username, coordinates, addresses, town or finer place names, or exact timestamps. Image EXIF is stripped.

**Credits are kept, not dropped.** A credits list (name as required, licence, link to the licensed photo) is generated from the restricted record and goes with any image that is shown or published, which is when the licence asks for it. Before an image is shared, its credit link is checked. If the only link available opens a page that shows where it was taken (an iNaturalist photo page links to its observation), the image is not shared. It may still be used for training or evaluation where its permissions allow.
- Any image in which a person is detected is deleted. Until a detector has screened it, a downloaded image stays quarantined and unused.
- No individual pet recognition from public photos.

## Testing honestly

DeepFaune New England's training data [includes iNaturalist, ENA24 and NACTI](https://pmc.ncbi.nlm.nih.gov/articles/PMC12617260/), so scores on those can be too high. SpeciesNet's public sources were not listed.

**A later upload date does not show independence.** A photo uploaded to iNaturalist after a model was trained can still be an old photo, a copy of one already in a dataset, or the same observer, site or animal as training images. Historical datasets (GBIF exports, LILA collections) also gather iNaturalist photos after the fact. So every test photo carries an overlap label per model:

- `known`: the photo, or its observation, is in the model's published training data;
- `none_shown`: the model's published training list can be checked and does not contain it, and no shared observer, site or individual is known;
- `unknown`: anything else, including every case where provenance cannot show separation. This is the default, and it is expected to be the usual label for SpeciesNet.

Results are reported separately for each label, and only `none_shown` is called held-out. Filtering by upload date (for example on or after 2026-01-01) is kept as a way to reduce overlap, not as proof of it. Splits are by observation, never by photo.

**Kinds of evidence, kept apart:**

| Kind | What it shows | What it does not show |
|---|---|---|
| Species list (`species.csv`) | Which classes to support | That a species is present on Aquidneck (see `ri_presence`) |
| Offline evaluation on downloaded ground photos | How a model labels these photos | Accuracy from the air, on our camera, at our altitudes, at night on Coyote |
| Field validation | Accuracy on footage from the intended aircraft and camera, with human-confirmed labels | Nothing yet: none exists, and it waits for the Coyote pause to lift |

No result from this folder qualifies a sensor, a model or an aircraft.

## Data stays out of Git

Photos, manifests and weights live outside the repository; [.gitignore](.gitignore) is a backstop, not the control.

## Roadmap

One reviewable step per run. Dates are targets, not commitments.

| Target | Step | Done when |
|---|---|---|
| 2026-12-29 | 1. This design and species list | Merged |
| 2027-01-01 | 2. Licensed-photo downloader and the two-part manifest (built) | Tested on fixtures only; no real download until the *Before any download* items are recorded |
| 2027-01-05 | 3. Offline baseline of DeepFaune NE and/or SpeciesNet | Per-species results on downloaded photos, split by overlap label; offline evaluation, not field validation |
| 2027-01-12 | 4. Inference module and flight interface | Frame in, detections out, documented |
| 2027-01-19 | 5. Review tool, then fine-tuning on misses | Dog/coyote/fox and night errors measured offline before and after |
| 2027-02 | 6. Individual recognition (own and owner-sent pets, coyotes) | Suggestions only, human-confirmed |
| 2027-03 | 7. Jetson export and optimisation; retrain on flight footage | Speed, memory and accuracy measured on the Orin NX; first field validation on flight footage |

**Next up:** step 3, the evaluation code, tested with a stand-in model. Real results wait for the records above and for photos and weights.

Steps 3 onward need real photos and weights. The cloud build environment refused these hosts on 2026-12-29, so either Travis runs the commands on his laptop or allows: `api.inaturalist.org`, `inaturalist-open-data.s3.amazonaws.com`, `storage.googleapis.com`, `lilawildlife.blob.core.windows.net`, `www.sciencebase.gov`, `code.usgs.gov`, `www.kaggle.com`, `huggingface.co`, `github.com` and `release-assets.githubusercontent.com`. This list is expected, not tested; redirects may add more. On 2027-01-01 `api.inaturalist.org` answered from the cloud environment and `inaturalist-open-data.s3.amazonaws.com` was refused.
