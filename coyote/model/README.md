# Coyote mass and endurance model

Regenerates the hover-endurance screening table from [`../bom.csv`](../bom.csv) plus a dated scenario file whenever a part changes (proposal P5, adopted 2026-10-18). **Screening estimates only**: catalogue claims, review claims and placeholders, not weighed mass or flight endurance. Requirements R5, R9 and R10 live in [DECISIONS.md](../DECISIONS.md).

## Run

From the repository root:

```bash
python -m coyote.model.endurance                       # Oct 15 configuration, Oct 15 assumptions
python -m coyote.model.endurance --profile conservative \
  --changes coyote/model/decisions_2026-10-18.csv      # current: Oct 18 decisions, E616P frame, P4 assumptions
python -m coyote.model.endurance --profile conservative \
  --changes coyote/model/decisions_2026-12-20.csv      # alternative: Coyote-1700 frame (superseded)
```

## Inputs

| File | What it holds |
|---|---|
| [`../bom.csv`](../bom.csv) | Component ledger; its `battery` row is replaced by each candidate pack |
| [`batteries.csv`](batteries.csv) | Candidate 12S packs from the feasibility study; blank `continuous_a` means not transcribed, and R10 then reports `unknown` |
| [`x8_original_46v.csv`](x8_original_46v.csv) | Original X8 bench thrust/power points. The model interpolates linearly and refuses to extrapolate |
| [`decisions_2026-10-18.csv`](decisions_2026-10-18.csv) | **Current scenario** (E616P frame baseline again since 2026-12-22). remove/add/set_mass rows applying the 2026-10-18 decisions: split camera (P1), Boson+ dropped, X8 G2 mass (P2) |
| [`decisions_2026-12-20.csv`](decisions_2026-12-20.csv) | Alternative (Coyote-1700, superseded 2026-12-22). The 2026-10-18 rows plus the 2026-12-20 frame decision: removes the E616P `frame` and the `structure` placeholder and adds one `coyote1700_frame` row equal to the installed sum of [`../frame/parts.csv`](../frame/parts.csv) (a test checks they match) |

