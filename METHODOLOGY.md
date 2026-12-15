# PortKit progress method, version 1

## Before implementation: readiness checklist

Run `portkit start <directory> --name "..."` before coding to record source/target platforms, port approach, and a first-pass checklist. It asks about scope, documented source-material authorization, version control and backup, target toolchain and validation route, and available reference/gameplay information. Each answer is `yes`, `no`, `unknown`, or (where applicable) `not_applicable`, with an optional evidence note. A `no` on a blocker yields `HOLD`; unknown items remain open. This checklist is a self-assessment, not legal advice, a technical certification, or a delivery percentage. Refresh it with `portkit readiness report` as preparation changes. It is kept distinct from implementation metrics so unknown readiness cannot inflate or deflate delivery progress.

The generated project log records risks, decisions, and every declared scope change with a rationale. PortKit does not silently update requirement weights when a scope-change entry is recorded; edit the manifest deliberately and preserve the dated history. The test matrix links tests to requirement and mechanic IDs, stores each run's configuration and evidence, and presents the latest result per test/configuration while retaining prior runs. A test matrix is a verification view, not a second completion score.

## Why this method

A single percentage is useful only when its scope and evidence are visible. Source-code size, commits, hours spent, number of extracted files, and maps that merely load do not prove that a game port is playable. PortKit treats the percentage as a weighted estimate of defined requirements and reports verification separately.

## 1. Freeze the scope before scoring

Create a requirements list before substantial implementation. Include the engine/platform work, the player-facing loop, campaign content, inputs, rendering, audio, saves, and release checks that belong in the first deliverable. Each requirement needs:

- a stable ID, a short title, and an area;
- an importance weight; all weights must sum to 100;
- observable acceptance criteria;
- a state and evidence records;
- a `gate` flag for requirements that block a named release milestone.

Change weights only with a dated scope revision. Keep removed work in the history or note the change; do not silently shrink the denominator to make the percentage rise. Split a requirement when it mixes independent outcomes.

## 2. Score implementation status

PortKit applies these fixed coefficients to each weighted requirement:

| State | Coefficient | Meaning |
|---|---:|---|
| planned | 0.00 | No implementation begun |
| in_progress | 0.25 | Work has begun; completion is not demonstrated |
| implemented | 0.60 | A build or artifact contains the implementation |
| verified | 0.85 | Acceptance behavior passes at a named test scope |
| accepted | 1.00 | All acceptance checks are marked met and current passing evidence meets the requirement's gate scope |

`implementation estimate = sum(weight × state coefficient) / sum(weights) × 100`.

This number is not a probability of release and is not a statement that the game is 60% playable. It is a status estimate across the frozen requirements.

## 3. Record evidence with scope

Evidence records need a type, result, date, reference, and scope. Useful references include a commit hash, build hash, test log, capture, issue, or hardware run. A log without a result or target is not enough to verify a requirement. `fail` and `inconclusive` evidence are retained; they must not be deleted to improve the score.

Evidence types have a verification-depth coefficient separate from implementation status:

| Evidence | Depth |
|---|---:|
| design_review | 0.15 |
| source_reference | 0.25 |
| build | 0.35 |
| automated_test | 0.55 |
| emulator_test | 0.75 |
| device_test | 0.90 |
| release_acceptance | 1.00 |

The report displays weighted evidence coverage and weighted verification depth separately. A test on desktop or an emulator does not count as a device test. A passing boot does not count as a passing mission. Evidence is considered current for the configured `stale_after_days` window (90 days by default); older proof remains in the manifest but no longer supports current coverage or a release gate.

## 4. Treat release gates as hard requirements

A gate passes only when its status is `accepted`, all listed acceptance criteria are marked met, and a recent passing evidence record meets or exceeds `minimum_gate_evidence`. Every gate must pass before PortKit reports `PASS`. If no gates are defined, the report says `NO GATES DEFINED`; it never infers readiness from a high average.

Define milestones explicitly. A first playable milestone might gate: boot to title, enter a mission through the normal menu, control a character, complete one objective without a scripted override, reach success/failure screens, and save/reload. A full campaign milestone should add gates for every in-scope mission and known critical mechanic.

## 5. Use an uncertainty-aware review cadence

At each release checkpoint:

1. Compare each status with its acceptance criteria and evidence.
2. Mark failed/inconclusive evidence honestly and create a follow-up requirement.
3. Re-run stale or high-risk checks on the target platform.
4. Review the frozen scope and record all additions/removals with rationale.
5. Report all measures and open gates together; do not publish only the headline estimate.

For rough planning, a team may report a range around the implementation estimate (for example ±5–10 percentage points) when weights or acceptance remain subjective. PortKit intentionally does not fabricate a statistical confidence interval: its input is a human-authored work breakdown, not a random sample.

## Known limits

- The tool cannot decide whether the requirements list is complete or the weights are fair.
- A dishonest or overly broad status still produces a misleading estimate; evidence and gates make that easier to detect, not impossible.
- Evidence depth is a labeled validation scope, not a universal quality score.
- The catalog and asset scanner do not prove legal rights, compatibility, or perceptual quality.
- Large files can make optional SHA-256 scanning slower.

The right response to weak evidence is to report low coverage or an open gate, then gather better evidence—not to raise the percentage by changing the formula.
