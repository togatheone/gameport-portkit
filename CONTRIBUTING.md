# Contributing to PortKit

Thanks for helping make PortKit useful across game ports and remasters. Start with the language index in [README.md](README.md); usage guides are available in English, Brazilian Portuguese, and Spanish.

## Project principles

- Keep the toolkit game-agnostic, dependency-light, and read-only when it scans project assets.
- Keep progress estimates separate from test coverage and pre-port readiness.
- Preserve evidence and scope-change history; do not silently improve reported percentages.
- Keep command names, JSON field names, enum values, and manifest schema stable across locales.
- When adding or changing human-facing text, update all three report locales (`en-US`, `pt-BR`, and `es`) and their user documentation.

## Local workflow

Requires Python 3.11 or newer. From the repository root:

```powershell
python -m pip install -e .
python -m compileall -q portkit
portkit --help
portkit --language en-US progress validate examples/demo-progress.json
portkit --language pt-BR mechanics validate examples/demo-mechanics.json
```

Use a temporary project directory when trying `start`, `extend`, or commands that write manifests. Never point smoke checks at a real game-data folder unless the task requires an asset scan.

## Contributions and project data

Describe the user-facing problem, the behavior expected, and any schema changes. Keep examples fictional and small. Do not submit commercial game assets, executables, decrypted keys, user save files, private captures, or personal local paths. The MIT license covers PortKit code only; contributors remain responsible for rights to data they provide.
