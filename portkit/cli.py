"""Command-line interface for PortKit."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys

from . import __version__
from . import assets, mechanics, planning, progress, readiness, test_matrix
from .github import publish_gist
from .localization import SUPPORTED_LANGUAGES, tr


def _write(content: str, output: str | None) -> None:
    if output:
        path = Path(output)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        print(f"Wrote {path}")
    else:
        print(content, end="")


def _json(data: dict) -> str:
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def _localize_progress_template(data: dict, language: str) -> dict:
    for requirement in data.get("requirements", []):
        title_key = f"template.{requirement.get('id')}"
        title = tr(language, title_key)
        if title != title_key:
            requirement["title"] = title
        for criterion in requirement.get("acceptance_criteria", []):
            criterion_key = f"criteria.{criterion.get('id')}"
            text = tr(language, criterion_key)
            if text != criterion_key:
                criterion["text"] = text
    return data


def _progress_parser(subparsers) -> None:
    parser = subparsers.add_parser("progress", help="Validate and report an evidence-backed progress manifest.")
    actions = parser.add_subparsers(dest="action", required=True)
    validate = actions.add_parser("validate", help="Check manifest structure, weights, and evidence.")
    validate.add_argument("manifest")
    report = actions.add_parser("report", help="Render progress as Markdown or JSON.")
    report.add_argument("manifest")
    report.add_argument("--format", choices=("markdown", "json"), default="markdown")
    report.add_argument("--output", "-o")
    report.add_argument("--github-summary", action="store_true", help="Append Markdown to GITHUB_STEP_SUMMARY when set.")


def _assets_parser(subparsers) -> None:
    parser = subparsers.add_parser("assets", help="Inventory and compare game assets.")
    actions = parser.add_subparsers(dest="action", required=True)
    scan = actions.add_parser("scan", help="Scan a tree and record recognized image/audio metadata.")
    scan.add_argument("root")
    scan.add_argument("--hash", action="store_true", help="Hash files for duplicate detection; can take time on large trees.")
    scan.add_argument("--output", "-o", required=True)
    compare = actions.add_parser("compare", help="Compare two previously scanned asset catalogs.")
    compare.add_argument("baseline")
    compare.add_argument("candidate")
    compare.add_argument("--format", choices=("markdown", "json"), default="markdown")
    compare.add_argument("--output", "-o")


def _mechanics_parser(subparsers) -> None:
    parser = subparsers.add_parser("mechanics", help="Validate and document observed game mechanics.")
    actions = parser.add_subparsers(dest="action", required=True)
    validate = actions.add_parser("validate", help="Validate a mechanics catalog.")
    validate.add_argument("catalog")
    validate.add_argument("--matrix", help="Also verify test_ids against a test-matrix JSON file.")
    report = actions.add_parser("report", help="Render a catalog as Markdown and an optional Mermaid graph.")
    report.add_argument("catalog")
    report.add_argument("--output", "-o")
    report.add_argument("--mermaid", help="Also write a Mermaid dependency graph to this path.")


def _readiness_parser(subparsers) -> None:
    parser = subparsers.add_parser("readiness", help="Review pre-port readiness separately from delivery progress.")
    actions = parser.add_subparsers(dest="action", required=True)
    validate = actions.add_parser("validate", help="Check a pre-port checklist.")
    validate.add_argument("checklist")
    report = actions.add_parser("report", help="Render a pre-port readiness report.")
    report.add_argument("checklist")
    report.add_argument("--output", "-o")


def _planning_parser(subparsers) -> None:
    parser = subparsers.add_parser("planning", help="Track risks, decisions, and scope changes.")
    actions = parser.add_subparsers(dest="action", required=True)
    validate = actions.add_parser("validate", help="Validate a project log.")
    validate.add_argument("file")
    report = actions.add_parser("report", help="Render risks, decisions, and scope history.")
    report.add_argument("file")
    report.add_argument("--output", "-o")
    risk = actions.add_parser("risk-add", help="Add a risk entry.")
    risk.add_argument("file"); risk.add_argument("--id", required=True); risk.add_argument("--title", required=True)
    risk.add_argument("--likelihood", choices=sorted(planning.LIKELIHOODS), required=True)
    risk.add_argument("--impact", choices=sorted(planning.LIKELIHOODS), required=True)
    risk.add_argument("--mitigation", required=True); risk.add_argument("--owner", default=""); risk.add_argument("--due", default="")
    update = actions.add_parser("risk-update", help="Change the status or mitigation of a risk.")
    update.add_argument("file"); update.add_argument("id"); update.add_argument("--status", choices=sorted(planning.STATUSES), required=True)
    update.add_argument("--mitigation")
    decision = actions.add_parser("decision-add", help="Record an architecture or project decision.")
    decision.add_argument("file"); decision.add_argument("--id", required=True); decision.add_argument("--title", required=True)
    decision.add_argument("--decision", required=True); decision.add_argument("--rationale", required=True)
    decision.add_argument("--alternative", action="append", default=[])
    change = actions.add_parser("scope-add", help="Record a dated scope or weight change.")
    change.add_argument("file"); change.add_argument("--id", required=True)
    change.add_argument("--change-type", choices=sorted(planning.CHANGE_TYPES), required=True)
    change.add_argument("--requirement-id", required=True); change.add_argument("--description", required=True)
    change.add_argument("--rationale", required=True); change.add_argument("--weight-before", type=float)
    change.add_argument("--weight-after", type=float); change.add_argument("--approved-by", default="")


def _matrix_parser(subparsers) -> None:
    parser = subparsers.add_parser("matrix", help="Manage tests and results across target configurations.")
    actions = parser.add_subparsers(dest="action", required=True)
    validate = actions.add_parser("validate", help="Validate test cases and optional cross-references.")
    validate.add_argument("file"); validate.add_argument("--progress"); validate.add_argument("--mechanics")
    add = actions.add_parser("add", help="Add a reusable test case.")
    add.add_argument("file"); add.add_argument("--id", required=True); add.add_argument("--title", required=True)
    add.add_argument("--category", required=True); add.add_argument("--priority", choices=sorted(test_matrix.PRIORITIES), default="medium")
    add.add_argument("--step", action="append", required=True); add.add_argument("--expected", required=True)
    add.add_argument("--requirement", action="append", default=[]); add.add_argument("--mechanic", action="append", default=[])
    run = actions.add_parser("record", help="Record a test result for a platform/device configuration.")
    run.add_argument("file"); run.add_argument("--test", dest="test_id", required=True)
    run.add_argument("--platform", required=True); run.add_argument("--device", required=True)
    run.add_argument("--build", required=True); run.add_argument("--result", choices=sorted(test_matrix.RESULTS), required=True)
    run.add_argument("--evidence", required=True); run.add_argument("--controller", default="")
    run.add_argument("--resolution", default=""); run.add_argument("--locale", default="")
    run.add_argument("--notes", default=""); run.add_argument("--date", dest="checked_at")
    report = actions.add_parser("report", help="Render the latest result per environment, retaining run history.")
    report.add_argument("file"); report.add_argument("--output", "-o")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="portkit", description="Reusable tools for game ports and remasters.")
    parser.add_argument("--version", action="version", version=f"PortKit {__version__}")
    parser.add_argument("--language", choices=SUPPORTED_LANGUAGES,
                        default=os.environ.get("PORTKIT_LANGUAGE", "en-US"),
                        help="Language for generated reports and starter files (default: en-US).")
    commands = parser.add_subparsers(dest="command", required=True)
    start = commands.add_parser("start", help="Run a simple pre-port checklist and create tracking files.")
    start.add_argument("directory", nargs="?", default=".")
    start.add_argument("--name", required=True, help="Game or port project name.")
    start.add_argument("--approach", choices=("native", "compatibility", "remaster", "other"), default="other")
    start.add_argument("--source-platform", default="unspecified")
    start.add_argument("--target-platform", default="unspecified")
    start.add_argument("--non-interactive", action="store_true", help="Leave all readiness answers as unknown.")
    extend = commands.add_parser("extend", help="Add new PortKit tracking files without overwriting existing ones.")
    extend.add_argument("directory", nargs="?", default=".")
    extend.add_argument("--name", help="Project name; inferred from .portkit/progress.json when available.")
    extend.add_argument("--approach")
    extend.add_argument("--source-platform")
    extend.add_argument("--target-platform")
    init = commands.add_parser("init", help="Create starter progress and mechanics files in a project.")
    init.add_argument("directory", nargs="?", default=".")
    init.add_argument("--name", required=True, help="Project name.")
    init.add_argument("--approach", choices=("native", "compatibility", "remaster", "other"), default="other")
    init.add_argument("--source-platform", default="unspecified")
    init.add_argument("--target-platform", default="unspecified")
    _progress_parser(commands)
    _assets_parser(commands)
    _mechanics_parser(commands)
    _readiness_parser(commands)
    _planning_parser(commands)
    _matrix_parser(commands)
    publish = commands.add_parser("publish", help="Upload a progress report as a GitHub gist using `gh`.")
    publish.add_argument("manifest")
    publish.add_argument("--public", action="store_true", help="Create a publicly listed gist. This cannot be made secret later.")
    publish.add_argument("--confirm-upload", action="store_true", help="Confirm that the report was reviewed for private information.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command == "extend":
            root = Path(args.directory).resolve()
            kit = root / ".portkit"
            if not kit.is_dir():
                raise ValueError(f"No .portkit folder found in {root}; use `portkit start` for a new project.")
            progress_path = kit / "progress.json"
            manifest = json.loads(progress_path.read_text(encoding="utf-8")) if progress_path.exists() else {}
            project = manifest.get("project", {}) if isinstance(manifest, dict) else {}
            if not isinstance(project, dict):
                project = {}
            name = args.name or project.get("name") or root.name
            approach = args.approach or project.get("kind") or "other"
            source = args.source_platform or project.get("source_platform") or "unknown"
            target = args.target_platform or project.get("target_platform") or "unknown"
            templates = Path(__file__).resolve().parent / "templates"
            additions: dict[str, str] = {
                "readiness.json": _json(readiness.new_readiness(name, approach, source, target, args.language)),
                "planning.json": _json({**json.loads((templates / "planning.template.json").read_text(encoding="utf-8")), "project": name}),
                "test-matrix.json": _json({**json.loads((templates / "test-matrix.template.json").read_text(encoding="utf-8")), "project": name}),
            }
            readiness_path = kit / "readiness.json"
            readiness_report = kit / "readiness.md"
            existing_checklist = None
            if readiness_path.exists() and not readiness_report.exists():
                existing_checklist = json.loads(readiness_path.read_text(encoding="utf-8"))
                errors = readiness.validate(existing_checklist)
                if errors:
                    raise ValueError("Existing readiness checklist is invalid:\n- " + "\n- ".join(errors))
            created = []
            for filename, content in additions.items():
                path = kit / filename
                if path.exists():
                    continue
                path.write_text(content, encoding="utf-8")
                created.append(path)
            if readiness_path.exists() and not readiness_report.exists():
                checklist = existing_checklist or json.loads(readiness_path.read_text(encoding="utf-8"))
                errors = readiness.validate(checklist)
                if errors:
                    raise ValueError("Existing readiness checklist is invalid:\n- " + "\n- ".join(errors))
                readiness_report.write_text(readiness.render_markdown(readiness.summarize(checklist, args.language), args.language), encoding="utf-8")
                created.append(readiness_report)
            if created:
                print("Added PortKit files:")
                for path in created:
                    print(f"- {path}")
            else:
                print(f"No files added; PortKit already has the tracking files in {kit}.")
            return 0

        if args.command == "start":
            root = Path(args.directory).resolve()
            kit = root / ".portkit"
            outputs = [kit / "progress.json", kit / "mechanics.json", kit / "readiness.json",
                       kit / "planning.json", kit / "test-matrix.json", kit / "readiness.md",
                       kit / "START-HERE.md"]
            existing = [str(path) for path in outputs if path.exists()]
            if existing:
                raise ValueError("Refusing to overwrite existing PortKit files: " + ", ".join(existing))
            root.mkdir(parents=True, exist_ok=True)
            kit.mkdir(exist_ok=True)
            templates = Path(__file__).resolve().parent / "templates"
            manifest = json.loads((templates / "progress.template.json").read_text(encoding="utf-8"))
            manifest = _localize_progress_template(manifest, args.language)
            manifest["project"].update({"name": args.name, "kind": args.approach,
                                        "source_platform": args.source_platform,
                                        "target_platform": args.target_platform})
            catalog = json.loads((templates / "mechanics.template.json").read_text(encoding="utf-8"))
            catalog["game"]["name"] = args.name
            checklist = readiness.new_readiness(args.name, args.approach,
                                                args.source_platform, args.target_platform, args.language)
            plan = json.loads((templates / "planning.template.json").read_text(encoding="utf-8"))
            plan["project"] = args.name
            matrix = json.loads((templates / "test-matrix.template.json").read_text(encoding="utf-8"))
            matrix["project"] = args.name
            if sys.stdin.isatty() and not args.non_interactive:
                if args.target_platform == "unspecified":
                    print(tr(args.language, "start.platform.prompt"))
                    platform_choices = {"1": "Switch", "2": "PS Vita"}
                    while True:
                        selection = input("  [1/2]: ").strip()
                        if selection in platform_choices:
                            args.target_platform = platform_choices[selection]
                            break
                        print("  Choose 1 for Switch or 2 for PS Vita.")
                print("\n" + tr(args.language, "start.prompt") + "\n")
                for check in checklist["checks"]:
                    print(f"[{check['impact']}] {check['question']}")
                    answer = input("  Answer [u]: ").strip().lower()
                    choices = {"y": "yes", "n": "no", "u": "unknown", "a": "not_applicable"}
                    if answer:
                        if answer not in choices:
                            print("  Unrecognized answer; saved as unknown.")
                            answer = "u"
                        check["status"] = choices[answer]
                    check["evidence"] = input("  Evidence or short note (optional): ").strip()
                    if check["impact"] == "blocker" and check["status"] == "not_applicable":
                        check["status"] = "unknown"
                        check["evidence"] = (check["evidence"] + " ").strip() + "Not applicable was selected; review this blocker."
            intro = (f"# {tr(args.language, 'start.heading')}\n\n"
                     f"{tr(args.language, 'start.body')} "
                     f"{tr(args.language, 'start.guide')}\n\n"
                     "```powershell\n"
                     "portkit readiness report .portkit/readiness.json --output .portkit/readiness.md\n"
                     "portkit progress validate .portkit/progress.json\n"
                     "portkit progress report .portkit/progress.json --output .portkit/progress.md\n"
                     "portkit mechanics validate .portkit/mechanics.json\n"
                     "portkit planning report .portkit/planning.json\n"
                     "portkit matrix report .portkit/test-matrix.json\n"
                     "```\n\n"
                     f"{tr(args.language, 'start.preflight_note')}\n\n"
                     "Use `portkit planning risk-add`, `planning decision-add`, and `planning scope-add` to record project history. "
                     "Use `portkit matrix add` to define tests and `matrix record` to record runs on each device/configuration.\n")
            outputs[0].write_text(_json(manifest), encoding="utf-8")
            outputs[1].write_text(_json(catalog), encoding="utf-8")
            outputs[2].write_text(_json(checklist), encoding="utf-8")
            outputs[3].write_text(_json(plan), encoding="utf-8")
            outputs[4].write_text(_json(matrix), encoding="utf-8")
            outputs[6].write_text(intro, encoding="utf-8")
            summary = readiness.summarize(checklist, args.language)
            report_path = outputs[5]
            report_path.write_text(readiness.render_markdown(summary, args.language), encoding="utf-8")
            print(f"Created the PortKit starter in {kit}")
            print(f"Preflight: {summary['decision']}")
            print(f"Checklist report: {report_path}")
            return 0

        if args.command == "init":
            root = Path(args.directory).resolve()
            root.mkdir(parents=True, exist_ok=True)
            (root / ".portkit").mkdir(exist_ok=True)
            progress_path = root / ".portkit" / "progress.json"
            mechanics_path = root / ".portkit" / "mechanics.json"
            if progress_path.exists() or mechanics_path.exists():
                raise ValueError("Refusing to overwrite existing .portkit files.")
            examples = Path(__file__).resolve().parent / "templates"
            data = json.loads((examples / "progress.template.json").read_text(encoding="utf-8"))
            data = _localize_progress_template(data, args.language)
            data["project"]["name"] = args.name
            data["project"].update({"kind": args.approach, "source_platform": args.source_platform,
                                    "target_platform": args.target_platform})
            progress_path.write_text(_json(data), encoding="utf-8")
            catalog = json.loads((examples / "mechanics.template.json").read_text(encoding="utf-8"))
            catalog["game"]["name"] = args.name
            mechanics_path.write_text(_json(catalog), encoding="utf-8")
            print(f"Created {progress_path} and {mechanics_path}")
            return 0

        if args.command == "progress":
            data = progress.load_manifest(args.manifest)
            errors, warnings = progress.validate_manifest(data)
            if args.action == "validate":
                for error in errors:
                    print(f"ERROR: {error}")
                for warning in warnings:
                    print(f"WARNING: {warning}")
                if not errors:
                    print(f"Valid manifest: {data['project']['name']} ({len(data['requirements'])} requirements).")
                return 1 if errors else 0
            result = progress.analyze(data)
            content = progress.render_markdown(result, args.language) if args.format == "markdown" else _json(result)
            if args.github_summary:
                summary = os.environ.get("GITHUB_STEP_SUMMARY")
                if not summary:
                    raise ValueError("GITHUB_STEP_SUMMARY is not set; run this option inside GitHub Actions.")
                with Path(summary).open("a", encoding="utf-8") as handle:
                    handle.write(content + "\n")
            _write(content, args.output)
            return 0

        if args.command == "assets":
            if args.action == "scan":
                result = assets.scan(args.root, hash_files=args.hash)
                _write(_json(result), args.output)
                return 0
            baseline = json.loads(Path(args.baseline).read_text(encoding="utf-8"))
            candidate = json.loads(Path(args.candidate).read_text(encoding="utf-8"))
            result = assets.compare(baseline, candidate)
            content = assets.render_comparison(result, args.language) if args.format == "markdown" else _json(result)
            _write(content, args.output)
            return 0

        if args.command == "mechanics":
            catalog = json.loads(Path(args.catalog).read_text(encoding="utf-8"))
            known_test_ids = None
            if args.action == "validate" and args.matrix:
                matrix_data = json.loads(Path(args.matrix).read_text(encoding="utf-8"))
                known_test_ids = {test.get("id") for test in matrix_data.get("tests", []) if isinstance(test, dict)}
            errors, warnings = mechanics.validate_catalog(catalog, known_test_ids)
            if args.action == "validate":
                for error in errors:
                    print(f"ERROR: {error}")
                for warning in warnings:
                    print(f"WARNING: {warning}")
                if not errors:
                    print(f"Valid catalog: {catalog['game']['name']} ({len(catalog['mechanics'])} mechanics).")
                return 1 if errors else 0
            if errors:
                raise ValueError("Invalid catalog:\n- " + "\n- ".join(errors))
            _write(mechanics.render_markdown(catalog, args.language), args.output)
            if args.mermaid:
                _write(mechanics.render_mermaid(catalog), args.mermaid)
            return 0

        if args.command == "readiness":
            data = json.loads(Path(args.checklist).read_text(encoding="utf-8"))
            errors = readiness.validate(data)
            if args.action == "validate":
                for error in errors:
                    print(f"ERROR: {error}")
                if not errors:
                    print(f"Valid readiness checklist: {data['project']['name']} ({len(data['checks'])} checks).")
                return 1 if errors else 0
            result = readiness.summarize(data, args.language)
            _write(readiness.render_markdown(result, args.language), args.output)
            return 0

        if args.command == "planning":
            data = planning.load(args.file)
            if args.action == "validate":
                errors = planning.validate(data)
                for error in errors:
                    print(f"ERROR: {error}")
                if not errors:
                    print(f"Valid project log: {data['project']} ({len(data['risks'])} risks, {len(data['decisions'])} decisions, {len(data['scope_changes'])} scope changes).")
                return 1 if errors else 0
            if args.action == "report":
                errors = planning.validate(data)
                if errors:
                    raise ValueError("Invalid project log:\n- " + "\n- ".join(errors))
                _write(planning.render_markdown(data, args.language), args.output)
                return 0
            if args.action == "risk-add":
                planning.add_risk(data, item_id=args.id, title=args.title,
                                  likelihood=args.likelihood, impact=args.impact,
                                  mitigation=args.mitigation, owner=args.owner, due=args.due)
            elif args.action == "risk-update":
                planning.update_risk(data, args.id, args.status, args.mitigation)
            elif args.action == "decision-add":
                planning.add_decision(data, item_id=args.id, title=args.title,
                                      decision=args.decision, rationale=args.rationale,
                                      alternatives=args.alternative)
            elif args.action == "scope-add":
                planning.add_scope_change(data, item_id=args.id, change_type=args.change_type,
                                          requirement_id=args.requirement_id, description=args.description,
                                          rationale=args.rationale, weight_before=args.weight_before,
                                          weight_after=args.weight_after, approved_by=args.approved_by)
            errors = planning.validate(data)
            if errors:
                raise ValueError("Invalid project log:\n- " + "\n- ".join(errors))
            planning.save(args.file, data)
            print(f"Updated project log: {args.file}")
            return 0

        if args.command == "matrix":
            data = json.loads(Path(args.file).read_text(encoding="utf-8"))
            if args.action == "validate":
                progress_data = json.loads(Path(args.progress).read_text(encoding="utf-8")) if args.progress else None
                mechanics_data = json.loads(Path(args.mechanics).read_text(encoding="utf-8")) if args.mechanics else None
                errors = test_matrix.validate(data, progress_data, mechanics_data)
                for error in errors:
                    print(f"ERROR: {error}")
                if not errors:
                    print(f"Valid test matrix: {data['project']} ({len(data['tests'])} test cases).")
                return 1 if errors else 0
            if args.action == "report":
                errors = test_matrix.validate(data)
                if errors:
                    raise ValueError("Invalid test matrix:\n- " + "\n- ".join(errors))
                _write(test_matrix.render_markdown(data, args.language), args.output)
                return 0
            if args.action == "add":
                test_matrix.add_test(data, test_id=args.id, title=args.title,
                                     category=args.category, priority=args.priority,
                                     steps=args.step, expected_result=args.expected,
                                     requirement_ids=args.requirement, mechanic_ids=args.mechanic)
            elif args.action == "record":
                test_matrix.record_run(data, test_id=args.test_id, platform=args.platform,
                                       device=args.device, build=args.build, result=args.result,
                                       reference=args.evidence, controller=args.controller,
                                       resolution=args.resolution, locale=args.locale,
                                       notes=args.notes, checked_at=args.checked_at)
            errors = test_matrix.validate(data)
            if errors:
                raise ValueError("Invalid test matrix:\n- " + "\n- ".join(errors))
            planning.save(args.file, data)
            print(f"Updated test matrix: {args.file}")
            return 0

        if args.command == "publish":
            data = progress.load_manifest(args.manifest)
            result = progress.analyze(data)
            report = progress.render_markdown(result, args.language)
            if not args.confirm_upload:
                raise ValueError("Review the report, then repeat with --confirm-upload to send it to GitHub.")
            if args.public:
                print("WARNING: this will create a publicly listed gist; the visibility cannot be changed back to secret.")
                confirmation = input("Type PUBLIC to continue: ").strip()
                if confirmation != "PUBLIC":
                    print("Cancelled.")
                    return 2
            else:
                print("This creates a secret gist. Secret gists are unlisted, not private; anyone with the URL can view them.")
            url = publish_gist(report, "progress-report.md",
                               f"Port progress: {data['project']['name']}",
                               public=args.public, confirmed=True)
            print(url)
            return 0
    except (OSError, json.JSONDecodeError, ValueError, RuntimeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    return 2
