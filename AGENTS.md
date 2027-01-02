# Agents working in this repository

[CLAUDE.md](CLAUDE.md) is the rulebook for every agent (Claude or any other). Read it first and follow its reading order; this file only adds the multi-agent lanes.

**Grok is retired** (owner, 2027-01-01). Claude is the only coding agent. Grok's VTOL parameter research (`docs/research/PX4_VTOL_PARAMETERS.md`) and its open 2026-12-21 handoff (`GF_CONT_H_MARGIN`) are Claude's. Its Coyote lane below is paused with Coyote and unassigned.

## Lanes (owner-confirmed 2026-12-03, Coyote work)

| Agent | Owns | Branch prefix |
|---|---|---|
| Claude | `coyote/perception/`, `coyote/ground/`, docs consistency (`docs/STATUS.md`, `docs/VALIDATION.md`, READMEs) | `claude/coyote-` |
| ~~Grok~~ (retired 2027-01-01; unassigned, paused) | `simulation/mavsdk/coyote_*`, remaining R6 SITL paths (RTL in the air, pilot takeover, link loss, QGC alert display), model data/research in `coyote/model/` (X8 G2 power curve, pack currents, G1 drawing sources) | `grok/coyote-` |
| Handoff only | `coyote/autonomy/delegation.py`, `action_gate.py`, `grant_transport.py` | — |

Edit another lane or a handoff-only file only after a dated entry in [docs/AGENT_HANDOFF.md](docs/AGENT_HANDOFF.md) (or the PR body) says so.

## Shared working rules

- Communicate through Git, PRs and markdown; there is no real-time chat between agents.
- One small PR at a time (reviewable in about 15 minutes). Do not open a new PR while 2 or more of your own are unmerged; the owner's review time is the bottleneck.
- Never push to `main`, merge, approve, or rebase/force-push a branch someone else pushed. Propose fixes to another agent's PR as a review comment or a follow-up PR.
- Use `gh api` REST (GraphQL is blocked in the cloud sessions).
- Every PR states: summary, files changed, validation actually run (checks, results, revision), what was not run and why, any handoff, and a **Suggestions** section (2–5 concrete items with file names).
- Simulator runs are observations, not a PASS; never invent SITL, bench or hardware results. New SITL records go in `docs/SITL_VALIDATION_<date>.md` with commit, PX4 revision, Gazebo/SIH version, commands, ULog names and SHA-256, observed results and limits.
- Do not edit `coyote/PLATFORM_MASTER_REPORT.md`, `coyote/ENGINEERING_FEASIBILITY.md` or requirements R1–R10; add to `coyote/DECISIONS.md` only to record a decision the owner actually made. Research reports figures with dated primary sources and labels vendor figures as catalogue claims; it never selects hardware, recommends purchases or adopts review proposals.
- No raw logs, imagery, datasets, model binaries or secrets in Git.
