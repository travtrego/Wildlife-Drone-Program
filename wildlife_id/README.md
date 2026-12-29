# Wildlife ID

Identify local animals, including neighbourhood pets, around Portsmouth and the rest of Rhode Island from a camera frame. Owner: Travis. **Status (2026-12-29): design only.** No downloader, model, photo or result exists yet.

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

`ri_presence` is `cited` when the [URI Rhode Island Woods wildlife page](https://web.uri.edu/rhodeislandwoods/wildlife/) mentions the animal (or its group, such as "fox"), otherwise `assumed`. Presence on Aquidneck Island specifically has not been checked.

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

No social media. Every terms entry is rechecked when its downloader is written.

### Licence rule

- Accept for training and testing: CC0, CC BY, CC BY-SA, CDLA permissive.
- CC BY-NC and BY-NC-SA: testing only by default, flagged in the manifest. Training on them waits for Travis to confirm the project stays non-commercial.
- No-derivatives, unlicensed and "all rights reserved": rejected.

### iNaturalist limits

Follow the [API recommended practices](https://www.inaturalist.org/pages/api+recommended+practices): about 1 request per second and 10,000 a day, a custom User-Agent, media under 5 GB per hour and 24 GB per day (more can get a permanent block). The API is not meant for bulk downloads; use exports, GBIF or the open-data bucket for large sets.

## Privacy

- Manifest keeps: source, photo id and page, licence, attribution text, species label, state, day/night, file checksum, and a hashed group id for train/test splitting.
- Manifest never keeps: coordinates, addresses, town or finer place names, exact timestamps, or observation links (an observation page can show where a pet was seen). Image EXIF is stripped.
- The photographer's name appears only as the attribution the licence requires.
- Any image in which a person is detected is deleted. Until a detector has screened it, a downloaded image stays quarantined and unused.
- No individual pet recognition from public photos.

## Testing honestly

DeepFaune New England's training data [includes iNaturalist, ENA24 and NACTI](https://pmc.ncbi.nlm.nih.gov/articles/PMC12617260/), so scores on those can be too high. The baseline will use iNaturalist observations **uploaded on or after 2026-01-01** and report it separately from anything that may overlap training. SpeciesNet's public sources were not listed, so overlap there is unknown. Splits are by observation, never by photo. Ground photos say nothing about accuracy from the air.

## Data stays out of Git

Photos, manifests and weights live outside the repository; [.gitignore](.gitignore) is a backstop, not the control.

## Roadmap

One reviewable step per run. Dates are targets, not commitments.

| Target | Step | Done when |
|---|---|---|
| 2026-12-29 | 1. This design and species list | Merged |
| 2027-01-01 | 2. Licensed-photo downloader and manifest | Tested on fixtures; Travis has a command to run |
| 2027-01-05 | 3. Baseline of DeepFaune NE and/or SpeciesNet | Real per-species results on downloaded photos |
| 2027-01-12 | 4. Inference module and flight interface | Frame in, detections out, documented |
| 2027-01-19 | 5. Review tool, then fine-tuning on misses | Dog/coyote/fox and night errors measured before and after |
| 2027-02 | 6. Individual recognition (own and owner-sent pets, coyotes) | Suggestions only, human-confirmed |
| 2027-03 | 7. Jetson export and optimisation; retrain on flight footage | Speed, memory and accuracy measured on the Orin NX |

**Next up:** step 2, the downloader and manifest.

Steps 3 onward need real photos and weights. The cloud build environment refused these hosts on 2026-12-29, so either Travis runs the commands on his laptop or allows: `api.inaturalist.org`, `inaturalist-open-data.s3.amazonaws.com`, `storage.googleapis.com`, `lilawildlife.blob.core.windows.net`, `www.sciencebase.gov`, `code.usgs.gov`, `www.kaggle.com`, `huggingface.co`, `github.com` and `release-assets.githubusercontent.com`. This list is expected, not tested; redirects may add more.
