"""Pre-port readiness checklist and report (separate from delivery progress)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from .localization import tr


CHECKS = [
    ("scope", "scope", "blocker", "Is the first milestone and its acceptance criteria written down?"),
    ("source-rights", "source", "blocker", "Is the origin and authorization for the source game materials documented for the planned use?"),
    ("source-reference", "source", "important", "Can the reference/original version be run or observed for comparison?"),
    ("repository-backup", "workflow", "blocker", "Is the work in version control with a recoverable backup?"),
    ("target-toolchain", "target", "blocker", "Is the target platform build toolchain available?"),
    ("target-validation", "target", "blocker", "Is there a way to validate builds on the target device or an appropriate emulator?"),
    ("asset-inventory", "assets", "recommended", "Have the available asset files and formats been inventoried?"),
    ("mechanics-observations", "gameplay", "recommended", "Have core mechanics and the first playable loop been observed and noted?"),
    ("known-risks", "planning", "important", "Are the main technical unknowns and risks recorded?"),
]
STATUSES = {"yes", "no", "unknown", "not_applicable"}


def new_readiness(name: str, approach: str, source_platform: str,
                  target_platform: str, language: str = "en-US") -> dict[str, Any]:
    return {
        "schema_version": 1,
        "project": {
            "name": name,
            "approach": approach,
            "source_platform": source_platform,
            "target_platform": target_platform,
        },
        "created_at": datetime.now(timezone.utc).date().isoformat(),
        "checks": [
            {"id": item_id, "area": area, "impact": impact,
             "question": tr(language, f"readiness.question.{item_id}"),
             "status": "unknown", "evidence": ""}
            for item_id, area, impact, question in CHECKS
        ],
    }


def validate(data: dict[str, Any]) -> list[str]:
    errors = []
    if data.get("schema_version") != 1:
        errors.append("schema_version must be 1.")
    project = data.get("project")
    if not isinstance(project, dict) or not str(project.get("name", "")).strip():
        errors.append("project.name is required.")
    checks = data.get("checks")
    if not isinstance(checks, list):
        errors.append("checks must be an array.")
        return errors
    ids = set()
    for index, check in enumerate(checks):
        label = f"checks[{index}]"
        if not isinstance(check, dict):
            errors.append(f"{label} must be an object.")
            continue
        item_id = str(check.get("id", "")).strip()
        if not item_id or item_id in ids:
            errors.append(f"{label} has a missing or duplicate id.")
        ids.add(item_id)
        if check.get("status") not in STATUSES:
            errors.append(f"{label}.status must be one of: {', '.join(sorted(STATUSES))}.")
        if check.get("impact") not in {"blocker", "important", "recommended"}:
            errors.append(f"{label}.impact must be blocker, important, or recommended.")
        if check.get("impact") == "blocker" and check.get("status") == "not_applicable":
            errors.append(f"{label}: a blocker cannot be marked not_applicable; use unknown and explain why in evidence.")
        for field in ("area", "question"):
            if not str(check.get(field, "")).strip():
                errors.append(f"{label}.{field} is required.")
    expected = {entry[0] for entry in CHECKS}
    if not expected.issubset(ids):
        errors.append("The checklist is missing one or more standard checks.")
    return errors


def summarize(data: dict[str, Any], language: str = "en-US") -> dict[str, Any]:
    errors = validate(data)
    if errors:
        raise ValueError("Invalid readiness checklist:\n- " + "\n- ".join(errors))
    blockers = [c for c in data["checks"] if c["impact"] == "blocker" and c["status"] == "no"]
    open_items = [c for c in data["checks"] if c["status"] in {"unknown", "no"}]
    applicable = [c for c in data["checks"] if c["status"] != "not_applicable"]
    if blockers:
        decision = tr(language, "decision.hold")
    elif open_items:
        decision = tr(language, "decision.conditional")
    else:
        decision = tr(language, "decision.ready")
    return {"project": data["project"], "decision": decision,
            "confirmed": sum(c["status"] == "yes" for c in data["checks"]),
            "not_applicable": sum(c["status"] == "not_applicable" for c in data["checks"]),
            "open": len(open_items), "blockers": len(blockers),
            "checks": data["checks"], "applicable": len(applicable)}


def render_markdown(result: dict[str, Any], language: str = "en-US") -> str:
    project = result["project"]
    lines = [f"# {tr(language, 'readiness.title', name=project['name'])}", "",
             f"- **{tr(language, 'readiness.decision')}:** {result['decision']}",
             f"- **{tr(language, 'readiness.approach')}:** {project.get('approach', 'unspecified')}",
             f"- **{tr(language, 'readiness.source')}:** {project.get('source_platform', 'unspecified')}",
             f"- **{tr(language, 'readiness.target')}:** {project.get('target_platform', 'unspecified')}",
             f"- **{tr(language, 'readiness.checklist')}:** {result['confirmed']} {tr(language, 'readiness.confirmed')} · {result['open']} {tr(language, 'readiness.open')} · {result['blockers']} {tr(language, 'readiness.blockers')}", "",
             f"{tr(language, 'readiness.note')}", "",
             f"| {tr(language, 'readiness.area')} | {tr(language, 'readiness.check')} | {tr(language, 'readiness.impact')} | {tr(language, 'readiness.status')} | {tr(language, 'readiness.evidence')} |",
             "|---|---|---|---|---|"]
    for check in result["checks"]:
        evidence = str(check.get("evidence", "")).replace("|", "\\|").replace("\n", " ")
        question = str(check["question"])
        question_key = f"readiness.question.{check['id']}"
        if question == tr("en-US", question_key):
            question = tr(language, question_key)
        question = question.replace("|", "\\|")
        impact = tr(language, f"value.{check['impact']}")
        status = tr(language, f"value.{check['status']}")
        area = tr(language, f"category.{check['area']}") if check["area"] in {"gameplay", "assets", "target", "source", "workflow", "scope", "planning"} else check["area"]
        lines.append(f"| {area} | {question} | {impact} | {status} | {evidence} |")
    lines.append("")
    return "\n".join(lines)