Profiles: `screening` (120 W load, 80% usable, no margin; reproduces ENGINEERING_FEASIBILITY.md section 3 exactly) and `conservative` (the review's P4: 150 W, 70% usable for about a 25% landing reserve, +10% wind/maneuver margin, +0.65 kg mounts/harness).

## Known gaps

- **Propulsion input is a stand-in.** The decision scenarios use X8 G2 *mass* with the *original X8* power curve. The owner will buy motors and ESCs separately (2026-12-22); once they are chosen, add their mass rows and thrust/power table as a new curve CSV and pass `--curve`.
- Split-camera masses are the October 15 review's claims (stills package about 1.1 kg including the camera body; ZT30 870 g), not vendor-verified assemblies.
- Most packs lack a transcribed continuous-current rating, so R10 is unknown for them.
- Hover only: no climb, cruise, gust, temperature, voltage sag or battery-ageing model.
- **Coyote-1700 scenario only: the lighter frame falls below the bench table for small packs.** With the 22Ah semi-solid (both profiles) and the Neo 26Ah (screening profile), per-motor thrust is under the table's lowest point (3.535 kg), so the model reports "outside bench table" instead of guessing. The X8 G2 curve would fix this too.

## Current output (2026-10-18 decisions, EFT E616P frame)

The E616P is the frame baseline again since 2026-12-22, so this is the current scenario. Its frame row is EFT's 6.41 kg catalogue claim plus a 1.20 kg structure placeholder, and propulsion is still the X8 G2 *mass* on the original X8 curve: the owner will buy motors and ESCs separately, which replaces that input once chosen.

**These are predictions, not qualification** (column relabelled 2026-12-21 after an audit; numbers unchanged). R5 asks for at least 20 minutes of *useful* flight with all hardware installed and landing with at least 25% battery remaining, shown by logged hover/mission tests ([DECISIONS.md](../DECISIONS.md)). The model predicts hover only, uses the *original X8* power curve as a stand-in for the X8 G2 in the decision scenario, and lacks battery-current ratings for most packs (R10 `unknown`). A "yes" in the last column means only that the hover prediction reaches 20 minutes.

`decisions_2026-10-18.csv`, `conservative` profile:

| Battery | Takeoff mass | Under 55 lb (R9) | Hover power | Hover current | Current rule (R10) | Predicted hover minutes | Prediction >= 20 min (not R5 evidence) |
|---|---:|---|---:|---:|---|---:|---|
| Tattu 12S 22Ah semi-solid | 22.627 kg (49.9 lb) | yes | 2.458 kW | 55 A | NO | 16.7 | NO |
| Tattu Neo 26Ah 12S | 23.386 kg (51.6 lb) | yes | 2.564 kW | 58 A | unknown | 18.9 | NO |
| Tattu Neo 33Ah 12S | 24.354 kg (53.7 lb) | yes | 2.699 kW | 61 A | unknown | 22.8 | yes |
| Tattu Neo 36Ah 12S | 24.707 kg (54.5 lb) | yes | 2.748 kW | 62 A | unknown | 24.4 | yes |
| Conventional Tattu 22Ah smart | 25.206 kg (55.6 lb) | NO | 2.818 kW | 63 A | unknown | 14.6 | NO |

`decisions_2026-10-18.csv`, `screening` profile:

| Battery | Takeoff mass | Under 55 lb (R9) | Hover power | Hover current | Current rule (R10) | Predicted hover minutes | Prediction >= 20 min (not R5 evidence) |
|---|---:|---|---:|---:|---|---:|---|
| Tattu 12S 22Ah semi-solid | 21.977 kg (48.5 lb) | yes | 2.122 kW | 48 A | NO | 22.1 | n/a |
| Tattu Neo 26Ah 12S | 22.736 kg (50.1 lb) | yes | 2.219 kW | 50 A | unknown | 25.0 | n/a |
| Tattu Neo 33Ah 12S | 23.704 kg (52.3 lb) | yes | 2.341 kW | 53 A | unknown | 30.0 | n/a |
| Tattu Neo 36Ah 12S | 24.057 kg (53.0 lb) | yes | 2.386 kW | 54 A | unknown | 32.2 | n/a |
| Conventional Tattu 22Ah smart | 24.556 kg (54.1 lb) | yes | 2.449 kW | 55 A | unknown | 19.1 | n/a |

## Alternative scenario (2026-12-20, Coyote-1700 frame, superseded 2026-12-22)

Kept for comparison with the custom frame design in [../frame/](../frame/README.md).

`decisions_2026-12-20.csv`, `conservative` profile:

| Battery | Takeoff mass | Under 55 lb (R9) | Hover power | Hover current | Current rule (R10) | Predicted hover minutes | Prediction >= 20 min (not R5 evidence) |
|---|---:|---|---:|---:|---|---:|---|
| Tattu 12S 22Ah semi-solid | 20.933 kg (46.1 lb) | yes | outside bench table | - | - | - | - |
| Tattu Neo 26Ah 12S | 21.692 kg (47.8 lb) | yes | 2.328 kW | 52 A | unknown | 20.8 | yes |
| Tattu Neo 33Ah 12S | 22.660 kg (50.0 lb) | yes | 2.463 kW | 55 A | unknown | 25.0 | yes |
| Tattu Neo 36Ah 12S | 23.013 kg (50.7 lb) | yes | 2.512 kW | 57 A | unknown | 26.7 | yes |
| Conventional Tattu 22Ah smart | 23.512 kg (51.8 lb) | yes | 2.582 kW | 58 A | unknown | 15.9 | NO |

`decisions_2026-12-20.csv`, `screening` profile:

| Battery | Takeoff mass | Under 55 lb (R9) | Hover power | Hover current | Current rule (R10) | Predicted hover minutes | Prediction >= 20 min (not R5 evidence) |
|---|---:|---|---:|---:|---|---:|---|
| Tattu 12S 22Ah semi-solid | 20.283 kg (44.7 lb) | yes | outside bench table | - | - | - | - |
| Tattu Neo 26Ah 12S | 21.042 kg (46.4 lb) | yes | outside bench table | - | - | - | - |
| Tattu Neo 33Ah 12S | 22.010 kg (48.5 lb) | yes | 2.126 kW | 48 A | unknown | 33.1 | n/a |
| Tattu Neo 36Ah 12S | 22.363 kg (49.3 lb) | yes | 2.171 kW | 49 A | unknown | 35.3 | n/a |
| Conventional Tattu 22Ah smart | 22.862 kg (50.4 lb) | yes | 2.235 kW | 50 A | unknown | 21.0 | n/a |

Rerun after any ledger change; these tables are not maintained by hand.
