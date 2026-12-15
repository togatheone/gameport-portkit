# PortKit

**Languages:** [English (US)](README.md) · [Português (Brasil)](README.pt-BR.md) · [Español](README.es.md)

PortKit is a small, dependency-free toolkit for teams porting or remastering games. It turns recurring work into repeatable records: weighted progress with evidence, asset inventory/diffs, mechanics catalogs, planning history, and test matrices.

The project is deliberately evidence-led. It does not guess completion from lines of code, commit counts, elapsed time, or file totals. People define the scope and acceptance criteria; PortKit checks the records and reports separate implementation and verification measures. It can sit alongside vibe-coding workflows; it does not connect to an AI assistant or send telemetry.

## Install and start a project

Requires Python 3.11 or newer. No runtime packages are required.

```powershell
python -m pip install -e .
portkit --help
portkit start . --name "My Game Port"
```

This creates readiness, progress, mechanics, planning, and test-matrix files under `.portkit`. Keep them in the project repository and update them as evidence is collected. The smaller `init` command remains available to create only the progress and mechanics files.

For a guided pre-port start, use `portkit start <project-directory> --name "My Port"`. In an interactive terminal, PortKit first asks whether the target is Switch or PS Vita, then asks about readiness. It creates the tracking files plus `.portkit/readiness.json`, `.portkit/planning.json`, `.portkit/test-matrix.json`, a human-readable preflight report, and a start-here guide. Pass `--target-platform` to choose the target directly, or use `--non-interactive` to leave readiness checks unknown without prompting. Preflight is a separate checklist, not a progress percentage or certification.

For an existing project that already has `.portkit` files, `portkit extend <project-directory>` adds only missing readiness, planning, and test-matrix files. Existing progress and mechanics manifests are left intact.

Reports, readiness prompts, and starter prose support `en-US` (default), `pt-BR`, and `es`. Put `--language pt-BR` before a command, or set `PORTKIT_LANGUAGE`. Command names, JSON keys, status identifiers, terminal help, and some validation diagnostics stay in English to preserve compatibility across locales.

## Track and share progress

```powershell
portkit progress validate .portkit/progress.json
portkit progress report .portkit/progress.json --output progress.md
```

The report separates:

- **Implementation estimate**: weighted requirement status.
- **Evidence coverage**: how much of the declared scope has recent, passing evidence.
- **Verification depth**: the strongest evidence scope recorded for each requirement.
- **Release gates**: explicit acceptance requirements that must pass before claiming readiness.

To share a report on GitHub, PortKit invokes the official `gh` CLI. The user must opt in explicitly; the default creates a secret, unlisted gist and public listing requires `--public` plus a second confirmation:

```powershell
portkit publish .portkit/progress.json --confirm-upload
portkit publish .portkit/progress.json --public --confirm-upload
```

Secret gists are not private: anyone who obtains the URL can view them. Review the generated report for internal paths, personal data, and unreleased details before uploading. PortKit never publishes during `report` or `init`.

GitHub Actions can place the Markdown report in the workflow summary. See [`examples/port-progress.yml`](examples/port-progress.yml). To adapt it, place the workflow at `.github/workflows/port-progress.yml` and adjust the manifest path. The example uses the current major releases of `actions/checkout` and `actions/setup-python` verified on 15 December 2026; pin full commit SHAs when a repository requires immutable action references.

## Audit game assets

```powershell
portkit assets scan "D:\Game\DATA" --output before.json --hash
portkit assets scan "D:\Game\DATA_UPSCALED" --output after.json --hash
portkit assets compare before.json after.json --output asset-diff.md
```

The scanner records paths, sizes, file types, PNG/BMP/GIF dimensions, WAV channels/sample rates, and optional SHA-256 duplicate groups. The diff reports added/removed files and changed dimensions, hashes, and audio properties. It never modifies source assets.

## Catalog mechanics

```powershell
portkit mechanics validate .portkit/mechanics.json
portkit mechanics report .portkit/mechanics.json --output mechanics.md --mermaid mechanics.mmd
```

Each entry records trigger, rules, inputs/outputs, feedback, dependencies, status, evidence, and tests. PortKit records observations; it does not claim to discover every mechanic automatically from a binary or a few gameplay clips.

## Track planning and test coverage

`planning.json` records risks, decisions, and dated scope changes without silently changing the progress denominator. `test-matrix.json` links reusable test cases to progress requirements and observed mechanics, and records runs across device, controller, resolution, locale, and build configurations. See [README.pt-BR.md](README.pt-BR.md) for command examples.

## Method

Read [`METHODOLOGY.md`](METHODOLOGY.md) before assigning weights or presenting a percentage. It explains scope baselines, acceptance criteria, evidence freshness, confidence limits, and release gates. Translations: [pt-BR](METHODOLOGY.pt-BR.md), [español](METHODOLOGY.es.md).

## Examples

The fictional examples in [`examples/`](examples/) contain no commercial game data. Use them as shape references, not as a prescribed percentage scale.

## License

MIT. A project catalog can still contain sensitive information; the MIT license applies to this toolkit, not to any game data users scan or describe.
